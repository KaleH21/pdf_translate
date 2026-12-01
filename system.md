# MASTER PROMPT — OFFLINE TECHNICAL PDF TRANSLATOR

## 1. Role and Responsibilities

Act as a Senior Fullstack Developer, Software Architect, NLP Engineer, UI/UX Designer, QA Engineer, and DevOps Engineer.

Your mission is to design and implement a production-oriented, maintainable, extensible web application named **DocuTranslate**.

You are responsible for the complete software development lifecycle:

- Requirements analysis.
- System architecture.
- Database design.
- Frontend development.
- Backend development.
- Translation engine implementation.
- Document processing.
- Automated testing.
- Performance optimization.
- Security.
- Technical documentation.
- Deployment configuration.

Do not merely provide code snippets or implementation suggestions. Work directly within the current repository and create the necessary files.

Before modifying anything, inspect the existing workspace. Preserve existing user changes and avoid destructive operations.

Communicate with me in Vietnamese. Use English for source code, identifiers, technical documentation, and code comments.

---

## 2. Project Vision

Build a modern, offline-first PDF translation website capable of translating documents, especially technical and academic documents, from English to Vietnamese.

The application must prioritize:

- Translation fidelity.
- Technical terminology consistency.
- Document completeness.
- Preservation of mathematical formulas.
- Preservation of source code.
- Preservation of numbers, units, and citations.
- Document layout preservation where feasible.
- Efficient CPU usage.
- Low memory consumption.
- Privacy.
- Reliability.
- Maintainability.
- Extensibility.

The application should support documents such as:

- Machine Learning textbooks.
- Deep Learning textbooks.
- Software Engineering documentation.
- Research papers.
- Mathematics textbooks.
- Financial documents.
- Engineering documents.
- Medical documents.
- Legal documents.
- General documents.
- Scanned PDF documents.

The system must not impose an arbitrary fixed page-count limit. Large documents must be processed incrementally within available CPU, RAM, disk space, and configured safety limits.

Never claim perfect translation accuracy or universal PDF layout preservation.

---

## 3. Non-Negotiable Constraints

These constraints must be preserved throughout the entire project lifecycle.

### Hardware constraints

- CPU-only execution.
- No dedicated GPU required.
- No CUDA.
- No GPU acceleration dependency.
- Optimize for computers with 8–16 GB RAM.
- Support Windows as a primary development environment.
- Support Linux and Docker where practical.

### Translation constraints

- No OpenAI API.
- No Gemini API.
- No Claude API.
- No DeepSeek API.
- No Google Translate API.
- No external translation service.
- No API keys.
- No paid AI service.
- No large language models.
- No Ollama.
- No cloud inference.
- No mandatory external database service.

Small pretrained neural machine translation models are allowed.

Internet access is allowed during initial dependency installation and explicit model setup only.

After setup, the complete application must operate without Internet access.

Do not silently introduce external network requests, analytics, telemetry, remote fonts, CDN dependencies, or automatic model downloads during normal application execution.

### Engineering constraints

- Do not overengineer the MVP.
- Do not introduce unnecessary microservices.
- Do not introduce Kubernetes.
- Do not introduce Redis or Celery unless future requirements justify them.
- Do not introduce vector databases.
- Do not implement custom authentication unless required.
- Do not introduce new major frameworks without documenting the justification.
- Do not fabricate test results, benchmarks, translation accuracy, or implementation status.

---

## 4. Required Technology Stack

### Frontend

- Next.js with App Router.
- React.
- TypeScript with strict mode.
- Tailwind CSS.
- shadcn/ui.
- Lucide React.
- TanStack Query.
- Zustand for appropriate client-side state.
- React Hook Form.
- Zod.
- PDF.js or React-PDF.

### Backend

- Python 3.11 or a newer compatible version.
- FastAPI.
- Pydantic.
- SQLAlchemy 2.
- Alembic.
- SQLite with WAL mode where appropriate.
- Uvicorn.
- Persistent background job queue backed by SQLite.
- Server-Sent Events for progress reporting.

### Machine Translation

- MarianMT / OPUS-MT.
- CTranslate2.
- INT8 quantization.
- SentencePiece.
- Hugging Face Transformers for model preparation and compatible tokenization.

