"""Discounts: add against a due and void with a reason."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.models import Discount, RentDue, User
from app.services.clock import today_ad
from app.services.dues import _ledger_item, due_detail, money_str
from rentcore.money import to_money


def add_discount(
    session: Session,
    due_id: int,
    amount: Any,
    reason: str,
    user: User,
) -> dict[str, Any]:
    due = session.execute(
        select(RentDue).where(RentDue.id == due_id).with_for_update()
    ).scalar_one_or_none()
    if due is None:
        raise ApiError(404, "DUE_NOT_FOUND", "Due not found")
    item = _ledger_item(session, due, today_ad())
    balance = Decimal(item["balance"])
    value = to_money(amount)
    if value > balance:
        raise ApiError(
            409,
            "DISCOUNT_EXCEEDS_BALANCE",
            "Discount cannot exceed the remaining balance",
            {"balance": money_str(balance), "month": item["month_label_en"]},
        )
    discount = Discount(
        rent_due_id=due_id,
        amount=value,
        reason=reason.strip(),
        created_by=user.id,
    )
    session.add(discount)
    session.commit()
    return due_detail(session, due_id)


def void_discount(session: Session, discount_id: int, reason: str, user: User) -> dict[str, Any]:
    discount = session.get(Discount, discount_id)
    if discount is None:
        raise ApiError(404, "DISCOUNT_NOT_FOUND", "Discount not found")
    if discount.voided_at is not None:
        raise ApiError(409, "DISCOUNT_ALREADY_VOIDED", "Discount is already void")
    discount.voided_at = utcnow()
    discount.voided_by = user.id
    discount.void_reason = reason.strip()
    session.commit()
    return due_detail(session, discount.rent_due_id)
