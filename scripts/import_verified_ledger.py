"""Import verified paper ledger rows into tenants, agreements, dues, readings and payments.

The CSV is the rent ledger template. Only rows with verified values are imported.
Run without --apply to check the rows and see a summary:

    python scripts/import_verified_ledger.py [path-to-csv] [--apply]

To report unconfirmed rows and duplicate months without writing anything, use --check:

    python scripts/import_verified_ledger.py ledger.csv --check

To import, pass a mapping CSV with columns `page,property,unit,tenant` and --mapping:

    python scripts/import_verified_ledger.py ledger.csv --mapping pages.csv --apply

Every page in the ledger must exist in the mapping. The property name, unit
label and tenant full name must already exist in the app.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.config import settings
from app.db.models import (
    Agreement,
    MeterReading,
    Payment,
    PaymentAllocation,
    Property,
    RentDue,
    Tenant,
    Unit,
    User,
)
from app.db.session import SessionLocal
from rentcore.bs_calendar import bs_to_ad
from rentcore.errors import RuleViolation
from rentcore.money import to_money

DEFAULT_CSV = ROOT / "docs" / "rent_ledger_import_template.csv"
DATE_RE = re.compile(r"^(\d{4})/(\d{1,2})/(\d{1,2})$")
UNVERIFIED_MARKS = ("?", "~", "[", "]", "—", "–")


@dataclass
class PageMapping:
    property_name: str
    unit_label: str
    tenant_name: str


@dataclass
class LedgerRow:
    page: int
    row_no: int
    bs_year: int
    bs_month: int
    bs_day: int
    payment_date_ad: date
    rent: Decimal
    unit_reading: Decimal | None
    batti: Decimal | None
    fohor: Decimal | None
    notes: str | None

    @property
    def total(self) -> Decimal:
        return to_money(self.rent + (self.batti or 0) + (self.fohor or 0))

    @property
    def receipt_no(self) -> str:
        return f"LEGACY-{self.page:02d}-{self.row_no:03d}"


def read_mapping(csv_path: Path) -> dict[int, PageMapping]:
    mappings: dict[int, PageMapping] = {}
    with csv_path.open(encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            page_text = (raw.get("page") or "").strip()
            try:
                page = int(page_text)
            except ValueError as exc:
                raise ValueError(f"Mapping page must be a number: {page_text!r}") from exc
            if page in mappings:
                raise ValueError(f"Mapping has more than one row for page {page}")
            values = {
                key: (raw.get(key) or "").strip()
                for key in ("property", "unit", "tenant")
            }
            missing = [key for key, value in values.items() if not value]
            if missing:
                raise ValueError(f"Mapping page {page} is missing: {', '.join(missing)}")
            mappings[page] = PageMapping(
                property_name=values["property"],
                unit_label=values["unit"],
                tenant_name=values["tenant"],
            )
    return mappings


def _parse_money(raw: str, field: str, row: str) -> Decimal | None:
    text = raw.strip().replace(",", "")
    if not text:
        return None
    if any(mark in text for mark in UNVERIFIED_MARKS):
        raise ValueError(f"{row}: {field} still has an unverified mark: {raw!r}")
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{row}: {field} is not a valid number: {raw!r}") from exc
    if value < 0:
        raise ValueError(f"{row}: {field} cannot be negative")
    return to_money(value)


def read_verified_rows(csv_path: Path) -> tuple[list[LedgerRow], int]:
    rows: list[LedgerRow] = []
    skipped = 0
    with csv_path.open(encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            page_text = (raw.get("page") or "").strip()
            row_text = (raw.get("row_no") or "").strip()
            where = f"page {page_text} row {row_text}"
            date_raw = (raw.get("verified_date_bs") or "").strip()
            rent_raw = (raw.get("verified_rent") or "").strip()
            if not date_raw and not rent_raw:
                skipped += 1
                continue
            if not date_raw or not rent_raw:
                raise ValueError(f"{where}: verified_date_bs and verified_rent are both required")
            match = DATE_RE.match(date_raw)
            if not match:
                raise ValueError(f"{where}: verified_date_bs must be YYYY/MM/DD, got {date_raw!r}")
            bs_year, bs_month, bs_day = (int(part) for part in match.groups())
            try:
                payment_date_ad = bs_to_ad(bs_year, bs_month, bs_day)
            except RuleViolation as exc:
                raise ValueError(f"{where}: invalid BS date {date_raw!r}") from exc
            rent = _parse_money(rent_raw, "verified_rent", where)
            if rent is None or rent <= 0:
                raise ValueError(f"{where}: verified_rent must be greater than zero")
            try:
                page = int(page_text)
                row_no = int(row_text)
            except ValueError as exc:
                raise ValueError(f"{where}: page and row_no must be numbers") from exc
            rows.append(
                LedgerRow(
                    page=page,
                    row_no=row_no,
                    bs_year=bs_year,
                    bs_month=bs_month,
                    bs_day=bs_day,
                    payment_date_ad=payment_date_ad,
                    rent=rent,
                    unit_reading=_parse_money(
                        raw.get("verified_unit_reading") or "", "verified_unit_reading", where
                    ),
                    batti=_parse_money(raw.get("verified_batti") or "", "verified_batti", where),
                    fohor=_parse_money(raw.get("verified_fohor") or "", "verified_fohor", where),
                    notes=(raw.get("notes") or "").strip() or None,
                )
            )
    _validate_rows(rows)
    return rows, skipped


def check_csv(csv_path: Path) -> dict[str, list[str]]:
    unconfirmed: list[str] = []
    month_rows: dict[tuple[str, int, int], list[str]] = {}
    with csv_path.open(encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            page_text = (raw.get("page") or "").strip()
            row_text = (raw.get("row_no") or "").strip()
            date_raw = (raw.get("verified_date_bs") or "").strip()
            rent_raw = (raw.get("verified_rent") or "").strip()
            missing = [
                field
                for field, value in (("verified_date_bs", date_raw), ("verified_rent", rent_raw))
                if not value
            ]
            if missing:
                unconfirmed.append(f"Page {page_text} row {row_text}: {', '.join(missing)}")
            match = DATE_RE.match(date_raw) if date_raw else None
            if match:
                year, month, _ = (int(part) for part in match.groups())
                month_rows.setdefault((page_text, year, month), []).append(row_text)
    duplicate_months = [
        f"Page {page} {year}/{month:02d}: rows {', '.join(rows)}"
        for (page, year, month), rows in month_rows.items()
        if len(rows) > 1
    ]
    return {"unconfirmed": unconfirmed, "duplicate_months": duplicate_months}


def _validate_rows(rows: list[LedgerRow]) -> None:
    seen_keys: set[tuple[int, int]] = set()
    seen_months: set[tuple[int, int, int]] = set()
    for row in rows:
        key = (row.page, row.row_no)
        if key in seen_keys:
            raise ValueError(f"Duplicate page/row in CSV: page {row.page} row {row.row_no}")
        seen_keys.add(key)
        month_key = (row.page, row.bs_year, row.bs_month)
        if month_key in seen_months:
            raise ValueError(
                f"Page {row.page} has more than one verified row for "
                f"{row.bs_year}/{row.bs_month:02d}. Keep one row per month."
            )
        seen_months.add(month_key)


def _group_by_page(rows: list[LedgerRow]) -> dict[int, list[LedgerRow]]:
    groups: dict[int, list[LedgerRow]] = {}
    for row in rows:
        groups.setdefault(row.page, []).append(row)
    for page_rows in groups.values():
        page_rows.sort(key=lambda r: (r.payment_date_ad, r.row_no))
    return groups


def import_rows(
    rows: list[LedgerRow],
    owner_username: str,
    mapping: dict[int, PageMapping],
) -> tuple[int, int]:
    database = make_url(settings.database_url).database or ""
    if not (database.endswith("_dev") or database.endswith("_test")):
        raise RuntimeError(f"Refusing to import into '{database}': name must end with _dev or _test")

    groups = _group_by_page(rows)
    missing = sorted(set(groups) - set(mapping))
    if missing:
        raise RuntimeError(
            "Mapping is missing pages: " + ", ".join(str(page) for page in missing)
        )

    created = 0
    already = 0
    with SessionLocal() as session:
        owner = session.scalar(
            select(User).where(User.username == owner_username, User.is_active.is_(True))
        )
        if owner is None:
            raise RuntimeError(f"Active user '{owner_username}' was not found")

        for page, page_rows in groups.items():
            target = mapping[page]
            prop = session.scalar(
                select(Property).where(Property.name == target.property_name)
            )
            if prop is None:
                raise RuntimeError(
                    f"Page {page}: property '{target.property_name}' was not found"
                )
            unit = session.scalar(
                select(Unit).where(
                    Unit.property_id == prop.id, Unit.label == target.unit_label
                )
            )
            if unit is None:
                raise RuntimeError(
                    f"Page {page}: unit '{target.unit_label}' was not found in property '{target.property_name}'"
                )
            tenants = session.scalars(
                select(Tenant).where(Tenant.full_name == target.tenant_name)
            ).all()
            if not tenants:
                raise RuntimeError(
                    f"Page {page}: tenant '{target.tenant_name}' was not found"
                )
            if len(tenants) > 1:
                raise RuntimeError(
                    f"Page {page}: more than one tenant is named '{target.tenant_name}'"
                )
            tenant = tenants[0]

            agreement = session.scalar(
                select(Agreement)
                .where(Agreement.tenant_id == tenant.id, Agreement.unit_id == unit.id)
                .order_by(Agreement.id)
            )
            first = page_rows[0]
            if agreement is None:
                agreement = Agreement(
                    tenant_id=tenant.id,
                    unit_id=unit.id,
                    start_date_ad=first.payment_date_ad,
                    due_day_bs=max(1, min(first.bs_day, 30)),
                    monthly_rent=first.rent,
                    deposit_amount=to_money(0),
                    status="active",
                    opening_direction="owes",
                    opening_amount=to_money(0),
                    opening_credit_remaining=to_money(0),
                    electricity_enabled=any(
                        r.unit_reading is not None or (r.batti or 0) > 0 for r in page_rows
                    ),
                    electricity_start_reading=next(
                        (r.unit_reading for r in page_rows if r.unit_reading is not None), None
                    ),
                    water_enabled=False,
                    water_amount=to_money(0),
                    waste_enabled=any((r.fohor or 0) > 0 for r in page_rows),
                    waste_amount=to_money(0),
                    created_by=owner.id,
                )
                session.add(agreement)
                session.flush()

            previous_reading = agreement.electricity_start_reading

            for row in page_rows:
                if session.scalar(select(Payment.id).where(Payment.receipt_no == row.receipt_no)):
                    already += 1
                    continue
                due = session.scalar(
                    select(RentDue).where(
                        RentDue.agreement_id == agreement.id,
                        RentDue.bs_year == row.bs_year,
                        RentDue.bs_month == row.bs_month,
                    )
                )
                if due is not None:
                    raise RuntimeError(
                        f"Page {row.page} row {row.row_no}: a due already exists for "
                        f"{row.bs_year}/{row.bs_month:02d} on agreement {agreement.id}"
                    )
                due = RentDue(
                    agreement_id=agreement.id,
                    bs_year=row.bs_year,
                    bs_month=row.bs_month,
                    due_date_ad=row.payment_date_ad,
                    rent_amount=row.rent,
                    electricity_amount=row.batti or to_money(0),
                    water_amount=to_money(0),
                    waste_amount=row.fohor or to_money(0),
                    opening_applied=to_money(0),
                )
                session.add(due)
                session.flush()

                if row.unit_reading is not None:
                    previous = previous_reading if previous_reading is not None else row.unit_reading
                    new_reading = to_money(row.unit_reading)
                    units = to_money(max(new_reading - previous, Decimal("0")))
                    reading = MeterReading(
                        agreement_id=agreement.id,
                        bs_year=row.bs_year,
                        bs_month=row.bs_month,
                        previous_reading=to_money(previous),
                        new_reading=new_reading,
                        units_used=units,
                        rate_per_unit=to_money(0),
                        amount=row.batti or to_money(0),
                        recorded_offline=False,
                        entered_by=owner.id,
                    )
                    session.add(reading)
                    session.flush()
                    due.meter_reading_id = reading.id
                    previous_reading = new_reading

                payment = Payment(
                    receipt_no=row.receipt_no,
                    bs_receipt_year=row.bs_year,
                    receipt_seq=row.row_no,
                    agreement_id=agreement.id,
                    payment_date_ad=row.payment_date_ad,
                    total_amount=row.total,
                    method="cash",
                    note=row.notes,
                    received_by=owner.id,
                    recorded_offline=False,
                )
                session.add(payment)
                session.flush()
                session.add(
                    PaymentAllocation(
                        payment_id=payment.id,
                        rent_due_id=due.id,
                        amount=row.total,
                    )
                )
                created += 1

        session.commit()
    return created, already


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv_path", nargs="?", default=str(DEFAULT_CSV))
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true", help="write the verified rows to the database")
    action.add_argument(
        "--check",
        action="store_true",
        help="report unconfirmed rows and duplicate months without writing",
    )
    parser.add_argument("--owner", default="ram", help="username that receives the imported records")
    parser.add_argument(
        "--mapping",
        help="CSV with page,property,unit,tenant columns for existing records",
    )
    args = parser.parse_args()

    csv_path = Path(args.csv_path)
    if not csv_path.is_file():
        print(f"CSV not found: {csv_path}")
        return 1
    if args.check:
        report = check_csv(csv_path)
        print(f"Unconfirmed rows: {len(report['unconfirmed'])}")
        for line in report["unconfirmed"]:
            print(f"  {line}")
        print(f"Duplicate-month rows: {len(report['duplicate_months'])}")
        for line in report["duplicate_months"]:
            print(f"  {line}")
        print("Check only. No data was written.")
        return 0
    if not args.mapping:
        print("Cannot import: --mapping is required unless --check is used")
        return 1
    mapping_path = Path(args.mapping)
    if not mapping_path.is_file():
        print(f"Mapping CSV not found: {mapping_path}")
        return 1
    try:
        mapping = read_mapping(mapping_path)
    except ValueError as exc:
        print(f"Cannot read mapping: {exc}")
        return 1
    try:
        rows, skipped = read_verified_rows(csv_path)
    except ValueError as exc:
        print(f"Cannot import: {exc}")
        return 1
    if not rows:
        print(f"No verified rows found. Fill verified_date_bs and verified_rent in {csv_path} first.")
        return 1
    pages = len({row.page for row in rows})
    total = to_money(sum((row.total for row in rows), Decimal("0")))
    print(f"Verified rows: {len(rows)} on {pages} pages (total {total}); unverified rows skipped: {skipped}")
    if not args.apply:
        print("Check only. Run again with --apply to write the rows.")
        return 0
    try:
        created, already = import_rows(rows, args.owner, mapping)
    except (RuntimeError, ValueError) as exc:
        print(f"Import failed: {exc}")
        return 1
    print(f"Imported {created} rows; {already} rows were already imported.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
