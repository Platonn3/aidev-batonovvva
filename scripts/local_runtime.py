"""Own the listening socket before any test server or database mutation."""

import os
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def reserve_listener(port):
    listener = socket.socket()
    try:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", port))
        listener.listen()
        return listener
    except BaseException:
        listener.close()
        raise


@contextmanager
def local_server(
    script, port, *, arguments=(), env=None, before_start=None, secure=False
):
    listener = reserve_listener(
        port
    )  # fail before migration or any request to an existing server
    process = None
    try:
        if before_start is not None:
            before_start()
        child_env = {
            **os.environ,
            **(env or {}),
            "TRAVELMATE_LISTEN_FD": str(listener.fileno()),
        }
        process = subprocess.Popen(
            [sys.executable, str(ROOT / "scripts" / script), *arguments],
            env=child_env,
            pass_fds=(listener.fileno(),),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 15
        origin = f"{'https' if secure else 'http'}://localhost:{port}"
        tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        tls_context.check_hostname = False
        tls_context.verify_mode = ssl.CERT_NONE
        while True:
            if process.poll() is not None:
                raise RuntimeError("Our local server exited before readiness")
            try:
                with urllib.request.urlopen(
                    origin + "/api/v1/auth/me", context=tls_context, timeout=0.25
                ):
                    raise RuntimeError("Unexpected authenticated readiness response")
            except urllib.error.HTTPError as error:
                if (
                    error.code == 401
                    and error.headers.get("Cache-Control") == "no-store"
                ):
                    if process.poll() is not None:
                        raise RuntimeError("Our local server exited during readiness")
                    break
                raise RuntimeError(
                    "Unexpected local server readiness response"
                ) from error
            except (urllib.error.URLError, TimeoutError):
                if time.monotonic() > deadline:
                    raise RuntimeError(
                        "Our local server did not become ready"
                    ) from None
                time.sleep(0.05)
        yield process
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        listener.close()
