import base64
import binascii
import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Connection, Engine, select, tuple_, update
from sqlalchemy.engine import RowMapping

from docutranslate.advanced_schema import page_details
from docutranslate.contracts import Document, Export, Job, Page, Problem, failure
from docutranslate.schema import blocks, documents, exports, jobs, pages, segments
from docutranslate.technical_schema import reviews


def new_id() -> str:
    return uuid4().hex


def now() -> str:
    return datetime.now(UTC).isoformat()


@contextmanager
def write(engine: Engine) -> Iterator[Connection]:
    with engine.begin() as connection:
        # Acquire the SQLite writer lock before reading state for a write decision.
        connection.execute(update(documents).where(False).values(id=documents.c.id))
        yield connection


def require(row: RowMapping | None) -> RowMapping:
    if row is None:
        raise Problem(404, "NOT_FOUND")
    return row


def snapshot(row: RowMapping) -> Job:
    data = dict(row)
    if code := row["failure_code"]:
        data["failure"] = failure(code, row["failure_page"], row["failure_segment"])
    return Job.model_validate(data)


def export_snapshot(row: RowMapping) -> Export:
    data = dict(row)
    data["notes"] = json.loads(row["notes_json"])
    if code := row["failure_code"]:
        data["failure"] = failure(code)
    return Export.model_validate(data)


def document_query():
    return (
        select(
            documents,
            jobs.c.id.label("job_id"),
            jobs.c.status.label("job_status"),
            exports.c.id.label("export_id"),
        )
        .select_from(
            documents.outerjoin(jobs).outerjoin(
                exports,
                (exports.c.job_id == jobs.c.id) & (exports.c.format == "reflow"),
            )
        )
        .where(documents.c.deleting_at.is_(None))
    )


def document_row(connection: Connection, document_id: str) -> RowMapping:
    return require(
        connection.execute(document_query().where(documents.c.id == document_id))
        .mappings()
        .one_or_none()
    )


def get_document(connection: Connection, document_id: str) -> Document:
    return Document.model_validate(dict(document_row(connection, document_id)))


def job_row(connection: Connection, job_id: str) -> RowMapping:
    return require(
        connection.execute(
            select(jobs)
            .join(documents)
            .where(jobs.c.id == job_id, documents.c.deleting_at.is_(None))
        )
        .mappings()
        .one_or_none()
    )


def export_row(connection: Connection, export_id: str) -> RowMapping:
    return require(
        connection.execute(
            select(exports, jobs.c.document_id)
            .select_from(exports.join(jobs).join(documents))
            .where(exports.c.id == export_id, documents.c.deleting_at.is_(None))
        )
        .mappings()
        .one_or_none()
    )


def page_query(document_id: str):
    return (
        select(pages, page_details.c.method, page_details.c.layout_json)
        .select_from(pages.outerjoin(page_details))
        .where(pages.c.document_id == document_id)
    )


def page_snapshot(row: RowMapping) -> Page:
    layout = json.loads(row["layout_json"] or "{}")
    return Page(
        **row,
        confidence=layout.get("confidence"),
        warnings=layout.get("warnings", []),
        columns=(2 if layout.get("gutter") else 1) if layout.get("bounds") else None,
        tables=len({cell["table"] for cell in layout.get("tables", [])}),
    )


def segment_query(document_id: str, page_number: int):
    return (
        select(
            segments,
            blocks.c.kind,
            blocks.c.bbox,
            blocks.c.source_text.label("block_source"),
            reviews.c.revision,
            reviews.c.origin,
            reviews.c.issues_json,
        )
        .select_from(segments.join(blocks).join(pages).outerjoin(reviews))
        .where(pages.c.document_id == document_id, pages.c.page_number == page_number)
        .order_by(blocks.c.position, segments.c.position)
    )


def _cursor(data: list) -> str:
    payload = json.dumps(data, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(payload).decode("ascii")


def _decode(cursor: str):
    return json.loads(base64.b64decode(cursor, altchars=b"-_", validate=True))


def list_documents(connection: Connection, cursor: str | None, limit: int):
    order = (documents.c.created_at, documents.c.id)
    query = document_query().order_by(*(column.desc() for column in order))
    if cursor:
        try:
            scope, date, identifier = _decode(cursor)
            if scope != "documents" or not all(
                isinstance(value, str) for value in (date, identifier)
            ):
                raise ValueError
            if len(identifier) != 32 or not datetime.fromisoformat(date).tzinfo:
                raise ValueError
        except (ValueError, TypeError, binascii.Error, UnicodeError):
            raise Problem(422, "INVALID_REQUEST") from None
        query = query.where(tuple_(*order) < (date, identifier))
    rows = connection.execute(query.limit(limit + 1)).mappings().all()
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = _cursor(["documents", last["created_at"], last["id"]])
    return rows[:limit], next_cursor


def paginate(connection: Connection, query, cursor: str | None, limit: int, scope: str):
    offset = 0
    if cursor is not None:
        try:
            key, offset = _decode(cursor)
            if key != scope or type(offset) is not int or not 0 < offset <= 2_000_000:
                raise ValueError
        except (ValueError, TypeError, binascii.Error, UnicodeError):
            raise Problem(422, "INVALID_REQUEST") from None
    records = connection.execute(query.offset(offset).limit(limit + 1)).mappings().all()
    following = None
    if len(records) > limit:
        following = _cursor([scope, offset + limit])
    return records[:limit], following
