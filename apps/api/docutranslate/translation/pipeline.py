import json
from collections.abc import Sequence
from typing import Protocol

from sqlalchemy import Connection, Engine, func, select, update

from docutranslate.contracts import Problem
from docutranslate.documents import source_path
from docutranslate.pdf_input import parse_pdf
from docutranslate.repository import document_row, new_id
from docutranslate.schema import blocks, jobs, pages, segments
from docutranslate.settings import Settings
from docutranslate.translation.local_model import MAX_INPUT_TOKENS
from docutranslate.translation.opus import TranslationError
from docutranslate.translation.protection import protect, restore, split_prose
from docutranslate.worker_store import Claim, checkpoint, claimed


class Provider(Protocol):
    def token_count(self, text: str) -> int: ...
    def translate_batch(self, segments: Sequence[str]) -> list[str]: ...


def fail(
    engine: Engine,
    claim: Claim,
    code: str,
    page: int | None = None,
    segment: str | None = None,
) -> None:
    checkpoint(
        engine,
        claim,
        status="FAILED",
        failure_code=code,
        failure_page=page,
        failure_segment=segment,
    )


def _page_checkpoint(
    engine: Engine,
    claim: Claim,
    provider: Provider,
    document_id: str,
    number: int,
    content: dict,
) -> None:
    page_id = new_id()
    persisted_blocks = []
    persisted_segments = []
    preserved = 0
    for position, block in enumerate(content["blocks"]):
        block_id = new_id()
        kind = block["kind"]
        original = block["text"]
        persisted_blocks.append(
            {
                "id": block_id,
                "page_id": page_id,
                "position": position,
                "kind": kind,
                "source_text": original,
                "bbox": json.dumps(block["bbox"]),
            }
        )
        verbatim = kind in ("code", "formula")
        parts = (
            [original]
            if verbatim
            else split_prose(original, provider.token_count, MAX_INPUT_TOKENS)
        )
        for index, part in enumerate(parts):
            persisted_segments.append(
                {
                    "id": new_id(),
                    "block_id": block_id,
                    "position": index,
                    "source_text": part,
                    "status": "PRESERVED" if verbatim else "PENDING",
                    "translated_text": part if verbatim else None,
                }
            )
            preserved += int(verbatim)

    def save(connection: Connection) -> None:
        connection.execute(
            pages.insert().values(
                id=page_id,
                document_id=document_id,
                page_number=number,
                status=content["status"],
            )
        )
        if persisted_blocks:
            connection.execute(blocks.insert(), persisted_blocks)
        if persisted_segments:
            connection.execute(segments.insert(), persisted_segments)

    checkpoint(
        engine,
        claim,
        save,
        processed_pages=number,
        resolved_segments=jobs.c.resolved_segments + preserved,
    )


def _extract(
    engine: Engine, settings: Settings, claim: Claim, provider: Provider, job
) -> None:
    doc_id = job["document_id"]
    for number in range(job["processed_pages"] + 1, job["total_pages"] + 1):
        try:
            content = parse_pdf(source_path(settings, doc_id), settings, number)
            _page_checkpoint(engine, claim, provider, doc_id, number, content)
        except Problem as error:
            fail(engine, claim, error.code, number)
            return
        except (ValueError, RuntimeError):
            fail(engine, claim, "EXTRACTION_FAILED", number)
            return

    with engine.connect() as connection:
        total = connection.scalar(
            select(func.count())
            .select_from(segments.join(blocks).join(pages))
            .where(pages.c.document_id == doc_id)
        )
    checkpoint(engine, claim, status="TRANSLATING", total_segments=total)


def _next_batch(engine: Engine, doc_id: str, limit: int):
    with engine.connect() as connection:
        return (
            connection.execute(
                select(segments.c.id, segments.c.source_text, pages.c.page_number)
                .select_from(segments.join(blocks).join(pages))
                .where(pages.c.document_id == doc_id, segments.c.status == "PENDING")
                .order_by(pages.c.page_number, blocks.c.position, segments.c.position)
                .limit(limit)
            )
            .mappings()
            .all()
        )


