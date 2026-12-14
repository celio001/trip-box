"""Throwaway database for integration tests. Import it before anything that reads settings."""

import os
import unittest
from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text

SERVER_URL = make_url(
    os.environ.get(
        "TEST_DATABASE_SERVER_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/postgres",
    )
)
NAME = f"flight_service_test_{uuid4().hex[:12]}"

# environment variables take precedence over .env, so the dev database is never touched
os.environ["DATABASE_URL"] = SERVER_URL.set(database=NAME).render_as_string(hide_password=False)
os.environ.setdefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
os.environ["DEBUG"] = "false"

from app.infrastructure.conn_postgres import SessionLocal, engine  # noqa: E402
from app.models import Base  # noqa: E402


def _admin(statement: str) -> None:
    admin = create_engine(SERVER_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(statement))
    admin.dispose()


def _drop() -> None:
    engine.dispose()
    _admin(f'DROP DATABASE IF EXISTS "{NAME}" WITH (FORCE)')


def create_database() -> None:
    _admin(f'CREATE DATABASE "{NAME}"')
    unittest.addModuleCleanup(_drop)
    command.upgrade(Config(Path(__file__).parents[2] / "alembic.ini"), "head")


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
        with SessionLocal.begin() as db:
            db.execute(text(f"TRUNCATE {tables}"))
