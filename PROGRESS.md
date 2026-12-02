# Development handoff

## Phase 0 — Project foundation

- P0-02 is complete. The pnpm workspace has a strict TypeScript Next.js app with Tailwind and a local connectivity page. The FastAPI project exposes `GET /api/v1/health`. Both dependency lockfiles are present.
- P0-03 implementation is ready. The [developer setup](docs/DEVELOPMENT.md) installs locked dependencies and applies Alembic revision `0001_baseline`. Managed storage defaults to `data/`. The shared SQLite engine enables WAL, per-connection foreign keys, and a five-second busy timeout.
- Verified on Windows using Node.js 24.1.0, pnpm 10.15.0, Python 3.12.1, and uv 0.13.12. Web lint, typecheck, 5 Vitest tests, production build, and 1 Playwright test passed. Playwright used the installed Chrome channel. The development web and API processes also responded on loopback.
- API Ruff and 2 Pytest tests passed. Tests cover the versioned health response, a fresh migration with repeat upgrade, and SQLite settings on separate connections. The setup script also completed using cached dependencies, and the default database reported `0001_baseline` and WAL.
- Verified on Debian 12 in a Docker container with external networking disabled during application setup and tests. Node.js 24.23.0, pnpm 10.15.0, Python 3.12.16, and uv 0.13.12 used pre-installed dependency and browser caches. Locked setup and migration, Ruff, 2 Pytest tests, web lint and typecheck, 5 Vitest tests, production build, and 1 Playwright test with Chromium Headless Shell passed. The development API and web app also responded on loopback. This run used no translation models.
- Reviewed new files, lockfile formats, and local documentation links. `git diff --check` passed. The [Windows/Linux CI workflow](.github/workflows/checks.yml) passed [actionlint v1.7.12](https://github.com/rhysd/actionlint/releases/tag/v1.7.12). The public GitHub repository has no published workflow yet. P0-03 remains open pending a hosted CI run.
- Next task after P0-03: P1-01, select and validate the offline translation model. PDF processing, translation, and export are later work.

## Pre-implementation specifications

- Added [MVP requirements](docs/MVP_REQUIREMENTS.md), the [API and SSE contract](docs/MVP_API_CONTRACT.md), the [logical database design](docs/DATABASE_SCHEMA.md), the [model evaluation plan](docs/MODEL_EVALUATION.md), and [user flows and acceptance scenarios](docs/MVP_ACCEPTANCE.md). Linked the specifications from the architecture and split P2-01 into implementation subtasks.
- MVP baseline: EN–VI native-text PDFs, one job per upload, fixture-backed preservation of identifiable technical content, incomplete previews for failed work, and reflowed PDF export after translation completes. Scanned pages, advanced layouts, broader terminology and user job controls remain in later phases.
- Evidence still pending: actual model selection and CPU results, effective resource-limit defaults, Phase 2 migrations, and MVP acceptance runs.
- Documentation verification: `git diff --check` passed. Checked 36 local Markdown links and traced 8 MVP requirements to 10 acceptance scenarios.

## MVP UI/UX specification

- Added the [MVP UI/UX guidelines](docs/UI_UX_GUIDELINES.md) with annotated wireframes, a state and action matrix, source-page review behavior, and links to acceptance scenarios. The specification supports P2-01C and P2-01D.
- Open integration decision for P2-01D: recover export status and download availability when reopening a document. The current API contract supports lookup by export ID, and document responses do not specify export discovery.
- Documentation verification: whitespace checks passed for tracked changes and the new file. Verified 29 local Markdown links and anchors and checked UI state identifiers against the API contract. Browser verification is pending implementation.
