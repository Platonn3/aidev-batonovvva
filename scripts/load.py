"""Run the approved workload against a separate local load database."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.db import DEV_URL, LOAD_URL, TEST_URL, migrate

url = os.environ.get("LOAD_DATABASE_URL", LOAD_URL)
parsed = make_url(url)
if (
    parsed.get_backend_name() != "postgresql"
    or not parsed.database.endswith("_load")
    or parsed.database
    in {
        make_url(os.environ.get("DATABASE_URL", DEV_URL)).database,
        make_url(os.environ.get("TEST_DATABASE_URL", TEST_URL)).database,
    }
):
    raise SystemExit("Load database must be separate from dev/test")
migrate(url, "head")
env = {**os.environ, "DATABASE_URL": url, "PUBLIC_ORIGIN": "https://localhost:8443"}
server = subprocess.Popen(
    [sys.executable, str(ROOT / "scripts/serve_tls.py")],
    env=env,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
try:
    deadline = time.monotonic() + 15
    while True:
        try:
            with socket.create_connection(("127.0.0.1", 8443), timeout=0.1):
                break
        except OSError:
            if server.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("Load server failed to start")
            time.sleep(0.05)
    smoke = "--smoke" in sys.argv
    steps = [("smoke", 2, 1)] if smoke else [("warmup", 60, 50), ("measure", 300, 50)]
    for label, seconds, vus in steps:
        command = [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{ROOT / 'backend/tests/performance'}:/scripts:ro",
            "-e",
            f"WINDOW_SECONDS={seconds}",
            "-e",
            f"VUS={vus}",
            "-e",
            f"RUN_PREFIX=lab9-{label}-{time.time_ns()}",
            "grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e",
            "run",
            "/scripts/auth.js",
        ]
        print(f"Starting {label}: {vus} users, {seconds}s", flush=True)
        subprocess.run(command, check=True)
finally:
    server.terminate()
    server.wait()
