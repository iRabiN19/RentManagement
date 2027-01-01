"""Tenant services: profile, search, archive rule and current agreement summary."""

from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.models import Agreement, Property, Tenant, Unit, User
from app.schemas.tenants import TenantCreate, TenantUpdate
from rentcore.money import to_money


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _active_agreement(db: Session, tenant_id: int) -> Agreement | None:
    return db.scalar(
        select(Agreement).where(
            Agreement.tenant_id == tenant_id, Agreement.status == "active"
        )
    )


def _agreement_summary(db: Session, agreement: Agreement) -> dict[str, Any]:
    unit = db.get(Unit, agreement.unit_id)
    prop = db.get(Property, unit.property_id) if unit else None
    return {
        "agreement_id": agreement.id,
        "unit_id": agreement.unit_id,
        "unit_label": unit.label if unit else None,
        "unit_type": unit.unit_type if unit else None,
        "property_id": prop.id if prop else None,
        "property_name": prop.name if prop else None,
        "start_date_ad": agreement.start_date_ad.isoformat(),
        "due_day_bs": agreement.due_day_bs,
        "monthly_rent": str(to_money(agreement.monthly_rent)),
        "deposit_amount": str(to_money(agreement.deposit_amount)),
        "electricity_enabled": agreement.electricity_enabled,
        "electricity_start_reading": (
            f"{agreement.electricity_start_reading:.2f}"
            if agreement.electricity_start_reading is not None
            else None
        ),
        "water_enabled": agreement.water_enabled,
        "water_amount": str(to_money(agreement.water_amount)),
        "waste_enabled": agreement.waste_enabled,
        "waste_amount": str(to_money(agreement.waste_amount)),
    }


def _current_info(db: Session, tenant_id: int) -> tuple[str | None, str | None, int | None]:
    agreement = _active_agreement(db, tenant_id)
    if agreement is None:
        return None, None, None
    unit = db.get(Unit, agreement.unit_id)
    prop = db.get(Property, unit.property_id) if unit else None
    return (
        unit.label if unit else None,
        prop.name if prop else None,
        agreement.id,
    )


def tenant_row(db: Session, tenant: Tenant) -> dict[str, Any]:
    current_unit, current_property, current_id = _current_info(db, tenant.id)
    return {
        "id": tenant.id,
        "full_name": tenant.full_name,
        "phone": tenant.phone,
        "is_former": tenant.is_former,
        "current_unit": current_unit,
        "current_property": current_property,
        "current_agreement_id": current_id,
    }


def tenant_detail(db: Session, tenant: Tenant) -> dict[str, Any]:
    agreement = _active_agreement(db, tenant.id)
    creator = db.get(User, getattr(tenant, "created_by", None) or 0)
    return {
        "id": tenant.id,
        "full_name": tenant.full_name,
        "phone": tenant.phone,
        "alt_phone": tenant.alt_phone,
        "id_type": tenant.id_type,
        "id_number": tenant.id_number,
        "address": tenant.address,
        "emergency_name": tenant.emergency_name,
        "emergency_phone": tenant.emergency_phone,
        "notes": tenant.notes,
        "is_former": tenant.is_former,
        "created_by_name": creator.display_name if creator else None,
        "current_agreement": _agreement_summary(db, agreement) if agreement else None,
    }


def list_tenants(db: Session, status: str = "active", q: str | None = None) -> dict[str, Any]:
    query = select(Tenant).order_by(Tenant.full_name, Tenant.id)
    if status == "active":
        query = query.where(Tenant.is_former.is_(False))
    elif status == "former":
        query = query.where(Tenant.is_former.is_(True))
    text = (q or "").strip().lower()
    if text:
        query = query.where(
            or_(
                func.lower(Tenant.full_name).like(f"%{text}%"),
                func.lower(func.coalesce(Tenant.phone, "")).like(f"%{text}%"),
            )
        )
    items = [tenant_row(db, t) for t in db.scalars(query).all()]
    return {"items": items, "total": len(items)}


def get_tenant(db: Session, tenant_id: int) -> Tenant:
    tenant = db.get(Tenant, tenant_id)
    if tenant is None:
        raise ApiError(404, "TENANT_NOT_FOUND", "Tenant not found")
    return tenant


def create_tenant(db: Session, body: TenantCreate) -> dict[str, Any]:
    full_name = body.full_name.strip()
    if not full_name:
        raise ApiError(422, "VALIDATION_ERROR", "Request validation failed", {"fields": ["full_name"]})
    tenant = Tenant(
        full_name=full_name,
        phone=_clean(body.phone),
        alt_phone=_clean(body.alt_phone),
        id_type=_clean(body.id_type),
        id_number=_clean(body.id_number),
        address=_clean(body.address),
        emergency_name=_clean(body.emergency_name),
        emergency_phone=_clean(body.emergency_phone),
        notes=_clean(body.notes),
        is_former=False,
    )
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant_detail(db, tenant)


def update_tenant(db: Session, tenant_id: int, body: TenantUpdate) -> dict[str, Any]:
    tenant = get_tenant(db, tenant_id)
    data = body.model_dump(exclude_unset=True)
    if "full_name" in data and data["full_name"] is not None:
        full_name = data["full_name"].strip()
        if not full_name:
            raise ApiError(422, "VALIDATION_ERROR", "Request validation failed", {"fields": ["full_name"]})
        tenant.full_name = full_name
    for field in (
        "phone", "alt_phone", "id_type", "id_number", "address",
        "emergency_name", "emergency_phone", "notes",
    ):
        if field in data:
            setattr(tenant, field, _clean(data[field]))
    db.commit()
    db.refresh(tenant)
    return tenant_detail(db, tenant)


def archive_tenant(db: Session, tenant_id: int) -> dict[str, Any]:
    tenant = get_tenant(db, tenant_id)
    if tenant.is_former:
        return tenant_detail(db, tenant)
    if _active_agreement(db, tenant.id) is not None:
        raise ApiError(409, "TENANT_HAS_ACTIVE_AGREEMENT", "This tenant has an active agreement")
    tenant.is_former = True
    db.commit()
    db.refresh(tenant)
    return tenant_detail(db, tenant)
