# MVP API and job lifecycle

This contract covers the routes needed for [Phase 0 and the PDF MVP](MVP_REQUIREMENTS.md). FastAPI's generated OpenAPI document should describe the implemented HTTP schemas, with the SSE payload tested explicitly. Paths below are relative to `/api/v1`. All resource IDs are opaque strings. Timestamps use UTC ISO 8601. Source page numbers are one-based.

See [the P3 API additions](TECHNICAL_TRANSLATION.md#http-resources) for glossary, translation memory, and segment edits.
See [the P4 API additions](ADVANCED_PDF.md#complex-pages-and-exports) for extraction details and separate export formats. The existing export request without a format still selects reflow.

## HTTP resources

| Method and path | Input | Success response |
| --- | --- | --- |
| `GET /health` | None | `200` with `status: "ok"` for API liveness. Model readiness is a separate check. |
| `GET /models/status` | None | `200` with `status` (`READY`, `MISSING`, or `INCOMPATIBLE`) and a reason for a non-ready state. Readiness is based on local assets. |
| `POST /documents/upload` | Multipart `file` | `201` with document metadata after the source is safely stored. |
| `GET /documents` | `cursor`, `limit` | `200` with paginated document summaries for the dashboard. |
| `GET /documents/{id}` | None | `200` with document metadata and its job ID if present. |
| `GET /documents/{id}/preview` | None | `200` with the locally stored source PDF as `application/pdf`. |
| `GET /documents/{id}/pages` | `cursor`, `limit` | `200` with committed page records ordered by source page number. Each record includes `id`, `page_number`, and `status`. |
| `GET /documents/{id}/pages/{page_number}` | None | `200` with the committed record for one source page, or `404` before extraction commits it. |
| `GET /documents/{id}/segments` | `page_number`, `cursor`, `limit` | `200` with ordered, committed segments for the selected source page. Each includes `id`, `block_id`, `status`, `source_text`, nullable `translated_text`, and an optional failure reason. |
| `POST /jobs` | JSON `document_id` | `202` with the new job snapshot. A duplicate request returns `200` with the existing job snapshot. |
| `GET /jobs/{id}` | None | `200` with the latest persisted job snapshot. |
| `GET /jobs/{id}/events` | None | `200` with a `text/event-stream` of persisted job snapshots. |
| `POST /documents/{id}/exports` | None | `202` with the queued export record. Return `200` with an existing queued, running, or completed record. Requeue a failed record with `202`. |
| `GET /exports/{id}` | None | `200` with `id`, `document_id`, `status`, and a failure reason when applicable. |
| `GET /exports/{id}/download` | None | `200` with the completed `application/pdf` attachment. |
| `DELETE /documents/{id}` | None | `204` once the document and artifacts are removed. Return `204` on a repeat for an already removed document. |

A document summary includes `id`, `display_name`, `page_count`, `created_at`, nullable `job_id`, nullable `job_status`, and nullable `export_id`. The workspace looks up the stored export ID when a document is reopened. Active job information on the dashboard comes from these summaries. List responses use `items` and nullable `next_cursor`. Cursors are opaque and tied to the list and filters. The server enforces a bounded page size and returns `422` for invalid parameters. A page can be `TEXT`, `BLANK`, or `UNSUPPORTED`. Segment responses include the block kind for rendering. A segment can be `PENDING`, `TRANSLATED`, `PRESERVED`, or `FAILED`. `PRESERVED` segments appear in the translated preview and export with their source text as the output value.

## Job lifecycle and progress

| State | Entry condition and persisted work |
| --- | --- |
| `QUEUED` | The API accepts a start request and commits a job. |
| `ANALYZING` | The worker claims the job and verifies that the source and model can be used. |
| `EXTRACTING` | The worker persists page, block, and segment records in source order. |
| `TRANSLATING` | The worker processes bounded segment batches and commits results. The segment total is fixed after successful extraction. |
| `VALIDATING` | The worker reconciles page and segment coverage and verifies preservation. |
| `COMPLETED` | All required output is present and valid. |
| `FAILED` | A definite error prevents completion. Existing committed output remains available. |

Normal transition order follows the table from `QUEUED` through `COMPLETED`. Each active stage can transition to `FAILED`. After lease expiry a worker reclaims the interrupted job at its last committed stage and checkpoint. Terminal states do not transition in the MVP. Worker writes are conditional on the current claim to prevent an expired worker from committing after recovery.

A job snapshot includes `id`, `document_id`, `status`, `revision`, `updated_at`, `processed_pages`, nullable `total_pages`, `resolved_segments`, nullable `total_segments`, and nullable `failure`. Failure contains `code`, `message`, and an optional `page_number` and `segment_id`. Page counts track committed extraction. Segment counts track successfully translated or verbatim-preserved segments. Report unknown totals as `null`. Display the stage and applicable counts. When shown, a percentage represents work in its current stage and does not imply job completion. Update a job's revision with each committed, user-visible job change.

SSE emits `event: job.snapshot` with the complete JSON snapshot and its revision as `id`. Send the latest snapshot on connection and emit later revisions as they become available. Reconnection returns current state even if intermediate revisions were missed. Clients apply the newest revision, reconnect or refresh through `GET /jobs/{id}` after interruption, and stop listening at a terminal state. The server may emit keepalive comments while active and closes the stream after the terminal snapshot.

## Exports and deletion

Exports run locally as bounded worker tasks with states `QUEUED`, `RUNNING`, `COMPLETED`, and `FAILED`. A completed translation is required. The API publishes downloads only when a complete artifact is available. Export failure leaves the translation job completed and permits a new generation request. Poll the export record until it reaches a terminal state.

Deletion and job or export creation must serialize against one another. Deletion returns `409` while work is queued or running. Once deletion begins, block new work and direct access to its artifacts. If cleanup cannot finish, return a retryable error and retain enough information for a repeated delete to complete it. The [storage design](DATABASE_SCHEMA.md) describes publication and cleanup boundaries.

## Errors and local access

Use an error envelope with `error.code`, `error.message`, and optional `error.details` for safe field or source location data. Clients branch on the code. Omit document text, internal paths, and parser traces. A job's failure reason follows the same code semantics when processing fails after HTTP has returned.

| HTTP status | Example code or condition |
| --- | --- |
| `400` | `INVALID_PDF` for malformed, unreadable PDF contents. |
| `403` | `ORIGIN_NOT_ALLOWED` for disallowed cross-origin requests. |
| `404` | `NOT_FOUND` for missing resources or artifacts hidden by deletion. |
| `409` | `MODEL_NOT_READY`, `DOCUMENT_BUSY`, `TRANSLATION_INCOMPLETE`, or `EXPORT_NOT_READY`. |
| `413` | `UPLOAD_TOO_LARGE` for the configured upload byte limit. |
| `415` | `UNSUPPORTED_MEDIA_TYPE` for content without a PDF signature. |
| `422` | `INVALID_REQUEST` for invalid fields or pagination, or `PDF_ENCRYPTED` for an encrypted PDF. |
| `422` | `PROCESSING_LIMIT_EXCEEDED` for PDF validation that exceeds the page, memory, or time limit. |
| `503` | `STORAGE_UNAVAILABLE` for a temporary storage or cleanup failure that can be retried. |

Use processing failure codes such as `NO_TRANSLATABLE_TEXT`, `UNSUPPORTED_PAGE`, `EXTRACTION_FAILED`, `PROCESSING_LIMIT_EXCEEDED`, `TRANSLATION_FAILED`, `PROTECTED_CONTENT_MISMATCH`, and `EXPORT_FAILED` when applicable. Default to localhost. Restrict browser origins to the configured local web origin and enforce origin checks for state-changing browser requests.
