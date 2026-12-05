"""Start local TLS and verify accepted/rejected protocol boundaries."""

import socket
import ssl
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from local_runtime import local_server

with local_server("serve_tls.py", 8443, secure=True):

    def handshake(version):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        context.minimum_version = version
        context.maximum_version = version
        context.set_ciphers("ALL:@SECLEVEL=0")
        with (
            socket.create_connection(("127.0.0.1", 8443)) as raw,
            context.wrap_socket(raw, server_hostname="localhost") as client,
        ):
            return client.version()

    assert handshake(ssl.TLSVersion.TLSv1_2) == "TLSv1.2"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        for old in [ssl.TLSVersion.TLSv1, ssl.TLSVersion.TLSv1_1]:
            try:
                handshake(old)
            except ssl.SSLError as exc:
                if not any(
                    reason in str(exc)
                    for reason in ["PROTOCOL_VERSION", "UNEXPECTED_EOF_WHILE_READING"]
                ):
                    raise RuntimeError(
                        "Old TLS failed for an unverified reason"
                    ) from exc
            else:
                raise AssertionError("Obsolete TLS protocol accepted")
    print(
        "PASS: TLS 1.2 accepted; TLS 1.0/1.1 rejected during handshake (server minimum TLS 1.2)"
    )
