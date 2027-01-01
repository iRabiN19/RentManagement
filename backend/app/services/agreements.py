"""Agreement services: start (locked), update terms and terminate."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.models import Agreement, MeterReading, Property, RentChange, Tenant, Unit, User
from app.schemas.agreements import AgreementCreate, AgreementTerminate, AgreementUpdate
from app.services.clock import today_ad
from app.services.dues import ensure_due, ensure_dues, month_start_bs, rent_in_force
from rentcore.bs_calendar import bs_today, month_label
from rentcore.money import to_money


def _money(value: Any) -> str:
    return str(to_money(value))


def _money_or_none(value: Any) -> str | None:
    if value is None:
        return None
    return str(to_money(value))


def _user_name(db: Session, user_id: int | None) -> str | None:
    if user_id is None:
        return None
    user = db.get(User, user_id)
    return user.display_name if user else None


def agreement_detail(db: Session, agreement: Agreement) -> dict[str, Any]:
    tenant = db.get(Tenant, agreement.tenant_id)
    unit = db.get(Unit, agreement.unit_id)
    prop = db.get(Property, unit.property_id) if unit else None
    current_bs = bs_today(today_ad())
    return {
        "id": agreement.id,
        "tenant_id": agreement.tenant_id,
        "unit_id": agreement.unit_id,
        "start_date_ad": agreement.start_date_ad.isoformat(),
        "due_day_bs": agreement.due_day_bs,
        "monthly_rent": _money(agreement.monthly_rent),
        "deposit_amount": _money(agreement.deposit_amount),
        "status": agreement.status,
        "end_date_ad": agreement.end_date_ad.isoformat() if agreement.end_date_ad else None,
        "end_reason": agreement.end_reason,
        "opening_direction": agreement.opening_direction,
        "opening_amount": _money(agreement.opening_amount),
        "opening_note": agreement.opening_note,
        "opening_credit_remaining": _money(agreement.opening_credit_remaining),
        "electricity_enabled": agreement.electricity_enabled,
        "electricity_start_reading": _money_or_none(agreement.electricity_start_reading),
        "water_enabled": agreement.water_enabled,
        "water_amount": _money(agreement.water_amount),
        "waste_enabled": agreement.waste_enabled,
        "waste_amount": _money(agreement.waste_amount),
        "created_by_name": _user_name(db, agreement.created_by),
        "tenant": (
            {"id": tenant.id, "full_name": tenant.full_name, "phone": tenant.phone}
            if tenant
            else None
        ),
        "unit": (
            {"id": unit.id, "label": unit.label, "unit_type": unit.unit_type}
            if unit
            else None
        ),
        "property": {"id": prop.id, "name": prop.name} if prop else None,
        "current_rent": _money(rent_in_force(db, agreement, current_bs.year, current_bs.month)),
        "rent_changes": [
            {
                "id": change.id,
                "effective_bs_year": change.effective_bs_year,
                "effective_bs_month": change.effective_bs_month,
                "month_label_en": month_label(change.effective_bs_year, change.effective_bs_month, "en"),
                "month_label_ne": month_label(change.effective_bs_year, change.effective_bs_month, "ne"),
                "new_rent": _money(change.new_rent),
                "reason": change.reason,
                "created_by_name": _user_name(db, change.created_by),
                "created_at": change.created_at.isoformat() if change.created_at else None,
            }
            for change in db.scalars(
                select(RentChange)
                .where(RentChange.agreement_id == agreement.id)
                .order_by(RentChange.effective_bs_year, RentChange.effective_bs_month)
            ).all()
        ],
    }


def _agreement_row(db: Session, agreement: Agreement) -> dict[str, Any]:
    tenant = db.get(Tenant, agreement.tenant_id)
    unit = db.get(Unit, agreement.unit_id)
    prop = db.get(Property, unit.property_id) if unit else None
    return {
        "id": agreement.id,
        "tenant_id": agreement.tenant_id,
        "tenant_name": tenant.full_name if tenant else None,
        "unit_id": agreement.unit_id,
        "unit_label": unit.label if unit else None,
        "property_name": prop.name if prop else None,
        "start_date_ad": agreement.start_date_ad.isoformat(),
        "monthly_rent": _money(agreement.monthly_rent),
        "due_day_bs": agreement.due_day_bs,
        "status": agreement.status,
        "end_date_ad": agreement.end_date_ad.isoformat() if agreement.end_date_ad else None,
    }


def _check_charge_rules(
    electricity_enabled: bool,
    electricity_start_reading: Any,
) -> None:
    if electricity_enabled and electricity_start_reading is None:
        raise ApiError(
            400, "ELECTRICITY_READING_REQUIRED", "Starting electricity reading is required"
        )
    if not electricity_enabled and electricity_start_reading is not None:
        raise ApiError(
            400, "ELECTRICITY_NOT_ENABLED", "Electricity is not enabled for this agreement"
        )


def create_agreement(db: Session, user: User, body: AgreementCreate) -> dict[str, Any]:
    unit = db.execute(
        select(Unit).where(Unit.id == body.unit_id).with_for_update()
    ).scalar_one_or_none()
    if unit is None:
        raise ApiError(404, "UNIT_NOT_FOUND", "Unit not found")
    tenant = db.get(Tenant, body.tenant_id)
    if tenant is None:
        raise ApiError(404, "TENANT_NOT_FOUND", "Tenant not found")
    if unit.is_archived:
        raise ApiError(409, "UNIT_ARCHIVED", "This unit is archived")
    if tenant.is_former:
        raise ApiError(409, "TENANT_ARCHIVED", "This tenant is archived")
    if db.scalar(
        select(Agreement.id).where(Agreement.unit_id == unit.id, Agreement.status == "active")
    ) is not None:
        raise ApiError(409, "UNIT_OCCUPIED", "This unit already has an active tenant")
    if db.scalar(
        select(Agreement.id).where(
            Agreement.tenant_id == tenant.id, Agreement.status == "active"
        )
    ) is not None:
        raise ApiError(
            409, "TENANT_HAS_ACTIVE_AGREEMENT", "This tenant already has an active agreement"
        )
    _check_charge_rules(body.electricity_enabled, body.electricity_start_reading)
    if body.opening_direction is None:
        if body.opening_amount != 0:
            raise ApiError(400, "INVALID_OPENING_BALANCE", "Opening amount needs a direction")
    elif body.opening_amount <= 0:
        raise ApiError(400, "INVALID_OPENING_BALANCE", "Opening amount must be greater than 0")

    opening_amount = to_money(body.opening_amount)
    agreement = Agreement(
        tenant_id=tenant.id,
        unit_id=unit.id,
        start_date_ad=body.start_date_ad,
        due_day_bs=body.due_day_bs,
        monthly_rent=to_money(body.monthly_rent),
        deposit_amount=to_money(body.deposit_amount),
        status="active",
        opening_direction=body.opening_direction,
        opening_amount=opening_amount,
        opening_note=(body.opening_note or "").strip() or None,
        opening_credit_remaining=(
            opening_amount if body.opening_direction == "credit" else to_money(0)
        ),
        electricity_enabled=body.electricity_enabled,
        electricity_start_reading=(
            to_money(body.electricity_start_reading)
            if body.electricity_start_reading is not None
            else None
        ),
        water_enabled=body.water_enabled,
        water_amount=to_money(body.water_amount),
        waste_enabled=body.waste_enabled,
        waste_amount=to_money(body.waste_amount),
        created_by=user.id,
    )
    db.add(agreement)
    db.flush()
    start_year, start_month = month_start_bs(agreement)
    ensure_due(db, agreement, start_year, start_month)
    db.commit()
    db.refresh(agreement)
    return agreement_detail(db, agreement)


def list_agreements(
    db: Session,
    status: str = "active",
    tenant_id: int | None = None,
    unit_id: int | None = None,
) -> dict[str, Any]:
    query = select(Agreement).order_by(Agreement.start_date_ad.desc(), Agreement.id.desc())
    if status in ("active", "terminated"):
        query = query.where(Agreement.status == status)
    if tenant_id is not None:
        query = query.where(Agreement.tenant_id == tenant_id)
    if unit_id is not None:
        query = query.where(Agreement.unit_id == unit_id)
    items = [_agreement_row(db, a) for a in db.scalars(query).all()]
    return {"items": items, "total": len(items)}


def get_agreement(db: Session, agreement_id: int) -> Agreement:
    agreement = db.get(Agreement, agreement_id)
    if agreement is None:
        raise ApiError(404, "AGREEMENT_NOT_FOUND", "Agreement not found")
    return agreement


def update_agreement(
    db: Session, agreement_id: int, body: AgreementUpdate
) -> dict[str, Any]:
    agreement = get_agreement(db, agreement_id)
    if agreement.status != "active":
        raise ApiError(409, "AGREEMENT_NOT_ACTIVE", "This agreement is not active")
    data = body.model_dump(exclude_unset=True)
    if "due_day_bs" in data and data["due_day_bs"] is not None:
        agreement.due_day_bs = data["due_day_bs"]
    if "deposit_amount" in data and data["deposit_amount"] is not None:
        agreement.deposit_amount = to_money(data["deposit_amount"])
    if "water_enabled" in data and data["water_enabled"] is not None:
        agreement.water_enabled = data["water_enabled"]
    if "water_amount" in data and data["water_amount"] is not None:
        agreement.water_amount = to_money(data["water_amount"])
    if "waste_enabled" in data and data["waste_enabled"] is not None:
        agreement.waste_enabled = data["waste_enabled"]
    if "waste_amount" in data and data["waste_amount"] is not None:
        agreement.waste_amount = to_money(data["waste_amount"])
    enabled = (
        data["electricity_enabled"]
        if data.get("electricity_enabled") is not None
        else agreement.electricity_enabled
    )
    reading = (
        data["electricity_start_reading"]
        if "electricity_start_reading" in data
        else agreement.electricity_start_reading
    )
    if "electricity_enabled" in data or "electricity_start_reading" in data:
        has_readings = db.scalar(
            select(MeterReading.id).where(MeterReading.agreement_id == agreement_id)
        ) is not None
        if has_readings and (
            (agreement.electricity_enabled and not enabled)
            or (
                reading is not None
                and (
                    agreement.electricity_start_reading is None
                    or to_money(reading) != to_money(agreement.electricity_start_reading)
                )
            )
        ):
            raise ApiError(
                409,
                "ELECTRICITY_HAS_READINGS",
                "Electricity readings exist; starting settings cannot change",
            )
        if enabled:
            _check_charge_rules(True, reading)
        else:
            if data.get("electricity_start_reading") is not None:
                raise ApiError(
                    400, "ELECTRICITY_NOT_ENABLED", "Electricity is not enabled for this agreement"
                )
            reading = None
        agreement.electricity_enabled = enabled
        agreement.electricity_start_reading = (
            to_money(reading) if reading is not None else None
        )
    db.commit()
    db.refresh(agreement)
    return agreement_detail(db, agreement)


def terminate_agreement(
    db: Session, agreement_id: int, body: AgreementTerminate
) -> dict[str, Any]:
    agreement = get_agreement(db, agreement_id)
    if agreement.status != "active":
        raise ApiError(409, "AGREEMENT_NOT_ACTIVE", "This agreement is not active")
    if body.end_date_ad < agreement.start_date_ad:
        raise ApiError(400, "END_BEFORE_START", "End date cannot be before the start date")
    if body.end_date_ad > today_ad():
        raise ApiError(400, "END_IN_FUTURE", "End date cannot be in the future")
    agreement.status = "terminated"
    agreement.end_date_ad = body.end_date_ad
    agreement.end_reason = (body.reason or "").strip() or None
    db.commit()
    ensure_dues(db)
    db.refresh(agreement)
    return agreement_detail(db, agreement)
