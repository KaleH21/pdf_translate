import pytest
from alembic import command
from alembic.config import Config

from docutranslate.database import create_sqlite_engine
from docutranslate.settings import Settings
from docutranslate.storage import StoragePaths


@pytest.fixture
def environment(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCUTRANSLATE_DATA_DIR", str(tmp_path))
    command.upgrade(Config("alembic.ini"), "head")
    settings = Settings(paths=StoragePaths(tmp_path), batch_size=1, ocr_enabled=False)
    engine = create_sqlite_engine(settings.paths.database)
    yield settings, engine
    engine.dispose()
