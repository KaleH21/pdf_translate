import logging
import re
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO

from sqlalchemy import Engine, delete, select, update

from docutranslate.contracts import (
    Document,
    Export,
    ExportFormat,
    Job,
    ModelStatus,
    Problem,
)
from docutranslate.pdf_input import parse_pdf
from docutranslate.repository import (
    document_row,
    export_row,
    export_snapshot,
    get_document,
    job_row,
    new_id,
    now,
    snapshot,
    write,
)
from docutranslate.schema import EXPORT_ACTIVE, JOB_ACTIVE, documents, exports, jobs
from docutranslate.settings import Settings
from docutranslate.technical import ProfileChoice, create_profile
from docutranslate.translation.local_model import MANIFEST

logger = logging.getLogger(__name__)


def source_path(settings: Settings, doc_id: str) -> Path:
    return settings.paths.sources / f"{doc_id}.pdf"


def store_upload(
    engine: Engine, settings: Settings, file: BinaryIO, name: str | None
) -> Document:
    display_name = (
        re.sub(
            r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]",
            "",
            re.split(r"[/\\]", name or "")[-1],
        ).strip()[:240]
        or "document.pdf"
    )
    doc_id = new_id()
    temporary: Path | None = None
    source = source_path(settings, doc_id)
    published = False
    try:
        with NamedTemporaryFile(
            dir=settings.paths.temporary, suffix=".upload", delete=False
        ) as output:
            temporary = Path(output.name)
            size = 0
            while chunk := file.read(256 * 1024):
                size += len(chunk)
                if size > settings.upload_bytes:
                    raise Problem(
                        413, "UPLOAD_TOO_LARGE", max_bytes=settings.upload_bytes
                    )
                output.write(chunk)
        inspection = parse_pdf(temporary, settings)
        with write(engine) as connection:
            temporary.replace(source)
            published = True
            connection.execute(
                documents.insert().values(
                    id=doc_id,
                    display_name=display_name,
                    size_bytes=size,
                    page_count=inspection["page_count"],
                    created_at=now(),
                )
            )
            document = get_document(connection, doc_id)
        published = False
        return document
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        if published:
            source.unlink(missing_ok=True)


def start_job(
    engine: Engine,
    document_id: str,
    readiness: Callable[[], ModelStatus],
    choice: ProfileChoice | None = None,
) -> tuple[Job, bool]:
    with engine.connect() as connection:
        document = document_row(connection, document_id)
        if job_id := document["job_id"]:
            return snapshot(job_row(connection, job_id)), False

    ready = readiness().status == "READY"
    with write(engine) as connection:
        document = document_row(connection, document_id)
        if job_id := document["job_id"]:
            return snapshot(job_row(connection, job_id)), False
        if not ready:
            raise Problem(409, "MODEL_NOT_READY")
        job_id = new_id()
        timestamp = now()
        connection.execute(
            jobs.insert().values(
                id=job_id,
                document_id=document_id,
                status="QUEUED",
                created_at=timestamp,
                updated_at=timestamp,
                model_id=MANIFEST["id"],
                model_revision=MANIFEST["revision"],
            )
        )
        create_profile(connection, job_id, choice or ProfileChoice())
        return snapshot(job_row(connection, job_id)), True


def queue_export(
    engine: Engine, document_id: str, format: ExportFormat = "reflow"
) -> tuple[Export, bool]:
    with write(engine) as connection:
        document = document_row(connection, document_id)
        if document["job_status"] != "COMPLETED":
            raise Problem(409, "TRANSLATION_INCOMPLETE")
        export_id = connection.scalar(
            select(exports.c.id).where(
                exports.c.job_id == document["job_id"], exports.c.format == format
            )
        )
        timestamp = now()
        if export_id:
            record = export_row(connection, export_id)
            if record["status"] != "FAILED":
                return export_snapshot(record), False
            connection.execute(
                update(exports)
                .where(exports.c.id == export_id)
                .values(
                    status="QUEUED",
                    failure_code=None,
                    notes_json="[]",
                    updated_at=timestamp,
                )
            )
        else:
            export_id = new_id()
            connection.execute(
                exports.insert().values(
                    id=export_id,
                    job_id=document["job_id"],
                    format=format,
                    status="QUEUED",
                    created_at=timestamp,
                    updated_at=timestamp,
                )
            )
        return export_snapshot(export_row(connection, export_id)), True


def remove_document(engine: Engine, settings: Settings, document_id: str) -> None:
    with write(engine) as connection:
        record = (
            connection.execute(
                select(
                    documents.c.deleting_at,
                    jobs.c.status.label("job_status"),
                )
                .select_from(documents.outerjoin(jobs))
                .where(documents.c.id == document_id)
            )
            .mappings()
            .one_or_none()
        )
        if record is None:
            return
        records = connection.execute(
            select(exports.c.id, exports.c.status)
            .join(jobs)
            .where(jobs.c.document_id == document_id)
        ).all()
        if record["job_status"] in JOB_ACTIVE or any(
            row.status in EXPORT_ACTIVE for row in records
        ):
            raise Problem(409, "DOCUMENT_BUSY")
        if record["deleting_at"] is None:
            connection.execute(
                update(documents)
                .where(documents.c.id == document_id)
                .values(deleting_at=now())
            )

    source_path(settings, document_id).unlink(missing_ok=True)
    for export_id, _ in records:
        for directory in (settings.paths.exports, settings.paths.temporary):
            for artifact in directory.glob(f"{export_id}-*.pdf"):
                artifact.unlink(missing_ok=True)
    with write(engine) as connection:
        connection.execute(delete(documents).where(documents.c.id == document_id))
