# DocuTranslate task board

Select the highest-priority unblocked task within the current request. Use TODO, IN_PROGRESS, BLOCKED, and DONE. Record acceptance evidence in PROGRESS.md.

## Phase 0 — Project foundation

- [x] **P0-01 — Initialize the workspace** (DONE, P0, dependencies: none). Inspect existing inputs and establish Git, agent guidance, architecture notes, and a handoff. Acceptance: Git resolves the workspace root, governance files and links are verified, and remaining work is tracked.
- [ ] **P0-02 — Scaffold the web and API applications** (TODO, P0, dependencies: P0-01). Create the pnpm workspace, Next.js app, and Python project with linting, tests, and compatible lockfiles. Acceptance: local web and API processes start, the web build and baseline checks pass, and the versioned health route has a smoke test.
- [ ] **P0-03 — Establish storage, migrations, and developer setup** (TODO, P0, dependencies: P0-02). Add the SQLite baseline, Alembic, local data paths, setup scripts, and CI. Acceptance: migrations apply to a fresh database, CI runs without model downloads, and Windows and Linux startup steps are documented with verified platforms identified.

## Phase 1 — Translation proof of concept

- [ ] **P1-01 — Select and validate the translation model** (TODO, P0, dependencies: P0-03). Verify availability, revision, license, tokenizer, and CPU compatibility of EN–VI candidates. Acceptance: an ADR and manifest record the chosen model and licensing evidence, with reproducible setup and a real offline inference smoke test.
- [ ] **P1-02 — Add the translation provider and baseline** (TODO, P0, dependencies: P1-01). Implement token-aware segmentation, CPU batched inference, and a reference evaluation. Acceptance: automated tests cover token limits and missing assets, and recorded runs report translation quality, throughput, and peak RAM.

## Phase 2 — PDF translation MVP

- [ ] **P2-01 — Translate native PDFs end to end** (TODO, P0, dependencies: P1-02). Add validated upload, structured extraction, persistent jobs and SSE, source and translated previews, and reflowed export. Acceptance: a synthetic PDF translates offline, progress reflects persisted work, and the export renders Vietnamese text.

## Phase 3 — Technical translation

- [ ] **P3-01 — Preserve technical content and terminology** (TODO, P1, dependencies: P2-01). Add glossary, domain selection, translation memory, protected content, quality checks, and manual edits. Acceptance: fixtures cover protected spans, reuse rules, terminology, and stable edit alignment.

## Phase 4 — Advanced document processing

- [ ] **P4-01 — Add OCR and advanced exports** (TODO, P1, dependencies: P2-01, P3-01). Process scanned and complex pages and add bilingual export and layout approximation. Acceptance: mixed-page fixtures verify selective OCR and readable fallback when reconstruction fails.

## Phase 5 — Reliability and performance

- [ ] **P5-01 — Verify recovery, resource limits, and security** (TODO, P1, dependencies: P4-01). Exercise large documents, pause and resume, restart recovery, and resource limits. Acceptance: fault-injection tests cover recovery, and benchmarks record CPU, peak RAM, and throughput on documented hardware.

## Phase 6 — Product polish

- [ ] **P6-01 — Finish workspace usability and packaging** (TODO, P2, dependencies: P5-01). Refine the document workspace, quality reports, accessibility, themes, and packaging. Acceptance: key keyboard and responsive flows pass, and release instructions cover offline use after setup.
