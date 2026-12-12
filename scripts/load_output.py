"""Protect invitation and session secrets in load-tool diagnostics."""

import re
import subprocess

OPAQUE_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{43}(?![A-Za-z0-9_-])")


def redact_load_output(output: str) -> str:
    return OPAQUE_TOKEN.sub("<TOKEN_REDACTED>", output)


def run_load_command(command: list[str]) -> int:
    with subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    ) as process:
        for line in process.stdout:
            print(redact_load_output(line), end="", flush=True)
        return process.wait()
