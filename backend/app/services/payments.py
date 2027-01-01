"""Payments: record with allocations, void and receipt details."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.models import (
    Agreement,
    Payment,
    PaymentAllocation,
    Property,
    ReceiptCounter,
    RentDue,
    Tenant,
    Unit,
    User,
)
from app.services.clock import today_ad as clock_today_ad
from app.services.dues import _ledger_item, money_str
from rentcore.bs_calendar import ad_to_bs, bs_month_end, bs_month_start, month_label
from rentcore.errors import RuleViolation
from rentcore.money import to_money
from rentcore.rules import check_allocation


def _user_name(session: Session, user_id: int | None) -> str | None:
    if user_id is None:
        return None
    user = session.get(User, user_id)
    return user.display_name if user else None


def payment_detail(session: Session, payment: Payment) -> dict[str, Any]:
    agreement = session.get(Agreement, payment.agreement_id)
    tenant = session.get(Tenant, agreement.tenant_id) if agreement else None
    unit = session.get(Unit, agreement.unit_id) if agreement else None
    prop = session.get(Property, unit.property_id) if unit else None
    rows = session.execute(
        select(PaymentAllocation, RentDue)
        .join(RentDue, RentDue.id == PaymentAllocation.rent_due_id)
        .where(PaymentAllocation.payment_id == payment.id)
        .order_by(RentDue.bs_year, RentDue.bs_month)
    ).all()
    bs = ad_to_bs(payment.payment_date_ad)
    return {
        "id": payment.id,
        "receipt_no": payment.receipt_no,
        "agreement_id": payment.agreement_id,
        "tenant_id": tenant.id if tenant else None,
        "tenant_name": tenant.full_name if tenant else None,
        "unit_label": unit.label if unit else None,
        "property_name": prop.name if prop else None,
        "payment_date_ad": payment.payment_date_ad.isoformat(),
        "payment_date_bs": {"year": bs.year, "month": bs.month, "day": bs.day},
        "bs_receipt_year": payment.bs_receipt_year,
        "receipt_seq": payment.receipt_seq,
        "total_amount": money_str(payment.total_amount),
        "method": payment.method,
        "note": payment.note,
        "received_by_name": _user_name(session, payment.received_by),
        "is_void": payment.voided_at is not None,
        "voided_at": payment.voided_at.isoformat() if payment.voided_at else None,
        "voided_by_name": _user_name(session, payment.voided_by),
        "void_reason": payment.void_reason,
        "allocations": [
            {
                "rent_due_id": due.id,
                "bs_year": due.bs_year,
                "bs_month": due.bs_month,
                "month_label_en": month_label(due.bs_year, due.bs_month, "en"),
                "month_label_ne": month_label(due.bs_year, due.bs_month, "ne"),
                "amount": money_str(allocation.amount),
            }
            for allocation, due in rows
        ],
    }


def _next_receipt_no(session: Session, bs_year: int) -> tuple[int, str]:
    session.execute(
        mysql_insert(ReceiptCounter)
        .values(bs_year=bs_year, last_seq=0)
        .on_duplicate_key_update(last_seq=ReceiptCounter.last_seq)
    )
    counter = session.scalar(
        select(ReceiptCounter).where(ReceiptCounter.bs_year == bs_year).with_for_update()
    )
    counter.last_seq += 1
    return counter.last_seq, f"{bs_year}-{counter.last_seq:04d}"


def record_payment(
    session: Session,
    agreement_id: int,
    payment_date_ad: date,
    allocations: list[dict[str, Any]],
    note: str | None,
    user: User,
) -> dict[str, Any]:
    agreement = session.scalar(
        select(Agreement).where(Agreement.id == agreement_id).with_for_update()
    )
    if agreement is None:
        raise ApiError(404, "AGREEMENT_NOT_FOUND", "Agreement not found")
    today = clock_today_ad()
    if payment_date_ad > today:
        raise ApiError(400, "PAYMENT_DATE_IN_FUTURE", "Payment date cannot be in the future")
    due_ids = [int(item["rent_due_id"]) for item in allocations]
    if len(set(due_ids)) != len(due_ids):
        raise ApiError(400, "DUPLICATE_ALLOCATION", "A due is listed more than once")

    dues = {
        due.id: due
        for due in session.scalars(
            select(RentDue)
            .where(RentDue.id.in_(sorted(due_ids)))
            .order_by(RentDue.id)
            .with_for_update()
        ).all()
    }
    due_items = []
    for item in allocations:
        due = dues.get(int(item["rent_due_id"]))
        if due is None:
            raise ApiError(404, "DUE_NOT_FOUND", "Due not found")
        if due.agreement_id != agreement_id:
            raise ApiError(
                400, "ALLOCATION_DUE_NOT_IN_AGREEMENT", "Due does not belong to this agreement"
            )
        ledger = _ledger_item(session, due, today)
        amount = to_money(item["amount"])
        try:
            check_allocation(amount, Decimal(ledger["balance"]))
        except RuleViolation as exc:
            if exc.code == "allocation_exceeds_balance":
                raise ApiError(
                    409,
                    "ALLOCATION_EXCEEDS_BALANCE",
                    "Payment amount is more than the month balance",
                    {
                        "month": ledger["month_label_en"],
                        "balance": ledger["balance"],
                        "amount": money_str(amount),
                    },
                ) from exc
            raise ApiError(400, "ALLOCATION_NOT_POSITIVE", "Payment amount must be positive") from exc
        due_items.append((due, amount))

    bs = ad_to_bs(payment_date_ad)
    receipt_seq, receipt_no = _next_receipt_no(session, bs.year)
    total = to_money(sum((amount for _, amount in due_items), Decimal("0")))
    payment = Payment(
        receipt_no=receipt_no,
        bs_receipt_year=bs.year,
        receipt_seq=receipt_seq,
        agreement_id=agreement_id,
        payment_date_ad=payment_date_ad,
        total_amount=total,
        method="cash",
        note=(note or "").strip() or None,
        received_by=user.id,
        recorded_offline=False,
    )
    session.add(payment)
    session.flush()
    for due, amount in due_items:
        session.add(PaymentAllocation(payment_id=payment.id, rent_due_id=due.id, amount=amount))
    session.commit()
    session.refresh(payment)
    return payment_detail(session, payment)


def list_payments(
    session: Session,
    tenant_id: int | None = None,
    agreement_id: int | None = None,
    bs_year: int | None = None,
    bs_month: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = None,
    include_void: bool = True,
) -> dict[str, Any]:
    query = select(Payment).join(Agreement, Agreement.id == Payment.agreement_id)
    if tenant_id is not None:
        query = query.where(Agreement.tenant_id == tenant_id)
    if agreement_id is not None:
        query = query.where(Payment.agreement_id == agreement_id)
    if bs_year is not None and bs_month is not None:
        query = query.where(
            Payment.payment_date_ad >= bs_month_start(bs_year, bs_month),
            Payment.payment_date_ad <= bs_month_end(bs_year, bs_month),
        )
    if date_from is not None:
        query = query.where(Payment.payment_date_ad >= date_from)
    if date_to is not None:
        query = query.where(Payment.payment_date_ad <= date_to)
    if q and q.strip():
        query = query.where(Payment.receipt_no.like(f"%{q.strip()}%"))
    if not include_void:
        query = query.where(Payment.voided_at.is_(None))
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = session.scalars(
        query.order_by(Payment.payment_date_ad.desc(), Payment.id.desc()).limit(100)
    ).all()
    items = [payment_detail(session, payment) for payment in rows]
    return {"items": items, "total": total, "limited": total > len(items)}


def get_payment(session: Session, payment_id: int) -> dict[str, Any]:
    payment = session.get(Payment, payment_id)
    if payment is None:
        raise ApiError(404, "PAYMENT_NOT_FOUND", "Payment not found")
    return payment_detail(session, payment)


def void_payment(session: Session, payment_id: int, reason: str, user: User) -> dict[str, Any]:
    payment = session.scalar(
        select(Payment).where(Payment.id == payment_id).with_for_update()
    )
    if payment is None:
        raise ApiError(404, "PAYMENT_NOT_FOUND", "Payment not found")
    if payment.voided_at is not None:
        raise ApiError(409, "PAYMENT_ALREADY_VOIDED", "Payment is already void")
    payment.voided_at = utcnow()
    payment.voided_by = user.id
    payment.void_reason = reason.strip()
    session.commit()
    session.refresh(payment)
    return payment_detail(session, payment)
