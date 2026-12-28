"""Tests for user management routes."""

from conftest import auth_headers

PASSWORD = "test-password-1"


def _create(client, owner_token, username, display_name="Test User"):
    return client.post(
        "/api/v1/users",
        headers=auth_headers(owner_token),
        json={"username": username, "display_name": display_name, "password": PASSWORD},
    )


def test_list_users_ordered_and_no_hash(client, owner):
    _create(client, owner["token"], "zara", "Zara")
    _create(client, owner["token"], "alice", "Alice")
    response = client.get("/api/v1/users", headers=auth_headers(owner["token"]))
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert [item["username"] for item in body["items"]] == ["alice", "owner", "zara"]
    for item in body["items"]:
        assert "password_hash" not in item
    assert "scrypt" not in response.text


def test_create_user_and_duplicate_username(client, owner):
    created = _create(client, owner["token"], "sita", "Sita")
    assert created.status_code == 201
    user = created.json()["user"]
    assert user["username"] == "sita"
    assert "password_hash" not in user
    assert "scrypt" not in created.text

    duplicate = _create(client, owner["token"], "sita", "Sita Again")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "USERNAME_TAKEN"


def test_invalid_usernames_are_validation_errors(client, owner):
    for bad_username in ("A B", "ab"):
        response = _create(client, owner["token"], bad_username)
        assert response.status_code == 422
        error = response.json()["error"]
        assert error["code"] == "VALIDATION_ERROR"
        assert "username" in error["params"]["fields"]


def test_patch_unknown_user(client, owner):
    response = client.patch(
        "/api/v1/users/999999",
        headers=auth_headers(owner["token"]),
        json={"display_name": "Ghost"},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


def test_patch_self_disable_refused(client, owner):
    response = client.patch(
        f"/api/v1/users/{owner['user']['id']}",
        headers=auth_headers(owner["token"]),
        json={"is_active": False},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "CANNOT_DISABLE_SELF"


def test_disabling_other_user_revokes_their_sessions(client, owner):
    sita = _create(client, owner["token"], "sita", "Sita").json()["user"]
    logged = client.post(
        "/api/v1/auth/login", json={"username": "sita", "password": PASSWORD}
    )
    sita_token = logged.json()["token"]

    updated = client.patch(
        f"/api/v1/users/{sita['id']}",
        headers=auth_headers(owner["token"]),
        json={"is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["user"]["is_active"] is False

    after = client.get("/api/v1/auth/me", headers=auth_headers(sita_token))
    assert after.status_code == 401


def test_reset_password_revokes_sessions_and_changes_login(client, owner):
    sita = _create(client, owner["token"], "sita", "Sita").json()["user"]
    old_token = client.post(
        "/api/v1/auth/login", json={"username": "sita", "password": PASSWORD}
    ).json()["token"]

    reset = client.post(
        f"/api/v1/users/{sita['id']}/reset-password",
        headers=auth_headers(owner["token"]),
        json={"new_password": "new-password-2"},
    )
    assert reset.status_code == 204

    old_session = client.get("/api/v1/auth/me", headers=auth_headers(old_token))
    assert old_session.status_code == 401
    old_login = client.post(
        "/api/v1/auth/login", json={"username": "sita", "password": PASSWORD}
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/v1/auth/login", json={"username": "sita", "password": "new-password-2"}
    )
    assert new_login.status_code == 200


def test_reset_password_weak_rejected(client, owner):
    sita = _create(client, owner["token"], "sita", "Sita").json()["user"]
    response = client.post(
        f"/api/v1/users/{sita['id']}/reset-password",
        headers=auth_headers(owner["token"]),
        json={"new_password": "1234567"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "WEAK_PASSWORD"
    login = client.post(
        "/api/v1/auth/login", json={"username": "sita", "password": PASSWORD}
    )
    assert login.status_code == 200


def test_reset_password_unknown_user(client, owner):
    response = client.post(
        "/api/v1/users/999999/reset-password",
        headers=auth_headers(owner["token"]),
        json={"new_password": "new-password-2"},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


def test_change_password_keeps_current_session_only(client, owner):
    other = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": owner["password"]},
    ).json()["token"]

    wrong_old = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(owner["token"]),
        json={"old_password": "not-the-password", "new_password": "new-password-2"},
    )
    assert wrong_old.status_code == 400
    assert wrong_old.json()["error"]["code"] == "WRONG_PASSWORD"

    weak = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(owner["token"]),
        json={"old_password": owner["password"], "new_password": "1234567"},
    )
    assert weak.status_code == 400
    assert weak.json()["error"]["code"] == "WEAK_PASSWORD"

    changed = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(owner["token"]),
        json={"old_password": owner["password"], "new_password": "new-password-2"},
    )
    assert changed.status_code == 204

    other_me = client.get("/api/v1/auth/me", headers=auth_headers(other))
    assert other_me.status_code == 401
    current_me = client.get("/api/v1/auth/me", headers=auth_headers(owner["token"]))
    assert current_me.status_code == 200

    old_login = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": owner["password"]},
    )
    assert old_login.status_code == 401
    new_login = client.post(
        "/api/v1/auth/login",
        json={"username": "owner", "password": "new-password-2"},
    )
    assert new_login.status_code == 200
