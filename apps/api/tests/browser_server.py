"""Run a migrated, isolated API and worker for Playwright."""

import os
import socket
import subprocess
import sys
import time
from tempfile import TemporaryDirectory

import uvicorn
from alembic import command
from alembic.config import Config

from docutranslate.contracts import ModelStatus
from docutranslate.database import create_sqlite_engine
from docutranslate.main import create_app
from docutranslate.settings import Settings
from docutranslate.storage import REPO_ROOT
from docutranslate.translation.local_model import load_model
from docutranslate.worker import process_one
from tests.pdf_fixtures import FixtureProvider

REAL_MODEL = os.getenv("DOCUTRANSLATE_E2E_REAL_MODEL") == "1"


def restrict_network() -> None:
    original = socket.socket.connect
    original_ex = socket.socket.connect_ex
    original_lookup = socket.getaddrinfo

    def validate(address):
        if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1"):
            raise OSError(
                "Non-loopback connections are disabled in the browser fixture"
            )

    def connect(sock, address):
        validate(address)
        return original(sock, address)

    def connect_ex(sock, address):
        validate(address)
        return original_ex(sock, address)

    def lookup(host, *args, **kwargs):
        if host not in (None, "localhost", "127.0.0.1", "::1"):
            raise OSError("Only loopback names may be resolved in the browser fixture")
        return original_lookup(host, *args, **kwargs)

    socket.socket.connect = connect
    socket.socket.connect_ex = connect_ex
    socket.getaddrinfo = lookup


class SlowFixtureProvider(FixtureProvider):
    def translate_batch(self, segments):
        time.sleep(0.24)
        if any("Fixture mismatch" in text for text in segments):
            return FixtureProvider(drop=True).translate_batch(segments)
        return super().translate_batch(segments)


def fixture_worker() -> None:
    settings = Settings.from_environment()
    engine = create_sqlite_engine(settings.paths.database)
    provider = load_model(settings) if REAL_MODEL else SlowFixtureProvider()
    while True:
        if not process_one(engine, settings, lambda: provider):
            time.sleep(0.1)


def serve() -> None:
    data = REPO_ROOT / "data"
    data.mkdir(exist_ok=True)
    with TemporaryDirectory(
        prefix="playwright-", dir=data, ignore_cleanup_errors=True
    ) as temp:
        os.environ.update(
            DOCUTRANSLATE_DATA_DIR=temp,
            DOCUTRANSLATE_MODEL_DIR=str(data / "models" / "opus-mt-en-vi"),
            DOCUTRANSLATE_WEB_ORIGINS="http://127.0.0.1:3100",
            DOCUTRANSLATE_BATCH_SIZE="1",
        )
        command.upgrade(Config("alembic.ini"), "head")
        settings = Settings.from_environment()
        worker = subprocess.Popen(
            [sys.executable, "-m", "tests.browser_server", "worker"]
        )
        try:
            readiness = None if REAL_MODEL else lambda: ModelStatus(status="READY")
            uvicorn.run(
                create_app(settings, readiness),
                host="127.0.0.1",
                port=8100,
                access_log=False,
            )
        finally:
            worker.terminate()
            worker.wait(timeout=10)


if __name__ == "__main__":
    restrict_network()
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        fixture_worker()
    else:
        serve()
