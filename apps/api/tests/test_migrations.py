from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from docutranslate.database import create_sqlite_engine
from docutranslate.storage import StoragePaths


def test_baseline_migrates_fresh_storage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "local storage % test"
    monkeypatch.setenv("DOCUTRANSLATE_DATA_DIR", str(root))
    paths = StoragePaths.from_environment()
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")

    command.upgrade(config, "0001_baseline")
    command.upgrade(config, "0002_pdf_mvp")
    legacy_engine = create_sqlite_engine(paths.database)
    try:
        with legacy_engine.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO documents "
                "(id, display_name, page_count, size_bytes, created_at) "
                "VALUES ('legacy', 'notes.pdf', 1, 200, '2026-12-01T00:00:00+00:00')"
            )
            connection.exec_driver_sql(
                "INSERT INTO translation_jobs "
                "(id, document_id, status, created_at, updated_at, "
                "model_id, model_revision) "
                "VALUES ('job', 'legacy', 'COMPLETED', 'date', 'date', "
                "'test', 'revision')"
            )
            connection.exec_driver_sql(
                "INSERT INTO export_files "
                "(id, job_id, status, created_at, updated_at, artifact_key) "
                "VALUES ('prior', 'job', 'COMPLETED', 'date', 'date', 'prior.pdf')"
            )
    finally:
        legacy_engine.dispose()
    command.upgrade(config, "head")
    command.upgrade(config, "head")

    assert paths.database.is_file()
    for directory in (paths.sources, paths.exports, paths.temporary):
        assert directory.is_dir()
    engine = create_sqlite_engine(paths.database)
    try:
        with engine.connect() as first, engine.connect() as second:
            revision = first.exec_driver_sql("SELECT version_num FROM alembic_version")
            assert revision.scalar_one() == "0004_advanced_pdf"
            assert (
                first.exec_driver_sql("SELECT display_name FROM documents").scalar_one()
                == "notes.pdf"
            )
            assert tuple(
                first.exec_driver_sql(
                    "SELECT id, format, artifact_key FROM export_files"
                ).one()
            ) == ("prior", "reflow", "prior.pdf")
            for db in (first, second):
                assert db.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "wal"
                assert db.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
                assert db.exec_driver_sql("PRAGMA busy_timeout").scalar_one() == 5000
    finally:
        engine.dispose()
