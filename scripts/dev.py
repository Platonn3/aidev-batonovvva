"""Run API and Vite together locally; Ctrl-C stops both."""

import os
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
processes = [
    subprocess.Popen(
        [
            str(root / "backend/.venv/bin/python"),
            "-m",
            "uvicorn",
            "app.main:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=root / "backend",
        env={**os.environ, "PUBLIC_ORIGIN": "http://127.0.0.1:5173"},
    ),
    subprocess.Popen(["npm", "run", "dev"], cwd=root / "frontend"),
]
try:
    for process in processes:
        if process.wait():
            raise SystemExit(1)
except KeyboardInterrupt:
    pass
finally:
    for process in processes:
        process.terminate()
    for process in processes:
        process.wait()
