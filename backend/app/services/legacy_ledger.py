"""List and verify the transcribed paper ledger rows."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.models import LegacyLedgerRow, User
from rentcore.bs_calendar import bs_to_ad
from rentcore.errors import RuleViolation

DATE_RE = re.compile(r"^(\d{4})/(\d{1,2})/(\d{1,2})$")
UNVERIFIED_MARKS = ("?", "~", "[", "]", "—", "–")
VERIFIED_FIELDS = (
    "verified_date_bs",
    "verified_rent",
    "verified_unit_reading",
    "verified_batti",
    "verified_fohor",
)
TEXT_FIELDS = (
    "tenant_label_raw",
    "date_raw",
    "rent_raw",
    "unit_reading_raw",
    "batti_raw",
    "fohor_raw",
    "final_column_raw",
    "notes",
)


def _invalid(field: str, message: str) -> ApiError:
    return ApiError(422, "VALIDATION_ERROR", message, {"fields": [field]})


def _clean(value: str | None) -> str | None:
    text = (value or "").strip()
    return text or None


def _clean_money(value: str | None, field: str, *, positive: bool = False) -> str | None:
    text = _clean(value)
    if text is None:
        return None
    if any(mark in text for mark in UNVERIFIED_MARKS):
        raise _invalid(field, f"{field} still has an unverified mark")
    try:
        amount = Decimal(text.replace(",", ""))
    except InvalidOperation as exc:
        raise _invalid(field, f"{field} is not a valid number") from exc
    if not amount.is_finite() or amount < 0 or (positive and amount <= 0):
        raise _invalid(field, f"{field} has an invalid value")
    return text


def _clean_date(value: str | None) -> str | None:
    text = _clean(value)
    if text is None:
        return None
    match = DATE_RE.match(text)
    if not match:
        raise _invalid("verified_date_bs", "verified_date_bs must be YYYY/MM/DD")
    year, month, day = (int(part) for part in match.groups())
    try:
        bs_to_ad(year, month, day)
    except RuleViolation as exc:
        raise _invalid("verified_date_bs", "verified_date_bs is not a valid BS date") from exc
    return text


def row_dict(row: LegacyLedgerRow) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": row.id,
        "source_page": row.source_page,
        "source_row": row.source_row,
    }
    for field in TEXT_FIELDS:
        data[field] = getattr(row, field)
    for field in VERIFIED_FIELDS:
        data[field] = getattr(row, field)
    data["verified_by"] = row.verified_by
    data["verified_at"] = row.verified_at
    data["confirmed"] = bool(row.verified_date_bs and row.verified_rent)
    return data


def list_rows(
    session: Session,
    status: str | None = None,
    page: int | None = None,
    q: str | None = None,
) -> dict[str, Any]:
    rows = session.scalars(
        select(LegacyLedgerRow).order_by(LegacyLedgerRow.source_page, LegacyLedgerRow.source_row)
    ).all()
    all_items = [row_dict(row) for row in rows]
    confirmed = sum(1 for item in all_items if item["confirmed"])
    items = all_items
    if status == "confirmed":
        items = [item for item in items if item["confirmed"]]
    elif status == "unconfirmed":
        items = [item for item in items if not item["confirmed"]]
    if page is not None:
        items = [item for item in items if item["source_page"] == page]
    if q and q.strip():
        needle = q.strip().lower()
        items = [
            item
            for item in items
            if any(needle in (item[field] or "").lower() for field in TEXT_FIELDS)
            or needle in (item["verified_date_bs"] or "").lower()
        ]
    return {
        "items": items,
        "total": len(items),
        "summary": {
            "total": len(all_items),
            "confirmed": confirmed,
            "unconfirmed": len(all_items) - confirmed,
        },
        "pages": sorted({item["source_page"] for item in all_items}),
    }


def update_row(
    session: Session,
    row_id: int,
    values: dict[str, str | None],
    user: User,
) -> dict[str, Any]:
    row = session.get(LegacyLedgerRow, row_id)
    if row is None:
        raise ApiError(404, "LEGACY_ROW_NOT_FOUND", "Legacy ledger row not found")
    cleaned = {
        "verified_date_bs": _clean_date(values.get("verified_date_bs")),
        "verified_rent": _clean_money(values.get("verified_rent"), "verified_rent", positive=True),
        "verified_unit_reading": _clean_money(
            values.get("verified_unit_reading"), "verified_unit_reading"
        ),
        "verified_batti": _clean_money(values.get("verified_batti"), "verified_batti"),
        "verified_fohor": _clean_money(values.get("verified_fohor"), "verified_fohor"),
    }
    for field, value in cleaned.items():
        setattr(row, field, value)
    if any(cleaned.values()):
        row.verified_by = user.display_name
        row.verified_at = utcnow().isoformat(timespec="seconds")
    else:
        row.verified_by = None
        row.verified_at = None
    session.commit()
    session.refresh(row)
    return row_dict(row)
