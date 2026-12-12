"""FR-007/008: opaque invitations, concurrent idempotent membership."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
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


@pytest.fixture
def trip(client):
    return client.post("/api/v1/trips", json=TRIP).json()["trip"]


@pytest.fixture
def invitation(client, trip):
    r = client.post("/api/v1/trips/" + trip["id"] + "/invitations")
    assert r.status_code == 201
    return r.json()["url"].split("/")[-1]


@pytest.fixture
def other(app):
    c = TestClient(app, base_url="https://testserver", headers={"Origin": "https://testserver"})
    c.post("/api/v1/auth/register", json={"email": "boris@example.com", "password": "Example9!"})
    return c


def test_preview_no_trip_data_and_hash_only(client, app, trip, invitation, engine):
    guest = TestClient(app, base_url="https://testserver")
    path = "/api/v1/invitations/" + invitation
    assert guest.get(path).json() == {"valid": True, "requires_auth": True}
    assert client.get(path).json() == {"valid": True, "requires_auth": False}
    assert guest.get("/api/v1/invitations/unknown").status_code == 404
    assert guest.post(path + "/join", headers={"Origin": "https://testserver"}).status_code == 401
    with engine.connect() as conn:
        row = conn.execute(text("SELECT token_hash,trip_id::text FROM invitations")).one()
        assert bytes(row[0]) == sha256(invitation.encode()).digest() and row[1] == trip["id"]
        assert invitation not in str(row)


def test_join_repeat_members_and_multiple_links(client, other, trip, invitation, engine):
    path = "/api/v1/invitations/" + invitation + "/join"
    assert other.get("/api/v1/trips/" + trip["id"]).status_code == 403
    assert other.post(path).json() == {"trip_id": trip["id"], "already_member": False}
    assert other.post(path).json() == {"trip_id": trip["id"], "already_member": True}
    for c in [client, other]:
        members = c.get("/api/v1/trips/" + trip["id"] + "/members").json()["items"]
        assert {m["user"]["email"] for m in members} == {"anna@example.com", "boris@example.com"}
        assert len([m for m in members if m["role"] == "organizer"]) == 1
    assert other.post("/api/v1/trips/" + trip["id"] + "/invitations").status_code == 403
    assert client.post("/api/v1/trips/" + trip["id"] + "/invitations").status_code == 201
    assert other.get("/api/v1/invitations/" + invitation).status_code == 200
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM memberships")).scalar() == 2


def test_concurrent_join_one_membership(client, other, trip, invitation, app, engine):
    token = other.cookies.get("session")
    barrier = Barrier(2)

    def join(_):
        c = TestClient(
            app,
            base_url="https://testserver",
            headers={"Origin": "https://testserver", "Cookie": "session=" + token},
        )
        barrier.wait(timeout=5)
        r = c.post("/api/v1/invitations/" + invitation + "/join")
        assert r.status_code == 200
        return r.json()["already_member"]

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(join, range(2))) == [False, True]
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM memberships")).scalar() == 2


def test_join_strict_body_and_origin(client, other, trip, invitation, app, engine):
    base = "/api/v1/invitations/" + invitation + "/join"
    assert other.post(base, json={}).status_code == 400
    assert other.post(base, headers={"Origin": "https://other.example"}).status_code == 403
    guest = TestClient(app, base_url="https://testserver")
    assert guest.post(base).status_code == 403
    assert client.post("/api/v1/trips/" + trip["id"] + "/invitations", json={}).status_code == 400
    assert other.post("/api/v1/invitations/unknown/join").status_code == 404
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM memberships")).scalar() == 1


def test_create_invitation_only_organizer(client, trip, other):
    path = "/api/v1/trips/" + trip["id"] + "/invitations"
    assert other.post(path).status_code == 403
    response = client.post(path)
    assert response.status_code == 201
    assert response.json()["url"].startswith("https://testserver/join/")
