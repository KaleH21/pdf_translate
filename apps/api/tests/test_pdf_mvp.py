import sys
import time
from dataclasses import replace

import pdfplumber
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from docutranslate.contracts import ModelStatus, Problem
from docutranslate.database import create_sqlite_engine
from docutranslate.main import create_app
from docutranslate.pdf_input import _inspect
from docutranslate.repository import write
from docutranslate.schema import jobs
from docutranslate.settings import Settings
from docutranslate.storage import StoragePaths
from docutranslate.translation.pipeline import translate_document
from docutranslate.translation.protection import protect, restore
from docutranslate.worker import process_one
from docutranslate.worker_store import ClaimExpired, acquire, checkpoint
from tests.pdf_fixtures import VIETNAMESE, FixtureProvider, blank_pdf, native_pdf


def test_protected_quantities_citations_and_literal_marker_text():
    source = "Sample XQ1 uses 001.50 µA, [2–4], `read( 0 )`, and $a+b$."
    protected, literals = protect(source)
    assert list(literals.values()) == [
        "XQ1",
        "001.50 µA",
        "[2–4]",
        "`read( 0 )`",
        "$a+b$",
    ]
    assert restore(protected, literals) == source
    assert restore(protected.replace("XQ2", "XQ3"), literals) is None


def test_parser_child_is_terminated_at_deadline():
    start_time = time.monotonic()
    with pytest.raises(Problem, match="PROCESSING_LIMIT_EXCEEDED"):
        _inspect([sys.executable, "-c", "import time; time.sleep(30)"], 1)
    assert time.monotonic() - start_time < 6


