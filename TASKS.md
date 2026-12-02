# DocuTranslate task board

Select the highest-priority unblocked task within the current request. Use TODO, IN_PROGRESS, BLOCKED, and DONE. Record acceptance evidence in PROGRESS.md.

## Phase 0 — Project foundation

- [x] **P0-01 — Initialize the workspace** (DONE, P0, dependencies: none). Inspect existing inputs and establish Git, agent guidance, architecture notes, and a handoff. Acceptance: Git resolves the workspace root, governance files and links are verified, and remaining work is tracked.
- [x] **P0-02 — Scaffold the web and API applications** (DONE, P0, dependencies: P0-01). Create the pnpm workspace, Next.js app, and Python project with linting, tests, and compatible lockfiles. Acceptance: local web and API processes start, the web build and baseline checks pass, and the [versioned health route](docs/MVP_API_CONTRACT.md#http-resources) has a smoke test.
- [ ] **P0-03 — Establish storage, migrations, and developer setup** (IN_PROGRESS, P0, dependencies: P0-02). The [SQLite baseline](docs/DATABASE_SCHEMA.md#migration-scope), Alembic, and [developer setup](docs/DEVELOPMENT.md) are implemented and verified locally on Windows and Debian 12. The [CI workflow](.github/workflows/checks.yml) passed static validation. Record a passing GitHub Actions run without model downloads to close the task. Acceptance: migrations apply to a fresh database, CI runs without model downloads, and Windows and Linux startup steps are documented with verified platforms identified.

## Phase 1 — Translation proof of concept

- [ ] **P1-01 — Select and validate the translation model** (TODO, P0, dependencies: P0-03). Verify availability, revision, license, tokenizer, and CPU compatibility of EN–VI candidates using the [model evaluation gates](docs/MODEL_EVALUATION.md#candidate-gates). Acceptance: an ADR and manifest record the chosen model and licensing evidence, with reproducible setup and a real offline inference smoke test.
- [ ] **P1-02 — Add the translation provider and baseline** (TODO, P0, dependencies: P1-01). Implement token-aware segmentation, CPU batched inference, and a reference evaluation. Acceptance: automated tests cover token limits and missing assets, and recorded runs report translation quality, throughput, and peak RAM using the [evaluation plan](docs/MODEL_EVALUATION.md#measurement-and-acceptance-evidence).

## Phase 2 — PDF translation MVP

- [ ] **P2-01 — Translate native PDFs end to end** (TODO, P0, dependencies: P1-02). Deliver the [MVP requirements](docs/MVP_REQUIREMENTS.md) using the [API and SSE contract](docs/MVP_API_CONTRACT.md). Acceptance: the subtasks below are complete and the [MVP acceptance scenarios](docs/MVP_ACCEPTANCE.md#acceptance-scenarios) have recorded passing evidence.
  - [ ] **P2-01A — Validate and store native PDF uploads** (TODO, P0, dependencies: P1-02). Add local model status, validated upload, document metadata and source preview API. Verify valid upload, rejected files, and safe storage in AC-01, AC-02, and AC-10.
  - [ ] **P2-01B — Process translation jobs and report progress** (TODO, P0, dependencies: P2-01A). Add structured extraction, technical-content preservation for the MVP fixtures, persistent jobs, checkpoints, and SSE. Verify the job and worker behavior in AC-01 and AC-03 through AC-06, plus the parser bound in AC-10.
  - [ ] **P2-01C — Deliver the dashboard and document workspace** (TODO, P0, dependencies: P2-01B). Add upload, progress, and source/translated previews using the [MVP UI/UX guidelines](docs/UI_UX_GUIDELINES.md). Verify the browser behavior in AC-01, AC-03, and AC-04, including incomplete output under AC-06.
  - [ ] **P2-01D — Export, delete, and verify offline** (TODO, P0, dependencies: P2-01C). Add reflowed Vietnamese PDF generation, download, and document deletion. Resolve export status discovery when reopening a document, following the [UI state matrix](docs/UI_UX_GUIDELINES.md#state-and-action-matrix). Verify AC-07 through AC-10 and record the full acceptance run.

## Phase 3 — Technical translation

- [ ] **P3-01 — Preserve technical content and terminology** (TODO, P1, dependencies: P2-01). Expand the MVP's technical-content protection and add glossary, domain selection, translation memory, broader quality checks, and manual edits. Acceptance: fixtures cover protected spans, reuse rules, terminology, and stable edit alignment.

## Phase 4 — Advanced document processing

- [ ] **P4-01 — Add OCR and advanced exports** (TODO, P1, dependencies: P2-01, P3-01). Process scanned and complex pages and add bilingual export and layout approximation. Acceptance: mixed-page fixtures verify selective OCR and readable fallback when reconstruction fails.

## Phase 5 — Reliability and performance

- [ ] **P5-01 — Verify recovery, resource limits, and security** (TODO, P1, dependencies: P4-01). Exercise large documents, pause and resume, restart recovery, and resource limits. Acceptance: fault-injection tests cover recovery, and benchmarks record CPU, peak RAM, and throughput on documented hardware.

## Phase 6 — Product polish

- [ ] **P6-01 — Finish workspace usability and packaging** (TODO, P2, dependencies: P5-01). Refine the document workspace, quality reports, accessibility, themes, and packaging. Acceptance: key keyboard and responsive flows pass, and release instructions cover offline use after setup.
