"""Run API and Vite together locally; Ctrl-C stops both."""

import os
import subprocess
import time

from local_runtime import ROOT, local_server

with local_server(
    "serve_built.py",
    8000,
    arguments=("--dev",),
    env={"PUBLIC_ORIGIN": "http://127.0.0.1:5173"},
) as api:
    frontend = subprocess.Popen(
        ["npm", "run", "dev", "--", "--strictPort"],
        cwd=ROOT / "frontend",
        env=os.environ.copy(),
    )
    try:
        while api.poll() is None and frontend.poll() is None:
            time.sleep(0.1)
        raise SystemExit("A development server exited")
    except KeyboardInterrupt:
        pass
    finally:
        frontend.terminate()
        frontend.wait()
