# Development handoff

## Phase 0 — Project foundation

- P0-02 is complete. The pnpm workspace has a strict TypeScript Next.js app with Tailwind and a local connectivity page. The FastAPI project exposes `GET /api/v1/health`. Both dependency lockfiles are present.
- P0-03 implementation is ready. The [developer setup](docs/DEVELOPMENT.md) installs locked dependencies and applies Alembic revision `0001_baseline`. Managed storage defaults to `data/`. The shared SQLite engine enables WAL, per-connection foreign keys, and a five-second busy timeout.
- Verified on Windows using Node.js 24.1.0, pnpm 10.15.0, Python 3.12.1, and uv 0.13.12. Web lint, typecheck, 5 Vitest tests, production build, and 1 Playwright test passed. Playwright used the installed Chrome channel. The development web and API processes also responded on loopback.
- API Ruff and 2 Pytest tests passed. Tests cover the versioned health response, a fresh migration with repeat upgrade, and SQLite settings on separate connections. The setup script also completed using cached dependencies, and the default database reported `0001_baseline` and WAL.
- Verified on Debian 12 in a Docker container with external networking disabled during application setup and tests. Node.js 24.23.0, pnpm 10.15.0, Python 3.12.16, and uv 0.13.12 used pre-installed dependency and browser caches. Locked setup and migration, Ruff, 2 Pytest tests, web lint and typecheck, 5 Vitest tests, production build, and 1 Playwright test with Chromium Headless Shell passed. The development API and web app also responded on loopback. This run used no translation models.
- Reviewed new files, lockfile formats, and local documentation links. `git diff --check` passed. The [Windows/Linux CI workflow](.github/workflows/checks.yml) passed [actionlint v1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12).
- P0-03 is complete. Commit `5abcb8c` on `phase-0-foundation` passed the [hosted GitHub Actions run](https://github.com/KaleH21/pdf_translate/actions/runs/46899746646) on `windows-latest` and `ubuntu-latest` without model downloads.

## Phase 1 — Translation proof of concept

- P1-01 is complete. The [model decision](docs/adr/006-model-selection.md) and [manifest](resources/model-manifest.json) record revision, license, source hashes, tokenizer files, and runtime configuration. The [explicit setup](docs/DEVELOPMENT.md#prepare-and-verify-the-local-translation-model) converted verified Hub files to INT8 on Windows with CPU-only preparation dependencies.
- P1-02 is complete. The API project contains a framework-independent provider with stable source offsets, bounded token batches, explicit errors for unavailable assets or incomplete output, and a synthetic benchmark. Windows produced 20.7–24.4 warmed median segments/s and 248.2–248.5 MiB peak process working set for the twelve-case fixture.
- Verification: Ruff and 7 Pytest tests passed on Windows and Debian. The full Debian setup, web lint, typecheck, 5 Vitest tests, build, Playwright, and local startup passed. Real CPU inference passed on Windows with offline tooling and a Python socket guard, and on Debian with external networking disabled at the container level. The [reference results](docs/MODEL_EVALUATION.md#phase-1-evidence) include technical literal and semantic errors from raw inference.

## Phase 2 — PDF translation MVP

- P2-01A through P2-01D are implemented. The browser uploads unencrypted native PDFs, previews their pages, follows persisted translation progress, shows located failures, and downloads an embedded-font Vietnamese PDF. Reopened documents recover their job and export states. Deletion removes local artifacts with retryable cleanup.
- SQLite revision `0002_pdf_mvp` adds document, page, block, segment, job, and export tables. A separate worker resumes from committed checkpoints. The parser uses page, time, and memory limits. Exports use local Noto family fonts. See [development setup](docs/DEVELOPMENT.md) for the three local processes and configurable limits.
- Windows verification passed. Standard dependency setup and migration succeeded from the local caches. API Ruff and 16 Pytest tests passed. Web lint, typecheck, 5 Vitest tests, the production build, and 4 Playwright tests passed. The isolated real-model Playwright run passed its two applicable tests, with two fixture-only tests skipped by design. [Acceptance evidence](docs/MVP_ACCEPTANCE.md#phase-2-windows-verification)
- The Phase 2 release focuses on predominantly single-column PDFs with extractable text.

## Phase 3 — Technical translation

- P3-01 is complete. Migration `0003_technical_translation` adds domain-specific glossaries and freezes each job's terminology and model context. Technical span validation preserves identifiable code, math, links, citations, quantities, chemical expressions, and identifiers. The workspace surfaces rule-based warnings and supports stable segment corrections. A text edit invalidates the prior PDF and allows regeneration.
- SQLite and RapidFuzz provide verified exact reuse and reviewable fuzzy suggestions. API fixtures cover glossary versions, domain isolation, technical span validation, CSV and JSON transfers, old database rows, and editing conflicts. See [technical translation](docs/TECHNICAL_TRANSLATION.md) for policy and usage.
- Windows verification passed with Python 3.13.15, Node.js 24.19.0, and Chrome. API Ruff and 18 Pytest tests passed. Web lint, type check, 5 Vitest tests, the production build, and 5 Playwright tests passed. Three applicable Playwright tests passed with the pinned local OPUS-MT model in a loopback-only test session, including glossary application, correction, and verified reuse. The standard local setup upgraded SQLite to `0003_technical_translation`.

## Phase 4 — Advanced document processing

- P4-01 is complete. The worker OCRs image-only pages and large scan regions when needed, then commits the extracted text, confidence, and warnings with each page checkpoint. Native searchable and blank pages skip OCR. Geometry handling supports clear two-column reading order, ruled tables, source image crops, and raster preservation of identifiable formulas.
- Reflow, approximate-layout, and aligned bilingual exports have separate records. Layout notes identify pages that were reflowed after checking overflow, overlaps, minimum font size, and geometry. Editing invalidates all variants. SQLite migration `0004_advanced_pdf` preserved pre-existing reflow IDs and artifact keys.
- On Windows, the standard setup verified both language packs and reported `READY` with Tesseract WebAssembly. Application Control blocked the separately evaluated native executable. The existing Node runtime supports the local WebAssembly engine. The API suite passed 22 tests including OCR plus pinned OPUS-MT on a mixed native, scan, and blank PDF. It preserved `12.50 V` from the OCR result through bilingual export. Chrome passed 6 standard Playwright tests and all 4 applicable real-model tests with loopback-only networking. Web lint, type check, 5 Vitest tests, and production build passed. [Configuration, scope, and reproduction](docs/ADVANCED_PDF.md)
- Next task: P5-01, large-document reliability, runtime resource measurements, and recovery testing.

## Pre-implementation specifications

- Added [MVP requirements](docs/MVP_REQUIREMENTS.md), the [API and SSE contract](docs/MVP_API_CONTRACT.md), the [logical database design](docs/DATABASE_SCHEMA.md), the [model evaluation plan](docs/MODEL_EVALUATION.md), and [user flows and acceptance scenarios](docs/MVP_ACCEPTANCE.md). Linked the specifications from the architecture and split P2-01 into implementation subtasks.
- MVP baseline: EN–VI native-text PDFs, one job per upload, fixture-backed preservation of identifiable technical content, incomplete previews for failed work, and reflowed PDF export after translation completes. Scanned pages, advanced layouts, broader terminology and user job controls remain in later phases.
- The Phase 1 and Phase 2 sections above record model selection, resource limits, migrations, and acceptance runs.
- Documentation verification: `git diff --check` passed. Checked 36 local Markdown links and traced 8 MVP requirements to 10 acceptance scenarios.

## MVP UI/UX specification

- Added the [MVP UI/UX guidelines](docs/UI_UX_GUIDELINES.md) with annotated wireframes, a state and action matrix, source-page review behavior, and links to acceptance scenarios. The specification supports P2-01C and P2-01D.
- The P2 implementation includes the export ID on document summaries. The workspace uses it to recover export status and download availability when a document is reopened.
- Documentation verification: whitespace checks passed for tracked changes and the new file. Verified 29 local Markdown links and anchors and checked UI state identifiers against the API contract. Browser verification is pending implementation.
