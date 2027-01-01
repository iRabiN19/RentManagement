"""Dues, ledger, readings, rent-change, discount and calendar routes."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, loopback_guard
from app.api.errors import ApiError
from app.db.models import User
from app.schemas.dues import DiscountCreate, DiscountVoid
from app.schemas.readings import ReadingCorrect, ReadingCreate
from app.schemas.rent_changes import RentChangeCreate
from app.services import discounts as discount_service
from app.services import dues as dues_service
from app.services import readings as reading_service
from app.services.clock import today_ad
from rentcore.bs_calendar import ad_to_bs, bs_month_in_range, month_label

router = APIRouter(prefix="/api/v1", tags=["dues"], dependencies=[Depends(loopback_guard)])


def _check_month(bs_year: int, bs_month: int) -> None:
    if not bs_month_in_range(bs_year, bs_month):
        raise ApiError(
            400,
            "BS_DATE_OUT_OF_RANGE",
            "BS month is outside the supported range",
            {"value": f"{bs_year}-{bs_month}"},
        )


@router.get("/calendar/today")
def calendar_today(_user: User = Depends(current_user)) -> dict:
    today = today_ad()
    bs = ad_to_bs(today)
    return {
        "ad": today.isoformat(),
        "bs": {"year": bs.year, "month": bs.month, "day": bs.day},
        "month_label_en": month_label(bs.year, bs.month, "en"),
        "month_label_ne": month_label(bs.year, bs.month, "ne"),
    }


@router.get("/dues")
def list_dues(
    bs_year: int = Query(...),
    bs_month: int = Query(...),
    status: Literal["paid", "paid_with_discount", "partly_paid", "overdue", "unpaid"] | None = None,
    property_id: int | None = None,
    q: str | None = None,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    _check_month(bs_year, bs_month)
    dues_service.ensure_dues(db)
    return dues_service.month_view(db, bs_year, bs_month, status, property_id, q)


@router.get("/dues/outstanding")
def outstanding_dues(
    as_of: date | None = None,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    dues_service.ensure_dues(db)
    return dues_service.outstanding(db, as_of)


@router.get("/rent-dues/{due_id}")
def get_due(
    due_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    dues_service.ensure_dues(db)
    return dues_service.due_detail(db, due_id)


@router.get("/agreements/{agreement_id}/ledger")
def get_ledger(
    agreement_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    dues_service.ensure_dues(db)
    return dues_service.agreement_ledger(db, agreement_id)


@router.get("/agreements/{agreement_id}/readings")
def list_readings(
    agreement_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return reading_service.list_readings(db, agreement_id)


@router.post("/agreements/{agreement_id}/rent-changes", status_code=201)
def create_rent_change(
    agreement_id: int,
    body: RentChangeCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    dues_service.ensure_dues(db)
    return dues_service.create_rent_change(
        db,
        agreement_id,
        body.effective_bs_year,
        body.effective_bs_month,
        body.new_rent,
        body.reason,
        user,
    )


@router.post("/meter-readings", status_code=201)
def create_reading(
    body: ReadingCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return reading_service.enter_reading(
        db, body.agreement_id, body.bs_year, body.bs_month, body.new_reading, user
    )


@router.patch("/meter-readings/{reading_id}")
def correct_reading(
    reading_id: int,
    body: ReadingCorrect,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return reading_service.correct_reading(
        db, reading_id, body.new_reading, body.reason, user
    )


@router.post("/rent-dues/{due_id}/discounts", status_code=201)
def add_discount(
    due_id: int,
    body: DiscountCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return discount_service.add_discount(db, due_id, body.amount, body.reason, user)


@router.post("/discounts/{discount_id}/void")
def void_discount(
    discount_id: int,
    body: DiscountVoid,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return discount_service.void_discount(db, discount_id, body.reason, user)