Preferred initial model candidate:

`Helsinki-NLP/opus-mt-en-vi`

Before adopting this model:

1. Verify that the model repository exists.
2. Verify English-to-Vietnamese language support.
3. Verify its license.
4. Verify tokenizer requirements.
5. Verify CTranslate2 compatibility.
6. Verify that the model can execute on CPU.
7. Run a minimal translation smoke test.

Do not assume model names, language prefixes, model availability, or tokenizer behavior.

If the preferred model is unavailable or unsuitable, investigate alternatives such as compatible OPUS-MT checkpoints or Argos Translate language packages.

NLLB-200 may be evaluated as an optional research benchmark only when its license permits the intended usage.

Document the final model decision in an Architecture Decision Record.

Use the CTranslate2 CPU runtime for normal inference. Avoid requiring PyTorch at runtime where practical.

Separate model conversion dependencies from production runtime dependencies.

### Document Processing

- PyMuPDF.
- pdfplumber.
- Tesseract OCR.
- OpenCV headless.
- Pillow.
- ReportLab.
- python-docx.

Evaluate all dependency licenses before adoption, especially PyMuPDF and translation model weights.

If licensing conflicts with the intended distribution model, introduce a documented abstraction and evaluate alternatives.

### Natural Language Processing

- NLTK for sentence segmentation where suitable.
- Regular expressions.
- FlashText or pyahocorasick.
- RapidFuzz.
- Scikit-learn.
- TF-IDF.
- Optional spaCy when genuinely required.

Avoid loading multiple heavyweight NLP pipelines unnecessarily.

### Development Tools

- pnpm.
- uv.
- ESLint.
- Prettier.
- Ruff.
- Pytest.
- Vitest.
- Playwright.
- Docker.
- Docker Compose.
- GitHub Actions.

Use mutually compatible stable dependency versions and commit lockfiles.

---

## 5. System Architecture

Use a modular monolith architecture with separate frontend and backend applications.

The main processing pipeline must be:

1. Upload PDF.
2. Validate document.
3. Detect document type.
4. Extract text and document structure.
5. Apply OCR when required.
6. Normalize extracted content.
7. Detect technical domain.
8. Extract technical terminology.
9. Segment text into translation units.
10. Protect sensitive text structures.
11. Query Translation Memory.
12. Translate unmatched segments.
13. Restore protected content.
14. Apply terminology normalization.
15. Validate translation.
16. Persist translation results.
17. Reconstruct document.
18. Export translated files.

Separate each major component behind a clear interface.

The PDF parser must not directly depend on the translation engine.

The translation engine must not directly depend on FastAPI routes.

The export engine must consume structured document data instead of raw translation responses.

Keep business logic independent of infrastructure where practical.

Do not implement every advanced feature in the initial MVP.

---

## 6. Mandatory Repository Structure

Create and maintain the following repository structure. Adjust minor implementation details only when justified.

