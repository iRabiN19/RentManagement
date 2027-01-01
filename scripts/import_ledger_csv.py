"""Import the transcribed paper ledger CSV into the staging table.

Run from the repository root:
    python scripts/import_ledger_csv.py [path-to-csv]
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.config import settings
from app.db.models import LegacyLedgerRow
from app.db.session import SessionLocal

DEFAULT_CSV = ROOT / "docs" / "rent_ledger_import_template.csv"
RAW_FIELDS = [
    "tenant_label_raw",
    "date_raw",
    "rent_raw",
    "unit_reading_raw",
    "batti_raw",
    "fohor_raw",
    "final_column_raw",
    "notes",
]
VERIFIED_FIELDS = [
    "verified_date_bs",
    "verified_rent",
    "verified_unit_reading",
    "verified_batti",
    "verified_fohor",
    "verified_by",
    "verified_at",
]


def _clean(value: str | None) -> str | None:
    return (value or "").strip() or None


def import_csv(csv_path: Path) -> int:
    stored = 0
    with csv_path.open(encoding="utf-8", newline="") as handle, SessionLocal() as session:
        for row in csv.DictReader(handle):
            page = int(row["page"])
            row_no = int(row["row_no"])
            existing = session.scalar(
                select(LegacyLedgerRow).where(
                    LegacyLedgerRow.source_page == page,
                    LegacyLedgerRow.source_row == row_no,
                )
            )
            if existing is None:
                existing = LegacyLedgerRow(source_page=page, source_row=row_no)
                session.add(existing)
            for field in RAW_FIELDS:
                setattr(existing, field, _clean(row.get(field)))
            for field in VERIFIED_FIELDS:
                value = _clean(row.get(field))
                if value:
                    setattr(existing, field, value)
            stored += 1
        session.commit()
    return stored


def main() -> int:
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not csv_path.is_file():
        print(f"CSV not found: {csv_path}")
        return 1
    database = make_url(settings.database_url).database or ""
    if not (database.endswith("_dev") or database.endswith("_test")):
        print(f"Refusing to import into '{database}': name must end with _dev or _test")
        return 1
    stored = import_csv(csv_path)
    print(f"Stored {stored} ledger rows in {database} (table legacy_ledger_rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
