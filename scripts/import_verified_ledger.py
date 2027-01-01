"""Import verified paper ledger rows into tenants, agreements, dues, readings and payments.

The CSV is the rent ledger template. Only rows with verified values are imported.
Run without --apply to check the rows and see a summary:

    python scripts/import_verified_ledger.py [path-to-csv] [--apply]

By default each page becomes one tenant under the property "Old rent records"
and unit "Page N". Use --property and --owner to change these.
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
class LedgerRow:
    page: int
    row_no: int
    tenant_name: str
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
                    tenant_name=(raw.get("tenant_label_raw") or "").strip() or f"Page {page}",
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


def import_rows(rows: list[LedgerRow], property_name: str, owner_username: str) -> tuple[int, int]:
    database = make_url(settings.database_url).database or ""
    if not (database.endswith("_dev") or database.endswith("_test")):
        raise RuntimeError(f"Refusing to import into '{database}': name must end with _dev or _test")

    created = 0
    already = 0
    with SessionLocal() as session:
        owner = session.scalar(
            select(User).where(User.username == owner_username, User.is_active.is_(True))
        )
        if owner is None:
            raise RuntimeError(f"Active user '{owner_username}' was not found")

        prop = session.scalar(select(Property).where(Property.name == property_name))
        if prop is None:
            prop = Property(name=property_name, notes="Imported from the paper rent ledger", created_by=owner.id)
            session.add(prop)
            session.flush()

        for page, page_rows in _group_by_page(rows).items():
            tenant_name = page_rows[0].tenant_name
            tenant = session.scalar(
                select(Tenant).where(Tenant.full_name == tenant_name).order_by(Tenant.id)
            )
            if tenant is None:
                tenant = Tenant(
                    full_name=tenant_name,
                    notes=f"Imported from paper ledger page {page}",
                )
                session.add(tenant)
                session.flush()

            unit_label = f"Page {page}"
            unit = session.scalar(
                select(Unit).where(Unit.property_id == prop.id, Unit.label == unit_label)
            )
            if unit is None:
                unit = Unit(property_id=prop.id, label=unit_label, unit_type="flat")
                session.add(unit)
                session.flush()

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
    parser.add_argument("--apply", action="store_true", help="write the verified rows to the database")
    parser.add_argument("--property", default="Old rent records", help="property name for imported rows")
    parser.add_argument("--owner", default="ram", help="username that receives the imported records")
    args = parser.parse_args()

    csv_path = Path(args.csv_path)
    if not csv_path.is_file():
        print(f"CSV not found: {csv_path}")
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
        created, already = import_rows(rows, args.property, args.owner)
    except (RuntimeError, ValueError) as exc:
        print(f"Import failed: {exc}")
        return 1
    print(f"Imported {created} rows; {already} rows were already imported.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
