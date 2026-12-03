import json
from typing import Annotated

from fastapi import APIRouter, Query, Response
from sqlalchemy import Engine, delete, select

from docutranslate.contracts import Problem
from docutranslate.repository import document_row, job_row, new_id, now, write
from docutranslate.review import edit_segment, segment_suggestions
from docutranslate.settings import Settings
from docutranslate.technical import (
    MAX_TERMS,
    MAX_TRANSFER,
    Format,
    Glossary,
    GlossaryInput,
    MemoryInput,
    Profile,
    SegmentEdit,
    Suggestion,
    Transfer,
    decode_records,
    encode_records,
    profile_for,
    read_glossary,
    save_glossary,
)
from docutranslate.technical_schema import glossaries, memory
from docutranslate.translation.terminology import DEFAULTS, Domain, Term


class GlossaryTransfer(Transfer):
    name: str
    domain: Domain


def attachment(content: str, name: str, format: Format) -> Response:
    media_type = "text/csv" if format == "csv" else "application/json"
    return Response(
        content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{name}.{format}"',
            "Cache-Control": "no-store",
        },
    )


def create_technical_router(engine: Engine, settings: Settings) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["technical translation"])

    @router.get("/domains")
    def domains() -> list[str]:
        return list(DEFAULTS)

    @router.get("/glossaries")
    def list_glossaries() -> list[Glossary]:
        with engine.connect() as connection:
            ids = connection.scalars(
                select(glossaries.c.id)
                .order_by(glossaries.c.name, glossaries.c.id)
                .limit(200)
            ).all()
            return [read_glossary(connection, identifier) for identifier in ids]

    @router.post("/glossaries", status_code=201)
    def create_glossary(payload: GlossaryInput) -> Glossary:
        with write(engine) as connection:
            return save_glossary(connection, payload)

    @router.post("/glossaries/import", status_code=201)
    def import_glossary(payload: GlossaryTransfer) -> Glossary:
        terms = decode_records(payload, Term, MAX_TERMS)
        if not payload.name.strip() or len(payload.name) > 100:
            raise Problem(422, "INVALID_TRANSFER")
        try:
            glossary = GlossaryInput(
                name=payload.name, domain=payload.domain, terms=terms
            )
        except ValueError:
            raise Problem(422, "INVALID_TRANSFER") from None
        return create_glossary(glossary)

    @router.put("/glossaries/{identifier}")
    def replace_glossary(identifier: str, payload: GlossaryInput) -> Glossary:
        with write(engine) as connection:
            return save_glossary(connection, payload, identifier)

    @router.delete("/glossaries/{identifier}", status_code=204)
    def delete_glossary(identifier: str) -> Response:
        with write(engine) as connection:
            connection.execute(delete(glossaries).where(glossaries.c.id == identifier))
        return Response(status_code=204)

    @router.get("/glossaries/{identifier}/export")
    def export_glossary(identifier: str, format: Format = "json") -> Response:
        with engine.connect() as connection:
            glossary = read_glossary(connection, identifier)
        return attachment(
            encode_records([term.model_dump() for term in glossary.terms], format),
            "glossary",
            format,
        )

    @router.get("/translation-memory/export")
    def export_memory(
        format: Format = "json",
        domain: Domain | None = None,
        source_language: Annotated[str, Query(pattern="^en$")] = "en",
        target_language: Annotated[str, Query(pattern="^vi$")] = "vi",
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> Response:
        query = select(memory).where(
            memory.c.source_language == source_language,
            memory.c.target_language == target_language,
        )
        if domain:
            query = query.where(memory.c.domain == domain)
        with engine.connect() as connection:
            rows = connection.execute(
                query.order_by(memory.c.updated_at.desc(), memory.c.id)
                .offset(offset)
                .limit(MAX_TRANSFER + 1)
            ).mappings()
            result = []
            size = 0
            following = None
            for index, row in enumerate(rows):
                record = MemoryInput.model_validate(dict(row)).model_dump()
                size += len(json.dumps(record, ensure_ascii=False))
                if index == MAX_TRANSFER or size > 1_000_000:
                    following = offset + index
                    break
                result.append(record)
        response = attachment(
            encode_records(result, format), "translation-memory", format
        )
        if following is not None:
            response.headers["X-Next-Offset"] = str(following)
        return response

    @router.post("/translation-memory/import", status_code=201)
    def import_memory(payload: Transfer) -> dict[str, int]:
        entries = decode_records(payload, MemoryInput)
        with write(engine) as connection:
            if entries:
                connection.execute(
                    memory.insert(),
                    [
                        {"id": new_id(), "updated_at": now(), **entry.model_dump()}
                        for entry in entries
                    ],
                )
        return {"imported": len(entries)}

    @router.get("/documents/{document_id}/profile")
    def document_profile(document_id: str) -> Profile:
        with engine.connect() as connection:
            document = document_row(connection, document_id)
            if not document["job_id"]:
                return Profile()
            job = job_row(connection, document["job_id"])
            return profile_for(connection, job["id"], job["model_revision"])

    @router.patch("/documents/{document_id}/segments/{segment_id}")
    def edit(document_id: str, segment_id: str, payload: SegmentEdit) -> dict:
        return edit_segment(engine, settings, document_id, segment_id, payload)

    @router.get("/documents/{document_id}/segments/{segment_id}/suggestions")
    def matches(document_id: str, segment_id: str) -> list[Suggestion]:
        return segment_suggestions(engine, document_id, segment_id)

    return router