def _translate(
    engine: Engine, settings: Settings, claim: Claim, provider: Provider, doc_id: str
) -> None:
    while batch := _next_batch(engine, doc_id, settings.batch_size):
        masked = [protect(row["source_text"]) for row in batch]
        try:
            outputs = provider.translate_batch([text for text, _ in masked])
            if len(outputs) != len(batch):
                raise TranslationError("The provider returned an incomplete batch")
            results = []
            for row, output, (_, literals) in zip(batch, outputs, masked, strict=True):
                translated = restore(output, literals)
                reason = None
                if translated is None:
                    reason = "PROTECTED_CONTENT_MISMATCH"
                elif not translated.strip():
                    reason = "TRANSLATION_FAILED"
                results.append((row, translated, reason))
        except (TranslationError, ValueError, RuntimeError):
            results = [(row, None, "TRANSLATION_FAILED") for row in batch]

        def save(connection: Connection, results=results) -> None:
            for row, translated, reason in results:
                connection.execute(
                    update(segments)
                    .where(segments.c.id == row["id"])
                    .values(
                        status="FAILED" if reason else "TRANSLATED",
                        translated_text=row["source_text"] if reason else translated,
                        failure_code=reason,
                    )
                )

        resolved = sum(reason is None for _, _, reason in results)
        checkpoint(
            engine, claim, save, resolved_segments=jobs.c.resolved_segments + resolved
        )
    checkpoint(engine, claim, status="VALIDATING")


def _validate(engine: Engine, claim: Claim, job) -> None:
    doc_id = job["document_id"]
    with engine.connect() as connection:
        unsupported = connection.scalar(
            select(pages.c.page_number)
            .where(
                pages.c.document_id == doc_id,
                pages.c.status == "UNSUPPORTED",
            )
            .order_by(pages.c.page_number)
            .limit(1)
        )
        unresolved = connection.execute(
            select(segments.c.id, segments.c.failure_code, pages.c.page_number)
            .select_from(segments.join(blocks).join(pages))
            .where(
                pages.c.document_id == doc_id,
                segments.c.status.not_in(("PRESERVED", "TRANSLATED")),
            )
            .order_by(pages.c.page_number, blocks.c.position, segments.c.position)
            .limit(1)
        ).one_or_none()

    if unsupported is not None:
        fail(engine, claim, "UNSUPPORTED_PAGE", unsupported)
    elif not job["total_segments"]:
        fail(engine, claim, "NO_TRANSLATABLE_TEXT")
    elif unresolved is not None:
        fail(
            engine,
            claim,
            unresolved.failure_code or "TRANSLATION_FAILED",
            unresolved.page_number,
            unresolved.id,
        )
    elif (
        job["processed_pages"] != job["total_pages"]
        or job["resolved_segments"] != job["total_segments"]
    ):
        fail(engine, claim, "EXTRACTION_FAILED")
    else:
        checkpoint(engine, claim, status="COMPLETED")


def translate_document(
    engine: Engine, settings: Settings, claim: Claim, provider: Provider
):
    while True:
        with engine.connect() as connection:
            job = claimed(connection, claim)
            doc_id = job["document_id"]
            status = job["status"]
            document = document_row(connection, doc_id)
        if status == "ANALYZING":
            if not source_path(settings, doc_id).is_file():
                fail(engine, claim, "EXTRACTION_FAILED")
                return
            checkpoint(
                engine, claim, status="EXTRACTING", total_pages=document["page_count"]
            )
        elif status == "EXTRACTING":
            _extract(engine, settings, claim, provider, job)
        elif status == "TRANSLATING":
            _translate(engine, settings, claim, provider, doc_id)
        elif status == "VALIDATING":
            _validate(engine, claim, job)
            return
        with engine.connect() as connection:
            if (
                connection.scalar(select(jobs.c.status).where(jobs.c.id == claim.id))
                == "FAILED"
            ):
                return
