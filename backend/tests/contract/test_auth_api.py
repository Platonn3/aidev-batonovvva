from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from app.db import TEST_URL, DEV_URL, migrate, validate_test_database
from app.main import create_auth_app

ORIGIN = "https://testserver"
PAIR = {"email": "anna@example.com", "password": "Example9!"}


@pytest.fixture
def app():
    validate_test_database(TEST_URL, DEV_URL)
    migrate(TEST_URL, "head")
    engine = create_engine(TEST_URL)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE sessions, users CASCADE"))
    now = [datetime(2026, 12, 5, tzinfo=timezone.utc)]
    instance = create_auth_app(engine=engine, public_origin=ORIGIN, clock=lambda: now[0])
    instance.state.test_now = now
    yield instance
    engine.dispose()


@pytest.fixture
def client(app):
    return TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN})


def snapshot(app):
    with app.state.auth.engine.connect() as conn:
        return [
            conn.execute(text("SELECT * FROM " + table + " ORDER BY id")).all()
            for table in ["users", "sessions"]
        ]


def test_register_me_login_logout_and_headers(client):
    created = client.post("/api/v1/auth/register", json=PAIR)
    assert created.status_code == 201
    user = created.json()["user"]
    assert set(user) == {"id", "email", "display_name"} and user["display_name"] is None
    assert user["email"] == PAIR["email"]
    cookie = created.headers["set-cookie"]
    assert all(value in cookie for value in ["HttpOnly", "Secure", "SameSite=lax", "Path=/"])
    assert "Max-Age" not in cookie and "expires=" not in cookie.lower()
    old = client.cookies.get("session")
    assert client.get("/api/v1/auth/me").json() == {"user": user}
    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 204 and logout.content == b""
    assert "Max-Age=0" in logout.headers["set-cookie"]
    assert client.get("/api/v1/auth/me", headers={"Cookie": "session=" + old}).status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 401
    login = client.post("/api/v1/auth/login", json=PAIR)
    assert login.status_code == 200 and login.json() == {"user": user}
    assert client.cookies.get("session") != old
    for response in [created, logout, login, client.get("/api/v1/auth/me")]:
        assert response.headers["cache-control"] == "no-store"
        assert PAIR["password"] not in response.text


@pytest.mark.parametrize("endpoint", ["register", "login", "logout"])
@pytest.mark.parametrize("origin", [None, "https://other.example"])
def test_origin_precedes_body_and_auth(client, app, endpoint, origin):
    before = snapshot(app)
    headers = {} if origin is None else {"Origin": origin}
    response = TestClient(app, base_url=ORIGIN).post(
        "/api/v1/auth/" + endpoint, content="{broken", headers=headers
    )
    assert response.status_code == 403 and response.json()["error"]["code"] == "csrf_failed"
    assert response.json()["error"]["fields"] == []
    assert "set-cookie" not in response.headers
    assert snapshot(app) == before


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"email": "a@b"},
        {"email": None, "password": "Example9!"},
        {"email": "a@b", "password": 123},
        {**PAIR, "extra": True},
        [],
        None,
    ],
)
@pytest.mark.parametrize("endpoint", ["register", "login"])
def test_strict_payload_no_writes(client, app, endpoint, payload):
    before = snapshot(app)
    response = client.post("/api/v1/auth/" + endpoint, json=payload)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_failed"
    assert isinstance(response.json()["error"]["fields"], list)
    assert "set-cookie" not in response.headers and snapshot(app) == before


def test_malformed_json_and_logout_body(client, app):
    response = client.post("/api/v1/auth/register", content=b'{"email":')
    assert response.status_code == 400 and response.json()["error"]["fields"] == []
    assert client.post("/api/v1/auth/register", json=PAIR).status_code == 201
    before = snapshot(app)
    assert client.post("/api/v1/auth/logout", content="{}").status_code == 400
    assert snapshot(app) == before and client.get("/api/v1/auth/me").status_code == 200


def test_duplicate_normalization_and_identical_invalid_credentials(client, app):
    assert client.post("/api/v1/auth/register", json=PAIR).status_code == 201
    before = snapshot(app)
    duplicate = client.post("/api/v1/auth/register", json={**PAIR, "email": " Anna@Example.com "})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["message"] == "Пользователь с такой почтой уже зарегистрирован"
    assert snapshot(app) == before
    responses = [
        client.post("/api/v1/auth/login", json={"email": email, "password": "Another9!"})
        for email in [PAIR["email"], "unknown@example.com"]
    ]
    assert all(r.status_code == 401 for r in responses)
    assert responses[0].json() == responses[1].json()
    assert responses[0].json()["error"]["message"] == "Неверная почта или пароль"
    assert all("set-cookie" not in r.headers for r in responses)
    assert snapshot(app) == before


def test_expiry_and_rotation_http(client, app):
    client.post("/api/v1/auth/register", json=PAIR)
    old = client.cookies.get("session")
    assert client.post("/api/v1/auth/login", json=PAIR).status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Cookie": "session=" + old}).status_code == 401
    start = app.state.test_now[0]
    for delta, status in [
        (timedelta(hours=24, microseconds=-1), 200),
        (timedelta(hours=24), 401),
        (timedelta(hours=24, microseconds=1), 401),
    ]:
        app.state.test_now[0] = start + delta
        assert client.get("/api/v1/auth/me").status_code == status


def test_no_session_me_does_not_require_origin(app):
    anonymous = TestClient(app, base_url=ORIGIN)
    for cookie in [None, "unknown"]:
        response = anonymous.get(
            "/api/v1/auth/me", headers={} if cookie is None else {"Cookie": "session=" + cookie}
        )
        assert response.status_code == 401 and response.json()["error"]["code"] == "unauthenticated"


def test_http_rollback_sanitizes_internal_error(app, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("SQL diagnostics must not leak")

    monkeypatch.setattr(app.state.auth.repository, "create_session", fail)
    before = snapshot(app)
    client = TestClient(
        app, base_url=ORIGIN, headers={"Origin": ORIGIN}, raise_server_exceptions=False
    )
    response = client.post("/api/v1/auth/register", json=PAIR)
    assert response.status_code == 500 and response.json()["error"]["code"] == "internal_error"
    assert "SQL" not in response.text and snapshot(app) == before
    assert response.headers["cache-control"] == "no-store"


def test_concurrent_http_registration(app):
    barrier = Barrier(2)

    def register(_):
        with TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
            barrier.wait(timeout=10)
            return client.post("/api/v1/auth/register", json=PAIR).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(register, range(2))) == [201, 409]
