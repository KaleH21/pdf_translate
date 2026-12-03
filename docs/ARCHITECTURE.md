# DocuTranslate architecture

This document records the initial design. See [the project brief](../system.md) for the full product requirements and [the task board](../TASKS.md) for implementation status.

## Applications and data flow

The browser uses the local Next.js origin to upload PDFs, render pages with PDF.js, and follow job state. Next.js streams versioned HTTP requests and server-sent events to and from FastAPI on loopback. The MVP stores metadata, jobs, segments, and failure reasons in SQLite. Large source and export files live under a managed filesystem root and use generated storage identifiers.

A separate CPU worker claims jobs in short SQLite transactions. It extracts structured pages in a subprocess, protects identifiable technical content, runs local translation in bounded batches, and validates results. Checkpoints allow processing to resume after interruptions. Phase 3 freezes domain and terminology settings per job and checks the local translation memory before inference. The ReportLab exporter reads committed blocks by source page and publishes a reflowed PDF with embedded Noto fonts. Manual edits preserve source IDs and invalidate outdated exports. [Technical translation](TECHNICAL_TRANSLATION.md)

Phase 4 runs Tesseract on bounded PDFium rasters only when pages or image regions lack usable native text. OCR results are committed with the extraction checkpoint. The export worker can produce reflowed, aligned bilingual, and geometry-based PDF variants. Geometry-based exports reflow individual pages when source bounds cannot hold the translation legibly. [Advanced PDF processing](ADVANCED_PDF.md)

Use the [MVP requirements](MVP_REQUIREMENTS.md) for release scope, the [API contract](MVP_API_CONTRACT.md) for HTTP and job behavior, the [database design](DATABASE_SCHEMA.md) for storage relationships and transaction boundaries, and the [MVP UI/UX guidelines](UI_UX_GUIDELINES.md) for screens and browser behavior. The [model evaluation plan](MODEL_EVALUATION.md) and [MVP acceptance scenarios](MVP_ACCEPTANCE.md) define the implementation evidence expected by phase.

See [local development](DEVELOPMENT.md) for dependency setup, startup, migrations, and checks.

## Initial decisions and open validation

| Area | Direction | Evidence still required |
| --- | --- | --- |
| Application boundary | Modular monolith with a Next.js frontend, FastAPI backend, and dedicated worker | Local startup and cross-origin behavior |
| Storage and jobs | SQLite with WAL where appropriate, Alembic migrations, transactional claims, leases, and idempotent checkpoints | Migration, concurrency, and restart tests |
| Translation | CTranslate2 CPU with INT8 where supported, one model instance per worker, compatible tokenizer and bounded batches | EN–VI model availability, license, exact revision, conversion, and measured inference |
| PDF processing | Page-based extraction, selective Tesseract OCR, structured output, and reflowed export first | Parser and font licenses, malformed PDF handling, page ordering, and Vietnamese rendering |
| Deployment | Dependency and model setup are explicit. Runtime assets and processing remain local | Offline smoke tests for frontend assets, OCR, translation, and export |

See the [initial ADRs](adr/) for decisions and pending investigations. The preferred model named in the brief requires verification before adoption. Keep downloaded weights, user documents, and exports out of version control.
