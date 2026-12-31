"""Phone pairing tests: HTTPS only, certificate pinning before code or token, claim."""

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
from src.pc_client import paired_request, pc_request
from src.views.pairing_view import (
    claim_device,
    fetch_fingerprint,
    format_fingerprint,
    is_valid_code,
    normalize_host,
)


class _Handler(BaseHTTPRequestHandler):
    server_version = "TestPC/1.0"
    requests = []

    def _record(self, method):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else None
        type(self).requests.append(
            (method, self.path, self.headers.get("X-Device-Token"), body)
        )

    def do_GET(self):
        self._record("GET")
        reply = json.dumps({"items": [], "total": 0}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def do_POST(self):
        self._record("POST")
        reply = json.dumps({"device_id": 1, "device_token": "tok"}).encode("utf-8")
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *args):
        pass


def _start_tls_server(tmp_path):
    cert_path, key_path, fingerprint = ensure_certificate(tmp_path)
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(str(cert_path), str(key_path))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, server.server_address[1], fingerprint


@pytest.fixture()
def tls_server(tmp_path):
    _Handler.requests = []
    server, port, fingerprint = _start_tls_server(tmp_path)
    try:
        yield port, fingerprint
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture()
def fake_server(tmp_path):
    """A different TLS server, like a fake PC on the same Wi-Fi."""
    _Handler.requests = []
    server, port, fingerprint = _start_tls_server(tmp_path / "fake")
    try:
        yield port, fingerprint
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
    assert _Handler.requests == [
        ("POST", "/api/v1/pairing/claim", None, {"code": "123456", "device_name": "Phone"})
    ]


def test_claim_device_without_saved_pin_still_checks_certificate(tls_server):
    port, fingerprint = tls_server
    result = claim_device("127.0.0.1", port, "123456")
    assert result["device_token"] == "tok"
    assert fetch_fingerprint("127.0.0.1", port) == fingerprint


def test_claim_device_rejects_different_certificate_before_sending_code(tls_server):
    port, _ = tls_server
    with pytest.raises(RuntimeError) as exc:
        claim_device("127.0.0.1", port, "123456", expected_fingerprint="00" * 32)
    assert str(exc.value) == "PAIR_CERT_CHANGED"
    assert _Handler.requests == []


def test_pc_request_sends_device_token_only_after_pin_matches(tls_server):
    port, fingerprint = tls_server
    pc_request("127.0.0.1", port, "GET", "/api/v1/devices", fingerprint, token="secret-token")
    assert _Handler.requests == [("GET", "/api/v1/devices", "secret-token", None)]


def test_pc_request_with_wrong_pin_sends_no_token_or_body(tls_server):
    port, _ = tls_server
    with pytest.raises(RuntimeError) as exc:
        pc_request(
            "127.0.0.1",
            port,
            "POST",
            "/api/v1/pairing/claim",
            "00" * 32,
            token="secret-token",
            payload={"code": "123456"},
        )
    assert str(exc.value) == "PAIR_CERT_CHANGED"
    assert _Handler.requests == []


def test_fake_server_cannot_get_code_or_token(tls_server, fake_server):
    real_port, real_fingerprint = tls_server
    fake_port, fake_fingerprint = fake_server
    assert fake_fingerprint != real_fingerprint

    # The phone shows the fingerprint it sees. The fake server has another one,
    # so the person does not confirm, and nothing is sent.
    seen = fetch_fingerprint("127.0.0.1", fake_port)
    assert seen == fake_fingerprint
    with pytest.raises(RuntimeError) as exc:
        claim_device("127.0.0.1", fake_port, "123456", expected_fingerprint=real_fingerprint)
    assert str(exc.value) == "PAIR_CERT_CHANGED"
    with pytest.raises(RuntimeError) as exc:
        pc_request("127.0.0.1", fake_port, "GET", "/api/v1/devices", real_fingerprint, token="tok")
    assert str(exc.value) == "PAIR_CERT_CHANGED"
    assert _Handler.requests == []

    # The same code and token work with the real PC and its fingerprint.
    assert claim_device("127.0.0.1", real_port, "123456", expected_fingerprint=real_fingerprint)
    pc_request("127.0.0.1", real_port, "GET", "/api/v1/devices", real_fingerprint, token="tok")
    assert len(_Handler.requests) == 2


def _save_pair(data_dir, port, fingerprint):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "device_token").write_text("saved-token", encoding="utf-8")
    (data_dir / "last_host").write_text("127.0.0.1", encoding="utf-8")
    (data_dir / "last_port").write_text(str(port), encoding="utf-8")
    (data_dir / "pc_cert_sha256").write_text(fingerprint, encoding="utf-8")


def test_paired_request_sends_saved_token_after_pin_check(tls_server, tmp_path):
    port, fingerprint = tls_server
    _save_pair(tmp_path, port, fingerprint)
    result = paired_request(str(tmp_path), "GET", "/api/v1/devices")
    assert result == {"items": [], "total": 0}
    assert _Handler.requests == [("GET", "/api/v1/devices", "saved-token", None)]


def test_paired_request_with_changed_certificate_sends_no_token(tls_server, fake_server, tmp_path):
    _, fake_fingerprint = fake_server
    port, _ = tls_server
    _save_pair(tmp_path, port, fake_fingerprint)
    with pytest.raises(RuntimeError) as exc:
        paired_request(str(tmp_path), "GET", "/api/v1/devices")
    assert str(exc.value) == "PAIR_CERT_CHANGED"
    assert _Handler.requests == []


def test_paired_request_before_pairing_needs_no_network(tmp_path):
    with pytest.raises(RuntimeError) as exc:
        paired_request(str(tmp_path), "GET", "/api/v1/devices")
    assert str(exc.value) == "NOT_PAIRED"


def test_fetch_fingerprint_unreachable_is_reported():
    with pytest.raises(RuntimeError) as exc:
        fetch_fingerprint("127.0.0.1", 1)
    assert str(exc.value) == "PAIR_UNREACHABLE"
