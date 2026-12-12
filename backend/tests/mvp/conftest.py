"""Real PostgreSQL fixtures for MVP scenarios; never use development data."""

from datetime import UTC, datetime
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from app.db import configured_test_database, migrate
from app.main import create_auth_app

ORIGIN = "https://testserver"


@pytest.fixture
def app():
    url = configured_test_database()
    migrate(url, "head")
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE users CASCADE"))
    instance = create_auth_app(
        engine, public_origin=ORIGIN, clock=lambda: datetime(2026, 12, 12, tzinfo=UTC)
    )
    yield instance
    engine.dispose()


@pytest.fixture
def client(app):
    c = TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN})
    assert (
        c.post(
            "/api/v1/auth/register", json={"email": "anna@example.com", "password": "Example9!"}
        ).status_code
        == 201
    )
    return c


@pytest.fixture
def engine(app):
    return app.state.auth.engine
