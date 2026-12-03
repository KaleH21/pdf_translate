import asyncio
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, File, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy import Engine
from starlette.concurrency import run_in_threadpool

from docutranslate.contracts import (
    Document,
    Export,
    ExportFormat,
    Job,
    Listing,
    ModelStatus,
    Page,
    Problem,
    Segment,
    StartJob,
    failure,
)
from docutranslate.documents import (
    queue_export,
    remove_document,
    source_path,
    start_job,
    store_upload,
)
from docutranslate.ocr import ocr_status
from docutranslate.repository import (
    document_row,
    export_row,
    export_snapshot,
    get_document,
    job_row,
    list_documents,
    page_query,
    page_snapshot,
    paginate,
    require,
    segment_query,
    snapshot,
)
from docutranslate.review import segment_details
from docutranslate.schema import TERMINAL, pages
from docutranslate.settings import Settings
from docutranslate.technical import ProfileChoice

Cursor = Annotated[str | None, Query(max_length=400)]
Limit = Annotated[int, Query(ge=1, le=100)]
PageNumber = Annotated[int, Query(ge=1)]


def pdf_response(path, name: str) -> FileResponse:
    if not path.is_file():
        raise Problem(404, "NOT_FOUND")
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=name,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
            "Content-Security-Policy": "sandbox",
        },
    )


