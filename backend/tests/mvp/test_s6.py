"""FR-005/006/012/013/014: role table, deleted resources, transactional races."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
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
}


@pytest.fixture
def setup_trip(client, app):
    trip = client.post("/api/v1/trips", json=TRIP).json()["trip"]
    base = "/api/v1/trips/" + trip["id"]
    event = client.post(base + "/events", json=EVENT).json()["event"]
    invitation = client.post(base + "/invitations").json()["url"].split("/")[-1]
    member = TestClient(
        app, base_url="https://testserver", headers={"Origin": "https://testserver"}
    )
    member.post(
        "/api/v1/auth/register", json={"email": "boris@example.com", "password": "Example9!"}
    )
    member.post("/api/v1/invitations/" + invitation + "/join")
    return trip, event, invitation, member


def snapshot(engine):
    with engine.connect() as conn:
        return [
            conn.execute(text("SELECT * FROM " + table + " ORDER BY 1,2")).all()
            for table in ["trips", "memberships", "events", "invitations"]
        ]


def test_trip_patch_merged_dates_and_participant_refusal(client, setup_trip, engine):
    trip, event, _, member = setup_trip
    base = "/api/v1/trips/" + trip["id"]
    before = snapshot(engine)
    for method in ["PATCH", "DELETE"]:
        kwargs = {"json": {"title": "Казань"}} if method == "PATCH" else {}
        assert member.request(method, base, **kwargs).status_code == 403
        assert snapshot(engine) == before
    for payload in [
        {},
        {"end_date": "2027-05-01"},
        {"start_date": "2027-06-06"},
        {"title": " "},
        {"id": "fake"},
    ]:
        assert client.patch(base, json=payload).status_code == 400
        assert snapshot(engine) == before
    r = client.patch(base, json={"end_date": "2027-06-01"})
    assert r.status_code == 200 and r.json()["trip"]["start_date"] == r.json()["trip"]["end_date"]
    assert r.json()["trip"]["id"] == trip["id"]


def test_event_owner_not_organizer_and_route_resort(client, setup_trip, engine):
    trip, event, _, member = setup_trip
    base = "/api/v1/trips/" + trip["id"]
    path = base + "/events/" + event["id"]
    before = snapshot(engine)
    assert member.patch(path, json={"event_time": "14:00"}).status_code == 403
    assert member.delete(path).status_code == 403
    assert snapshot(engine) == before
    other = member.post(base + "/events", json=EVENT).json()["event"]
    assert (
        client.patch(base + "/events/" + other["id"], json={"title": "Казань"}).status_code == 403
    )
    assert client.delete(base + "/events/" + other["id"]).status_code == 403
    changed = client.patch(path, json={"event_date": "2027-06-02", "event_time": "14:00"})
    assert changed.status_code == 200 and changed.json()["event"]["id"] == event["id"]
    for items in [client.get(base).json()["events"], client.get(base + "/events").json()["items"]]:
        assert [v["id"] for v in items] == [other["id"], event["id"]]
    before = snapshot(engine)
    for payload in [
        {},
        {"title": ""},
        {"event_date": ""},
        {"event_time": "24:00"},
        {"owner_id": trip["organizer_id"]},
    ]:
        assert client.patch(path, json=payload).status_code == 400
        assert snapshot(engine) == before
    assert client.delete(path).status_code == 204
    assert client.get(base + "/events").json()["items"] == [other]
    assert member.get(base + "/events").json()["items"] == [other]
    assert client.post(base + "/events", json=EVENT).json()["event"]["id"] == "3"
    assert client.patch(path, json={"title": "Казань"}).status_code == 404


OPERATIONS = [
    ("GET", "", None),
    ("GET", "/members", None),
    ("GET", "/events", None),
    ("POST", "/events", EVENT),
    ("PATCH", "", {"title": "Казань"}),
    ("DELETE", "", None),
    ("POST", "/invitations", None),
    ("PATCH", "/events/1", {"title": "Казань"}),
    ("DELETE", "/events/1", None),
]


@pytest.mark.parametrize("role", ["guest", "outsider", "revoked"])
@pytest.mark.parametrize("method,suffix,payload", OPERATIONS)
def test_all_protected_operations_reject_without_writes(
    client, setup_trip, engine, app, role, method, suffix, payload
):
    trip, _, _, _ = setup_trip
    c = TestClient(app, base_url="https://testserver", headers={"Origin": "https://testserver"})
    if role == "outsider":
        c.post(
            "/api/v1/auth/register", json={"email": "other@example.com", "password": "Example9!"}
        )
    elif role == "revoked":
        old = client.cookies.get("session")
        client.post("/api/v1/auth/logout")
        c.headers["Cookie"] = "session=" + old
    before = snapshot(engine)
    r = c.request(
        method,
        "/api/v1/trips/" + trip["id"] + suffix,
        **({"json": payload} if payload is not None else {}),
    )
    assert r.status_code == (403 if role == "outsider" else 401)
    assert snapshot(engine) == before
    assert "Казань" not in r.text and "anna@example.com" not in r.text


def test_deleted_trip_all_operations_and_invitations_disappear(client, setup_trip, engine):
    trip, _, invitation, member = setup_trip
    base = "/api/v1/trips/" + trip["id"]
    assert client.delete(base).status_code == 204
    for c in [client, member]:
        assert c.get("/api/v1/trips").json() == {"items": []}
        for method, suffix, payload in OPERATIONS:
            r = c.request(
                method, base + suffix, **({"json": payload} if payload is not None else {})
            )
            assert r.status_code == 404, (method, suffix, r.text)
        assert c.get("/api/v1/invitations/" + invitation).status_code == 404
        assert c.post("/api/v1/invitations/" + invitation + "/join").status_code == 404
    with engine.connect() as conn:
        assert conn.execute(text("SELECT deleted_at FROM trips")).scalar() is not None


def test_wrong_event_trip_and_malformed_id(client, setup_trip):
    trip, event, _, _ = setup_trip
    for event_id in ["0", "-1", "abc", "9223372036854775808", "01"]:
        assert (
            client.patch(
                "/api/v1/trips/" + trip["id"] + "/events/" + event_id, json={"title": "Казань"}
            ).status_code
            == 404
        )
    other = client.post("/api/v1/trips", json=TRIP).json()["trip"]
    assert (
        client.patch(
            "/api/v1/trips/" + other["id"] + "/events/" + event["id"], json={"title": "Казань"}
        ).status_code
        == 404
    )


def test_delete_races_with_add_without_resurrecting_trip(client, setup_trip, app):
    trip, _, _, _ = setup_trip
    base = "/api/v1/trips/" + trip["id"]
    old = client.cookies.get("session")
    second = TestClient(
        app, base_url="https://testserver", headers={"Origin": "https://testserver"}
    )
    second.post("/api/v1/auth/login", json={"email": "anna@example.com", "password": "Example9!"})
    barrier = Barrier(2)

    def action(args):
        operation, token = args
        c = TestClient(
            app,
            base_url="https://testserver",
            headers={"Origin": "https://testserver", "Cookie": "session=" + token},
        )
        barrier.wait(timeout=5)
        return (
            c.delete(base).status_code
            if operation == "delete"
            else c.post(base + "/events", json=EVENT).status_code
        )

    with ThreadPoolExecutor(2) as pool:
        delete, add = list(
            pool.map(action, [("delete", old), ("add", second.cookies.get("session"))])
        )
    assert delete == 204 and add in [201, 404]
    assert client.get(base).status_code == 404 and client.get(base + "/events").status_code == 404
