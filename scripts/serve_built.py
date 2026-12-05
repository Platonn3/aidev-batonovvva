"""Serve the built browser client and real API from one localhost origin."""

import os
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import uvicorn
from app.db import DEV_URL, TEST_URL, migrate, validate_test_database

if "--test" in sys.argv:
    url = os.environ.get("TEST_DATABASE_URL", TEST_URL)
    validate_test_database(url, os.environ.get("DATABASE_URL", DEV_URL))
else:
    url = os.environ.get("DATABASE_URL", DEV_URL)
if "--dev" not in sys.argv and not (ROOT / "frontend/dist/index.html").exists():
    raise SystemExit("Build the frontend before starting the server")
migrate(url, "head")
os.environ["DATABASE_URL"] = url
if "--dev" not in sys.argv:
    os.environ["PUBLIC_ORIGIN"] = "http://localhost:8000"
config = uvicorn.Config(
    "app.main:create_app", factory=True, host="127.0.0.1", port=8000, access_log=False
)
server = uvicorn.Server(config)
if "TRAVELMATE_LISTEN_FD" in os.environ:
    listener = socket.socket(fileno=int(os.environ["TRAVELMATE_LISTEN_FD"]))
    server.run(sockets=[listener])
else:
    server.run()
