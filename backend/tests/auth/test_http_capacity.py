"""DB-stage waits in four auth calls must not serialize later password work."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, Lock
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.auth.routes import install_auth


def test_fifth_auth_service_can_start_while_four_wait_on_non_hash_work():
    start = Barrier(6)
    all_started, release = Event(), Event()
    lock = Lock()
    count = 0

    class Service:
        def register(self, email, password, old_token):
            nonlocal count
            # Models a service waiting for its DB stage, after password work.
            with lock:
                count += 1
                if count == 5:
                    all_started.set()
            assert release.wait(5), "test did not release held DB stage"
            return {"id": email, "email": email, "display_name": None}, "synthetic"

    app = FastAPI()
    install_auth(app, Service(), "http://localhost:8000", False)
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=5) as pool:
        def request(index):
            start.wait()
            return client.post('/api/v1/auth/register', json={'email': f'capacity-{index}@example.com', 'password': 'Example9!'}, headers={'Origin': 'http://localhost:8000'})
        futures = [pool.submit(request, index) for index in range(5)]
        start.wait()
        try:
            assert all_started.wait(1), "fifth auth request queued behind four non-hash service stages"
        finally:
            release.set()
            responses = [future.result(timeout=5) for future in futures]
        assert [response.status_code for response in responses] == [201] * 5
