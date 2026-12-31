"""Phone login tests: saved device token plus pinned certificate, then /auth/me."""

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
from src.views.login_view import (
    current_user_phone,
    error_label_key,
    login_phone,
    logout_phone,
)


class _Handler(BaseHTTPRequestHandler):
    requests = []

    def _record(self, method):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else None
        type(self).requests.append(
            {
                "method": method,
                "path": self.path,
                "device": self.headers.get("X-Device-Token"),
                "authorization": self.headers.get("Authorization"),
                "body": body,
            }
        )

    def _reply(self, status, data):
        raw = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        self._record("POST")
        if self.path == "/api/v1/auth/login":
            self._reply(200, {"token": "session-1", "user": {"display_name": "Owner"}})
        elif self.path == "/api/v1/auth/logout":
            self.send_response(204)
            self.end_headers()
        else:
            self._reply(404, {"error": {"code": "HTTP_ERROR", "params": {}}})

    def do_GET(self):
        self._record("GET")
        if self.path == "/api/v1/auth/me":
            self._reply(200, {"user": {"display_name": "Owner", "username": "demo"}})
        else:
            self._reply(404, {"error": {"code": "HTTP_ERROR", "params": {}}})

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


def _save_pair(data_dir, port, fingerprint):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "device_token").write_text("device-token-1", encoding="utf-8")
    (data_dir / "last_host").write_text("127.0.0.1", encoding="utf-8")
    (data_dir / "last_port").write_text(str(port), encoding="utf-8")
    (data_dir / "pc_cert_sha256").write_text(fingerprint, encoding="utf-8")


def test_login_uses_device_token_and_session_for_me(tls_server, tmp_path):
    port, fingerprint = tls_server
    _save_pair(tmp_path, port, fingerprint)
    result = login_phone(str(tmp_path), "demo", "secret-pass")
    assert result["token"] == "session-1"
    assert result["user"]["display_name"] == "Owner"
    assert _Handler.requests[0] == {
        "method": "POST",
        "path": "/api/v1/auth/login",
        "device": "device-token-1",
        "authorization": None,
        "body": {"username": "demo", "password": "secret-pass"},
    }
    assert _Handler.requests[1] == {
        "method": "GET",
        "path": "/api/v1/auth/me",
        "device": "device-token-1",
        "authorization": "Bearer session-1",
        "body": None,
    }
    assert (tmp_path / "session_token").read_text(encoding="utf-8") == "session-1"


def test_saved_session_reads_current_user(tls_server, tmp_path):
    port, fingerprint = tls_server
    _save_pair(tmp_path, port, fingerprint)
    login_phone(str(tmp_path), "demo", "secret-pass")
    _Handler.requests = []
    user = current_user_phone(str(tmp_path))
    assert user == {"display_name": "Owner", "username": "demo"}
    assert _Handler.requests[0]["authorization"] == "Bearer session-1"
    assert _Handler.requests[0]["device"] == "device-token-1"


def test_logout_sends_session_and_deletes_it(tls_server, tmp_path):
    port, fingerprint = tls_server
    _save_pair(tmp_path, port, fingerprint)
    login_phone(str(tmp_path), "demo", "secret-pass")
    logout_phone(str(tmp_path))
    assert _Handler.requests[-1]["path"] == "/api/v1/auth/logout"
    assert _Handler.requests[-1]["authorization"] == "Bearer session-1"
    assert not (tmp_path / "session_token").exists()
    assert current_user_phone(str(tmp_path)) is None


def test_login_before_pairing_raises_not_paired(tmp_path):
    with pytest.raises(RuntimeError) as exc:
        login_phone(str(tmp_path), "demo", "secret-pass")
    assert str(exc.value) == "NOT_PAIRED"


def test_login_error_codes_have_labels():
    assert error_label_key("INVALID_CREDENTIALS") == "login.error.credentials"
    assert error_label_key("DEVICE_REVOKED") == "login.error.revoked"
    assert error_label_key("SOMETHING_ELSE") == "login.error.generic"
