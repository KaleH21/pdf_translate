# Development handoff

## Phase 0 — Project foundation

- Last completed task: P0-01, workspace initialization.
- Next task: P0-02, scaffold the web and API applications. No implementation task is currently active.
- Initial workspace: product and session briefs at the root, plus three UI reference images in `ui/`.
- Delivered: local Git repository, root and scoped AGENTS.md files, agent compatibility files, Git ignore rules, phased task board, and [architecture notes](docs/ARCHITECTURE.md).
- Application status: web and API scaffolds, application tests, database migrations, inference, and PDF processing are pending.
- Architectural direction: local modular monolith with SQLite-backed jobs, separate CPU worker, and reflowed export first.
- Tooling: Git, Node.js 24.1.0, pnpm 10.15.0, and Python 3.12.1 are available. `uv` and Tesseract were absent from PATH. The API workflow requires `uv` during scaffolding. Tesseract is required for OCR work.
- Bugs and technical debt: application behavior is unverified until executable code exists. Model and PDF dependency licensing and compatibility remain open.
- Verification: Git repository initialized, onboarding files and Markdown links checked, runtime data ignore rules checked, and existing briefs and UI references retained. Application checks begin with P0-02.

## Pre-implementation specifications

- Added [MVP requirements](docs/MVP_REQUIREMENTS.md), the [API and SSE contract](docs/MVP_API_CONTRACT.md), the [logical database design](docs/DATABASE_SCHEMA.md), the [model evaluation plan](docs/MODEL_EVALUATION.md), and [user flows and acceptance scenarios](docs/MVP_ACCEPTANCE.md). Linked the specifications from the architecture and split P2-01 into implementation subtasks.
- MVP baseline: EN–VI native-text PDFs, one job per upload, fixture-backed preservation of identifiable technical content, incomplete previews for failed work, and reflowed PDF export after translation completes. Scanned pages, advanced layouts, broader terminology and user job controls remain in later phases.
- Evidence still pending: actual model selection and CPU results, effective resource-limit defaults, migrations, and acceptance runs. P0-02 is the next implementation task.
- Documentation verification: `git diff --check` passed. Checked 36 local Markdown links and traced 8 MVP requirements to 10 acceptance scenarios. Application checks remain pending until scaffolding.
