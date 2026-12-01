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
