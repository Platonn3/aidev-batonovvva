"""R6: malformed Unicode in an unknown JSON key must stay a JSON 400."""

import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

PAIR = {"email": "anna@example.com", "password": "Example9!"}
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
}


@pytest.mark.parametrize(
    "target", ["register", "login", "trip_post", "trip_patch", "event_post", "event_patch"]
)
def test_unknown_surrogate_key_returns_contract_error(client, app, engine, target):
    trip = client.post("/api/v1/trips", json=TRIP).json()["trip"]
    event = client.post("/api/v1/trips/" + trip["id"] + "/events", json=EVENT).json()["event"]
    if target in ["register", "login"]:
        method, path, payload = "POST", "/api/v1/auth/" + target, PAIR
    elif target.startswith("trip"):
        method, path, payload = (
            ("PATCH", "/api/v1/trips/" + trip["id"], TRIP)
            if target.endswith("patch")
            else ("POST", "/api/v1/trips", TRIP)
        )
    else:
        path = "/api/v1/trips/" + trip["id"] + "/events"
        method = "PATCH" if target.endswith("patch") else "POST"
        if method == "PATCH":
            path += "/" + event["id"]
        payload = EVENT
    c = TestClient(
        app,
        base_url="https://testserver",
        headers={"Origin": "https://testserver"},
        cookies=client.cookies,
        raise_server_exceptions=False,
    )
    with engine.connect() as conn:
        before = [
            conn.execute(text("SELECT count(*) FROM " + t)).scalar()
            for t in ["users", "sessions", "trips", "events"]
        ]
    r = c.request(
        method,
        path,
        content=json.dumps({**payload, "\ud800": "x"}),
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "validation_failed"
    assert "\ud800" in [v["field"] for v in r.json()["error"]["fields"]]
    with engine.connect() as conn:
        assert before == [
            conn.execute(text("SELECT count(*) FROM " + t)).scalar()
            for t in ["users", "sessions", "trips", "events"]
        ]
