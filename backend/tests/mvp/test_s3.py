"""FR-003, A22 and NFR-005/006, expectations from API/ADR-004."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

TRIP = {
    "title": "Казань",
    "start_date": "2027-06-01",
    "end_date": "2027-06-05",
    "destination": "Казань",
}


def test_create_membership_and_one_day(client, engine):
    response = client.post("/api/v1/trips", json={**TRIP, "end_date": TRIP["start_date"]})
    assert response.status_code == 201
    trip = response.json()["trip"]
    user = client.get("/api/v1/auth/me").json()["user"]
    assert trip == {
        **TRIP,
        "end_date": TRIP["start_date"],
        "id": trip["id"],
        "organizer_id": user["id"],
    }
    with engine.connect() as conn:
        assert conn.execute(text("SELECT trip_id::text, user_id::text FROM memberships")).all() == [
            (trip["id"], user["id"])
        ]
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "changes,field",
    [
        ({"end_date": "2027-05-01"}, "end_date"),
        ({"start_date": "2027-02-29"}, "start_date"),
        ({"start_date": "20270601"}, "start_date"),
        ({"title": ""}, "title"),
        ({"title": "   "}, "title"),
        ({"destination": None}, "destination"),
        ({"title": 4}, "title"),
        ({"organizer_id": "fake"}, "organizer_id"),
    ],
)
def test_invalid_trip_is_not_written(client, engine, changes, field):
    r = client.post("/api/v1/trips", json={**TRIP, **changes})
    assert r.status_code == 400
    assert field in [v["field"] for v in r.json()["error"]["fields"]]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM trips")).scalar() == 0
        assert conn.execute(text("SELECT count(*) FROM memberships")).scalar() == 0


@pytest.mark.parametrize("payload", [{}, None, [], {"title": "Казань"}])
def test_missing_payload_no_creation(client, payload):
    assert client.post("/api/v1/trips", json=payload).status_code == 400


def test_guest_origin_and_revoked_cookie_a22(client, app):
    guest = TestClient(app, base_url="https://testserver")
    assert (
        guest.post("/api/v1/trips", json=TRIP, headers={"Origin": "https://testserver"}).status_code
        == 401
    )
    assert guest.post("/api/v1/trips", content="{bad").status_code == 403
    old = client.cookies.get("session")
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert (
        guest.post(
            "/api/v1/trips",
            json=TRIP,
            headers={"Origin": "https://testserver", "Cookie": "session=" + old},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "anna@example.com", "password": "Example9!"}
        ).status_code
        == 200
    )
    assert client.post("/api/v1/trips", json=TRIP).status_code == 201


def test_membership_failure_rolls_back_trip(client, engine):
    assert "memberships" in inspect(engine).get_table_names()
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE FUNCTION test_fail_member() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'injected membership failure'; END; $$"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER test_fail_member BEFORE INSERT ON memberships FOR EACH ROW EXECUTE FUNCTION test_fail_member()"
            )
        )
    try:
        r = client.post("/api/v1/trips", json=TRIP)
        assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
        assert "injected" not in r.text
        with engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM trips")).scalar() == 0
    finally:
        with engine.begin() as conn:
            conn.execute(text("DROP TRIGGER test_fail_member ON memberships"))
            conn.execute(text("DROP FUNCTION test_fail_member()"))


def test_trip_schema_constraints_and_index(engine):
    schema = inspect(engine)
    assert {"trips", "memberships"} <= set(schema.get_table_names())
    assert schema.get_pk_constraint("memberships")["constrained_columns"] == ["trip_id", "user_id"]
    assert "end_date >= start_date" in " ".join(
        v["sqltext"] for v in schema.get_check_constraints("trips")
    )
