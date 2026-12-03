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
    command.upgrade(config, "head")
    command.upgrade(config, "head")

    assert paths.database.is_file()
    for directory in (paths.sources, paths.exports, paths.temporary):
        assert directory.is_dir()
    engine = create_sqlite_engine(paths.database)
    try:
        with engine.connect() as first, engine.connect() as second:
            revision = first.exec_driver_sql("SELECT version_num FROM alembic_version")
            assert revision.scalar_one() == "0002_pdf_mvp"
            assert (
                first.exec_driver_sql("SELECT COUNT(*) FROM documents").scalar_one()
                == 0
            )
            for db in (first, second):
                assert db.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "wal"
                assert db.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
                assert db.exec_driver_sql("PRAGMA busy_timeout").scalar_one() == 5000
    finally:
        engine.dispose()
