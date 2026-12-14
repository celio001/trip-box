"""Throwaway database for integration tests."""

import unittest
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.infrastructure.conn_postgres import SessionLocal, engine
from app.models import Base
from test.integration import NAME, SERVER_URL


def _admin(statement: str) -> None:
    admin = create_engine(SERVER_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(statement))
    admin.dispose()


def _drop() -> None:
    engine.dispose()
    _admin(f'DROP DATABASE IF EXISTS "{NAME}" WITH (FORCE)')


def create_database() -> None:
    if engine.url.database != NAME:
        raise RuntimeError(f"refusing to run against database {engine.url.database}")
    _admin(f'CREATE DATABASE "{NAME}"')
    unittest.addModuleCleanup(_drop)
    command.upgrade(Config(Path(__file__).parents[2] / "alembic.ini"), "head")


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
        with SessionLocal.begin() as db:
            db.execute(text(f"TRUNCATE {tables}"))
