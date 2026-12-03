# Logical database and artifact design

This design follows the [SQLite ADR](adr/003-sqlite.md) and the [queue ADR](adr/004-persistent-queue.md). The table and field names below describe the Phase 2 data model. Alembic migrations define the physical schema as each feature is implemented.

## Migration scope

- P0-03 establishes the local storage roots, SQLite connection settings, and Alembic baseline `0001_baseline`. This revision records migration history with the `alembic_version` table. The shared SQLite engine applies WAL, foreign-key enforcement, and a five-second busy timeout to each connection. See [local development](DEVELOPMENT.md#configuration-and-storage) for the default and configurable paths.
- P1 records model identity in the shipped manifest. Persist the selected model identity and revision on each job when the job table is introduced in P2.
- P2 adds the document, page, block, segment, job, and export tables in revision `0002_pdf_mvp`. P3 adds `glossaries`, `glossary_terms`, `translation_profiles`, `segment_reviews`, and `translation_memory` in revision `0003_technical_translation`. Profiles freeze terminology and model context per job. Review rows store quality warnings and optimistic edit revisions per segment. Memory entries retain context and verification metadata. Document-owned entries cascade on deletion and explicitly imported entries are shared. [Long-term data requirements](../system.md#15-database-design)
- P4 adds `page_details` and changes export uniqueness to `(job_id, format)` in revision `0004_advanced_pdf`. Older exports keep their IDs and become reflow records. Page details store extraction method, OCR warnings and confidence, and bounded geometry alongside the extraction checkpoint.

## Relationships

```mermaid
erDiagram
    documents ||--o{ document_pages : contains
    document_pages ||--o{ document_blocks : contains
    document_blocks ||--o{ translation_segments : contains
    documents ||--o| translation_jobs : starts
    translation_jobs ||--o{ export_files : produces
```

In the MVP, a document has at most one translation job and that job owns the translation results stored on the document's segments. Future support for multiple runs per document will need to version those results explicitly.

| Entity | Key and relationships | Data and constraints |
| --- | --- | --- |
| `documents` | `id` PK | Display filename, file size in bytes, source page count, creation time, nullable deletion marker. The generated ID determines the source storage key. |
| `document_pages` | `id` PK, `document_id` FK | Source page number and extraction status. Unique `(document_id, page_number)`. |
| `document_blocks` | `id` PK, `page_id` FK | Block order, kind, source text, and source bounding box when known. Unique `(page_id, block_order)`. |
| `translation_segments` | `id` PK, `block_id` FK | Segment order, source text, protection metadata where needed, nullable output text, status, and optional failure code. Unique `(block_id, segment_order)`. A verbatim-preserved segment records its source text as the output. |
| `translation_jobs` | `id` PK, unique `document_id` FK | Status, claim token and lease expiry, stage checkpoint, progress totals and counts, revision, model identity and revision, timestamps, and optional failure code and source location. |
| `export_files` | `id` PK, `job_id` FK, unique `(job_id, format)` | PDF generation status, claim token and lease expiry, nullable artifact key, timestamps, page-level layout notes, and optional failure code. Artifact key is unique when set. |

Use generated opaque IDs. Keep IDs stable by updating the records identified by their unique source positions during checkpoint replay. Keep user-facing source page numbers one-based. Index foreign-key traversals and access paths for queue claims, expired leases, and the dashboard list. Store timestamps consistently in UTC. Derive the schema and state constraints from the [API lifecycle](MVP_API_CONTRACT.md) and exercise them through migrations and worker integration tests.

## Transactions, files, and cleanup

- Keep source PDFs, export PDFs, and temporary artifacts in managed local directories. Database records store generated relative keys. Resolve keys within the relevant root and keep the user's original filename as display metadata only.
- Claim work in a short transaction, process outside it, then verify the claim token is current before committing. Commit a bounded batch of outputs, its checkpoint, and visible progress in the same transaction. Read progress and SSE snapshots from committed rows.
- Write uploads and exports to temporary files before publishing. Expose them only when the artifact is complete and the corresponding database state is committed. Recover or clean up unpublished files after errors or interrupted writes. For exports, a recovered worker publishes only the artifact produced for its current claim.
- To delete a document, check for active work and mark deletion in a single transaction. Hide the document and its dependent records from normal reads and reject new work. Remove its source, export, and temporary artifacts, then remove dependent rows and the document record. A repeat delete resumes failed cleanup using the durable marker. Treat missing artifacts as already removed.

Keep database and artifact directories outside Git. Log identifiers and failure codes for operational diagnosis. Source and translated content remain in managed storage and are excluded from logs.