@pytest.fixture
def environment(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCUTRANSLATE_DATA_DIR", str(tmp_path))
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(paths=StoragePaths(tmp_path), batch_size=1)
    engine = create_sqlite_engine(settings.paths.database)
    yield settings, engine
    engine.dispose()


def browser(settings, state="READY"):
    return TestClient(
        create_app(settings, lambda: ModelStatus(status=state)),
        base_url="http://127.0.0.1",
    )


def upload(client, body, filename="journal.pdf"):
    return client.post("/api/v1/documents/upload", files={"file": (filename, body)})


def start(client, document_id):
    return client.post("/api/v1/jobs", json={"document_id": document_id})


def test_upload_storage_and_readiness(environment):
    settings, _ = environment
    fixture = native_pdf()
    client = browser(settings, "MISSING")
    accepted = upload(client, fixture, "../../private/journal.pdf")
    assert accepted.status_code == 201, accepted.text
    doc = accepted.json()
    assert doc["display_name"] == "journal.pdf"
    assert doc["page_count"] == 2
    assert client.get("/api/v1/documents").json()["items"] == [doc]
    assert list(settings.paths.sources.iterdir()) == [
        settings.paths.sources / f"{doc['id']}.pdf"
    ]
    preview = client.get(f"/api/v1/documents/{doc['id']}/preview")
    assert preview.content == fixture
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.headers["content-disposition"].startswith("attachment")
    assert client.get("/api/v1/models/status").json()["status"] == "MISSING"
    rejected = start(client, doc["id"])
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "MODEL_NOT_READY"
    assert start(browser(settings, "INCOMPATIBLE"), doc["id"]).status_code == 409
    assert client.get(f"/api/v1/documents/{doc['id']}").json()["job_id"] is None
    initial = start(browser(settings), doc["id"])
    repeated = start(client, doc["id"])
    assert initial.status_code == 202
    assert repeated.status_code == 200
    assert initial.json() == repeated.json()


def test_upload_rejections_and_cross_origin(environment):
    settings, _ = environment
    client = browser(replace(settings, upload_bytes=4000))
    for content, status, code in (
        (b"example", 415, "UNSUPPORTED_MEDIA_TYPE"),
        (b"%PDF-1.7\n%%EOF", 400, "INVALID_PDF"),
        (native_pdf(password="secret"), 422, "PDF_ENCRYPTED"),
        (b"x" * 4001, 413, "UPLOAD_TOO_LARGE"),
    ):
        response = upload(client, content)
        assert response.status_code == status, response.text
        assert response.json()["error"]["code"] == code

    limited = upload(browser(replace(settings, max_pages=1)), native_pdf())
    assert limited.json()["error"]["code"] == "PROCESSING_LIMIT_EXCEEDED"
    forbidden = client.post(
        "/api/v1/documents/upload",
        headers={"Origin": "http://example.invalid"},
        files={"file": ("source.pdf", native_pdf())},
    )
    assert forbidden.status_code == 403
    assert client.get("/api/v1/documents").json()["items"] == []
    assert not list(settings.paths.sources.iterdir())
    assert not list(settings.paths.temporary.iterdir())


def test_translation_export_retry_and_delete(environment, monkeypatch, caplog):
    settings, engine = environment
    client = browser(settings)
    doc_id = upload(client, native_pdf(technical=True, extra_page="blank")).json()["id"]
    job_id = start(client, doc_id).json()["id"]
    doc_path = f"/api/v1/documents/{doc_id}"
    assert client.delete(doc_path).json()["error"]["code"] == "DOCUMENT_BUSY"
    assert process_one(engine, settings, FixtureProvider)

    job_path = f"/api/v1/jobs/{job_id}"
    job = client.get(job_path).json()
    assert job["status"] == "COMPLETED", job
    assert job["processed_pages"] == 3
    assert job["resolved_segments"] == job["total_segments"] == 5
    events = client.get(f"{job_path}/events")
    assert f"id: {job['revision']}\nevent: job.snapshot\n" in events.text
    assert '"status":"COMPLETED"' in events.text
    assert client.get(f"{doc_path}/pages/3").json()["status"] == "BLANK"
    query = f"{doc_path}/segments?page_number=1"
    page = client.get(query).json()["items"]
    translated = [segment["translated_text"] for segment in page]
    assert any("3.50 V [12]" in text for text in translated)
    assert any("`read()`" in text for text in translated)
    assert "E = m * c^2" in translated
    assert "if ready:\n    read()" in translated

    initial = client.post(f"{doc_path}/exports")
    assert initial.status_code == 202
    export_id = initial.json()["id"]
    export_path = f"/api/v1/exports/{export_id}"
    assert client.post(f"{doc_path}/exports").json() == initial.json()
    assert client.get(f"{export_path}/download").status_code == 409
    assert client.delete(doc_path).status_code == 409

    def bad_export(path, _):
        path.write_bytes(b"partial")
        raise OSError("Fixture failure")

    with monkeypatch.context() as patch:
        patch.setattr("docutranslate.worker.make_pdf", bad_export)
        assert process_one(engine, settings, FixtureProvider)

    assert client.get(export_path).json()["status"] == "FAILED"
    assert client.get(job_path).json()["status"] == "COMPLETED"
    assert not list(settings.paths.temporary.iterdir())
    retry = client.post(f"{doc_path}/exports")
    assert retry.status_code == 202 and retry.json()["id"] == export_id
    assert process_one(engine, settings, FixtureProvider)
    assert client.get(doc_path).json()["export_id"] == export_id
    pdf = client.get(f"{export_path}/download")
    assert pdf.status_code == 200

    import io

    with pdfplumber.open(io.BytesIO(pdf.content)) as exported:
        text = "\n".join(page.extract_text() for page in exported.pages)
    assert VIETNAMESE in text and "Trang gốc 3" in text and "Trang trắng" in text
    assert "3.50 V [12]" in text and "E = m * c^2" in text
    assert "The supply voltage" not in caplog.text and VIETNAMESE not in caplog.text

    source = settings.paths.sources / f"{doc_id}.pdf"
    with monkeypatch.context() as patch:
        original = type(source).unlink

        def deny(path, *args, **kwargs):
            if path == source:
                raise PermissionError
            return original(path, *args, **kwargs)

        patch.setattr(type(source), "unlink", deny)
        assert client.delete(doc_path).status_code == 503
        assert client.get(f"{doc_path}/preview").status_code == 404
        assert client.get(job_path).status_code == 404
        assert client.get(export_path).status_code == 404

    assert client.delete(doc_path).status_code == 204
    assert client.delete(doc_path).status_code == 204
    assert not list(settings.paths.sources.iterdir())
    assert not list(settings.paths.exports.iterdir())


@pytest.mark.parametrize(
    ("body", "provider", "code", "page_number"),
    [
        (native_pdf(extra_page="image"), FixtureProvider(), "UNSUPPORTED_PAGE", 3),
        (blank_pdf(), FixtureProvider(), "NO_TRANSLATABLE_TEXT", None),
        (
            native_pdf(technical=True),
            FixtureProvider(drop=True),
            "PROTECTED_CONTENT_MISMATCH",
            1,
        ),
    ],
)
def test_unexportable_failures(environment, body, provider, code, page_number):
    settings, engine = environment
    client = browser(settings)
    doc_id = upload(client, body).json()["id"]
    job_id = start(client, doc_id).json()["id"]
    assert process_one(engine, settings, lambda: provider)
    checked = client.get(f"/api/v1/jobs/{job_id}").json()
    assert checked["status"] == "FAILED"
    assert checked["failure"]["code"] == code
    assert checked["failure"]["page_number"] == page_number
    doc_path = f"/api/v1/documents/{doc_id}"
    assert client.post(f"{doc_path}/exports").status_code == 409
    if code == "PROTECTED_CONTENT_MISMATCH":
        items = client.get(f"{doc_path}/segments?page_number=1").json()["items"]
        failed = next(item for item in items if item["status"] == "FAILED")
        assert failed["translated_text"] == failed["source_text"]
        assert failed["failure"]["segment_id"] == failed["id"]


def test_recovery_reuses_checkpoints_and_rejects_stale_writes(environment):
    settings, engine = environment
    client = browser(settings)
    doc_id = upload(client, native_pdf()).json()["id"]
    job_id = start(client, doc_id).json()["id"]
    stale = acquire(engine, jobs)

    class WorkerExit(BaseException):
        pass

    class Interrupted(FixtureProvider):
        calls = 0

        def translate_batch(self, values):
            self.calls += 1
            if self.calls == 2:
                raise WorkerExit
            return super().translate_batch(values)

    with pytest.raises(WorkerExit):
        translate_document(engine, settings, stale, Interrupted())
    route = f"/api/v1/documents/{doc_id}/segments?page_number=1"
    old = client.get(route).json()["items"]
    job_route = f"/api/v1/jobs/{job_id}"
    interrupted = client.get(job_route).json()
    assert (
        interrupted["status"] == "TRANSLATING" and interrupted["resolved_segments"] == 1
    )
    with write(engine) as connection:
        connection.execute(update(jobs).values(lease_until=time.time() - 1))
    assert process_one(engine, settings, FixtureProvider)
    assert client.get(route).json()["items"] == old
    completed = client.get(job_route).json()
    assert (
        completed["status"] == "COMPLETED"
        and completed["revision"] > interrupted["revision"]
    )
    with pytest.raises(ClaimExpired):
        checkpoint(engine, stale, status="FAILED")
    with engine.connect() as connection:
        assert connection.scalar(select(jobs.c.status)) == "COMPLETED"