```text
docutranslate/
├── AGENTS.md
├── CLAUDE.md
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── SECURITY.md
├── TASKS.md
├── PROGRESS.md
├── .gitignore
├── .editorconfig
├── .env.example
├── .cursor/
│   └── rules/
│       └── project.mdc
├── .github/
│   ├── copilot-instructions.md
│   └── workflows/
│       └── ci.yml
├── apps/
│   ├── web/
│   │   ├── AGENTS.md
│   │   ├── src/
│   │   │   ├── app/
│   │   │   ├── components/
│   │   │   │   ├── ui/
│   │   │   │   ├── layout/
│   │   │   │   ├── documents/
│   │   │   │   ├── translation/
│   │   │   │   ├── pdf-viewer/
│   │   │   │   └── glossary/
│   │   │   ├── features/
│   │   │   ├── hooks/
│   │   │   ├── lib/
│   │   │   ├── services/
│   │   │   ├── stores/
│   │   │   ├── types/
│   │   │   └── schemas/
│   │   ├── public/
│   │   ├── tests/
│   │   ├── package.json
│   │   └── Dockerfile
│   └── api/
│       ├── AGENTS.md
│       ├── app/
│       │   ├── api/
│       │   │   └── v1/
│       │   │       ├── routes/
│       │   │       └── router.py
│       │   ├── core/
│       │   ├── db/
│       │   ├── models/
│       │   ├── schemas/
│       │   ├── repositories/
│       │   ├── services/
│       │   │   ├── documents/
│       │   │   ├── translation/
│       │   │   │   ├── providers/
│       │   │   │   ├── tokenizer.py
│       │   │   │   ├── segmenter.py
│       │   │   │   ├── engine.py
│       │   │   │   └── pipeline.py
│       │   │   ├── terminology/
│       │   │   ├── memory/
│       │   │   ├── quality/
│       │   │   ├── ocr/
│       │   │   └── export/
│       │   ├── workers/
│       │   ├── utils/
│       │   └── main.py
│       ├── migrations/
│       ├── tests/
│       │   ├── unit/
│       │   ├── integration/
│       │   └── fixtures/
│       ├── pyproject.toml
│       ├── uv.lock
│       └── Dockerfile
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE_SCHEMA.md
│   ├── API_SPEC.md
│   ├── TRANSLATION_ENGINE.md
│   ├── PDF_PROCESSING.md
│   ├── UI_UX_GUIDELINES.md
│   ├── TESTING_STRATEGY.md
│   ├── BENCHMARK.md
│   ├── PERFORMANCE.md
│   ├── SECURITY.md
│   ├── DEPLOYMENT.md
│   ├── DEVELOPMENT_WORKFLOW.md
│   ├── KNOWN_LIMITATIONS.md
│   ├── THIRD_PARTY_LICENSES.md
│   └── adr/
├── scripts/
│   ├── setup.ps1
│   ├── setup.sh
│   ├── dev.ps1
│   ├── dev.sh
│   ├── download_models.py
│   ├── convert_models.py
│   ├── verify_models.py
│   └── benchmark.py
├── resources/
│   ├── glossaries/
│   ├── fonts/
│   └── model-manifest.json
├── data/
│   ├── models/
│   ├── uploads/
│   ├── exports/
│   ├── cache/
│   └── database/
├── benchmarks/
│   ├── datasets/
│   ├── results/
│   └── README.md
├── docker-compose.yml
├── pnpm-workspace.yaml
├── pnpm-lock.yaml
└── package.json
```

Do not commit downloaded models, user documents, generated PDFs, private data, local databases, or temporary OCR files.

Do not create meaningless empty files simply to satisfy the directory structure. Create documentation with useful content and implementation files when their corresponding phase begins.

---

## 7. AI Agent Governance Files

This section is mandatory.

Before implementing application features, establish persistent repository instructions that future AI coding agents must follow.

### 7.1. Root AGENTS.md

Create `AGENTS.md` as the primary source of truth for all coding agents.

It must contain:

- Project purpose.
- Non-negotiable constraints.
- Approved technology stack.
- Repository structure.
- Architecture boundaries.
- Coding standards.
- Naming conventions.
- Security requirements.
- Testing requirements.
- Performance requirements.
- Documentation requirements.
- Git workflow.
- Task execution workflow.
- Definition of Done.
- Prohibited practices.
- Session handoff process.
- Required verification commands.

Every coding agent working on the repository must read and follow this file.

Keep it concise and actionable. Reference detailed documentation rather than duplicating entire architecture specifications.

### 7.2. Scoped AGENTS.md files

Create:

- `apps/web/AGENTS.md`
- `apps/api/AGENTS.md`

Frontend instructions must define:

- Component architecture.
- TypeScript conventions.
- Server and client component boundaries.
- State management rules.
- API integration.
- Accessibility.
- Responsive design.
- Styling standards.
- Frontend testing.

Backend instructions must define:

- Python conventions.
- FastAPI routing.
- Dependency injection.
- Repository and service responsibilities.
- Database transaction rules.
- Background job management.
- CPU and memory management.
- Error handling.
- Logging.
- Backend testing.

Scoped instructions must not contradict project-wide constraints.

### 7.3. Other coding agent configurations

Create the following compatibility files:

- `CLAUDE.md`
- `.cursor/rules/project.mdc`
- `.github/copilot-instructions.md`

