"""Build the data for a payment receipt."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.api.settings import read_settings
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
from app.services.dues import _non_void_discount_sum, _non_void_paid_sum, money_str
from rentcore.bs_calendar import ad_to_bs, month_label
from rentcore.rules import month_balance


def receipt_context(session: Session, payment_id: int, lang: str = "ne") -> dict[str, Any]:
    """Return all values needed to draw one payment receipt."""
    payment = session.get(Payment, payment_id)
    if payment is None:
        raise ApiError(404, "PAYMENT_NOT_FOUND", "Payment not found")
    agreement = session.get(Agreement, payment.agreement_id)
    tenant = session.get(Tenant, agreement.tenant_id) if agreement else None
    unit = session.get(Unit, agreement.unit_id) if agreement else None
    prop = session.get(Property, unit.property_id) if unit else None
    receiver = session.get(User, payment.received_by) if payment.received_by else None
    settings = read_settings(session)

    rows = session.execute(
        select(PaymentAllocation, RentDue)
        .join(RentDue, RentDue.id == PaymentAllocation.rent_due_id)
        .where(PaymentAllocation.payment_id == payment.id)
        .order_by(RentDue.bs_year, RentDue.bs_month, PaymentAllocation.id)
    ).all()
    lines: list[dict[str, Any]] = []
    for allocation, due in rows:
        reading = session.get(MeterReading, due.meter_reading_id) if due.meter_reading_id else None
        discounts = _non_void_discount_sum(session, due.id)
        paid = _non_void_paid_sum(session, due.id)
        balance = month_balance(
            due.rent_amount,
            due.electricity_amount,
            due.water_amount,
            due.waste_amount,
            due.opening_applied,
            discounts,
            paid,
        )
        electricity_enabled = bool(agreement and agreement.electricity_enabled)
        lines.append(
            {
                "month_label": month_label(due.bs_year, due.bs_month, lang),
                "rent_amount": money_str(due.rent_amount),
                "electricity_amount": money_str(due.electricity_amount),
                "electricity_enabled": electricity_enabled,
                "reading_pending": electricity_enabled and reading is None,
                "units_used": money_str(reading.units_used) if reading else None,
                "rate_per_unit": money_str(reading.rate_per_unit) if reading else None,
                "water_enabled": bool(agreement and agreement.water_enabled),
                "water_amount": money_str(due.water_amount),
                "waste_enabled": bool(agreement and agreement.waste_enabled),
                "waste_amount": money_str(due.waste_amount),
                "opening_applied": money_str(due.opening_applied),
                "discounts_total": money_str(discounts),
                "paid_on_this_receipt": money_str(allocation.amount),
                "balance_after": money_str(balance),
            }
        )

    bs = ad_to_bs(payment.payment_date_ad)
    return {
        "payment_id": payment.id,
        "receipt_no": payment.receipt_no,
        "date_bs": f"{bs.year:04d}-{bs.month:02d}-{bs.day:02d}",
        "date_ad": payment.payment_date_ad.isoformat(),
        "landlord": {
            "name": settings.get("landlord_name") or "",
            "address": settings.get("landlord_address") or "",
            "phone": settings.get("landlord_phone") or "",
        },
        "tenant_name": tenant.full_name if tenant else None,
        "property_name": prop.name if prop else None,
        "unit_label": unit.label if unit else None,
        "lines": lines,
        "total_amount": money_str(payment.total_amount),
        "method": payment.method,
        "received_by_name": receiver.display_name if receiver else None,
        "note": payment.note,
        "is_void": payment.voided_at is not None,
        "void_reason": payment.void_reason,
        "lang": lang,
    }
