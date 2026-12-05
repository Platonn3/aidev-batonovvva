"""Database configuration and migration boundary, without product behavior."""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

DEV_URL = "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_dev"
TEST_URL = "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_test"
LOAD_URL = "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_load"


def validate_test_database(test_url: str, dev_url: str) -> str:
    test, dev = make_url(test_url), make_url(dev_url)
    # Conservative: matching database names are rejected even across host aliases.
    if test.get_backend_name() != "postgresql" or not test.database:
        raise ValueError("test database must be PostgreSQL")
    if test.database == dev.database or not test.database.endswith("_test"):
        raise ValueError("test database must be separate from development")
    return test_url


def make_engine(url: str):
    return create_engine(
        url, pool_size=10, max_overflow=10, pool_pre_ping=True, hide_parameters=True
    )


def migrate(url: str, revision: str) -> None:
    config = Config()
    config.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "migrations")
    )
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    if revision == "base":
        command.downgrade(config, "base")
    else:
        command.upgrade(config, revision)


if __name__ == "__main__":
    import sys

    target = sys.argv[1]
    url = os.environ.get("TEST_DATABASE_URL", TEST_URL)
    validate_test_database(url, os.environ.get("DATABASE_URL", DEV_URL))
    migrate(url, target)


def configured_test_database() -> str:
    return validate_test_database(
        os.environ.get("TEST_DATABASE_URL", TEST_URL),
        os.environ.get("DATABASE_URL", DEV_URL),
    )
