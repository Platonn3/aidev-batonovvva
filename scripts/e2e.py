"""Run E2E against a real built client/API, no Vite or mocked backend."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
process = subprocess.Popen(
    [sys.executable, str(ROOT / "scripts/serve_built.py"), "--test"],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
try:
    deadline = time.monotonic() + 15
    while True:
        try:
            with socket.create_connection(("127.0.0.1", 8000), timeout=0.1):
                break
        except OSError:
            if process.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("E2E server failed to start")
            time.sleep(0.05)
    # Give bundled macOS browsers their own app-data directory, never the user's profile.
    with tempfile.TemporaryDirectory(
        prefix="travelmate-browser-home-", ignore_cleanup_errors=True
    ) as browser_home:
        subprocess.run(
            ["npx", "playwright", "test", *sys.argv[1:]],
            cwd=ROOT / "frontend",
            env={**os.environ, "CFFIXED_USER_HOME": browser_home},
            check=True,
        )
    if Path(browser_home).exists():
        print(
            "WARNING: macOS restricted cleanup of temporary browser app-data; directory remains in system temp, no permission changes attempted"
        )
finally:
    process.terminate()
    process.wait()
