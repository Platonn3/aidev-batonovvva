"""E2E uses our socket, real test DB and built UI, without Vite."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from local_runtime import ROOT, local_server

with local_server("serve_built.py", 8000, arguments=("--test",)):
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
