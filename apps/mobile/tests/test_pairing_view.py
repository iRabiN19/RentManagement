"""Phone pairing tests: HTTPS only, certificate fingerprint pinning and code claim."""

import json
import ssl
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "backend"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest

from app.security.certs import ensure_certificate
from src.views.pairing_view import (
    claim_device,
    fetch_fingerprint,
    format_fingerprint,
    is_valid_code,
    normalize_host,
)


class _Handler(BaseHTTPRequestHandler):
    server_version = "TestPC/1.0"
    claims = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        type(self).claims.append((self.path, body))
        reply = json.dumps({"device_id": 1, "device_token": "tok"}).encode("utf-8")
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *args):
        pass


@pytest.fixture()
def tls_server(tmp_path):
    cert_path, key_path, fingerprint = ensure_certificate(tmp_path)
    _Handler.claims = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(str(cert_path), str(key_path))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1], fingerprint
    finally:
        server.shutdown()
        server.server_close()


def test_normalize_host_strips_scheme_path_and_port():
    assert normalize_host(" https://192.168.1.23:8443/ ") == "192.168.1.23"
    assert normalize_host("192.168.1.23") == "192.168.1.23"


def test_is_valid_code():
    assert is_valid_code("123456")
    assert not is_valid_code("12345")
    assert not is_valid_code("12345a")


def test_format_fingerprint_groups_in_fours():
    assert format_fingerprint("abcd1234") == "ABCD 1234"


def test_fetch_fingerprint_reads_certificate(tls_server):
    port, fingerprint = tls_server
    assert fetch_fingerprint("127.0.0.1", port) == fingerprint


def test_claim_device_pins_fingerprint_and_returns_token(tls_server):
    port, fingerprint = tls_server
    result = claim_device(
        "127.0.0.1", port, "123456", "Phone", expected_fingerprint=fingerprint
    )
    assert result == {"device_id": 1, "device_token": "tok"}
    assert _Handler.claims == [
        ("/api/v1/pairing/claim", {"code": "123456", "device_name": "Phone"})
    ]


def test_claim_device_rejects_different_certificate_before_sending_code(tls_server):
    port, _ = tls_server
    with pytest.raises(RuntimeError) as exc:
        claim_device("127.0.0.1", port, "123456", expected_fingerprint="00" * 32)
    assert str(exc.value) == "PAIR_CERT_CHANGED"
    assert _Handler.claims == []


def test_fetch_fingerprint_unreachable_is_reported():
    with pytest.raises(RuntimeError) as exc:
        fetch_fingerprint("127.0.0.1", 1)
    assert str(exc.value) == "PAIR_UNREACHABLE"
