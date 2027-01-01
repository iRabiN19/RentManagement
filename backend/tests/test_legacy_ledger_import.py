"""Tests for importing verified paper ledger rows into app tables."""

import csv
import sys
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models import (
    Agreement,
    LegacyLedgerRow,
    MeterReading,
    Payment,
    PaymentAllocation,
    RentDue,
    Tenant,
    User,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import import_ledger_csv as staging_importer
import import_verified_ledger as importer


def _write_csv(path: Path) -> None:
    columns = [
        "page",
        "row_no",
        "tenant_label_raw",
        "notes",
        "verified_date_bs",
        "verified_rent",
        "verified_unit_reading",
        "verified_batti",
        "verified_fohor",
    ]
    rows = [
        {
            "page": "1",
            "row_no": "1",
            "tenant_label_raw": "Sita",
            "notes": "",
            "verified_date_bs": "2082/02/22",
            "verified_rent": "6,000",
            "verified_unit_reading": "2000",
            "verified_batti": "780",
            "verified_fohor": "90",
        },
        {
            "page": "1",
            "row_no": "2",
            "tenant_label_raw": "Sita",
            "notes": "",
            "verified_date_bs": "2082/03/24",
            "verified_rent": "6000",
            "verified_unit_reading": "2050",
            "verified_batti": "950",
            "verified_fohor": "90",
        },
        {
            "page": "1",
            "row_no": "3",
            "tenant_label_raw": "Sita",
            "notes": "",
            "verified_date_bs": "",
            "verified_rent": "",
            "verified_unit_reading": "",
            "verified_batti": "",
            "verified_fohor": "",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def test_import_verified_rows_and_rerun_is_idempotent(tmp_path, test_engine, monkeypatch):
    csv_path = tmp_path / "ledger.csv"
    _write_csv(csv_path)
    rows, skipped = importer.read_verified_rows(csv_path)
    assert len(rows) == 2
    assert skipped == 1
    assert rows[0].total == Decimal("6870.00")

    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(importer, "SessionLocal", factory)
    with factory() as session:
        session.add(
            User(username="importer", display_name="Importer", password_hash="x", is_active=True)
        )
        session.commit()

    created, already = importer.import_rows(rows, "Old rent records", "importer")
    assert (created, already) == (2, 0)
    created, already = importer.import_rows(rows, "Old rent records", "importer")
    assert (created, already) == (0, 2)

    with factory() as session:
        assert len(session.scalars(select(Tenant)).all()) == 1
        assert len(session.scalars(select(Agreement)).all()) == 1
        dues = session.scalars(select(RentDue).order_by(RentDue.bs_month)).all()
        assert [(d.rent_amount, d.electricity_amount, d.waste_amount) for d in dues] == [
            (Decimal("6000.00"), Decimal("780.00"), Decimal("90.00")),
            (Decimal("6000.00"), Decimal("950.00"), Decimal("90.00")),
        ]
        readings = session.scalars(
            select(MeterReading).order_by(MeterReading.bs_month)
        ).all()
        assert [(r.previous_reading, r.new_reading, r.units_used) for r in readings] == [
            (Decimal("2000.00"), Decimal("2000.00"), Decimal("0.00")),
            (Decimal("2000.00"), Decimal("2050.00"), Decimal("50.00")),
        ]
        payments = session.scalars(select(Payment).order_by(Payment.receipt_no)).all()
        assert [p.receipt_no for p in payments] == ["LEGACY-01-001", "LEGACY-01-002"]
        assert [p.total_amount for p in payments] == [Decimal("6870.00"), Decimal("7040.00")]
        assert len(session.scalars(select(PaymentAllocation)).all()) == 2


def test_import_rejects_unverified_mark(tmp_path):
    csv_path = tmp_path / "bad.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["page", "row_no", "verified_date_bs", "verified_rent"],
        )
        writer.writeheader()
        writer.writerow(
            {"page": "1", "row_no": "1", "verified_date_bs": "2082/02/22", "verified_rent": "6000?"}
        )
    try:
        importer.read_verified_rows(csv_path)
    except ValueError as exc:
        assert "unverified mark" in str(exc)
    else:
        raise AssertionError("unverified amount was accepted")


def test_staging_import_rerun_updates_without_duplicates_and_keeps_verified(
    tmp_path, test_engine, monkeypatch
):
    csv_path = tmp_path / "ledger.csv"
    columns = [
        "page",
        "row_no",
        "tenant_label_raw",
        "date_raw",
        "rent_raw",
        "verified_date_bs",
        "verified_rent",
        "verified_unit_reading",
        "verified_batti",
        "verified_fohor",
        "verified_by",
        "verified_at",
    ]

    def write_csv(rent_raw: str, verified_rent: str) -> None:
        with csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerow(
                {
                    "page": 1,
                    "row_no": 1,
                    "tenant_label_raw": "Sita",
                    "date_raw": "2082/02/22",
                    "rent_raw": rent_raw,
                    "verified_date_bs": "2082/02/22",
                    "verified_rent": verified_rent,
                    "verified_unit_reading": "2000",
                    "verified_batti": "780",
                    "verified_fohor": "90",
                    "verified_by": "Owner",
                    "verified_at": "2027-01-01T10:00:00",
                }
            )
            writer.writerow(
                {
                    "page": 1,
                    "row_no": 2,
                    "tenant_label_raw": "Sita",
                    "date_raw": "2082/03/24",
                    "rent_raw": "6,000?",
                    "verified_date_bs": "",
                    "verified_rent": "",
                    "verified_unit_reading": "",
                    "verified_batti": "",
                    "verified_fohor": "",
                    "verified_by": "",
                    "verified_at": "",
                }
            )

    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(staging_importer, "SessionLocal", factory)

    write_csv("6,000?", "6000")
    assert staging_importer.import_csv(csv_path) == 2
    write_csv("6,100?", "")
    assert staging_importer.import_csv(csv_path) == 2

    with factory() as session:
        rows = session.scalars(select(LegacyLedgerRow).order_by(LegacyLedgerRow.source_row)).all()
        assert len(rows) == 2
        first = rows[0]
        assert first.rent_raw == "6,100?"
        assert first.verified_date_bs == "2082/02/22"
        assert first.verified_rent == "6000"
        assert first.verified_unit_reading == "2000"
        assert first.verified_batti == "780"
        assert first.verified_fohor == "90"
        assert first.verified_by == "Owner"
        assert first.verified_at == "2027-01-01T10:00:00"
        assert rows[1].verified_date_bs is None
