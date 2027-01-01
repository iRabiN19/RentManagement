"""Tests for GET/PUT /api/v1/settings."""

import json
from datetime import datetime

import pytest
from sqlalchemy import select

from app.db.models import AppSetting
from conftest import auth_headers

DEFAULTS = {
    "default_due_day_bs": 5,
    "remind_days": 7,
    "electricity_rate_per_unit": "15",
    "landlord_name": "",
    "landlord_address": "",
    "landlord_phone": "",
    "backup_folder": "",
    "backup_hour": 2,
    "allow_lan": False,
    "language": "ne",
}


def test_settings_requires_auth(client):
    response = client.get("/api/v1/settings")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_get_settings_returns_defaults(client, owner):
    response = client.get("/api/v1/settings", headers=auth_headers(owner["token"]))
    assert response.status_code == 200
    assert response.json() == {"settings": DEFAULTS}


def test_put_subset_updates_only_those_keys_and_get_follows(client, owner):
    headers = auth_headers(owner["token"])
    changes = {
        "default_due_day_bs": 6,
        "remind_days": 10,
        "electricity_rate_per_unit": "16.5",
        "landlord_name": "Ram Bahadur",
        "allow_lan": True,
    }
    saved = client.put("/api/v1/settings", headers=headers, json=changes)
    assert saved.status_code == 200
    expected = DEFAULTS | changes
    assert saved.json() == {"settings": expected}

    fetched = client.get("/api/v1/settings", headers=headers)
    assert fetched.json() == {"settings": expected}


def test_put_empty_object_changes_nothing(client, owner):
    headers = auth_headers(owner["token"])
    response = client.put("/api/v1/settings", headers=headers, json={})
    assert response.status_code == 200
    assert response.json() == {"settings": DEFAULTS}


def test_put_unknown_key_rejected(client, owner, db):
    response = client.put(
        "/api/v1/settings",
        headers=auth_headers(owner["token"]),
        json={"favourite_colour": "blue"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "UNKNOWN_SETTING"
    assert response.json()["error"]["params"] == {"key": "favourite_colour"}
    assert db.scalar(select(AppSetting)) is None


@pytest.mark.parametrize(
    "key,value",
    [
        ("default_due_day_bs", 0),
        ("default_due_day_bs", 31),
        ("remind_days", "ten"),
        ("electricity_rate_per_unit", "abc"),
        ("electricity_rate_per_unit", "0"),
        ("electricity_rate_per_unit", "1000.01"),
        ("allow_lan", "yes"),
    ],
)
def test_put_invalid_value_rejected(client, owner, key, value):
    response = client.put(
        "/api/v1/settings",
        headers=auth_headers(owner["token"]),
        json={key: value},
    )
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "INVALID_SETTING_VALUE"
    assert error["params"]["key"] == key
    assert error["params"]["reason"]


def test_put_validates_every_key_before_saving(client, owner, db):
    response = client.put(
        "/api/v1/settings",
        headers=auth_headers(owner["token"]),
        json={"default_due_day_bs": 6, "remind_days": 61},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_SETTING_VALUE"
    assert db.scalar(select(AppSetting)) is None


def test_stored_values_are_json_text_with_updater_and_time(client, owner, db):
    headers = auth_headers(owner["token"])
    first = client.put(
        "/api/v1/settings", headers=headers, json={"default_due_day_bs": 6, "allow_lan": True}
    )
    assert first.status_code == 200

    rows = {row.key: row for row in db.scalars(select(AppSetting)).all()}
    assert set(rows) == {"default_due_day_bs", "allow_lan"}
    assert rows["default_due_day_bs"].value == json.dumps(6)
    assert rows["allow_lan"].value == json.dumps(True)
    for row in rows.values():
        assert row.updated_by == owner["user"]["id"]
        assert row.updated_at is not None

    rows["default_due_day_bs"].updated_at = datetime(2020, 1, 1, 0, 0, 0)
    db.commit()

    second = client.put(
        "/api/v1/settings", headers=headers, json={"default_due_day_bs": 7}
    )
    assert second.status_code == 200
    db.expire_all()
    moved = db.get(AppSetting, "default_due_day_bs")
    assert moved.updated_at > datetime(2020, 1, 1, 0, 0, 0)


def test_corrupt_stored_value_falls_back_to_default(client, owner, db):
    db.add(AppSetting(key="default_due_day_bs", value="not json"))
    db.add(AppSetting(key="allow_lan", value=json.dumps("maybe")))
    db.commit()
    response = client.get("/api/v1/settings", headers=auth_headers(owner["token"]))
    assert response.status_code == 200
    assert response.json()["settings"]["default_due_day_bs"] == 5
    assert response.json()["settings"]["allow_lan"] is False


def test_settings_error_body_shape(client, owner):
    response = client.put(
        "/api/v1/settings",
        headers=auth_headers(owner["token"]),
        json={"default_due_day_bs": 31},
    )
    assert response.status_code == 400
    body = response.json()
    assert set(body) == {"error"}
    error = body["error"]
    assert set(error) == {"code", "params", "message"}
    assert error["code"] == "INVALID_SETTING_VALUE"
    assert isinstance(error["params"], dict)
    assert isinstance(error["message"], str) and error["message"]


def test_server_info_requires_auth(client):
    response = client.get("/api/v1/settings/server-info")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_server_info_returns_fields(client, owner, monkeypatch):
    import app.api.settings as settings_api

    monkeypatch.setattr(settings_api, "lan_ipv4", lambda: "192.168.1.23")
    monkeypatch.setattr(settings_api, "current_fingerprint", lambda: "ab" * 32)
    response = client.get("/api/v1/settings/server-info", headers=auth_headers(owner["token"]))
    assert response.status_code == 200
    body = response.json()
    assert body["lan_ip"] == "192.168.1.23"
    assert body["port"] is not None
    assert body["fingerprint"] == "ab" * 32
    assert body["allow_lan"] is False
    assert body["lan_bound"] is False
    assert body["server_name"]
