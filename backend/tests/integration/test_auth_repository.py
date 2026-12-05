from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import base64
import itertools
from threading import Barrier
import pytest
from argon2 import PasswordHasher
from sqlalchemy import create_engine, text
from app.auth.service import AuthService, AuthError
from app.db import TEST_URL, DEV_URL, migrate, validate_test_database


@pytest.fixture
def service():
    validate_test_database(TEST_URL, DEV_URL)
    migrate(TEST_URL, "head")
    engine = create_engine(TEST_URL)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE sessions, users CASCADE"))
    now = [datetime(2026, 12, 5, tzinfo=timezone.utc)]
    counter = itertools.count(1)
    factory = lambda: (
        base64.urlsafe_b64encode(next(counter).to_bytes(32, "big")).decode().rstrip("=")
    )
    svc = AuthService(engine, clock=lambda: now[0], token_factory=factory)
    svc.test_now = now
    yield svc
    engine.dispose()


def count(service, table):
    with service.engine.connect() as conn:
        return conn.execute(text("SELECT count(*) FROM " + table)).scalar_one()


def assert_error(code, action):
    with pytest.raises(AuthError) as error:
        action()
    assert error.value.code == code


def test_register_login_storage_and_salts(service):
    user, token = service.register(" Anna@Example.com ", "Example9!")
    assert user["email"] == "anna@example.com" and user["display_name"] is None
    assert set(user) == {"id", "email", "display_name"}
    assert len(token) == 43
    assert service.current(token) == user
    second, _ = service.register("b@c", "Example9!")
    with service.engine.connect() as conn:
        hashes = conn.execute(text("SELECT password_hash FROM users")).scalars().all()
        digest = conn.execute(text("SELECT token_hash FROM sessions LIMIT 1")).scalar_one()
    assert hashes[0] != hashes[1]
    assert all(PasswordHasher().verify(h, "Example9!") for h in hashes)
    assert all("Example9!" not in h for h in hashes)
    assert len(digest) == 32 and digest != token.encode()
    logged, new = service.login("ANNA@example.com", "Example9!")
    assert logged == user and new != token and service.current(new) == user
    assert second["id"] != user["id"]


def test_duplicate_and_invalid_credentials_do_not_write(service):
    user, token = service.register("a@b", "Example9!")
    assert_error("email_taken", lambda: service.register(" A@B ", "Example9!"))
    for email in ["a@b", "unknown@b"]:
        assert_error("invalid_credentials", lambda: service.login(email, "Another9!", token))
    assert count(service, "users") == 1 and count(service, "sessions") == 1
    assert service.current(token) == user


def test_expiry_boundary_and_no_extension(service):
    _, token = service.register("a@b", "Example9!")
    start = service.test_now[0]
    service.test_now[0] = start + timedelta(hours=24, microseconds=-1)
    assert service.current(token)["email"] == "a@b"
    for delta in [timedelta(hours=24), timedelta(hours=24, microseconds=1)]:
        service.test_now[0] = start + delta
        assert_error("unauthenticated", lambda: service.current(token))


def test_logout_rotation_and_other_device(service):
    user, old = service.register("a@b", "Example9!")
    _, device = service.login("a@b", "Example9!")
    _, fresh = service.login("a@b", "Example9!", old)
    assert_error("unauthenticated", lambda: service.current(old))
    assert service.current(device) == user
    service.logout(fresh)
    for token in [None, "unknown", fresh]:
        assert_error("unauthenticated", lambda: service.current(token))
        assert_error("unauthenticated", lambda: service.logout(token))
    assert service.current(device) == user


def test_register_rollback_on_session_failure(service, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("injected transaction failure")

    monkeypatch.setattr(service.repository, "create_session", fail)
    with pytest.raises(RuntimeError, match="injected transaction failure"):
        service.register("a@b", "Example9!")
    assert count(service, "users") == count(service, "sessions") == 0


def test_rotation_rollback_on_session_failure(service, monkeypatch):
    user, old = service.register("a@b", "Example9!")

    def fail(*args, **kwargs):
        raise RuntimeError("injected transaction failure")

    monkeypatch.setattr(service.repository, "create_session", fail)
    with pytest.raises(RuntimeError, match="injected transaction failure"):
        service.login("a@b", "Example9!", old)
    assert service.current(old) == user and count(service, "sessions") == 1


def test_real_concurrent_registration(service):
    barrier = Barrier(2)

    def register():
        barrier.wait(timeout=10)
        try:
            service.register("same@example.com", "Example9!")
            return "created"
        except AuthError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: register(), range(2)))
    assert sorted(results) == ["created", "email_taken"]
    assert count(service, "users") == count(service, "sessions") == 1
