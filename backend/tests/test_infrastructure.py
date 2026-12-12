import pytest
from fastapi.testclient import TestClient
from app.main import create_app
from app.db import validate_test_database


def test_application_denies_unauthenticated_trip_list():
    response = TestClient(create_app()).get("/api/v1/trips")
    assert response.status_code == 401


@pytest.mark.parametrize(
    "test_url",
    [
        "postgresql+psycopg://other:other@localhost:55439/travelmate_dev?sslmode=disable",
        "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_dev",
    ],
)
def test_test_database_rejects_alias_of_dev(test_url):
    with pytest.raises(ValueError, match="test database"):
        validate_test_database(
            test_url, "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_dev"
        )


def test_separate_test_database_is_accepted():
    url = "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_test"
    assert (
        validate_test_database(url, "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_dev")
        == url
    )