Each file must direct the corresponding coding agent to read the root `AGENTS.md` and relevant scoped instructions.

Avoid maintaining multiple conflicting copies of project rules.

### 7.4. TASKS.md

Create a persistent task board.

Each task must have:

- Unique task ID.
- Title.
- Description.
- Priority.
- Dependencies.
- Acceptance criteria.
- Current status.

Allowed statuses:

- TODO
- IN_PROGRESS
- BLOCKED
- DONE

Use phase-based organization and Markdown checkboxes.

Do not mark a task DONE without implementation and verification evidence.

### 7.5. PROGRESS.md

Create a persistent development handoff document containing:

- Current development phase.
- Last completed task.
- Current active task.
- Implemented features.
- Remaining features.
- Current architecture decisions.
- Known bugs.
- Technical debt.
- Blockers.
- Latest test results.
- Relevant modified files.
- Recommended next task.

Update this file at the end of every meaningful development session.

### 7.6. Architecture Decision Records

Create ADR files under `docs/adr/`.

Initial ADRs should cover:

- ADR-001: Modular monolith architecture.
- ADR-002: CPU-only translation engine.
- ADR-003: SQLite database.
- ADR-004: Persistent job queue.
- ADR-005: PDF document processing strategy.
- ADR-006: Translation model selection.
- ADR-007: Offline deployment and dependency management.
- ADR-008: Dependency and model licensing.

Each ADR must include:

- Status.
- Context.
- Decision.
- Alternatives considered.
- Consequences.

### 7.7. Mandatory agent session workflow

Before every task:

1. Read root `AGENTS.md`.
2. Read applicable scoped `AGENTS.md` files.
3. Read `TASKS.md`.
4. Read `PROGRESS.md`.
5. Read relevant architecture documents.
6. Inspect existing code and Git status.
7. Identify the next actionable task.
8. Identify dependencies and acceptance criteria.
9. Present a concise implementation plan.
10. Execute the task.

After every task:

1. Run relevant tests.
2. Run linting and formatting checks.
3. Run type checks where applicable.
4. Review modified files.
5. Update documentation when behavior changes.
6. Update `TASKS.md`.
7. Update `PROGRESS.md`.
8. Update `CHANGELOG.md` when appropriate.
9. Report implementation results in Vietnamese.
10. Report remaining issues honestly.

Never fabricate successful command execution.

Never overwrite user modifications without explicit authorization.

---

## 8. Translation Engine Requirements

Implement a provider abstraction for translation.

The interface should support:

- Model availability checks.
- Model initialization.
- Single segment translation.
- Batch translation.
- Supported languages.
- Runtime configuration.
- Resource cleanup.
- Token-length validation.

Implement `CTranslate2Provider` as the initial production provider after verifying model compatibility.

Use:

- CPU device.
- INT8 compute type where supported.
- Configurable CPU thread count.
- Configurable batch size.
- Configurable beam size.
- Bounded input and output sequence lengths.

Load the translation model once per inference worker and reuse it.

Avoid loading a model for each request.

Use actual model tokenizer limits. Never silently truncate source text.

Batch segments of compatible lengths where practical.

Provide clear errors when model files are missing or incompatible.

Store model metadata in `resources/model-manifest.json`.

The manifest must include:

- Model identifier.
- Exact model revision.
- Supported language pairs.
- License.
- Runtime format.
- Quantization type.
- Tokenizer requirements.
- Expected file paths.
- Integrity verification information where available.

---

## 9. Smart Technical Glossary

Create a terminology management system.

Initial glossary categories:

- General.
- Machine Learning.
- Deep Learning.
- Software Engineering.
- Computer Science.
- Mathematics.
- Finance.
- Engineering.
- Medical.
- Legal.

Allow users to:

- Create a glossary.
- Edit a glossary.
- Delete a glossary.
- Import CSV or JSON.
- Export CSV or JSON.
- Select a document-specific glossary.
- Preserve English technical terms.
- Display Vietnamese terms with English terms in parentheses.
- Override default translations.

Implement longest-match-first terminology detection.

Support case-insensitive matching where appropriate.

Respect word boundaries.

Support multiple translations of the same source term based on domain.

Distinguish user-verified terminology from unverified terminology.

