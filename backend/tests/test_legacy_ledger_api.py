"""API tests for reviewing and verifying legacy ledger rows."""

from app.db.models import LegacyLedgerRow


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed(db):
    db.add_all(
        [
            LegacyLedgerRow(
                source_page=1,
                source_row=1,
                tenant_label_raw="सुजु",
                date_raw="2082/02/22",
                rent_raw="6,000?",
                notes="unclear",
            ),
            LegacyLedgerRow(
                source_page=1,
                source_row=2,
                tenant_label_raw="सुजु",
                date_raw="2082/03/24",
                rent_raw="6,000?",
                verified_date_bs="2082/03/24",
                verified_rent="6000",
            ),
            LegacyLedgerRow(
                source_page=2,
                source_row=1,
                tenant_label_raw="विमला",
                date_raw="2082/02/29",
                rent_raw="9,500?",
            ),
        ]
    )
    db.commit()


def test_list_legacy_rows_shows_summary_and_raw_values(client, owner, db):
    _seed(db)
    response = client.get("/api/v1/legacy-ledger", headers=auth_headers(owner["token"]))
    assert response.status_code == 200
    body = response.json()
    assert body["summary"] == {"total": 3, "confirmed": 1, "unconfirmed": 2}
    assert body["pages"] == [1, 2]
    first = body["items"][0]
    assert first["rent_raw"] == "6,000?"
    assert first["verified_rent"] is None
    assert first["confirmed"] is False
    assert body["items"][1]["confirmed"] is True

    unconfirmed = client.get(
        "/api/v1/legacy-ledger",
        params={"status": "unconfirmed"},
        headers=auth_headers(owner["token"]),
    ).json()
    assert unconfirmed["total"] == 2
    assert all(item["confirmed"] is False for item in unconfirmed["items"])

    page2 = client.get(
        "/api/v1/legacy-ledger",
        params={"page": 2},
        headers=auth_headers(owner["token"]),
    ).json()
    assert [item["tenant_label_raw"] for item in page2["items"]] == ["विमला"]


def test_patch_legacy_row_saves_verified_values_and_marks_confirmed(client, owner, db):
    _seed(db)
    listed = client.get("/api/v1/legacy-ledger", headers=auth_headers(owner["token"])).json()
    row_id = listed["items"][0]["id"]
    response = client.patch(
        f"/api/v1/legacy-ledger/{row_id}",
        json={
            "verified_date_bs": "2082/02/22",
            "verified_rent": "6,000",
            "verified_unit_reading": "2003.3",
            "verified_batti": "780",
            "verified_fohor": "90",
        },
        headers=auth_headers(owner["token"]),
    )
    assert response.status_code == 200
    body = response.json()
    assert body["confirmed"] is True
    assert body["rent_raw"] == "6,000?"
    assert body["verified_rent"] == "6,000"
    assert body["verified_by"] == "Owner"
    assert body["verified_at"]
    assert body["verified_date_bs"] == "2082/02/22"

    after = client.get("/api/v1/legacy-ledger", headers=auth_headers(owner["token"])).json()
    assert after["summary"] == {"total": 3, "confirmed": 2, "unconfirmed": 1}

    partial = client.patch(
        f"/api/v1/legacy-ledger/{row_id}",
        json={"verified_rent": "6500"},
        headers=auth_headers(owner["token"]),
    ).json()
    assert partial["verified_date_bs"] == "2082/02/22"
    assert partial["verified_rent"] == "6500"
    assert partial["verified_unit_reading"] == "2003.3"
    assert partial["verified_by"] == "Owner"

    cleared = client.patch(
        f"/api/v1/legacy-ledger/{row_id}",
        json={
            "verified_date_bs": "",
            "verified_rent": None,
            "verified_unit_reading": None,
            "verified_batti": None,
            "verified_fohor": None,
        },
        headers=auth_headers(owner["token"]),
    ).json()
    assert cleared["confirmed"] is False
    assert cleared["verified_date_bs"] is None
    assert cleared["verified_unit_reading"] is None
    assert cleared["verified_by"] is None
    assert cleared["verified_at"] is None


def test_patch_legacy_row_rejects_bad_values(client, owner, db):
    _seed(db)
    listed = client.get("/api/v1/legacy-ledger", headers=auth_headers(owner["token"])).json()
    row_id = listed["items"][0]["id"]
    bad_date = client.patch(
        f"/api/v1/legacy-ledger/{row_id}",
        json={"verified_date_bs": "2082/02/99", "verified_rent": "6000"},
        headers=auth_headers(owner["token"]),
    )
    assert bad_date.status_code == 422
    assert bad_date.json()["error"]["code"] == "VALIDATION_ERROR"
    assert bad_date.json()["error"]["params"]["fields"] == ["verified_date_bs"]

    bad_rent = client.patch(
        f"/api/v1/legacy-ledger/{row_id}",
        json={"verified_date_bs": "2082/02/22", "verified_rent": "6000?"},
        headers=auth_headers(owner["token"]),
    )
    assert bad_rent.status_code == 422
    assert bad_rent.json()["error"]["params"]["fields"] == ["verified_rent"]

    missing = client.patch(
        "/api/v1/legacy-ledger/99999",
        json={"verified_rent": "6000"},
        headers=auth_headers(owner["token"]),
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "LEGACY_ROW_NOT_FOUND"

    unauth = client.get("/api/v1/legacy-ledger")
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "NOT_AUTHENTICATED"