def create_router(
    engine: Engine, settings: Settings, readiness: Callable[[], ModelStatus]
) -> APIRouter:
    router = APIRouter(prefix="/api/v1")

    @router.get("/models/status", tags=["models"])
    def models() -> ModelStatus:
        return readiness()

    @router.get("/ocr/status", tags=["models"])
    def ocr_readiness() -> dict:
        return ocr_status(settings)

    @router.post("/documents/upload", status_code=201, tags=["documents"])
    def upload(file: Annotated[UploadFile, File()]) -> Document:
        return store_upload(engine, settings, file.file, file.filename)

    @router.get("/documents", tags=["documents"])
    def recent_documents(cursor: Cursor = None, limit: Limit = 30) -> Listing[Document]:
        with engine.connect() as connection:
            rows, next_cursor = list_documents(connection, cursor, limit)
            return Listing[Document](
                items=[Document.model_validate(dict(row)) for row in rows],
                next_cursor=next_cursor,
            )

    @router.get("/documents/{document_id}", tags=["documents"])
    def document(document_id: str) -> Document:
        with engine.connect() as connection:
            return get_document(connection, document_id)

    @router.get(
        "/documents/{document_id}/preview",
        tags=["documents"],
        responses={200: {"content": {"application/pdf": {}}}},
    )
    def preview(document_id: str) -> FileResponse:
        with engine.connect() as connection:
            row = document_row(connection, document_id)
        return pdf_response(source_path(settings, row["id"]), row["display_name"])

    @router.get("/documents/{document_id}/pages", tags=["documents"])
    def list_pages(
        document_id: str, cursor: Cursor = None, limit: Limit = 30
    ) -> Listing[Page]:
        with engine.connect() as connection:
            document_row(connection, document_id)
            query = page_query(document_id).order_by(pages.c.page_number)
            rows, next_cursor = paginate(
                connection, query, cursor, limit, f"pages:{document_id}"
            )
            return Listing[Page](
                items=[page_snapshot(row) for row in rows],
                next_cursor=next_cursor,
            )

    @router.get("/documents/{document_id}/pages/{page_number}", tags=["documents"])
    def page(document_id: str, page_number: int) -> Page:
        with engine.connect() as connection:
            document_row(connection, document_id)
            row = require(
                connection.execute(
                    page_query(document_id).where(pages.c.page_number == page_number)
                )
                .mappings()
                .one_or_none()
            )
            return page_snapshot(row)

    @router.get("/documents/{document_id}/segments", tags=["documents"])
    def list_segments(
        document_id: str,
        page_number: PageNumber,
        cursor: Cursor = None,
        limit: Limit = 40,
    ) -> Listing[Segment]:
        with engine.connect() as connection:
            doc = document_row(connection, document_id)
            if page_number > doc["page_count"]:
                raise Problem(422, "INVALID_REQUEST")
            rows, next_cursor = paginate(
                connection,
                segment_query(document_id, page_number),
                cursor,
                limit,
                f"segments:{document_id}:{page_number}",
            )
            items = []
            for row in rows:
                data = dict(row) | segment_details(row)
                if code := row["failure_code"]:
                    data["failure"] = failure(code, page_number, row["id"])
                items.append(Segment.model_validate(data))
            return Listing[Segment](items=items, next_cursor=next_cursor)

    @router.post(
        "/jobs", status_code=202, tags=["jobs"], responses={200: {"model": Job}}
    )
    def enqueue_job(payload: StartJob, response: Response) -> Job:
        job, created = start_job(
            engine,
            payload.document_id,
            readiness,
            ProfileChoice(domain=payload.domain, glossary_id=payload.glossary_id),
        )
        if not created:
            response.status_code = 200
        return job

    @router.get("/jobs/{job_id}", tags=["jobs"])
    def get_job(job_id: str) -> Job:
        with engine.connect() as connection:
            return snapshot(job_row(connection, job_id))

    @router.get(
        "/jobs/{job_id}/events",
        tags=["jobs"],
        response_class=StreamingResponse,
        responses={200: {"content": {"text/event-stream": {}}}},
    )
    async def events(job_id: str, request: Request) -> StreamingResponse:
        first = await run_in_threadpool(get_job, job_id)

        async def stream():
            current = first
            previous = 0
            idle = 0
            while not await request.is_disconnected():
                if current.revision != previous:
                    yield (
                        f"id: {current.revision}\nevent: job.snapshot\n"
                        f"data: {current.model_dump_json()}\n\n"
                    )
                    previous = current.revision
                    idle = 0
                if current.status in TERMINAL:
                    break
                await asyncio.sleep(0.5)
                idle += 1
                if idle == 30:
                    yield ": keepalive\n\n"
                    idle = 0
                try:
                    current = await run_in_threadpool(get_job, job_id)
                except Problem:
                    break

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @router.post(
        "/documents/{document_id}/exports",
        status_code=202,
        tags=["exports"],
        responses={200: {"model": Export}},
    )
    def request_export(
        document_id: str, response: Response, format: ExportFormat = "reflow"
    ) -> Export:
        export, created = queue_export(engine, document_id, format)
        if not created:
            response.status_code = 200
        return export

    @router.get("/documents/{document_id}/exports", tags=["exports"])
    def list_exports(document_id: str) -> list[Export]:
        from sqlalchemy import select

        from docutranslate.schema import exports

        with engine.connect() as connection:
            document = document_row(connection, document_id)
            rows = connection.execute(
                select(exports)
                .where(exports.c.job_id == document["job_id"])
                .order_by(exports.c.format)
            ).mappings()
            return [
                export_snapshot(dict(row) | {"document_id": document_id})
                for row in rows
            ]

    @router.get("/exports/{export_id}", tags=["exports"])
    def get_export(export_id: str) -> Export:
        with engine.connect() as connection:
            return export_snapshot(export_row(connection, export_id))

    @router.get(
        "/exports/{export_id}/download",
        tags=["exports"],
        responses={200: {"content": {"application/pdf": {}}}},
    )
    def download(export_id: str) -> FileResponse:
        with engine.connect() as connection:
            row = export_row(connection, export_id)
            if row["status"] != "COMPLETED" or not row["artifact_key"]:
                raise Problem(409, "EXPORT_NOT_READY")
            name = document_row(connection, row["document_id"])["display_name"]
        suffix = {"reflow": "vi", "layout": "vi-layout", "bilingual": "en-vi"}[
            row["format"]
        ]
        return pdf_response(
            settings.paths.exports / row["artifact_key"],
            f"{name.removesuffix('.pdf')}-{suffix}.pdf",
        )

    @router.delete("/documents/{document_id}", status_code=204, tags=["documents"])
    def delete(document_id: str) -> Response:
        remove_document(engine, settings, document_id)
        return Response(status_code=204)

    return router