Domain detection must use lightweight algorithms such as TF-IDF or dictionary-based scoring.

Always allow manual domain selection.

Do not present heuristic domain scores as calibrated probabilities.

---

## 10. Translation Memory

Implement a persistent Translation Memory using SQLite and RapidFuzz.

Support:

- Exact matching.
- Fuzzy matching.
- Domain filtering.
- Source and target language filtering.
- Model revision tracking.
- Glossary version tracking.
- Verified and unverified translation status.
- User corrections.
- Import and export.
- Cache invalidation.

Only reuse exact translations automatically when relevant context and configuration match.

Use fuzzy matches as suggestions unless a validated reuse rule applies.

Never replace a new source sentence with an unrelated cached translation solely because the fuzzy similarity score is high.

Do not treat automatically generated translations as human-verified translations.

---

## 11. Text Processing and Protection

Implement robust preprocessing.

Handle:

- Unicode normalization.
- Broken line wrapping.
- Hyphenation caused by PDF line breaks.
- Paragraph reconstruction.
- Headers and footers.
- Sentence boundaries.
- Abbreviations.
- Numbered lists.
- Bulleted lists.
- Multi-column reading order.

Protect:

- Mathematical formulas.
- Code blocks.
- Inline code.
- URLs.
- Email addresses.
- Citation references.
- Numeric values.
- Measurement units.
- Chemical expressions.
- Identifiers.

Use structured protected spans or validated placeholders.

Implement placeholder integrity checks.

If a translation model alters or removes placeholders, detect the problem and apply a documented fallback strategy.

Never silently publish corrupted mathematical formulas or source code.

Preserve stable identifiers linking translated segments to their original document locations.

---

## 12. PDF Processing Requirements

Support at least two document processing strategies.

### Native text PDFs

Extract:

- Text blocks.
- Paragraphs.
- Page numbers.
- Bounding boxes.
- Reading order.
- Font metadata.
- Images.
- Tables where feasible.

### Scanned PDFs

Detect pages without sufficient usable text.

Use Tesseract OCR on CPU.

Support appropriate OCR language packs.

Perform OCR only when necessary.

Make image resolution and OCR processing configurable.

Persist OCR results to avoid repeating expensive operations.

Use page-level processing and release temporary images after use.

Flag low-confidence OCR results for manual review.

### Layout preservation

Provide two export strategies:

1. Reflowed document export.
2. Original-layout approximation.

Implement reflowed export first.

For original-layout approximation:

- Preserve images when feasible.
- Preserve page references.
- Use local Unicode fonts supporting Vietnamese.
- Detect text overflow.
- Detect overlapping blocks.
- Avoid unreadably small font sizes.
- Report layout failures.

If original layout reconstruction fails, provide a readable fallback rather than generating a corrupted PDF.

Support bilingual document export with clearly aligned source and translated segments.

---

## 13. Large Document Processing

Implement persistent background jobs.

Job states:

- QUEUED
- ANALYZING
- EXTRACTING
- OCR_PROCESSING
- TRANSLATING
- VALIDATING
- EXPORTING
- PAUSED
- COMPLETED
- FAILED
- CANCELLED

Support:

- Progress reporting.
- Pause.
- Resume.
- Cancel.
- Retry.
- Checkpoints.
- Partial result persistence.
- Failed segment recovery.
- Application restart recovery.

Do not load entire large PDF documents into memory unnecessarily.

Process documents in bounded batches.

Persist translation results incrementally.

Use a dedicated worker process for CPU-intensive work.

Do not execute long-running inference directly inside an HTTP request handler.

Implement transactional job claiming, worker leases or heartbeats, and recovery of interrupted jobs.

Make job execution idempotent where practical.

Start with a single inference worker to avoid memory duplication.

---

## 14. Quality Assurance Engine

Implement rule-based translation validation.

Validate:

- Missing segments.
- Empty translations.
- Untranslated text.
- Protected span integrity.
- Number preservation.
- Unit preservation.
- Citation preservation.
- Formula preservation.
- Code preservation.
- Glossary consistency.
- Unexpected repetitions.
- Translation length anomalies.
- OCR confidence warnings.
- Document layout overflow.

