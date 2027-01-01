"""HTTPS client for the PC: check the certificate fingerprint before sending anything."""

from __future__ import annotations

import hashlib
import http.client
import json
import socket
import ssl
from typing import Any

from src.storage import (
    read_last_host,
    read_last_port,
    read_pc_fingerprint,
    read_token,
)

DEFAULT_PORT = "8443"


def normalize_host(value: str) -> str:
    value = (value or "").strip()
    if "://" in value:
        value = value.split("://", 1)[1]
    value = value.split("/", 1)[0].strip()
    if ":" in value and not value.startswith("["):
        value = value.split(":", 1)[0]
    return value


def _peer_fingerprint(sock) -> str:
    der = sock.getpeercert(binary_form=True)
    return hashlib.sha256(der).hexdigest()


def fetch_fingerprint(host: str, port: str | int) -> str:
    """Read the PC certificate fingerprint from a new TLS connection."""
    try:
        context = ssl._create_unverified_context()
        with socket.create_connection((normalize_host(host), int(port)), timeout=10) as raw:
            with context.wrap_socket(raw, server_hostname=normalize_host(host)) as tls:
                return _peer_fingerprint(tls)
    except (OSError, ssl.SSLError, ValueError) as exc:
        raise RuntimeError("PAIR_UNREACHABLE") from exc


def pc_request(
    host: str,
    port: str | int,
    method: str,
    path: str,
    fingerprint: str,
    token: str | None = None,
    payload: dict | None = None,
    session_token: str | None = None,
    lang: str | None = None,
) -> dict:
    """Send one request to the PC only after its certificate matches the fingerprint.

    The code (in payload) and the device token (in X-Device-Token) are written to the
    socket only after the check passes. A TLS server with another certificate gets
    nothing; the call raises RuntimeError("PAIR_CERT_CHANGED").
    """
    host = normalize_host(host)
    port = int(str(port).strip() or DEFAULT_PORT)
    headers = {}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["X-Device-Token"] = token
    if session_token:
        headers["Authorization"] = f"Bearer {session_token}"
    if lang:
        headers["Accept-Language"] = lang
    # The PC certificate is self-signed, so a CA check cannot be used.
    # The fingerprint check below replaces it before any secret is sent.
    context = ssl._create_unverified_context()
    conn = http.client.HTTPSConnection(host, port, timeout=10, context=context)
    try:
        conn.connect()
        if _peer_fingerprint(conn.sock) != fingerprint:
            raise RuntimeError("PAIR_CERT_CHANGED")
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        raw = response.read()
    except RuntimeError:
        raise
    except (OSError, ssl.SSLError, http.client.HTTPException, ValueError) as exc:
        raise RuntimeError("PAIR_UNREACHABLE") from exc
    finally:
        conn.close()

    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        data = {}
    if response.status >= 400:
        error = data.get("error", {}) if isinstance(data, dict) else {}
        raise RuntimeError(error.get("code", "REQUEST_FAILED"))
    return data


def paired_request(
    data_dir: str,
    method: str,
    path: str,
    payload: dict | None = None,
    session_token: str | None = None,
) -> dict:
    """Send an authenticated request to the paired PC; the saved pin is always checked."""
    token = read_token(data_dir)
    host = read_last_host(data_dir)
    fingerprint = read_pc_fingerprint(data_dir)
    if not (token and host and fingerprint):
        raise RuntimeError("NOT_PAIRED")
    from src.storage import read_language

    return pc_request(
        host,
        read_last_port(data_dir) or DEFAULT_PORT,
        method,
        path,
        fingerprint,
        token=token,
        payload=payload,
        session_token=session_token,
        lang=read_language(data_dir),
    )
