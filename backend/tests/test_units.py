"""Tests for unit list endpoint filters."""

from conftest import auth_headers
from phase9_helpers import make_property, make_unit


def test_units_requires_auth(client):
    assert client.get("/api/v1/units").status_code == 401


def test_units_filter_by_property_and_status(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop_a = make_property(client, token, "A")
    prop_b = make_property(client, token, "B")
    make_unit(client, token, prop_a["id"], label="A1")
    make_unit(client, token, prop_b["id"], label="B1")
    all_units = client.get("/api/v1/units", headers=headers).json()
    assert all_units["total"] == 2
    only_a = client.get(
        f"/api/v1/units?property_id={prop_a['id']}", headers=headers
    ).json()
    assert only_a["total"] == 1 and only_a["items"][0]["label"] == "A1"
    missing = client.get("/api/v1/units?property_id=999", headers=headers)
    assert missing.status_code == 404