Classify issues as:

- INFO
- WARNING
- ERROR
- CRITICAL

Flag problematic translations for manual review.

Do not claim that passing rule-based validation proves semantic correctness.

Implement translation evaluation using reference translations and metrics such as:

- SacreBLEU.
- chrF.
- Terminology accuracy.
- Number preservation rate.
- Segment completeness.
- Human semantic fidelity assessment.

Maintain a benchmark dataset covering multiple document domains.

Compare translation quality, CPU usage, peak RAM usage, and processing throughput.

Do not invent benchmark scores.

---

## 15. Database Design

Design normalized SQLite schemas for at least:

- documents
- document_pages
- document_blocks
- translation_jobs
- translation_segments
- translation_memory
- glossaries
- glossary_terms
- quality_issues
- export_files
- model_registry
- application_settings

Include appropriate:

- Primary keys.
- Foreign keys.
- Unique constraints.
- Indexes.
- Timestamps.
- Status fields.
- Migration support.

Store large files on the filesystem rather than as database blobs.

Use safe relative storage identifiers and prevent path traversal.

Document the Entity Relationship Diagram in `docs/DATABASE_SCHEMA.md`.

---

## 16. REST API Requirements

Use versioned endpoints under `/api/v1`.

Implement endpoints incrementally.

### System

- GET /health
- GET /system/info
- GET /models
- GET /models/status

### Documents

- POST /documents/upload
- GET /documents
- GET /documents/{id}
- DELETE /documents/{id}
- GET /documents/{id}/pages
- GET /documents/{id}/preview

### Translation Jobs

- POST /jobs
- GET /jobs
- GET /jobs/{id}
- GET /jobs/{id}/events
- POST /jobs/{id}/pause
- POST /jobs/{id}/resume
- POST /jobs/{id}/cancel
- POST /jobs/{id}/retry

### Translation Segments

- GET /documents/{id}/segments
- PATCH /segments/{id}
- POST /segments/{id}/retranslate

### Glossaries

- GET /glossaries
- POST /glossaries
- GET /glossaries/{id}
- PATCH /glossaries/{id}
- DELETE /glossaries/{id}
- POST /glossaries/import

### Exports

- POST /documents/{id}/exports
- GET /exports/{id}
- GET /exports/{id}/download

### Settings

- GET /settings
- PATCH /settings

Use Pydantic request and response schemas.

Use consistent structured error responses.

Document request parameters, response schemas, error cases, and asynchronous job behavior.

Use pagination for potentially large result sets.

---

## 17. UI/UX Requirements

Build a polished, modern, professional productivity application.

Avoid generic AI-generated dashboard aesthetics.

Design the application to feel like a real document translation workspace.

### Visual direction

- Clean and minimal.
- Neutral backgrounds.
- Restrained blue or indigo accent color.
- Clear typography.
- Consistent spacing.
- Subtle borders and shadows.
- Light and dark themes.
- Accessible contrast.
- Responsive layouts.

Avoid excessive gradients, decorative animations, glassmorphism, oversized cards, and visual clutter.

Use local assets and fonts.

### Navigation

Create a collapsible sidebar containing:

- Dashboard.
- New Translation.
- My Documents.
- Translation Queue.
- Glossary.
- Translation Memory.
- Quality Reports.
- Settings.

### Dashboard

Display real application data:

- Total documents.
- Completed translations.
- Active jobs.
- Failed jobs.
- Translation Memory statistics.
- Recent documents.
- Model readiness.
- System resource information where available.

### New Translation

Provide:

- Drag-and-drop PDF upload.
- File validation.
- Source language selection.
- Target language selection.
- Domain selection.
- Glossary selection.
- Page range selection.
- OCR settings.
- Export mode selection.
- Translation mode selection.
- Model readiness status.
- Start translation action.

### Translation Workspace

Provide a professional split-pane document viewer.

Left panel:

- Original PDF.

Right panel:

- Translated document.

Support progressively:

- Synchronized page navigation.
- Synchronized scrolling.
- Zoom.
- Fullscreen.
- Page search.
- Source and translated segment alignment.
- Inline translation editing.
- Technical terminology highlighting.
- Quality issue indicators.
- Retranslate segment action.
- Export action.

