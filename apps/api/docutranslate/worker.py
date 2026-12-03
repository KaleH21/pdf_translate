import json
import logging
import os
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from itertools import groupby
from pathlib import Path

from sqlalchemy import Connection, Engine, select
from sqlalchemy.exc import OperationalError

from docutranslate.advanced_output import (
    ExportPage,
    FigureLoader,
    TranslatedBlock,
    make_bilingual_pdf,
    make_layout_pdf,
    reflow_items,
)
from docutranslate.advanced_schema import page_details
from docutranslate.database import create_sqlite_engine
from docutranslate.documents import source_path
from docutranslate.pdf_output import make_pdf
from docutranslate.repository import segment_query
from docutranslate.schema import documents, exports, jobs, pages
from docutranslate.settings import Settings
from docutranslate.translation.local_model import load_model
from docutranslate.translation.opus import ModelUnavailableError
from docutranslate.translation.pipeline import Provider, fail, translate_document
from docutranslate.worker_store import (
    Claim,
    ClaimExpired,
    acquire_next,
    checkpoint,
    claimed,
)

logger = logging.getLogger(__name__)
ORPHAN_AGE_SECONDS = 3600


def _export_pages(
    engine: Engine, document_id: str, claim: Claim
) -> Iterator[ExportPage]:
    with engine.connect() as connection:
        page_rows = connection.execute(
            select(pages.c.page_number, pages.c.status, page_details.c.layout_json)
            .select_from(pages.outerjoin(page_details))
            .where(pages.c.document_id == document_id)
            .order_by(pages.c.page_number)
        ).all()
    renewed = time.monotonic()
    for number, status, layout in page_rows:
        if time.monotonic() - renewed >= 30:
            checkpoint(engine, claim)
            renewed = time.monotonic()
        with engine.connect() as connection:
            rows = (
                connection.execute(segment_query(document_id, number)).mappings().all()
            )
        # Reassemble long token-split segments within the source block before wrapping.
        content = []
        for block_id, group in groupby(rows, lambda row: row["block_id"]):
            parts = list(group)
            first = parts[0]
            if any(not row["translated_text"] for row in parts):
                raise ValueError("A completed translation is missing output")
            target = (
                parts[0]["translated_text"]
                if len(parts) == 1
                else " ".join(row["translated_text"].strip() for row in parts)
            )
            content.append(
                TranslatedBlock(
                    block_id,
                    first["kind"],
                    first["block_source"],
                    target,
                    tuple(json.loads(first["bbox"])) if first["bbox"] else None,
                )
            )
        yield ExportPage(number, status, content, json.loads(layout or "{}"))


def run_export(engine: Engine, settings: Settings, claim: Claim) -> None:
    with engine.connect() as connection:
        export = claimed(connection, claim)
        document_id = connection.scalar(
            select(jobs.c.document_id).where(jobs.c.id == export["job_id"])
        )
    key = f"{claim.id}-{claim.token}.pdf"
    temporary = settings.paths.temporary / key
    artifact = settings.paths.exports / key
    committed = False
    notes: set[tuple[int, str]] = set()

    def note(number: int, code: str) -> None:
        notes.add((number, code))

    figures = FigureLoader(settings, source_path(settings, document_id), note)
    source_pages = _export_pages(engine, document_id, claim)
    try:
        if export["format"] == "layout":
            make_layout_pdf(temporary, source_pages, figures, note)
        elif export["format"] == "bilingual":
            make_bilingual_pdf(temporary, source_pages, figures)
        else:
            make_pdf(
                temporary,
                (
                    (page.number, page.status, reflow_items(page, figures.read(page)))
                    for page in source_pages
                ),
            )

        def publish(_: Connection) -> None:
            temporary.replace(artifact)

        checkpoint(
            engine,
            claim,
            publish,
            status="COMPLETED",
            artifact_key=key,
            notes_json=json.dumps(
                [
                    {"page_number": number, "code": code}
                    for number, code in sorted(notes)
                ]
            ),
        )
        committed = True
    finally:
        temporary.unlink(missing_ok=True)
        if not committed:
            artifact.unlink(missing_ok=True)


def process_one(
    engine: Engine, settings: Settings, provider: Callable[[], Provider]
) -> bool:
    claim = acquire_next(engine)
    if claim is None:
        return False
    try:
        if claim.table is exports:
            run_export(engine, settings, claim)
        else:
            translate_document(engine, settings, claim, provider())
    except ClaimExpired:
        logger.info("claim_expired resource_id=%s", claim.id)
    except OperationalError:
        raise
    except Exception as error:
        logger.warning(
            "task_failed resource_id=%s error_type=%s", claim.id, type(error).__name__
        )
        try:
            if claim.table is exports:
                checkpoint(engine, claim, status="FAILED", failure_code="EXPORT_FAILED")
            else:
                code = (
                    "MODEL_NOT_READY"
                    if isinstance(error, ModelUnavailableError)
                    else ("TRANSLATION_FAILED")
                )
                fail(engine, claim, code)
        except ClaimExpired:
            logger.info("claim_expired resource_id=%s", claim.id)
    return True


def remove_orphans(engine: Engine, settings: Settings) -> None:
    deadline = time.time() - ORPHAN_AGE_SECONDS
    for directory, known_query, pattern in (
        (settings.paths.sources, select(documents.c.id), "*.pdf"),
        (settings.paths.exports, select(exports.c.artifact_key), "*.pdf"),
        (settings.paths.temporary, None, "*.upload"),
        (settings.paths.temporary, None, "*.pdf"),
    ):
        with engine.connect() as connection:
            known = (
                set(connection.scalars(known_query))
                if known_query is not None
                else set()
            )
        for path in directory.glob(pattern):
            if (
                path.stem if directory == settings.paths.sources else path.name
            ) in known:
                continue
            try:
                if path.stat().st_mtime < deadline:
                    path.unlink(missing_ok=True)
            except OSError:
                logger.info("artifact_cleanup_deferred")


@contextmanager
def worker_lock(path: Path) -> Iterator[None]:
    # The operating system releases the lock automatically when a worker exits.
    with path.open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_environment()
    engine = create_sqlite_engine(settings.paths.database)
    provider: Provider | None = None

    def local_provider() -> Provider:
        nonlocal provider
        if provider is None:
            provider = load_model(settings)
        return provider

    try:
        with worker_lock(settings.paths.root / "worker.lock"):
            remove_orphans(engine, settings)
            logger.info("worker_ready")
            while True:
                try:
                    if not process_one(engine, settings, local_provider):
                        time.sleep(0.5)
                except OperationalError:
                    logger.warning("worker_storage_retry")
                    time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
