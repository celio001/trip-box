import os
from uuid import uuid4

from sqlalchemy import make_url

# set here, not in a module, so it runs before any app import whatever the import order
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
