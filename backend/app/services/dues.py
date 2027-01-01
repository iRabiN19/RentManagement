"""Monthly rent dues, derived ledger and rent changes."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.models import (
    Agreement,
    Discount,
    MeterReading,
    Payment,
    PaymentAllocation,
    Property,
    RentChange,
    RentDue,
    Tenant,
    Unit,
    User,
)
from app.services.clock import today_ad as clock_today_ad
from rentcore.bs_calendar import (
    ad_to_bs,
    bs_add_months,
    bs_month_in_range,
    bs_month_lengths,
    bs_month_ordinal,
    bs_to_ad,
    bs_today,
    month_label,
)
from rentcore.money import to_money
from rentcore.rules import bill_total, month_balance


def money_str(value: Any) -> str:
    return str(to_money(value))


def month_start_bs(agreement: Agreement) -> tuple[int, int]:
    bs = ad_to_bs(agreement.start_date_ad)
    return bs.year, bs.month


def rent_in_force(session: Session, agreement: Agreement, bs_year: int, bs_month: int) -> Decimal:
    target = bs_month_ordinal(bs_year, bs_month)
    changes = session.scalars(
        select(RentChange)
        .where(RentChange.agreement_id == agreement.id)
        .order_by(RentChange.effective_bs_year.desc(), RentChange.effective_bs_month.desc())
    ).all()
    for change in changes:
        if bs_month_ordinal(change.effective_bs_year, change.effective_bs_month) <= target:
            return to_money(change.new_rent)
    return to_money(agreement.monthly_rent)


def _due_values(session: Session, agreement: Agreement, bs_year: int, bs_month: int) -> dict[str, Any]:
    start_year, start_month = month_start_bs(agreement)
    rent_amount = rent_in_force(session, agreement, bs_year, bs_month)
    day = min(agreement.due_day_bs, bs_month_lengths(bs_year)[bs_month - 1])
    due_date = bs_to_ad(bs_year, bs_month, day)
    is_start = (bs_year, bs_month) == (start_year, start_month)
    if is_start:
        due_date = max(due_date, agreement.start_date_ad)
    opening_applied = to_money(0)
    if is_start and agreement.opening_direction == "owes":
        opening_applied = to_money(agreement.opening_amount)
    elif (
        agreement.opening_direction == "credit"
        and agreement.opening_credit_remaining > 0
    ):
        applied = min(to_money(agreement.opening_credit_remaining), rent_amount)
        opening_applied = to_money(-applied)
    return {
        "rent_amount": rent_amount,
        "electricity_amount": to_money(0),
        "water_amount": to_money(agreement.water_amount) if agreement.water_enabled else to_money(0),
        "waste_amount": to_money(agreement.waste_amount) if agreement.waste_enabled else to_money(0),
        "opening_applied": opening_applied,
        "due_date_ad": due_date,
        "applied_credit": to_money(-opening_applied) if opening_applied < 0 else to_money(0),
    }


def ensure_due(
    session: Session,
    agreement: Agreement,
    bs_year: int,
    bs_month: int,
) -> RentDue:
    existing = session.scalar(
        select(RentDue).where(
            RentDue.agreement_id == agreement.id,
            RentDue.bs_year == bs_year,
            RentDue.bs_month == bs_month,
        )
    )
    if existing is not None:
        return existing
    values = _due_values(session, agreement, bs_year, bs_month)
    due = RentDue(
        agreement_id=agreement.id,
        bs_year=bs_year,
        bs_month=bs_month,
        due_date_ad=values["due_date_ad"],
        rent_amount=values["rent_amount"],
        electricity_amount=values["electricity_amount"],
        water_amount=values["water_amount"],
        waste_amount=values["waste_amount"],
        opening_applied=values["opening_applied"],
    )
    try:
        with session.begin_nested():
            session.add(due)
            session.flush()
    except IntegrityError:
        session.expire(agreement)
        return session.scalar(
            select(RentDue).where(
                RentDue.agreement_id == agreement.id,
                RentDue.bs_year == bs_year,
                RentDue.bs_month == bs_month,
            )
        )
    if values["applied_credit"] > 0:
        agreement.opening_credit_remaining = to_money(
            agreement.opening_credit_remaining - values["applied_credit"]
        )
    return due


def ensure_dues(session: Session, today_ad: date | None = None) -> int:
    today = today_ad or clock_today_ad()
    target = bs_today(today)
    target_ord = bs_month_ordinal(target.year, target.month)
    created = 0
    agreements = session.scalars(select(Agreement).order_by(Agreement.id)).all()
    for agreement in agreements:
        start_year, start_month = month_start_bs(agreement)
        start_ord = bs_month_ordinal(start_year, start_month)
        end_ord = target_ord
        if agreement.status == "terminated" and agreement.end_date_ad is not None:
            end_bs = ad_to_bs(agreement.end_date_ad)
            end_ord = min(end_ord, bs_month_ordinal(end_bs.year, end_bs.month))
        if end_ord < start_ord:
            continue
        existing = {
            (d.bs_year, d.bs_month)
            for d in session.scalars(
                select(RentDue).where(RentDue.agreement_id == agreement.id)
            ).all()
        }
        year, month = start_year, start_month
        for ordinal in range(start_ord, end_ord + 1):
            if (year, month) not in existing:
                ensure_due(session, agreement, year, month)
                created += 1
            year, month = bs_add_months(year, month, 1)
    if created:
        session.commit()
    return created


def _non_void_discount_sum(session: Session, due_id: int) -> Decimal:
    total = session.scalar(
        select(func.coalesce(func.sum(Discount.amount), 0)).where(
            Discount.rent_due_id == due_id, Discount.voided_at.is_(None)
        )
    )
    return to_money(total or 0)


def _non_void_paid_sum(session: Session, due_id: int) -> Decimal:
    # Use a locking read so concurrent payment transactions see the latest
    # committed allocations instead of a stale repeatable-read snapshot.
    rows = session.scalars(
        select(PaymentAllocation.amount)
        .join(Payment, Payment.id == PaymentAllocation.payment_id)
        .where(
            PaymentAllocation.rent_due_id == due_id,
            Payment.voided_at.is_(None),
        )
        .with_for_update()
    ).all()
    total = sum((row for row in rows), Decimal("0"))
    return to_money(total or 0)


def due_figures(due: RentDue, discounts: Decimal, paid: Decimal, today: date) -> dict[str, Any]:
    billed = bill_total(
        due.rent_amount,
        due.electricity_amount,
        due.water_amount,
        due.waste_amount,
        due.opening_applied,
    )
    balance = month_balance(
        due.rent_amount,
        due.electricity_amount,
        due.water_amount,
        due.waste_amount,
        due.opening_applied,
        discounts,
        paid,
    )
    overdue_days = 0
    if balance > 0 and today > due.due_date_ad:
        overdue_days = (today - due.due_date_ad).days
    if balance == 0:
        status = "paid_with_discount" if discounts > 0 else "paid"
    elif overdue_days > 0:
        status = "overdue"
    elif paid > 0 or discounts > 0:
        status = "partly_paid"
    else:
        status = "unpaid"
    days_until_due = 0
    if balance > 0 and today <= due.due_date_ad:
        days_until_due = (due.due_date_ad - today).days
    return {
        "billed": to_money(billed),
        "discounts_total": discounts,
        "paid_total": paid,
        "balance": to_money(balance),
        "overdue_days": overdue_days,
        "days_until_due": days_until_due,
        "status": status,
    }


def _ledger_item(session: Session, due: RentDue, today: date) -> dict[str, Any]:
    agreement = session.get(Agreement, due.agreement_id)
    tenant = session.get(Tenant, agreement.tenant_id) if agreement else None
    unit = session.get(Unit, agreement.unit_id) if agreement else None
    prop = session.get(Property, unit.property_id) if unit else None
    discounts = _non_void_discount_sum(session, due.id)
    paid = _non_void_paid_sum(session, due.id)
    figures = due_figures(due, discounts, paid, today)
    due_bs = ad_to_bs(due.due_date_ad)
    reading_pending = bool(agreement and agreement.electricity_enabled and due.meter_reading_id is None)
    return {
        "id": due.id,
        "agreement_id": due.agreement_id,
        "bs_year": due.bs_year,
        "bs_month": due.bs_month,
        "month_label_en": month_label(due.bs_year, due.bs_month, "en"),
        "month_label_ne": month_label(due.bs_year, due.bs_month, "ne"),
        "due_date_ad": due.due_date_ad.isoformat(),
        "due_date_bs": {"year": due_bs.year, "month": due_bs.month, "day": due_bs.day},
        "tenant_id": tenant.id if tenant else None,
        "tenant_name": tenant.full_name if tenant else None,
        "unit_id": unit.id if unit else None,
        "unit_label": unit.label if unit else None,
        "property_id": prop.id if prop else None,
        "property_name": prop.name if prop else None,
        "rent_amount": money_str(due.rent_amount),
        "electricity_amount": money_str(due.electricity_amount),
        "water_amount": money_str(due.water_amount),
        "waste_amount": money_str(due.waste_amount),
        "opening_applied": money_str(due.opening_applied),
        "billed": money_str(figures["billed"]),
        "discounts_total": money_str(discounts),
        "paid_total": money_str(figures["paid_total"]),
        "balance": money_str(figures["balance"]),
        "status": figures["status"],
        "overdue_days": figures["overdue_days"],
        "days_until_due": figures["days_until_due"],
        "electricity_enabled": bool(agreement.electricity_enabled) if agreement else False,
        "reading_pending": reading_pending,
        "meter_reading_id": due.meter_reading_id,
    }


def _totals(items: list[dict[str, Any]]) -> dict[str, str]:
    def total(key: str) -> str:
        return str(sum((Decimal(item[key]) for item in items), Decimal("0.00")).quantize(Decimal("0.01")))

    return {
        "billed": total("billed"),
        "paid": total("paid_total"),
        "discounts": total("discounts_total"),
        "balance": total("balance"),
    }


def month_view(
    session: Session,
    bs_year: int,
    bs_month: int,
    status: str | None = None,
    property_id: int | None = None,
    q: str | None = None,
    today_ad: date | None = None,
) -> dict[str, Any]:
    today = today_ad or clock_today_ad()
    dues = session.scalars(
        select(RentDue)
        .where(RentDue.bs_year == bs_year, RentDue.bs_month == bs_month)
        .order_by(RentDue.id)
    ).all()
    items = [_ledger_item(session, due, today) for due in dues]
    if status:
        items = [item for item in items if item["status"] == status]
    if property_id is not None:
        items = [item for item in items if item["property_id"] == property_id]
    if q:
        needle = q.strip().lower()
        items = [item for item in items if needle in (item["tenant_name"] or "").lower()]
    items.sort(
        key=lambda item: (
            (item["property_name"] or "").lower(),
            (item["unit_label"] or "").lower(),
            (item["tenant_name"] or "").lower(),
        )
    )
    return {"items": items, "total": len(items), "totals": _totals(items)}


def outstanding(
    session: Session,
    as_of_ad: date | None = None,
    today_ad: date | None = None,
) -> dict[str, Any]:
    today = today_ad or clock_today_ad()
    dues = session.scalars(select(RentDue).order_by(RentDue.id)).all()
    items = [item for item in (_ledger_item(session, due, today) for due in dues) if Decimal(item["balance"]) > 0]
    if as_of_ad is not None:
        items = [item for item in items if item["due_date_ad"] <= as_of_ad.isoformat()]
    items.sort(key=lambda item: (-item["overdue_days"], item["due_date_ad"], item["id"]))
    return {"items": items, "total": len(items), "totals": _totals(items)}


def agreement_ledger(
    session: Session, agreement_id: int, today_ad: date | None = None
) -> dict[str, Any]:
    today = today_ad or clock_today_ad()
    agreement = session.get(Agreement, agreement_id)
    if agreement is None:
        raise ApiError(404, "AGREEMENT_NOT_FOUND", "Agreement not found")
    dues = session.scalars(
        select(RentDue)
        .where(RentDue.agreement_id == agreement_id)
        .order_by(RentDue.bs_year, RentDue.bs_month)
    ).all()
    items = [_ledger_item(session, due, today) for due in dues]
    current = bs_today(today)
    return {
        "agreement_id": agreement_id,
        "opening_credit_remaining": money_str(agreement.opening_credit_remaining),
        "current_rent": money_str(rent_in_force(session, agreement, current.year, current.month)),
        "totals": _totals(items),
        "items": items,
    }


def due_detail(session: Session, due_id: int, today_ad: date | None = None) -> dict[str, Any]:
    today = today_ad or clock_today_ad()
    due = session.get(RentDue, due_id)
    if due is None:
        raise ApiError(404, "DUE_NOT_FOUND", "Due not found")
    item = _ledger_item(session, due, today)
    discounts = session.scalars(
        select(Discount).where(Discount.rent_due_id == due_id).order_by(Discount.id)
    ).all()
    user_names: dict[int, str] = {}

    def user_name(user_id: int | None) -> str | None:
        if user_id is None:
            return None
        if user_id not in user_names:
            user = session.get(User, user_id)
            user_names[user_id] = user.display_name if user else ""
        return user_names[user_id] or None

    item["discounts"] = [
        {
            "id": d.id,
            "amount": money_str(d.amount),
            "reason": d.reason,
            "created_by_name": user_name(d.created_by),
            "created_at": d.created_at.isoformat() if d.created_at else None,
            "voided_at": d.voided_at.isoformat() if d.voided_at else None,
            "voided_by_name": user_name(d.voided_by),
            "void_reason": d.void_reason,
            "is_void": d.voided_at is not None,
        }
        for d in discounts
    ]
    allocation_rows = session.execute(
        select(PaymentAllocation, Payment)
        .join(Payment, Payment.id == PaymentAllocation.payment_id)
        .where(PaymentAllocation.rent_due_id == due_id)
        .order_by(PaymentAllocation.id)
    ).all()
    item["allocations"] = [
        {
            "payment_id": payment.id,
            "receipt_no": payment.receipt_no,
            "payment_date_ad": payment.payment_date_ad.isoformat(),
            "amount": money_str(allocation.amount),
            "is_void": payment.voided_at is not None,
        }
        for allocation, payment in allocation_rows
    ]
    reading = session.get(MeterReading, due.meter_reading_id) if due.meter_reading_id else None
    item["reading"] = (
        {
            "id": reading.id,
            "previous_reading": money_str(reading.previous_reading),
            "new_reading": money_str(reading.new_reading),
            "units_used": money_str(reading.units_used),
            "rate_per_unit": money_str(reading.rate_per_unit),
            "amount": money_str(reading.amount),
            "is_corrected": reading.corrected_at is not None,
            "correction_reason": reading.correction_reason,
        }
        if reading
        else None
    )
    return item


def create_rent_change(
    session: Session,
    agreement_id: int,
    effective_bs_year: int,
    effective_bs_month: int,
    new_rent: Any,
    reason: str | None,
    user: User,
) -> dict[str, Any]:
    agreement = session.get(Agreement, agreement_id)
    if agreement is None:
        raise ApiError(404, "AGREEMENT_NOT_FOUND", "Agreement not found")
    if agreement.status != "active":
        raise ApiError(409, "AGREEMENT_NOT_ACTIVE", "This agreement is not active")
    if not bs_month_in_range(effective_bs_year, effective_bs_month):
        raise ApiError(
            400,
            "BS_DATE_OUT_OF_RANGE",
            "BS month is outside the supported range",
            {"value": f"{effective_bs_year}-{effective_bs_month}"},
        )
    start_year, start_month = month_start_bs(agreement)
    if bs_month_ordinal(effective_bs_year, effective_bs_month) < bs_month_ordinal(start_year, start_month):
        raise ApiError(400, "RENT_CHANGE_BEFORE_START", "Rent change cannot be before the start month")
    existing = session.scalar(
        select(RentChange).where(
            RentChange.agreement_id == agreement_id,
            RentChange.effective_bs_year == effective_bs_year,
            RentChange.effective_bs_month == effective_bs_month,
        )
    )
    if existing is not None:
        raise ApiError(409, "RENT_CHANGE_EXISTS", "A rent change already exists for this month")
    target = bs_month_ordinal(effective_bs_year, effective_bs_month)
    dues = session.scalars(select(RentDue).where(RentDue.agreement_id == agreement_id)).all()
    later_dues = [d for d in dues if bs_month_ordinal(d.bs_year, d.bs_month) >= target]
    for due in later_dues:
        has_discount = session.scalar(
            select(Discount.id).where(
                Discount.rent_due_id == due.id, Discount.voided_at.is_(None)
            )
        )
        if has_discount is not None:
            raise ApiError(
                409,
                "RENT_CHANGE_CONFLICT",
                "This month already has money on it",
                {"month": month_label(due.bs_year, due.bs_month, "en")},
            )
    change = RentChange(
        agreement_id=agreement_id,
        effective_bs_year=effective_bs_year,
        effective_bs_month=effective_bs_month,
        new_rent=to_money(new_rent),
        reason=(reason or "").strip() or None,
        created_by=user.id,
    )
    session.add(change)
    for due in later_dues:
        due.rent_amount = to_money(new_rent)
    session.commit()
    session.refresh(change)
    current = bs_today(clock_today_ad())
    return {
        "id": change.id,
        "agreement_id": change.agreement_id,
        "effective_bs_year": change.effective_bs_year,
        "effective_bs_month": change.effective_bs_month,
        "month_label_en": month_label(change.effective_bs_year, change.effective_bs_month, "en"),
        "month_label_ne": month_label(change.effective_bs_year, change.effective_bs_month, "ne"),
        "new_rent": money_str(change.new_rent),
        "reason": change.reason,
        "created_by_name": user.display_name,
        "created_at": change.created_at.isoformat() if change.created_at else None,
        "current_rent": money_str(rent_in_force(session, agreement, current.year, current.month)),
    }
