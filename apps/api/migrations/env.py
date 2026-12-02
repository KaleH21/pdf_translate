from alembic import context

from docutranslate.database import create_sqlite_engine
from docutranslate.storage import StoragePaths


def run_migrations() -> None:
    if context.is_offline_mode():
        context.configure(dialect_name="sqlite")
        with context.begin_transaction():
            context.run_migrations()
        return

    paths = StoragePaths.from_environment()
    paths.initialize()
    engine = create_sqlite_engine(paths.database)
    try:
        with engine.begin() as connection:
            context.configure(connection=connection)
            context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
