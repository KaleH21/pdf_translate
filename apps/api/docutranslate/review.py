import json
from contextlib import suppress

from sqlalchemy import Connection, Engine, select, update

from docutranslate.contracts import Problem
from docutranslate.repository import document_row, job_row, now, require, write
from docutranslate.schema import (
    EXPORT_ACTIVE,
    TERMINAL,
    blocks,
    exports,
    jobs,
    pages,
    segments,
)
from docutranslate.settings import Settings
from docutranslate.technical import (
    Origin,
    SegmentEdit,
    profile_for,
    quality,
    remember,
    save_review,
    suggestions,
)
from docutranslate.technical_schema import reviews


def located_segment(connection: Connection, document_id: str, segment_id: str):
    return require(
        connection.execute(
            select(
                segments,
                blocks.c.kind,
                pages.c.page_number,
                reviews.c.revision,
                reviews.c.origin,
                reviews.c.issues_json,
            )
            .select_from(segments.join(blocks).join(pages).outerjoin(reviews))
            .where(
                pages.c.document_id == document_id,
                segments.c.id == segment_id,
            )
        )
        .mappings()
        .first()
    )


def segment_details(row) -> dict:
    return {
        "revision": row.get("revision") or 0,
        "origin": row.get("origin"),
        "issues": json.loads(row.get("issues_json") or "[]"),
    }


def edit_segment(
    engine: Engine,
    settings: Settings,
    document_id: str,
    segment_id: str,
    edit: SegmentEdit,
) -> dict:
    obsolete = []
    with write(engine) as connection:
        document = document_row(connection, document_id)
        if document["job_status"] not in TERMINAL:
            raise Problem(409, "DOCUMENT_BUSY")
        job = job_row(connection, document["job_id"])
        segment = located_segment(connection, document_id, segment_id)
        if segment["status"] not in ("TRANSLATED", "FAILED"):
            raise Problem(409, "SEGMENT_NOT_EDITABLE")
        if (segment["revision"] or 0) != edit.revision:
            raise Problem(409, "EDIT_CONFLICT")
        rendered = connection.execute(
            select(exports.c.status, exports.c.artifact_key).where(
                exports.c.job_id == job["id"]
            )
        ).all()
        if any(export.status in EXPORT_ACTIVE for export in rendered):
            raise Problem(409, "DOCUMENT_BUSY")

        target = edit.translated_text.strip()
        profile = profile_for(connection, job["id"], job["model_revision"])
        if not profile.context_key and edit.verify:
            # Documents created before P3 retain their versionless translation profile.
            edit = edit.model_copy(update={"verify": False})
        issues = quality(
            segment["source_text"], target, segment["kind"], profile.effective_terms
        )
        if "EMPTY_TRANSLATION" in issues:
            raise Problem(422, "INVALID_REQUEST")
        if "PROTECTED_CONTENT_MISMATCH" in issues:
            raise Problem(422, "PROTECTED_CONTENT_MISMATCH")
        connection.execute(
            update(segments)
            .where(segments.c.id == segment_id)
            .values(
                translated_text=target,
                status="TRANSLATED",
                failure_code=None,
            )
        )
        save_review(connection, segment_id, Origin.HUMAN, issues, edit.revision + 1)
        remember(
            connection,
            profile,
            document_id,
            segment_id,
            segment["source_text"],
            target,
            segment["kind"],
            edit.verify and not issues,
        )

        resolved = job["resolved_segments"] + int(segment["status"] == "FAILED")
        values = {
            "revision": jobs.c.revision + 1,
            "resolved_segments": resolved,
            "updated_at": now(),
        }
        if job["failure_code"] in ("PROTECTED_CONTENT_MISMATCH", "TRANSLATION_FAILED"):
            if (
                resolved == job["total_segments"]
                and job["processed_pages"] == job["total_pages"]
            ):
                values.update(
                    status="COMPLETED",
                    failure_code=None,
                    failure_page=None,
                    failure_segment=None,
                )
            elif job["failure_segment"] == segment_id:
                remaining = connection.execute(
                    select(segments.c.id, segments.c.failure_code, pages.c.page_number)
                    .select_from(segments.join(blocks).join(pages))
                    .where(
                        pages.c.document_id == document_id,
                        segments.c.status == "FAILED",
                    )
                    .order_by(
                        pages.c.page_number, blocks.c.position, segments.c.position
                    )
                    .limit(1)
                ).first()
                if remaining:
                    values.update(
                        failure_code=remaining.failure_code,
                        failure_page=remaining.page_number,
                        failure_segment=remaining.id,
                    )
        connection.execute(update(jobs).where(jobs.c.id == job["id"]).values(**values))
        if rendered and segment["translated_text"] != target:
            obsolete = [
                export.artifact_key for export in rendered if export.artifact_key
            ]
            connection.execute(
                update(exports)
                .where(exports.c.job_id == job["id"])
                .values(
                    status="FAILED",
                    failure_code="EXPORT_STALE",
                    artifact_key=None,
                    notes_json="[]",
                    updated_at=now(),
                )
            )
    for artifact_key in obsolete:
        # A concurrent downloader may still hold the old file open on Windows.
        # The normal orphan sweep can remove it later.
        with suppress(OSError):
            (settings.paths.exports / artifact_key).unlink(missing_ok=True)
    return {
        "id": segment_id,
        "translated_text": target,
        "revision": edit.revision + 1,
        "origin": Origin.HUMAN,
        "issues": issues,
    }


def segment_suggestions(engine: Engine, document_id: str, segment_id: str):
    with engine.connect() as connection:
        document = document_row(connection, document_id)
        if not document["job_id"]:
            raise Problem(404, "NOT_FOUND")
        job = job_row(connection, document["job_id"])
        row = located_segment(connection, document_id, segment_id)
        return suggestions(
            connection,
            profile_for(connection, job["id"], job["model_revision"]),
            row["source_text"],
            row["kind"],
        )
