"""Protect invitation and session secrets in load-tool diagnostics."""


def redact_load_output(output: str) -> str:
    raise NotImplementedError("Load diagnostics must redact opaque tokens")


def run_load_command(command: list[str]) -> int:
    raise NotImplementedError("Load output must be redacted while preserving failure status")
