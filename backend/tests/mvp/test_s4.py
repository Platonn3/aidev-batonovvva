"""FR-004/009/010/011 and A22: real storage, no substitute repository."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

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
def trip(client):
    return client.post("/api/v1/trips", json=TRIP).json()["trip"]


def test_empty_detail_members_and_member_only_list(client, trip, app):
    base = "/api/v1/trips/" + trip["id"]
    r = client.get(base)
    assert r.status_code == 200
    data = r.json()
    assert data["trip"] == trip and data["events"] == []
    assert data["members"][0]["role"] == "organizer"
    assert data["members"][0]["user"]["email"] == "anna@example.com"
    assert client.get(base + "/members").json()["items"] == data["members"]
    assert client.get(base + "/events").json() == {"items": []}
    other = TestClient(app, base_url="https://testserver", headers={"Origin": "https://testserver"})
    other.post(
        "/api/v1/auth/register", json={"email": "boris@example.com", "password": "Example9!"}
    )
    assert other.get("/api/v1/trips").json() == {"items": []}
    assert other.get(base).status_code == 403
    for path in ["/events", "/members"]:
        assert other.get(base + path).status_code == 403
    assert other.post(base + "/events", json=EVENT).status_code == 403


def test_two_route_responses_numeric_order_and_owner(client, trip):
    base = "/api/v1/trips/" + trip["id"]
    ids = []
    for _ in range(10):
        r = client.post(base + "/events", json=EVENT)
        assert r.status_code == 201
        event = r.json()["event"]
        ids.append(event["id"])
        assert event == {
            **EVENT,
            "id": event["id"],
            "trip_id": trip["id"],
            "owner_id": trip["organizer_id"],
        }
    for values in [client.get(base).json()["events"], client.get(base + "/events").json()["items"]]:
        assert [v["id"] for v in values] == [str(i) for i in range(1, 11)]
    earlier = client.post(
        base + "/events", json={**EVENT, "event_date": "2027-05-01", "location": None}
    ).json()["event"]
    assert client.get(base + "/events").json()["items"][0] == earlier


@pytest.mark.parametrize(
    "changes,field",
    [
        ({"title": ""}, "title"),
        ({"event_date": ""}, "event_date"),
        ({"event_date": "2027-02-29"}, "event_date"),
        ({"event_time": "24:00"}, "event_time"),
        ({"event_time": "9:00"}, "event_time"),
        ({"description": None}, "description"),
        ({"owner_id": "fake"}, "owner_id"),
        ({"location": 2}, "location"),
    ],
)
def test_invalid_event_has_field_and_no_write(client, trip, engine, changes, field):
    base = "/api/v1/trips/" + trip["id"]
    r = client.post(base + "/events", json={**EVENT, **changes})
    assert r.status_code == 400
    assert field in [v["field"] for v in r.json()["error"]["fields"]]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM events")).scalar() == 0
        assert conn.execute(text("SELECT next_event_id FROM trips")).scalar() == 1


def test_location_optional_description_empty_and_bounds(client, trip):
    event = {k: v for k, v in EVENT.items() if k != "location"}
    r = client.post(
        "/api/v1/trips/" + trip["id"] + "/events",
        json={**event, "event_time": "00:00", "description": ""},
    )
    assert r.status_code == 201 and r.json()["event"]["location"] is None
    assert (
        client.post(
            "/api/v1/trips/" + trip["id"] + "/events", json={**event, "event_time": "23:59"}
        ).status_code
        == 201
    )


def test_parallel_insert_ids_are_unique(client, trip, app):
    token1 = client.cookies.get("session")
    other = TestClient(app, base_url="https://testserver", headers={"Origin": "https://testserver"})
    other.post("/api/v1/auth/login", json={"email": "anna@example.com", "password": "Example9!"})
    tokens = [token1, other.cookies.get("session")]
    barrier = Barrier(2)

    def add(token):
        c = TestClient(
            app,
            base_url="https://testserver",
            headers={"Origin": "https://testserver", "Cookie": "session=" + token},
        )
        barrier.wait(timeout=5)
        r = c.post("/api/v1/trips/" + trip["id"] + "/events", json=EVENT)
        assert r.status_code == 201
        return r.json()["event"]["id"]

    with ThreadPoolExecutor(2) as pool:
        assert set(pool.map(add, tokens)) == {"1", "2"}
    assert [
        v["id"] for v in client.get("/api/v1/trips/" + trip["id"] + "/events").json()["items"]
    ] == ["1", "2"]


def test_failed_insert_rolls_back_counter(client, trip, engine):
    assert "events" in inspect(engine).get_table_names()
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE FUNCTION test_fail_event() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'injected event failure'; END; $$"
            )
        )
        conn.execute(
            text(
                "CREATE TRIGGER test_fail_event BEFORE INSERT ON events FOR EACH ROW EXECUTE FUNCTION test_fail_event()"
            )
        )
    try:
        assert client.post("/api/v1/trips/" + trip["id"] + "/events", json=EVENT).status_code == 500
        with engine.connect() as conn:
            assert conn.execute(text("SELECT next_event_id FROM trips")).scalar() == 1
            assert conn.execute(text("SELECT count(*) FROM events")).scalar() == 0
    finally:
        with engine.begin() as conn:
            conn.execute(text("DROP TRIGGER test_fail_event ON events"))
            conn.execute(text("DROP FUNCTION test_fail_event()"))


def test_a22_reads_after_logout_and_unknown_ids(client, trip, app):
    base = "/api/v1/trips/" + trip["id"]
    assert client.get("/api/v1/trips/not-a-uuid").status_code == 404
    old = client.cookies.get("session")
    client.post("/api/v1/auth/logout")
    guest = TestClient(app, base_url="https://testserver", headers={"Cookie": "session=" + old})
    for suffix in ["", "/events", "/members"]:
        assert guest.get(base + suffix).status_code == 401
    client.post("/api/v1/auth/login", json={"email": "anna@example.com", "password": "Example9!"})
    assert client.get(base).status_code == 200
