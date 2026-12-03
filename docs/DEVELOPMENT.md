# Local development

DocuTranslate runs as a Next.js web process, a FastAPI process, and a local worker. Start all three on loopback. The browser uses the web origin for API calls, progress events, and PDF viewer assets.

The web commands disable Next.js telemetry. Next.js development also disables automatic advisory requests and generation of agent instructions.

## Setup

Install Node.js 24, pnpm 10.15.0, Python 3.12, and uv. Node.js 22.12 or newer within the 22.x line also satisfies the dependency requirements. Put the tools on `PATH`. The project uses [pnpm](https://pnpm.io/installation) and [uv](https://docs.astral.sh/uv/getting-started/installation/) lockfiles for dependency setup.

From the repository root, run `python scripts/setup.py` on Windows PowerShell or `python3 scripts/setup.py` on Linux. Setup installs locked dependencies and runs `alembic upgrade head`. This step may access package registries. Run it again when dependencies or migrations change.

## Windows PowerShell

From the repository root, run the API in one terminal.

```powershell
Set-Location apps/api
uv run --locked --no-sync python -m uvicorn docutranslate.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

From the repository root, run the web app in another terminal.

```powershell
Set-Location apps/web
pnpm.cmd dev
```

Start the worker in a third terminal from the repository root.

```powershell
Set-Location apps/api
uv run --locked --no-sync python -m docutranslate.worker
```

## Linux

From the repository root, run the API in one terminal.

```sh
cd apps/api
uv run --locked --no-sync python -m uvicorn docutranslate.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

From the repository root, run the web app in another terminal.

```sh
cd apps/web
pnpm dev
```

Start the worker from `apps/api` with `uv run --locked --no-sync python -m docutranslate.worker`. Open `http://127.0.0.1:3000` and upload an unencrypted PDF with selectable text. A direct GET to `http://127.0.0.1:8000/api/v1/health` checks API liveness. The document workspace shows model readiness before translation.

## Configuration and storage

| Setting | Default | Purpose |
| --- | --- | --- |
| `DOCUTRANSLATE_API_URL` | `http://127.0.0.1:8000` | Loopback HTTP API base URL read by the Next.js server. Set it in the web process environment when using another local port. |
| `DOCUTRANSLATE_DATA_DIR` | `data/` under the repository root | Directory read by migrations. Relative values resolve from the repository root. For a custom location, use a private directory on a local disk outside Git. |
| `DOCUTRANSLATE_MODEL_DIR` | `models/opus-mt-en-vi/` beneath the data directory | Optional runtime path to an explicitly prepared model. Point the API and worker at the same model. |
| `DOCUTRANSLATE_WEB_ORIGINS` | `http://127.0.0.1:3000,http://localhost:3000` | Comma-separated browser origins accepted by the API. Set it when running Next.js on a different port. |
| `DOCUTRANSLATE_UPLOAD_MIB` | 32 | Per-file upload limit in MiB. Maximum 128. Up to two uploads run at once. |
| `DOCUTRANSLATE_MAX_PAGES` | 300 | Maximum source pages per document. Maximum 1,000. |
| `DOCUTRANSLATE_PARSE_SECONDS` | 15 | Deadline for initial validation or a single page parser subprocess. Maximum 60. |
| `DOCUTRANSLATE_MAX_PAGE_CHARS` | 40,000 | Maximum extracted characters per page. Maximum 100,000. |
| `DOCUTRANSLATE_BATCH_SIZE` | 8 | Translation segments per checkpoint. Maximum 16. Each segment uses a 256-token input budget. |
| `DOCUTRANSLATE_CPU_THREADS` | 2 | Worker CPU inference threads. Maximum 8. |

Setup applies migration `0004_advanced_pdf` and initializes the SQLite database and the managed source, export, and temporary directories. The worker uses an OS lock to prevent concurrent workers in the same data directory. An interrupted translation can be reclaimed after its three-minute lease expires. Publication uses temporary files and same-volume renames. Worker startup removes unpublished files older than an hour. See [technical translation](TECHNICAL_TRANSLATION.md) for glossary management and [advanced PDF processing](ADVANCED_PDF.md) for OCR setup and PDF export formats.

The parser child is terminated at its deadline or when sampled process memory exceeds 384 MiB. On Linux it also has a 512 MiB address-space limit. Each export is bounded to 1,500 PDF pages and 64 MiB. PDFs that contain scans, complex layouts, or unavailable glyphs may require manual review. See [the input and output scope](MVP_REQUIREMENTS.md#supported-documents-and-output).

## Verification

From `apps/api`, run `uv run --locked --no-sync ruff check .` and `uv run --locked --no-sync pytest`. Pytest creates temporary storage for migration checks.

From `apps/web`, run `pnpm lint`, `pnpm typecheck`, `pnpm test`, and `pnpm build`. Use `pnpm.cmd` on Windows if PowerShell blocks the pnpm script shim. After the build and API dependency setup, run `pnpm test:e2e`. The suite starts the production web app, an isolated migrated API, and a separate worker with a deterministic provider double on loopback ports 3100 and 8100.

Playwright needs a browser installed in advance. Run `pnpm exec playwright install --only-shell chromium` on Windows or `pnpm exec playwright install --with-deps --only-shell chromium` on Linux. Browser setup is an explicit download. To use an existing Chromium-based browser, set `PLAYWRIGHT_CHROMIUM_CHANNEL` to `chrome` or `msedge` before running the suite. [Foundation checks](../.github/workflows/checks.yml) target Windows and Linux without translation models.

## Prepare and verify the local translation model

Run these commands from the repository root after dependency setup. This explicit step downloads the pinned Helsinki-NLP checkpoint, verifies its SHA-256 hashes, and converts it to CTranslate2 INT8. It needs roughly 300 MB for the source checkpoint plus space for its converted form and the separate CPU conversion environment.

```sh
uv sync --project scripts/model_setup --locked
uv run --project scripts/model_setup --locked --no-sync python scripts/model_setup/prepare.py
```

The default output is `data/models/opus-mt-en-vi/`. Set `DOCUTRANSLATE_DATA_DIR` before setup to use another local storage root. A failed download or conversion leaves the runtime directory unpublished. An existing runtime directory must be moved aside before it can be prepared again.

From `apps/api`, run the model benchmark after disconnecting external networking.

```sh
uv run --offline --locked --no-sync python -m docutranslate.translation.benchmark
```

Use `--report` to save the metrics and synthetic results beneath the configured local data directory. The [manifest](../resources/model-manifest.json) records the exact revision, required runtime files, and tokenizer configuration. See the [evaluation](MODEL_EVALUATION.md) for what the raw-model tests cover.

For the separate real-model browser check on Windows, prepare the default assets above and build the web application. Disconnect external networking and run the following from `apps/web`.

```powershell
$env:DOCUTRANSLATE_E2E_REAL_MODEL = '1'
pnpm.cmd test:e2e
Remove-Item Env:DOCUTRANSLATE_E2E_REAL_MODEL
```
