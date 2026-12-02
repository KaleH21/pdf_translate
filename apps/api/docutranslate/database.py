from pathlib import Path
from sqlite3 import Connection

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.pool import ConnectionPoolEntry


def create_sqlite_engine(database_path: Path) -> Engine:
    engine = create_engine(
        URL.create("sqlite+pysqlite", database=str(database_path)),
        connect_args={"autocommit": False, "timeout": 5},
    )

    @event.listens_for(engine, "connect")
    def configure_connection(connection: Connection, _: ConnectionPoolEntry) -> None:
        # SQLite applies these settings outside a transaction.
        connection.autocommit = True
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            if cursor.fetchone() != ("wal",):
                raise RuntimeError("Unable to enable WAL for the local SQLite database")
        finally:
            cursor.close()
            connection.autocommit = False

    return engine
