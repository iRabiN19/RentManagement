"""Tests for properties and units endpoints."""

from conftest import auth_headers
from phase9_helpers import make_property, make_tenant, make_unit, setup_one, start_agreement


def test_properties_require_auth(client):
    assert client.get("/api/v1/properties").status_code == 401


def test_create_and_list_property(client, owner):
    headers = auth_headers(owner["token"])
    created = client.post(
        "/api/v1/properties",
        json={"name": "Ghar 1", "address": "Ward 5, Lalitpur"},
        headers=headers,
    )
    assert created.status_code == 201
    prop = created.json()
    assert prop["name"] == "Ghar 1"
    assert prop["created_by_name"] == "Owner"
    assert prop["unit_count"] == 0 and prop["occupied_count"] == 0

    listed = client.get("/api/v1/properties", headers=headers).json()
    assert listed["total"] == 1


def test_duplicate_active_property_name_is_refused(client, owner):
    token = owner["token"]
    make_property(client, token, "Ghar 1")
    again = client.post(
        "/api/v1/properties", json={"name": "ghar 1"}, headers=auth_headers(token)
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "PROPERTY_NAME_TAKEN"


def test_edit_property_and_duplicate_check(client, owner):
    token = owner["token"]
    first = make_property(client, token, "Ghar 1")
    second = make_property(client, token, "Ghar 2")
    headers = auth_headers(token)
    updated = client.patch(
        f"/api/v1/properties/{first['id']}", json={"address": "New road"}, headers=headers
    )
    assert updated.status_code == 200 and updated.json()["address"] == "New road"
    clash = client.patch(
        f"/api/v1/properties/{second['id']}", json={"name": "Ghar 1"}, headers=headers
    )
    assert clash.status_code == 409 and clash.json()["error"]["code"] == "PROPERTY_NAME_TAKEN"
    missing = client.patch("/api/v1/properties/999", json={"name": "X"}, headers=headers)
    assert missing.status_code == 404


def test_unknown_property_is_404(client, owner):
    response = client.get(
        "/api/v1/properties/999/units", headers=auth_headers(owner["token"])
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROPERTY_NOT_FOUND"


def test_units_create_shapes_and_duplicate_label(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop = make_property(client, token)
    unit = make_unit(client, token, prop["id"], label="Flat 2B", floor="Second")
    assert unit["label"] == "Flat 2B" and unit["status"] == "vacant"
    assert unit["property_name"] == "Ghar 1"
    assert unit["tenant_name"] is None and unit["agreement_id"] is None

    dup = client.post(
        f"/api/v1/properties/{prop['id']}/units",
        json={"label": "flat 2b", "unit_type": "flat"},
        headers=headers,
    )
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "UNIT_LABEL_TAKEN"

    other = make_property(client, token, "Ghar 2")
    same_elsewhere = make_unit(client, token, other["id"], label="Flat 2B")
    assert same_elsewhere["label"] == "Flat 2B"


def test_edit_unit_and_archive_rules(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop, unit, tenant = setup_one(client, token)
    edited = client.patch(
        f"/api/v1/units/{unit['id']}",
        json={"label": "Flat 3C", "unit_type": "shop", "floor": "Ground"},
        headers=headers,
    )
    assert edited.status_code == 200 and edited.json()["unit_type"] == "shop"

    started = start_agreement(client, token, tenant["id"], unit["id"])
    assert started.status_code == 201
    assert started.json()["opening_direction"] is None
    assert started.json()["monthly_rent"] == "9000.00"

    refused = client.post(f"/api/v1/units/{unit['id']}/archive", headers=headers)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "UNIT_HAS_ACTIVE_AGREEMENT"

    prop_refused = client.post(f"/api/v1/properties/{prop['id']}/archive", headers=headers)
    assert prop_refused.status_code == 409
    assert prop_refused.json()["error"]["code"] == "PROPERTY_HAS_ACTIVE_AGREEMENT"

    units = client.get(f"/api/v1/properties/{prop['id']}/units", headers=headers).json()
    row = units["items"][0]
    assert row["status"] == "occupied"
    assert row["tenant_name"] == "Sita Sharma"
    assert row["agreement_id"] == started.json()["id"]

    vacant = client.get("/api/v1/units?status=vacant", headers=headers).json()
    assert vacant["total"] == 0
    occupied = client.get("/api/v1/units?status=occupied", headers=headers).json()
    assert occupied["total"] == 1

    terminated = client.post(
        f"/api/v1/agreements/{started.json()['id']}/terminate",
        json={"end_date_ad": "2025-05-14", "reason": "Left"},
        headers=headers,
    )
    assert terminated.status_code == 200
    after = client.get(f"/api/v1/properties/{prop['id']}/units", headers=headers).json()
    assert after["items"][0]["status"] == "vacant"
    assert client.post(f"/api/v1/units/{unit['id']}/archive", headers=headers).status_code == 200


def test_archive_property_archives_units_and_hides_by_default(client, owner):
    token = owner["token"]
    headers = auth_headers(token)
    prop = make_property(client, token)
    unit = make_unit(client, token, prop["id"])
    archived = client.post(f"/api/v1/properties/{prop['id']}/archive", headers=headers)
    assert archived.status_code == 200
    assert archived.json()["is_archived"] is True
    assert client.get("/api/v1/properties", headers=headers).json()["total"] == 0
    listed = client.get("/api/v1/properties?include_archived=true", headers=headers).json()
    assert listed["total"] == 1
    units = client.get(f"/api/v1/properties/{prop['id']}/units", headers=headers).json()
    assert units["total"] == 0
    archived_units = client.get(
        f"/api/v1/properties/{prop['id']}/units?include_archived=true", headers=headers
    ).json()
    assert archived_units["items"][0]["is_archived"] is True

    tenant = make_tenant(client, token)
    blocked = start_agreement(client, token, tenant["id"], unit["id"])
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "UNIT_ARCHIVED"
