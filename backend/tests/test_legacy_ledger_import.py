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
    Property,
    RentDue,
    Tenant,
    Unit,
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
        prop = Property(name="Old rent records")
        tenant = Tenant(full_name="Sita")
        session.add_all(
            [
                User(username="importer", display_name="Importer", password_hash="x", is_active=True),
                prop,
                tenant,
            ]
        )
        session.flush()
        session.add(Unit(property_id=prop.id, label="Page 1", unit_type="flat"))
        session.commit()

    mapping = {1: importer.PageMapping("Old rent records", "Page 1", "Sita")}
    created, already = importer.import_rows(rows, "importer", mapping)
    assert (created, already) == (2, 0)
    created, already = importer.import_rows(rows, "importer", mapping)
    assert (created, already) == (0, 2)

    with factory() as session:
        assert [p.name for p in session.scalars(select(Property)).all()] == ["Old rent records"]
        assert [u.label for u in session.scalars(select(Unit)).all()] == ["Page 1"]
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


def test_check_reports_unconfirmed_and_duplicate_months_without_writing(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "ledger.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["page", "row_no", "verified_date_bs", "verified_rent"]
        )
        writer.writeheader()
        writer.writerows(
            [
                {"page": "1", "row_no": "1", "verified_date_bs": "2082/02/22", "verified_rent": "6000"},
                {"page": "1", "row_no": "2", "verified_date_bs": "2082/02/23", "verified_rent": "6500"},
                {"page": "1", "row_no": "3", "verified_date_bs": "", "verified_rent": ""},
                {"page": "2", "row_no": "1", "verified_date_bs": "2082/03/01", "verified_rent": ""},
            ]
        )

    assert importer.check_csv(csv_path) == {
        "unconfirmed": [
            "Page 1 row 3: verified_date_bs, verified_rent",
            "Page 2 row 1: verified_rent",
        ],
        "duplicate_months": ["Page 1 2082/02: rows 1, 2"],
    }

    def fail_import(*args, **kwargs):
        raise AssertionError("check must not write to the database")

    monkeypatch.setattr(importer, "import_rows", fail_import)
    monkeypatch.setattr(sys, "argv", ["import_verified_ledger.py", str(csv_path), "--check"])
    assert importer.main() == 0
    out = capsys.readouterr().out
    assert "Unconfirmed rows: 2" in out
    assert "Duplicate-month rows: 1" in out
    assert "No data was written" in out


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


def test_mapping_matches_real_property_unit_and_tenant(tmp_path, test_engine, monkeypatch):
    csv_path = tmp_path / "ledger.csv"
    _write_csv(csv_path)
    rows, _ = importer.read_verified_rows(csv_path)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(importer, "SessionLocal", factory)
    with factory() as session:
        user = User(
            username="importer", display_name="Importer", password_hash="x", is_active=True
        )
        prop = Property(name="Real Ghar")
        session.add_all([user, prop])
        session.flush()
        unit = Unit(property_id=prop.id, label="Flat 1", unit_type="flat")
        tenant = Tenant(full_name="Sita Real")
        session.add_all([unit, tenant])
        session.commit()
        unit_id, tenant_id = unit.id, tenant.id

    mapping = {1: importer.PageMapping("Real Ghar", "Flat 1", "Sita Real")}
    created, already = importer.import_rows(rows, "importer", mapping)
    assert (created, already) == (2, 0)
    with factory() as session:
        assert [p.name for p in session.scalars(select(Property)).all()] == ["Real Ghar"]
        assert [u.label for u in session.scalars(select(Unit)).all()] == ["Flat 1"]
        assert [t.full_name for t in session.scalars(select(Tenant)).all()] == ["Sita Real"]
        agreement = session.scalars(select(Agreement)).one()
        assert (agreement.unit_id, agreement.tenant_id) == (unit_id, tenant_id)


def test_mapping_reads_columns_and_reports_bad_rows(tmp_path, test_engine, monkeypatch):
    mapping_path = tmp_path / "pages.csv"
    mapping_path.write_text(
        "page,property,unit,tenant\n1,Real Ghar,Flat 1,Sita Real\n", encoding="utf-8"
    )
    mapping = importer.read_mapping(mapping_path)
    assert mapping == {1: importer.PageMapping("Real Ghar", "Flat 1", "Sita Real")}

    mapping_path.write_text("page,property,unit,tenant\n1,Real Ghar,,Sita\n", encoding="utf-8")
    try:
        importer.read_mapping(mapping_path)
    except ValueError as exc:
        assert "missing: unit" in str(exc)
    else:
        raise AssertionError("missing unit was accepted")

    csv_path = tmp_path / "ledger.csv"
    _write_csv(csv_path)
    rows, _ = importer.read_verified_rows(csv_path)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(importer, "SessionLocal", factory)
    with factory() as session:
        session.add(
            User(username="importer", display_name="Importer", password_hash="x", is_active=True)
        )
        session.commit()
    try:
        importer.import_rows(
            rows, "importer", {1: importer.PageMapping("Missing", "Flat 1", "Sita")}
        )
    except RuntimeError as exc:
        assert "property 'Missing' was not found" in str(exc)
    else:
        raise AssertionError("missing property was accepted")
    with factory() as session:
        assert session.scalars(select(Property)).all() == []


def test_cli_requires_mapping(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "ledger.csv"
    _write_csv(csv_path)
    monkeypatch.setattr(sys, "argv", ["import_verified_ledger.py", str(csv_path)])
    assert importer.main() == 1
    out = capsys.readouterr().out
    assert "--mapping is required" in out


def test_cli_rejects_mapping_row_missing_fields(tmp_path, monkeypatch, capsys):
    csv_path = tmp_path / "ledger.csv"
    _write_csv(csv_path)
    mapping_path = tmp_path / "pages.csv"
    mapping_path.write_text("page,property,unit,tenant\n1,Real Ghar,,Sita\n", encoding="utf-8")
    monkeypatch.setattr(
        sys, "argv", ["import_verified_ledger.py", str(csv_path), "--mapping", str(mapping_path)]
    )
    assert importer.main() == 1
    out = capsys.readouterr().out
    assert "Cannot read mapping" in out
    assert "missing: unit" in out


def test_cli_rejects_missing_mapping_pages(tmp_path, test_engine, monkeypatch, capsys):
    csv_path = tmp_path / "ledger.csv"
    _write_csv(csv_path)
    mapping_path = tmp_path / "pages.csv"
    mapping_path.write_text("page,property,unit,tenant\n", encoding="utf-8")
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(importer, "SessionLocal", factory)
    monkeypatch.setattr(
        sys,
        "argv",
        ["import_verified_ledger.py", str(csv_path), "--mapping", str(mapping_path), "--apply"],
    )
    assert importer.main() == 1
    out = capsys.readouterr().out
    assert "Import failed" in out
    assert "Mapping is missing pages: 1" in out
