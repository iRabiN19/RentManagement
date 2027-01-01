"""Payment routes: record, list, detail and void."""

import re
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, loopback_guard
from app.db.models import User
from app.pdf.receipt import build_receipt_pdf
from app.schemas.payments import PaymentCreate, PaymentVoid
from app.services import payments as payment_service
from app.services import receipts as receipt_service

router = APIRouter(prefix="/api/v1", tags=["payments"], dependencies=[Depends(loopback_guard)])


@router.post("/payments", status_code=201)
def create_payment(
    body: PaymentCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return payment_service.record_payment(
        db,
        body.agreement_id,
        body.payment_date_ad,
        [item.model_dump() for item in body.allocations],
        body.note,
        user,
    )


@router.get("/payments")
def list_payments(
    tenant_id: int | None = None,
    agreement_id: int | None = None,
    bs_year: int | None = None,
    bs_month: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    q: str | None = None,
    include_void: bool = True,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return payment_service.list_payments(
        db,
        tenant_id,
        agreement_id,
        bs_year,
        bs_month,
        date_from,
        date_to,
        q,
        include_void,
    )


@router.get("/payments/{payment_id}")
def get_payment(
    payment_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return payment_service.get_payment(db, payment_id)


@router.get("/payments/{payment_id}/receipt.pdf")
def get_receipt_pdf(
    payment_id: int,
    lang: Literal["ne", "en"] = "ne",
    mark: Literal["duplicate"] | None = None,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    context = receipt_service.receipt_context(db, payment_id, lang)
    duplicate = mark == "duplicate"
    pdf = build_receipt_pdf(context, duplicate=duplicate)
    receipt_no = re.sub(r"[^A-Za-z0-9._-]+", "_", str(context.get("receipt_no") or payment_id))
    filename = f"{receipt_no}{'_duplicate' if duplicate else ''}.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post("/payments/{payment_id}/void")
def void_payment(
    payment_id: int,
    body: PaymentVoid,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return payment_service.void_payment(db, payment_id, body.reason, user)
