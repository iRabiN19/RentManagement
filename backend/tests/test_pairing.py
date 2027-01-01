"""Pairing session tests: code, LAN address and port."""

from sqlalchemy import select

from app.api import pairing
from app.db.models import PairingCode
from conftest import auth_headers


def test_create_pairing_session_returns_lan_address_and_port(client, owner, monkeypatch):
    monkeypatch.setattr(pairing, "lan_ipv4", lambda: "192.168.1.23")
    monkeypatch.setattr(pairing, "current_fingerprint", lambda: "ab" * 32)
    response = client.post(
        "/api/v1/pairing/sessions", headers=auth_headers(owner["token"])
    )
    assert response.status_code == 201
    body = response.json()
    assert body["host"] == "192.168.1.23"
    # The test client URL has no port number; HTTPS default port is used.
    assert body["port"] == 443
    assert body["fingerprint"] == "ab" * 32
    assert len(body["code"]) == 6 and body["code"].isdigit()
    assert body["expires_at"]


def test_create_pairing_session_without_lan_address(client, owner, monkeypatch, db):
    monkeypatch.setattr(pairing, "lan_ipv4", lambda: None)
    response = client.post(
        "/api/v1/pairing/sessions", headers=auth_headers(owner["token"])
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "NO_LAN_ADDRESS"
    assert db.scalar(select(PairingCode)) is None

