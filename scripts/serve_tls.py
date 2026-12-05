"""Local HTTPS only. Private key stays in ignored .local/."""

import os
import socket
import ssl
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import uvicorn

cert = ROOT / ".local/tls/cert.pem"
key = ROOT / ".local/tls/key.pem"
cert.parent.mkdir(parents=True, exist_ok=True)
if not cert.exists() or not key.exists():
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "7",
            "-subj",
            "/CN=localhost",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    key.chmod(0o600)
os.environ.setdefault("PUBLIC_ORIGIN", "https://localhost:8443")
config = uvicorn.Config(
    "app.main:create_app",
    factory=True,
    host="127.0.0.1",
    port=8443,
    ssl_certfile=str(cert),
    ssl_keyfile=str(key),
    access_log=False,
)
config.load()
config.ssl.minimum_version = ssl.TLSVersion.TLSv1_2
server = uvicorn.Server(config)
if "TRAVELMATE_LISTEN_FD" in os.environ:
    listener = socket.socket(fileno=int(os.environ["TRAVELMATE_LISTEN_FD"]))
    server.run(sockets=[listener])
else:
    server.run()
