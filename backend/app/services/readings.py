"""Electricity meter readings: entry and correction chain."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.api.settings import read_settings
from app.db.base import utcnow
from app.db.models import Agreement, MeterReading, RentDue, User
from app.services.clock import today_ad as clock_today_ad
from app.services.dues import _ledger_item, ensure_due, money_str
from rentcore.bs_calendar import (
    ad_to_bs,
    bs_month_in_range,
    bs_month_ordinal,
    bs_today,
    month_label,
)
from rentcore.money import to_money
from rentcore.rules import electricity_amount


def current_bs(today: date | None = None) -> tuple[int, int]:
    bs = bs_today(today or clock_today_ad())
    return bs.year, bs.month


def agreement_month_bounds(agreement: Agreement) -> tuple[int, int, int | None, int | None]:
    start = ad_to_bs(agreement.start_date_ad)
    if agreement.status == "terminated" and agreement.end_date_ad is not None:
        end = ad_to_bs(agreement.end_date_ad)
        return start.year, start.month, end.year, end.month
    return start.year, start.month, None, None


def _validate_month(agreement: Agreement, bs_year: int, bs_month: int) -> None:
    if not bs_month_in_range(bs_year, bs_month):
        raise ApiError(
            400,
            "BS_DATE_OUT_OF_RANGE",
            "BS month is outside the supported range",
            {"value": f"{bs_year}-{bs_month}"},
        )
    start_y, start_m, end_y, end_m = agreement_month_bounds(agreement)
    current_y, current_m = current_bs()
    if bs_month_ordinal(bs_year, bs_month) > bs_month_ordinal(current_y, current_m):
        raise ApiError(400, "READING_MONTH_FUTURE", "Readings cannot be entered for a future month")
    if bs_month_ordinal(bs_year, bs_month) < bs_month_ordinal(start_y, start_m):
        raise ApiError(
            400, "READING_MONTH_BEFORE_START", "Reading month is before the agreement start"
        )
    if end_y is not None and bs_month_ordinal(bs_year, bs_month) > bs_month_ordinal(end_y, end_m):
        raise ApiError(
            400, "READING_MONTH_AFTER_END", "Reading month is after the agreement end"
        )


def _reading_row(reading: MeterReading, user_names: dict[int | None, str | None]) -> dict[str, Any]:
    return {
        "id": reading.id,
        "agreement_id": reading.agreement_id,
        "bs_year": reading.bs_year,
        "bs_month": reading.bs_month,
        "month_label_en": month_label(reading.bs_year, reading.bs_month, "en"),
        "month_label_ne": month_label(reading.bs_year, reading.bs_month, "ne"),
        "previous_reading": money_str(reading.previous_reading),
        "new_reading": money_str(reading.new_reading),
        "units_used": money_str(reading.units_used),
        "rate_per_unit": money_str(reading.rate_per_unit),
        "amount": money_str(reading.amount),
        "entered_by_name": user_names.get(reading.entered_by),
        "corrected_by_name": user_names.get(reading.corrected_by),
        "corrected_at": reading.corrected_at.isoformat() if reading.corrected_at else None,
        "correction_reason": reading.correction_reason,
    }


def _user_names(session: Session, readings: list[MeterReading]) -> dict[int | None, str | None]:
    ids = {r.entered_by for r in readings} | {r.corrected_by for r in readings}
    names: dict[int | None, str | None] = {None: None}
    for user_id in ids:
        if user_id is None:
            continue
        user = session.get(User, user_id)
        names[user_id] = user.display_name if user else None
    return names


def list_readings(session: Session, agreement_id: int) -> dict[str, Any]:
    agreement = session.get(Agreement, agreement_id)
    if agreement is None:
        raise ApiError(404, "AGREEMENT_NOT_FOUND", "Agreement not found")
    readings = session.scalars(
        select(MeterReading)
        .where(MeterReading.agreement_id == agreement_id)
        .order_by(MeterReading.bs_year, MeterReading.bs_month)
    ).all()
    names = _user_names(session, readings)
    items = [_reading_row(r, names) for r in readings]
    return {"items": items, "total": len(items)}


def enter_reading(
    session: Session,
    agreement_id: int,
    bs_year: int,
    bs_month: int,
    new_reading: Any,
    user: User,
) -> dict[str, Any]:
    agreement = session.execute(
        select(Agreement).where(Agreement.id == agreement_id).with_for_update()
    ).scalar_one_or_none()
    if agreement is None:
        raise ApiError(404, "AGREEMENT_NOT_FOUND", "Agreement not found")
    if not agreement.electricity_enabled:
        raise ApiError(400, "ELECTRICITY_NOT_ENABLED", "Electricity is not enabled for this agreement")
    _validate_month(agreement, bs_year, bs_month)
    due = ensure_due(session, agreement, bs_year, bs_month)
    existing = session.scalar(
        select(MeterReading.id).where(
            MeterReading.agreement_id == agreement_id,
            MeterReading.bs_year == bs_year,
            MeterReading.bs_month == bs_month,
        )
    )
    if existing is not None:
        raise ApiError(409, "READING_EXISTS", "A reading already exists for this month")

    target_ord = bs_month_ordinal(bs_year, bs_month)
    prior = session.scalars(
        select(MeterReading)
        .where(MeterReading.agreement_id == agreement_id)
        .order_by(MeterReading.bs_year.desc(), MeterReading.bs_month.desc())
    ).all()
    previous = None
    for reading in prior:
        if bs_month_ordinal(reading.bs_year, reading.bs_month) < target_ord:
            previous = to_money(reading.new_reading)
            break
    if previous is None:
        if agreement.electricity_start_reading is None:
            raise ApiError(
                400,
                "ELECTRICITY_START_READING_MISSING",
                "Starting electricity reading is missing",
            )
        previous = to_money(agreement.electricity_start_reading)
    new_value = to_money(new_reading)
    if new_value < previous:
        raise ApiError(
            400,
            "NEW_READING_LOWER",
            "New reading cannot be lower than the previous reading",
            {"previous": money_str(previous), "new": money_str(new_value)},
        )
    settings = read_settings(session)
    rate = to_money(Decimal(str(settings.get("electricity_rate_per_unit", "15"))))
    amount = electricity_amount(previous, new_value, rate)
    reading = MeterReading(
        agreement_id=agreement_id,
        bs_year=bs_year,
        bs_month=bs_month,
        previous_reading=previous,
        new_reading=new_value,
        units_used=to_money(new_value - previous),
        rate_per_unit=rate,
        amount=amount,
        entered_by=user.id,
        recorded_offline=False,
    )
    session.add(reading)
    session.flush()
    due.electricity_amount = amount
    due.meter_reading_id = reading.id
    session.commit()
    session.refresh(reading)
    names = _user_names(session, [reading])
    return {"reading": _reading_row(reading, names), "due": _ledger_item(session, due, clock_today_ad())}


def correct_reading(
    session: Session,
    reading_id: int,
    new_reading: Any,
    reason: str,
    user: User,
) -> dict[str, Any]:
    target = session.get(MeterReading, reading_id)
    if target is None:
        raise ApiError(404, "READING_NOT_FOUND", "Reading not found")
    agreement = session.execute(
        select(Agreement).where(Agreement.id == target.agreement_id).with_for_update()
    ).scalar_one()
    readings = session.scalars(
        select(MeterReading)
        .where(MeterReading.agreement_id == target.agreement_id)
        .order_by(MeterReading.bs_year, MeterReading.bs_month)
    ).all()
    index = next(i for i, r in enumerate(readings) if r.id == target.id)
    corrected_value = to_money(new_reading)
    new_values: dict[int, tuple[Decimal, Decimal, Decimal, Decimal]] = {}
    previous_new: Decimal | None = None
    for offset, reading in enumerate(readings[index:]):
        if offset == 0:
            prev = to_money(reading.previous_reading)
            value = corrected_value
        else:
            prev = previous_new
            value = to_money(reading.new_reading)
        units = to_money(value - prev)
        if units < 0:
            raise ApiError(
                400,
                "CORRECTION_BREAKS_CHAIN",
                "This correction makes a later month negative",
                {"month": month_label(reading.bs_year, reading.bs_month, "en")},
            )
        amount = to_money(units * to_money(reading.rate_per_unit))
        new_values[reading.id] = (prev, value, units, amount)
        previous_new = value

    affected_dues = []
    for reading in readings[index:]:
        prev, value, units, amount = new_values[reading.id]
        reading.previous_reading = prev
        reading.new_reading = value
        reading.units_used = units
        reading.amount = amount
        due = session.scalar(
            select(RentDue).where(
                RentDue.agreement_id == reading.agreement_id,
                RentDue.bs_year == reading.bs_year,
                RentDue.bs_month == reading.bs_month,
            )
        )
        if due is not None:
            due.electricity_amount = amount
        affected_dues.append((reading, due))
    target.corrected_by = user.id
    target.corrected_at = utcnow()
    target.correction_reason = reason
    session.commit()
    session.refresh(target)
    names = _user_names(session, [target])
    affected = [
        _ledger_item(session, due, clock_today_ad())
        for _, due in affected_dues
        if due is not None
    ]
    target_due = next((due for reading, due in affected_dues if reading.id == target.id), None)
    return {
        "reading": _reading_row(target, names),
        "due": _ledger_item(session, target_due, clock_today_ad()) if target_due else None,
        "affected_months": affected,
    }