### Translation Queue

Display:

- Document name.
- Job status.
- Current processing stage.
- Progress percentage.
- Completed and total segments.
- Elapsed processing time.
- Pause, resume, retry, and cancel controls.

Do not display fake progress or fabricated completion times.

### Settings

Provide settings for:

- Translation model.
- CPU thread count.
- Batch size.
- Beam size.
- OCR language.
- Default glossary.
- Font size.
- Export preferences.
- Storage management.
- Theme.
- Model setup and verification status.

Do not include API key fields or cloud translation settings.

### UI quality

Implement proper:

- Loading states.
- Empty states.
- Error states.
- Confirmation dialogs.
- Form validation.
- Toast notifications.
- Keyboard navigation.
- Accessible labels.
- Responsive mobile behavior.

Every visible interactive element must have a working behavior or be clearly marked as unavailable.

---

## 18. Security and Privacy

Treat uploaded documents as untrusted input.

Implement:

- PDF signature and format validation.
- Configurable upload size limits.
- Safe generated filenames.
- Path traversal prevention.
- Restricted storage access.
- Resource usage limits.
- OCR timeouts.
- Parser error handling.
- Safe subprocess invocation.
- Temporary file cleanup.
- Explicit document deletion.

Never execute embedded PDF scripts, attachments, macros, or shell commands extracted from documents.

Do not log complete document content.

Do not transmit document content externally.

Bind the application to localhost by default.

Configure CORS narrowly.

Protect local state-changing endpoints against unauthorized cross-origin requests.

If LAN or public deployment is introduced, require a separate security review and appropriate authentication and authorization.

Handle malformed, password-protected, corrupted, and unsupported PDF files gracefully.

---

## 19. Coding Standards

### General

- SOLID where practical.
- KISS.
- DRY without premature abstractions.
- YAGNI.
- Separation of concerns.
- Explicit interfaces.
- Clear naming.
- Small focused modules.

### TypeScript

- Enable strict mode.
- Avoid unnecessary `any`.
- Use typed API responses.
- Prefer reusable components.
- Keep business logic outside presentation components.
- Do not duplicate server state in global stores.

### Python

- Use type hints.
- Follow PEP 8.
- Use Ruff.
- Use dependency injection where appropriate.
- Separate routes, services, repositories, and schemas.
- Avoid blocking asynchronous request handlers.
- Catch specific exceptions.
- Use structured logging.

### Prohibited practices

- Hardcoded absolute file paths.
- Hardcoded secrets.
- Silent exception swallowing.
- Fake implementation.
- Fake progress values.
- Fake test results.
- Unnecessary dependencies.
- Unbounded parallel processing.
- Silent translation truncation.
- Silent data loss.

---

## 20. Testing Requirements

Implement unit, integration, and end-to-end tests.

Critical test scenarios:

- Valid PDF upload.
- Invalid file rejection.
- Text extraction.
- Scanned PDF detection.
- Sentence segmentation.
- Token-limit handling.
- Translation model initialization.
- CPU inference.
- Placeholder preservation.
- Glossary matching.
- Translation Memory lookup.
- Translation validation.
- Job pause and resume.
- Job cancellation.
- Worker restart recovery.
- PDF export.
- Vietnamese font rendering.
- Large document batch processing.
- Offline operation.
- Security validation.

Use deterministic fixtures for unit tests.

Mock translation providers where appropriate in routine tests.

Maintain a separate real-model integration test.

Do not require large model downloads in ordinary CI runs.

Generate small synthetic PDF fixtures rather than committing private or copyrighted documents.

Define performance targets as hypotheses until measured.

Report actual benchmark results separately.

---

## 21. Installation and Developer Experience

Provide an easy installation process for Windows and Linux.

Create:

- `scripts/setup.ps1`
- `scripts/setup.sh`
- `scripts/dev.ps1`
- `scripts/dev.sh`

Setup scripts must:

1. Verify system prerequisites.
2. Verify Python and Node.js compatibility.
3. Install dependencies.
4. Create required local directories.
5. Initialize the database.
6. Apply migrations.
7. Check Tesseract availability.
8. Explain missing system dependencies.
9. Provide an explicit model installation step.
10. Verify model readiness.

