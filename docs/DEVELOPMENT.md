# Local development

Phase 0 provides a Next.js startup page, FastAPI liveness endpoint, and a local SQLite migration baseline. Start both development processes on loopback. The web server checks API liveness from its server component. The browser talks to the web origin for this startup flow.

The web commands disable Next.js telemetry. Next.js development also disables automatic advisory requests and generation of agent instructions.

## Setup

Install Node.js 24, pnpm 10.15.0, Python 3.12, and uv. Node.js 22.12 or newer within the 22.x line also satisfies the dependency requirements. Put the tools on `PATH`. The project uses [pnpm](https://pnpm.io/installation) and [uv](https://docs.astral.sh/uv/getting-started/installation/) lockfiles for dependency setup.

From the repository root, run `python scripts/setup.py` on Windows PowerShell or `python3 scripts/setup.py` on Linux. Setup installs locked dependencies and runs `alembic upgrade head`. This step may access package registries. Run it again when dependencies or migrations change.

## Windows PowerShell

From the repository root, run the API in one terminal.

```powershell
Set-Location apps/api
uv run --locked --no-sync uvicorn docutranslate.main:app --host 127.0.0.1 --port 8000
```

From the repository root, run the web app in another terminal.

```powershell
Set-Location apps/web
pnpm.cmd dev
```

## Linux

From the repository root, run the API in one terminal.

```sh
cd apps/api
uv run --locked --no-sync uvicorn docutranslate.main:app --host 127.0.0.1 --port 8000
```

From the repository root, run the web app in another terminal.

```sh
cd apps/web
pnpm dev
```

Open `http://127.0.0.1:3000` and look for **API cục bộ đang hoạt động.** A direct GET to `http://127.0.0.1:8000/api/v1/health` responds with `{"status":"ok"}`. See [the handoff](../PROGRESS.md#phase-0--project-foundation) for verified platforms and results.

## Configuration and storage

| Setting | Default | Purpose |
| --- | --- | --- |
| `DOCUTRANSLATE_API_URL` | `http://127.0.0.1:8000` | Loopback HTTP API base URL read by the Next.js server. Set it in the web process environment when using another local port. |
| `DOCUTRANSLATE_DATA_DIR` | `data/` under the repository root | Directory read by migrations. Relative values resolve from the repository root. For a custom location, use a private directory on a local disk outside Git. |

The baseline creates `docutranslate.sqlite3` and the `sources/`, `exports/`, and `tmp/` directories. SQLite enables WAL, per-connection foreign keys, and a five-second busy timeout. After setup, startup and migrations with installed dependencies can run offline. See [the migration scope](DATABASE_SCHEMA.md#migration-scope) for table ownership by phase.

## Verification

From `apps/api`, run `uv run --locked --no-sync ruff check .` and `uv run --locked --no-sync pytest`. Pytest creates temporary storage for migration checks.

From `apps/web`, run `pnpm lint`, `pnpm typecheck`, `pnpm test`, and `pnpm build`. Use `pnpm.cmd` on Windows if PowerShell blocks the pnpm script shim. After the build and API dependency setup, run `pnpm test:e2e`. The suite starts the production web app and API on loopback ports 3100 and 8100.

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
