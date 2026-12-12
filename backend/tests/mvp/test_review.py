"""Independent-review regressions and additional required acceptance evidence."""

import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

TRIP = {
    "title": "Казань",
    "start_date": "2027-06-01",
    "end_date": "2027-06-05",
    "destination": "Казань",
}
EVENT = {
    "title": "Прогулка по улице Баумана",
    "event_date": "2027-06-01",
    "event_time": "10:00",
    "description": "Главная пешеходная улица Казани",
    "location": "ул. Баумана",
}


@pytest.fixture
def scenario(client):
    trip = client.post("/api/v1/trips", json=TRIP).json()["trip"]
    event = client.post("/api/v1/trips/" + trip["id"] + "/events", json=EVENT).json()["event"]
    return trip, event


def snapshot(engine):
    with engine.connect() as conn:
        return [
            conn.execute(text("SELECT * FROM " + table + " ORDER BY 1,2")).all()
            for table in ["trips", "events", "memberships"]
        ]


@pytest.mark.parametrize("invalid", ["\0", "\ud800"])
@pytest.mark.parametrize("method", ["POST", "PATCH"])
@pytest.mark.parametrize(
    "resource,field",
    [
        ("trips", "title"),
        ("trips", "destination"),
        ("events", "title"),
        ("events", "description"),
        ("events", "location"),
    ],
)
def test_nul_is_validation_error_not_500(
    client, scenario, engine, method, resource, field, invalid
):
    trip, event = scenario
    path = "/api/v1/trips"
    payload = TRIP if resource == "trips" else EVENT
    if resource == "events":
        path += "/" + trip["id"] + "/events"
    if method == "PATCH":
        path += "/" + (trip["id"] if resource == "trips" else event["id"])
    before = snapshot(engine)
    r = client.request(
        method,
        path,
        content=json.dumps({**payload, field: payload[field] + invalid}),
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 400
    assert field in [item["field"] for item in r.json()["error"]["fields"]]
    assert snapshot(engine) == before


def test_expired_session_rejected_for_all_trip_operations(client, scenario, engine):
    trip, event = scenario
    base = "/api/v1/trips/" + trip["id"]
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE sessions SET created_at=created_at-interval '2 seconds',expires_at=created_at-interval '1 second'"
            )
        )
    before = snapshot(engine)
    operations = [
        ("GET", "", None),
        ("GET", "/members", None),
        ("GET", "/events", None),
        ("POST", "/events", EVENT),
        ("POST", "/invitations", None),
        ("PATCH", "", {"title": "Казань"}),
        ("DELETE", "", None),
        ("PATCH", "/events/" + event["id"], {"title": "Казань"}),
        ("DELETE", "/events/" + event["id"], None),
    ]
    for method, suffix, payload in operations:
        r = client.request(
            method, base + suffix, **({"json": payload} if payload is not None else {})
        )
        assert r.status_code == 401, (method, suffix)
    assert client.get("/api/v1/trips").status_code == 401
    assert snapshot(engine) == before


def test_join_failure_rolls_back_membership(client, scenario, app, engine):
    trip, _ = scenario
    token = client.post("/api/v1/trips/" + trip["id"] + "/invitations").json()["url"].split("/")[-1]
    other = TestClient(app, base_url="https://testserver", headers={"Origin": "https://testserver"})
    other.post(
        "/api/v1/auth/register", json={"email": "boris@example.com", "password": "Example9!"}
    )
    before = snapshot(engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE FUNCTION test_fail_join() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'injected join failure'; END; $$"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER test_fail_join AFTER INSERT ON memberships FOR EACH ROW EXECUTE FUNCTION test_fail_join()"
            )
        )
    try:
        r = other.post("/api/v1/invitations/" + token + "/join")
        assert r.status_code == 500 and r.json()["error"]["code"] == "internal_error"
        assert snapshot(engine) == before
        assert "injected" not in r.text
    finally:
        with engine.begin() as conn:
            conn.execute(text("DROP TRIGGER test_fail_join ON memberships"))
            conn.execute(text("DROP FUNCTION test_fail_join()"))
    assert other.post("/api/v1/invitations/" + token + "/join").json()["already_member"] is False
