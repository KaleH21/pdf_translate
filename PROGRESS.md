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
- Next task: P3-01, broaden technical-content protection and terminology support. The Phase 2 release focuses on predominantly single-column PDFs with extractable text.

## Pre-implementation specifications

- Added [MVP requirements](docs/MVP_REQUIREMENTS.md), the [API and SSE contract](docs/MVP_API_CONTRACT.md), the [logical database design](docs/DATABASE_SCHEMA.md), the [model evaluation plan](docs/MODEL_EVALUATION.md), and [user flows and acceptance scenarios](docs/MVP_ACCEPTANCE.md). Linked the specifications from the architecture and split P2-01 into implementation subtasks.
- MVP baseline: EN–VI native-text PDFs, one job per upload, fixture-backed preservation of identifiable technical content, incomplete previews for failed work, and reflowed PDF export after translation completes. Scanned pages, advanced layouts, broader terminology and user job controls remain in later phases.
- The Phase 1 and Phase 2 sections above record model selection, resource limits, migrations, and acceptance runs.
- Documentation verification: `git diff --check` passed. Checked 36 local Markdown links and traced 8 MVP requirements to 10 acceptance scenarios.

## MVP UI/UX specification

- Added the [MVP UI/UX guidelines](docs/UI_UX_GUIDELINES.md) with annotated wireframes, a state and action matrix, source-page review behavior, and links to acceptance scenarios. The specification supports P2-01C and P2-01D.
- The P2 implementation includes the export ID on document summaries. The workspace uses it to recover export status and download availability when a document is reopened.
- Documentation verification: whitespace checks passed for tracked changes and the new file. Verified 29 local Markdown links and anchors and checked UI state identifiers against the API contract. Browser verification is pending implementation.