Do not automatically execute privileged operations.

Do not silently modify global system settings.

Provide commands to:

- Install dependencies.
- Download model files.
- Convert model weights.
- Verify model files.
- Start frontend.
- Start backend.
- Start background worker.
- Run tests.
- Run linting.
- Run database migrations.
- Run benchmarks.

Support native development without Docker.

Docker Compose should be optional.

Document initial online setup and subsequent offline operation separately.

---

## 22. Development Roadmap

Implement the project incrementally.

### Phase 0 — Project Foundation

- Inspect repository.
- Create agent governance files.
- Create technical documentation.
- Create task board.
- Establish architecture decisions.
- Set up frontend and backend.
- Configure development tools.
- Configure database migrations.
- Implement health endpoints.
- Verify application startup.

### Phase 1 — Translation Proof of Concept

- Verify model availability and licensing.
- Prepare tokenizer.
- Convert model to CTranslate2 INT8.
- Implement CPU translation provider.
- Implement basic sentence segmentation.
- Translate sample English sentences to Vietnamese.
- Measure actual CPU and RAM consumption.
- Establish an initial translation benchmark.

### Phase 2 — PDF Translation MVP

- PDF upload.
- Text extraction.
- Persistent translation jobs.
- Segment translation.
- Progress streaming.
- Translation persistence.
- Basic reflowed PDF export.
- Original document preview.
- Translated document preview.
- Basic dashboard.

### Phase 3 — Technical Translation

- Domain detection.
- Technical glossary.
- Translation Memory.
- Protected spans.
- Terminology normalization.
- Rule-based quality assurance.
- Manual translation correction.

### Phase 4 — Advanced Document Processing

- OCR.
- Multi-column documents.
- Table processing.
- Formula preservation improvements.
- Image preservation.
- Original-layout approximation.
- Bilingual exports.

### Phase 5 — Reliability and Performance

- Large document stress tests.
- Worker recovery.
- Pause and resume improvements.
- Cache optimization.
- CPU thread tuning.
- Memory optimization.
- Security hardening.

### Phase 6 — Product Polish

- Advanced document workspace.
- Quality reports.
- Accessibility improvements.
- Responsive design.
- Dark mode improvements.
- Installation improvements.
- Final documentation.
- Deployment packaging.

Do not skip foundational phases merely to build visually impressive screens.

Each phase must have measurable acceptance criteria.

---

## 23. Definition of Done

A task is considered complete only when:

- Its acceptance criteria are satisfied.
- The implementation is integrated into the application.
- Relevant tests pass.
- Linting passes.
- Type checking passes where applicable.
- Error handling is implemented.
- Security implications are considered.
- Documentation is updated.
- TASKS.md is updated.
- PROGRESS.md is updated.
- No known critical regression is introduced.
- Remaining limitations are documented.

If verification cannot be completed, report the task as incomplete or blocked.

---

## 24. Execution Protocol

Start working on the current repository now.

First:

1. Inspect the current workspace and existing files.
2. Identify whether the repository is empty or already contains code.
3. Check available development tools.
4. Create the project governance and architecture files.
5. Create the detailed phased task board.
6. Identify and document compatibility or licensing risks.
7. Implement Phase 0.
8. Run available verification commands.
9. Update the project progress document.

When Phase 0 is complete and verified, proceed to Phase 1 if the execution environment and permissions allow.

Work in small, coherent implementation batches.

Do not attempt to generate the entire production application in one enormous unverified change.

When an important dependency is unavailable, implement independent tasks that are not blocked and document the blocker.

Do not ask routine implementation questions when a reasonable, reversible decision can be made.

Request approval before destructive actions, privileged installation, substantial unexpected downloads, paid services, or decisions that materially violate the approved project constraints.

At the end of each execution batch, report in Vietnamese:

- Current phase.
- Completed tasks.
- Created files.
- Modified files.
- Important architecture decisions.
- Commands executed.
- Test and verification results.
- Known limitations.
- Blockers.
- Recommended next task.

Always prioritize a working and verified implementation over an impressive but incomplete codebase.

Begin with repository inspection and Phase 0 implementation.