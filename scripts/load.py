"""Run the approved workload against a separate local load database."""

import os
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
from load_output import run_load_command
from local_runtime import local_server

env = {**os.environ, "DATABASE_URL": url, "PUBLIC_ORIGIN": "https://localhost:8443"}
with local_server(
    "serve_tls.py",
    8443,
    env=env,
    secure=True,
    before_start=lambda: migrate(url, "head"),
):
    profile = "mvp" if "--mvp" in sys.argv else "auth"
    smoke = "--smoke" in sys.argv
    steps = (
        [("smoke", 2, 1)]
        if smoke
        else (
            [("diagnostic", 20, 50)]
            if "--diagnostic" in sys.argv
            else [("warmup", 60, 50), ("measure", 300, 50)]
        )
    )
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
            f"RUN_PREFIX={profile}-{label}-{time.time_ns()}",
            "-e",
            f"PHASE={label}",
            "grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e",
            "run",
            f"/scripts/{profile}.js",
        ]
        print(f"Starting {profile}/{label}: {vus} users, {seconds}s", flush=True)
        result = run_load_command(command)
        if result:
            raise SystemExit(result)
