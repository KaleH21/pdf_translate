# DocuTranslate agent instructions

## Purpose and constraints

DocuTranslate translates technical and academic PDFs from English to Vietnamese. Prioritize semantic fidelity, complete output, consistent terminology, and preservation of formulas, code, numbers, units, and citations. Process large documents incrementally with configurable resource limits.

- Target Windows first, with Linux and optional Docker support. Run on CPU in 8–16 GB RAM.
- Allow network access during dependency installation and explicit model setup. Runtime must work offline with local models, fonts, PDF assets, and OCR data. Keep external inference, LLMs, API keys, telemetry, CDNs, and implicit downloads out of the application.
- Use a modular monolith. Keep optional infrastructure out of the MVP and document architectural changes in an ADR.

## Stack and layout

- `apps/web/` houses Next.js App Router, React, strict TypeScript, Tailwind, shadcn/ui, Lucide, TanStack Query, Zustand, React Hook Form, Zod, and PDF.js or React-PDF.
- `apps/api/` houses FastAPI, Pydantic, SQLAlchemy 2, Alembic, and SQLite with WAL where appropriate. Use a separate worker process, a SQLite-backed queue, and server-sent events.
- Use CTranslate2 CPU inference with INT8 where supported and a compatible tokenizer. Verify model identity, revision, license, tokenizer, and CPU inference before adoption. Keep model preparation dependencies separate from runtime.
- Evaluate PyMuPDF and pdfplumber for extraction, Tesseract and OpenCV headless for OCR, and ReportLab and python-docx for exports. Review licenses before adoption.
- `docs/` holds design and operating documentation. Use `scripts/` for setup and verification, `resources/` for shipped local assets and model metadata, and `data/` for local runtime artifacts. The existing `ui/` holds design references.

## Architecture and engineering

- Keep PDF extraction independent of the translation provider. Keep providers independent of FastAPI, and make exporters consume structured document data.
- Preserve stable page, block, and segment identities. Check protected spans and tokenizer lengths. Surface failed segments and layout issues. Use reflowed export as the initial delivery format.
- Use bounded page and token batches, a single inference worker initially, transactional job claims, and incremental checkpoints. Measure throughput and peak RAM before claiming improvements.
- Treat uploads as untrusted. Validate PDF content and resource limits, generate safe storage identifiers, handle malformed and encrypted PDFs, and bound parser and OCR work. Bind to localhost by default and restrict cross-origin access. Keep document text out of logs.
- Use small, typed, focused modules and descriptive English names. Use snake_case for Python and camelCase or PascalCase as appropriate for TypeScript. Avoid silent data loss, fake progress, unbounded concurrency, hardcoded secrets, and unnecessary dependencies.

## Session and Git workflow

1. Read this file, the applicable scoped instructions, [TASKS.md](TASKS.md), [PROGRESS.md](PROGRESS.md), and relevant design notes. Inspect the code and Git status before changing anything.
2. Pick the highest-priority unblocked task within the current request. Confirm its dependencies and acceptance criteria, then communicate a concise plan in Vietnamese.
3. Preserve user changes and work in small batches. Keep code, comments, and technical docs in English. Keep lockfiles with dependency changes and exclude local models, databases, user documents, generated exports, and OCR artifacts from Git.
4. Run applicable checks and record actual results. Update TASKS.md, PROGRESS.md, and affected documentation. Report changes, verification, blockers, and the next task in Vietnamese.

## Verification and definition of done

- Run `git status --short --branch` and `git diff --check`. For new files, verify their contents and references as well.
- Once the web scaffold defines its scripts, run `pnpm lint`, `pnpm typecheck`, and `pnpm test` from `apps/web`. Run the build and configured Playwright suite for work affecting startup or end-to-end flows.
- Once the API scaffold is available, run `uv run ruff check .` and `uv run pytest` from `apps/api`. Test migrations and health checks when those paths change. Routine tests use deterministic fixtures and provider doubles. Run real-model and offline smoke tests separately when the required assets are installed.
- Mark a task DONE when its acceptance criteria are met, any affected behavior is integrated, applicable checks pass, and error handling, security, documentation, and remaining limitations are accounted for. Record unavailable checks and keep the affected task open.

The full product brief and phased requirements are in [system.md](system.md).
