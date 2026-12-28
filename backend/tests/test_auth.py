"""Tests for setup, login, sessions, throttling and password hashing."""

import logging
import time
from datetime import timedelta

from sqlalchemy import select

from app.api.auth import get_throttle
from app.db.base import utcnow
from app.db.models import User, UserSession
from app.security.passwords import DUMMY_PASSWORD_HASH, hash_password, verify_password
from app.security.throttle import LoginThrottle
from app.security.tokens import hash_token
from conftest import auth_headers


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_setup_owner_once_and_second_refused(client):
    response = client.post(
        "/api/v1/setup/owner",
        json={"username": "ram", "display_name": "Ram", "password": "test-password-1"},
    )
    assert response.status_code == 201
    user = response.json()["user"]
    assert user["username"] == "ram"
    assert "password_hash" not in user
    assert "test-password-1" not in response.text

    again = client.post(
        "/api/v1/setup/owner",
        json={"username": "other", "display_name": "Other", "password": "test-password-1"},
    )
    assert again.status_code == 403
    assert again.json()["error"]["code"] == "SETUP_ALREADY_DONE"


def test_login_me_and_missing_or_garbage_token(client, owner):
    me = client.get("/api/v1/auth/me", headers=auth_headers(owner["token"]))
    assert me.status_code == 200
    assert me.json()["user"]["username"] == "owner"

    missing = client.get("/api/v1/auth/me")
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "NOT_AUTHENTICATED"

    garbage = client.get("/api/v1/auth/me", headers=auth_headers("not-a-real-token"))
    assert garbage.status_code == 401
    assert garbage.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_wrong_password_and_unknown_user_are_identical(client, owner):
    wrong = client.post(
        "/api/v1/auth/login", json={"username": "owner", "password": "wrong-password"}
    )
    unknown = client.post(
        "/api/v1/auth/login", json={"username": "nobody", "password": "wrong-password"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert wrong.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_throttle_and_reset(client, owner):
    clock = FakeClock()
    throttle = LoginThrottle(clock=clock)
    client.app.dependency_overrides[get_throttle] = lambda: throttle

    for _ in range(5):
        failed = client.post(
            "/api/v1/auth/login", json={"username": "owner", "password": "wrong-password"}
        )
        assert failed.status_code == 401

    limited = client.post(
        "/api/v1/auth/login", json={"username": "owner", "password": "wrong-password"}
    )
    assert limited.status_code == 429
    error = limited.json()["error"]
    assert error["code"] == "RATE_LIMITED"
    assert error["params"]["retry_after_seconds"] > 0

    clock.now += 61
    ok = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": owner["password"]},
    )
    assert ok.status_code == 200

    # Successful login cleared the counter: five more failures are allowed.
    for _ in range(5):
        failed = client.post(
            "/api/v1/auth/login", json={"username": "owner", "password": "wrong-password"}
        )
        assert failed.status_code == 401


def test_inactive_user_login_disabled(client, owner, db):
    user = db.scalar(select(User).where(User.username == "owner"))
    user.is_active = False
    db.commit()
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": owner["password"]},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "USER_DISABLED"


def test_logout_revokes_session(client, owner, db):
    response = client.post("/api/v1/auth/logout", headers=auth_headers(owner["token"]))
    assert response.status_code == 204
    after = client.get("/api/v1/auth/me", headers=auth_headers(owner["token"]))
    assert after.status_code == 401
    row = db.scalar(select(UserSession))
    assert row is not None
    assert row.revoked_at is not None


def test_expired_session_returns_session_expired(client, owner, db):
    token = "expired-session-token"
    db.add(
        UserSession(
            user_id=owner["user"]["id"],
            token_hash=hash_token(token),
            created_at=utcnow() - timedelta(days=31),
            expires_at=utcnow() - timedelta(days=1),
        )
    )
    db.commit()
    response = client.get("/api/v1/auth/me", headers=auth_headers(token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "SESSION_EXPIRED"


def test_password_hash_format_and_verify():
    stored = hash_password("correct horse")
    parts = stored.split("$")
    assert len(parts) == 6
    assert parts[0] == "scrypt"
    assert parts[1:4] == ["16384", "8", "1"]
    assert len(parts[4]) == 32
    assert len(parts[5]) == 64
    assert verify_password("correct horse", stored) is True
    assert verify_password("wrong", stored) is False
    assert hash_password("correct horse") != stored


def test_password_boundary_seven_rejected_eight_accepted(client, owner):
    rejected = client.post(
        "/api/v1/users",
        headers=auth_headers(owner["token"]),
        json={"username": "sita", "display_name": "Sita", "password": "1234567"},
    )
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "WEAK_PASSWORD"

    accepted = client.post(
        "/api/v1/users",
        headers=auth_headers(owner["token"]),
        json={"username": "sita", "display_name": "Sita", "password": "12345678"},
    )
    assert accepted.status_code == 201
    logged = client.post(
        "/api/v1/auth/login", json={"username": "sita", "password": "12345678"}
    )
    assert logged.status_code == 200


def test_unknown_username_runs_dummy_hash_check(client, owner, monkeypatch):
    import app.api.auth as auth_module

    real_verify = auth_module.verify_password
    checked_hashes = []

    def slow_verify(password, stored):
        checked_hashes.append(stored)
        time.sleep(0.05)
        return real_verify(password, stored)

    monkeypatch.setattr(auth_module, "verify_password", slow_verify)

    started = time.perf_counter()
    wrong = client.post(
        "/api/v1/auth/login", json={"username": "owner", "password": "wrong-password"}
    )
    wrong_elapsed = time.perf_counter() - started

    started = time.perf_counter()
    unknown = client.post(
        "/api/v1/auth/login", json={"username": "nobody", "password": "wrong-password"}
    )
    unknown_elapsed = time.perf_counter() - started

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert checked_hashes[1] == DUMMY_PASSWORD_HASH
    assert wrong_elapsed >= 0.05
    assert unknown_elapsed >= 0.05


def test_passwords_never_appear_in_logs_or_responses(client, owner, caplog):
    secret = "Log-Secret-Pass-1"
    with caplog.at_level(logging.DEBUG):
        bad = client.post(
            "/api/v1/auth/login", json={"username": "owner", "password": secret}
        )
        good = client.post(
            "/api/v1/auth/login",
            json={"username": "owner", "password": owner["password"]},
        )
        created = client.post(
            "/api/v1/users",
            headers=auth_headers(owner["token"]),
            json={"username": "sita", "display_name": "Sita", "password": secret},
        )
        reset = client.post(
            f"/api/v1/users/{created.json()['user']['id']}/reset-password",
            headers=auth_headers(owner["token"]),
            json={"new_password": secret},
        )
    assert bad.status_code == 401
    assert good.status_code == 200
    assert created.status_code == 201
    assert reset.status_code == 204
    for text in (caplog.text, bad.text, good.text, created.text):
        assert secret not in text
        assert owner["password"] not in text
        assert "scrypt$" not in text


def test_stored_token_hash_and_password_hash(client, owner, db):
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": owner["password"]},
    )
    token = response.json()["token"]
    session_row = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_token(token))
    )
    assert session_row is not None
    assert len(session_row.token_hash) == 64
    assert all(c in "0123456789abcdef" for c in session_row.token_hash)
    assert session_row.token_hash != token

    user = db.scalar(select(User).where(User.username == "owner"))
    assert user.password_hash != owner["password"]
    assert user.password_hash.startswith("scrypt$")
