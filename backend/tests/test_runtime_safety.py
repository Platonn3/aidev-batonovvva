import importlib.util
from pathlib import Path
import socket
import pytest
from app.db import TEST_URL, configured_test_database


def test_configured_test_database_rejects_actual_dev_even_if_default_names_differ(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_URL)
    monkeypatch.setenv("TEST_DATABASE_URL", TEST_URL)
    with pytest.raises(ValueError, match="test database"):
        configured_test_database()


def test_configured_test_database_honors_explicit_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://postgres@localhost:55439/other_dev")
    url = "postgresql+psycopg://postgres@localhost:55439/other_test"
    monkeypatch.setenv("TEST_DATABASE_URL", url)
    assert configured_test_database() == url


def runtime_module():
    path = Path(__file__).resolve().parents[2] / "scripts/local_runtime.py"
    spec = importlib.util.spec_from_file_location("local_runtime", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_busy_port_rejected_before_another_server_can_be_used():
    runtime = runtime_module()
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        with pytest.raises(OSError):
            runtime.reserve_listener(other.getsockname()[1])


def test_reserved_socket_is_owned_until_closed():
    runtime = runtime_module()
    listener = runtime.reserve_listener(0)
    try:
        assert listener.getsockname()[0] == "127.0.0.1"
        with socket.socket() as other, pytest.raises(OSError):
            other.bind(listener.getsockname())
    finally:
        listener.close()
