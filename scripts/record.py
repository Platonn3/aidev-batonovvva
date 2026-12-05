"""Capture a command and exit status, removing local paths and session cookies."""

import argparse
import re
import subprocess
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("name")
parser.add_argument("--cwd", default=".")
parser.add_argument("command", nargs=argparse.REMAINDER)
args = parser.parse_args()
command = args.command
if command and command[0] == "--":
    command = command[1:]
start = time.monotonic()
p = subprocess.run(
    command,
    check=False,
    cwd=args.cwd,
    text=True,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
output = p.stdout.replace(str(Path.cwd()), "<REPOSITORY>").replace(
    str(Path.home()), "<USER_HOME>"
)
output = re.sub(r"session=[A-Za-z0-9_-]+", "session=<REDACTED>", output)
log = f"cwd: {args.cwd}\ncommand: {command!r}\n{output}\nexit_code={p.returncode}\nelapsed_seconds={time.monotonic() - start:.6f}\n"
Path("lab/lab9/evidence", args.name + ".txt").write_text(log)
print(log)
raise SystemExit(p.returncode)
