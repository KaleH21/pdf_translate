# DocuTranslate task board

Select the highest-priority unblocked task within the current request. Use TODO, IN_PROGRESS, BLOCKED, and DONE. Record acceptance evidence in PROGRESS.md.

## Phase 0 — Project foundation

- [x] **P0-01 — Initialize the workspace** (DONE, P0, dependencies: none). Inspect existing inputs and establish Git, agent guidance, architecture notes, and a handoff. Acceptance: Git resolves the workspace root, governance files and links are verified, and remaining work is tracked.
- [x] **P0-02 — Scaffold the web and API applications** (DONE, P0, dependencies: P0-01). Create the pnpm workspace, Next.js app, and Python project with linting, tests, and compatible lockfiles. Acceptance: local web and API processes start, the web build and baseline checks pass, and the [versioned health route](docs/MVP_API_CONTRACT.md#http-resources) has a smoke test.
- [x] **P0-03 — Establish storage, migrations, and developer setup** (DONE, P0, dependencies: P0-02). The [SQLite baseline](docs/DATABASE_SCHEMA.md#migration-scope), Alembic, and [developer setup](docs/DEVELOPMENT.md) are verified locally on Windows and Debian 12. The [GitHub Actions run](https://github.com/KaleH21/pdf_translate/actions/runs/46899746646) passed on Windows and Ubuntu without model downloads.

## Phase 1 — Translation proof of concept

- [x] **P1-01 — Select and validate the translation model** (DONE, P0, dependencies: P0-03). The pinned OPUS-MT EN–VI checkpoint is recorded in the [model decision](docs/adr/006-model-selection.md) and [manifest](resources/model-manifest.json). Verified SHA-256, local INT8 conversion, tokenizer compatibility, and real CPU inference on Windows and offline Debian.
- [x] **P1-02 — Add the translation provider and baseline** (DONE, P0, dependencies: P1-01). Added token-aware segmentation and bounded CPU batches. Automated tests cover token limits, missing or corrupt assets, and truncated output. The [reference evaluation](docs/MODEL_EVALUATION.md#phase-1-evidence) records translation quality, throughput, peak RAM, and technical-content failures to address before PDF MVP acceptance.

## Phase 2 — PDF translation MVP

- [x] **P2-01 — Translate native PDFs end to end** (DONE, P0, dependencies: P1-02). Delivered the [MVP requirements](docs/MVP_REQUIREMENTS.md) through the [API and SSE contract](docs/MVP_API_CONTRACT.md) and recorded [Windows acceptance evidence](docs/MVP_ACCEPTANCE.md#phase-2-windows-verification).
  - [x] **P2-01A — Validate and store native PDF uploads** (DONE, P0, dependencies: P1-02). Added local model status, validated upload, document metadata and source preview API. Verified valid upload, rejected files, and safe storage in AC-01, AC-02, and AC-10.
  - [x] **P2-01B — Process translation jobs and report progress** (DONE, P0, dependencies: P2-01A). Added structured extraction, fixture-backed technical-content preservation, persistent jobs, checkpoints, and SSE. Verified AC-01, AC-03 through AC-06, and the parser bound in AC-10.
  - [x] **P2-01C — Deliver the dashboard and document workspace** (DONE, P0, dependencies: P2-01B). Added upload, progress, per-page originals and translated previews, and incomplete output review. Verified AC-01, AC-03, AC-04, and AC-06 in the browser.
  - [x] **P2-01D — Export, delete, and verify offline** (DONE, P0, dependencies: P2-01C). Added reflowed Vietnamese PDF generation, download, export discovery when reopening a document, and deletion with retryable cleanup. Verified AC-07 through AC-10.

## Phase 3 — Technical translation

- [x] **P3-01 — Preserve technical content and terminology** (DONE, P1, dependencies: P2-01). Added domain detection and manual selection, glossary management and transfers, validated technical spans, context-bound translation memory, quality warnings, and segment editing. API and browser fixtures cover terminology, safe reuse, stable edit alignment, and export regeneration. [Feature and API guide](docs/TECHNICAL_TRANSLATION.md)

## Phase 4 — Advanced document processing

- [x] **P4-01 — Add OCR and advanced exports** (DONE, P1, dependencies: P2-01, P3-01). Added selective local OCR, two-column reading order, ruled tables, retained images and formula crops, bilingual PDF, and layout approximation with per-page reflow fallback. Mixed-page fixtures and Windows real-model verification passed. [Advanced PDF guide](docs/ADVANCED_PDF.md)

## Phase 5 — Reliability and performance

- [ ] **P5-01 — Verify recovery, resource limits, and security** (TODO, P1, dependencies: P4-01). Exercise large documents, pause and resume, restart recovery, and resource limits. Acceptance: fault-injection tests cover recovery, and benchmarks record CPU, peak RAM, and throughput on documented hardware.

## Phase 6 — Product polish

- [ ] **P6-01 — Finish workspace usability and packaging** (TODO, P2, dependencies: P5-01). Refine the document workspace, quality reports, accessibility, themes, and packaging. Acceptance: key keyboard and responsive flows pass, and release instructions cover offline use after setup.
