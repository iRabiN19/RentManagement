"""Property and unit services: archive rules and derived occupancy."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.models import Agreement, Property, Unit, User
from app.schemas.properties import PropertyCreate, PropertyUpdate, UnitCreate, UnitUpdate


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _user_name(db: Session, user_id: int | None) -> str | None:
    if user_id is None:
        return None
    user = db.get(User, user_id)
    return user.display_name if user else None


def _name_taken(db: Session, name: str, exclude_id: int | None = None) -> bool:
    row = db.scalar(
        select(Property.id).where(
            Property.is_archived.is_(False),
            func.lower(Property.name) == name.lower(),
            Property.id != exclude_id if exclude_id is not None else True,
        )
    )
    return row is not None


def _unit_taken(db: Session, property_id: int, label: str, exclude_id: int | None = None) -> bool:
    row = db.scalar(
        select(Unit.id).where(
            Unit.property_id == property_id,
            func.lower(Unit.label) == label.lower(),
            Unit.id != exclude_id if exclude_id is not None else True,
        )
    )
    return row is not None


def property_out(db: Session, prop: Property) -> dict[str, Any]:
    units = db.scalars(
        select(Unit).where(Unit.property_id == prop.id, Unit.is_archived.is_(False))
    ).all()
    unit_ids = [u.id for u in units]
    occupied = 0
    if unit_ids:
        occupied = db.scalar(
            select(func.count(func.distinct(Agreement.unit_id))).where(
                Agreement.unit_id.in_(unit_ids), Agreement.status == "active"
            )
        ) or 0
    return {
        "id": prop.id,
        "name": prop.name,
        "address": prop.address,
        "notes": prop.notes,
        "is_archived": prop.is_archived,
        "unit_count": len(units),
        "occupied_count": int(occupied),
        "created_by_name": _user_name(db, prop.created_by),
    }


def get_property(db: Session, property_id: int) -> Property:
    prop = db.get(Property, property_id)
    if prop is None:
        raise ApiError(404, "PROPERTY_NOT_FOUND", "Property not found")
    return prop


def list_properties(db: Session, include_archived: bool = False) -> dict[str, Any]:
    query = select(Property).order_by(Property.name, Property.id)
    if not include_archived:
        query = query.where(Property.is_archived.is_(False))
    items = [property_out(db, p) for p in db.scalars(query).all()]
    return {"items": items, "total": len(items)}


def create_property(db: Session, user: User, body: PropertyCreate) -> dict[str, Any]:
    name = body.name.strip()
    if not name:
        raise ApiError(422, "VALIDATION_ERROR", "Request validation failed", {"fields": ["name"]})
    if _name_taken(db, name):
        raise ApiError(409, "PROPERTY_NAME_TAKEN", "A property with this name already exists")
    prop = Property(
        name=name,
        address=_clean(body.address),
        notes=_clean(body.notes),
        is_archived=False,
        created_by=user.id,
    )
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return property_out(db, prop)


def update_property(db: Session, property_id: int, body: PropertyUpdate) -> dict[str, Any]:
    prop = get_property(db, property_id)
    if prop.is_archived:
        raise ApiError(409, "PROPERTY_ARCHIVED", "This property is archived")
    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        name = data["name"].strip()
        if not name:
            raise ApiError(422, "VALIDATION_ERROR", "Request validation failed", {"fields": ["name"]})
        if _name_taken(db, name, exclude_id=prop.id):
            raise ApiError(409, "PROPERTY_NAME_TAKEN", "A property with this name already exists")
        prop.name = name
    if "address" in data:
        prop.address = _clean(data["address"])
    if "notes" in data:
        prop.notes = _clean(data["notes"])
    db.commit()
    db.refresh(prop)
    return property_out(db, prop)


def archive_property(db: Session, property_id: int) -> dict[str, Any]:
    prop = get_property(db, property_id)
    if prop.is_archived:
        return property_out(db, prop)
    unit_ids = db.scalars(select(Unit.id).where(Unit.property_id == prop.id)).all()
    if unit_ids:
        active = db.scalar(
            select(func.count()).select_from(Agreement).where(
                Agreement.unit_id.in_(unit_ids), Agreement.status == "active"
            )
        )
        if active:
            raise ApiError(
                409, "PROPERTY_HAS_ACTIVE_AGREEMENT",
                "A unit in this property has an active agreement",
            )
    for unit in db.scalars(select(Unit).where(Unit.property_id == prop.id)).all():
        unit.is_archived = True
    prop.is_archived = True
    db.commit()
    db.refresh(prop)
    return property_out(db, prop)


def _unit_rows(db: Session, units: list[Unit]) -> list[dict[str, Any]]:
    unit_ids = [u.id for u in units]
    active: dict[int, Agreement] = {}
    if unit_ids:
        for agreement in db.scalars(
            select(Agreement).where(
                Agreement.unit_id.in_(unit_ids), Agreement.status == "active"
            )
        ).all():
            active[agreement.unit_id] = agreement
    property_names = {
        p.id: p.name
        for p in db.scalars(
            select(Property).where(Property.id.in_({u.property_id for u in units}))
        ).all()
    } if units else {}
    rows = []
    for unit in units:
        agreement = active.get(unit.id)
        rows.append(
            {
                "id": unit.id,
                "property_id": unit.property_id,
                "property_name": property_names.get(unit.property_id),
                "label": unit.label,
                "unit_type": unit.unit_type,
                "floor": unit.floor,
                "notes": unit.notes,
                "is_archived": unit.is_archived,
                "status": "occupied" if agreement else "vacant",
                "tenant_id": agreement.tenant_id if agreement else None,
                "tenant_name": agreement.tenant.full_name if agreement else None,
                "agreement_id": agreement.id if agreement else None,
            }
        )
    return rows


def _unit_out(db: Session, unit: Unit) -> dict[str, Any]:
    return _unit_rows(db, [unit])[0]


def list_property_units(
    db: Session, property_id: int, include_archived: bool = False
) -> dict[str, Any]:
    get_property(db, property_id)
    query = select(Unit).where(Unit.property_id == property_id).order_by(Unit.label, Unit.id)
    if not include_archived:
        query = query.where(Unit.is_archived.is_(False))
    items = _unit_rows(db, list(db.scalars(query).all()))
    return {"items": items, "total": len(items)}


def list_units(
    db: Session,
    status: str | None = None,
    property_id: int | None = None,
    include_archived: bool = False,
) -> dict[str, Any]:
    query = select(Unit).order_by(Unit.label, Unit.id)
    if property_id is not None:
        get_property(db, property_id)
        query = query.where(Unit.property_id == property_id)
    if not include_archived:
        query = query.where(Unit.is_archived.is_(False))
    items = _unit_rows(db, list(db.scalars(query).all()))
    if status in ("vacant", "occupied"):
        items = [item for item in items if item["status"] == status]
    return {"items": items, "total": len(items)}


def get_unit(db: Session, unit_id: int) -> Unit:
    unit = db.get(Unit, unit_id)
    if unit is None:
        raise ApiError(404, "UNIT_NOT_FOUND", "Unit not found")
    return unit


def create_unit(db: Session, property_id: int, body: UnitCreate) -> dict[str, Any]:
    prop = get_property(db, property_id)
    if prop.is_archived:
        raise ApiError(409, "PROPERTY_ARCHIVED", "This property is archived")
    label = body.label.strip()
    if not label:
        raise ApiError(422, "VALIDATION_ERROR", "Request validation failed", {"fields": ["label"]})
    if _unit_taken(db, property_id, label):
        raise ApiError(409, "UNIT_LABEL_TAKEN", "This unit label already exists in the property")
    unit = Unit(
        property_id=property_id,
        label=label,
        unit_type=body.unit_type,
        floor=_clean(body.floor),
        notes=_clean(body.notes),
        is_archived=False,
    )
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return _unit_out(db, unit)


def update_unit(db: Session, unit_id: int, body: UnitUpdate) -> dict[str, Any]:
    unit = get_unit(db, unit_id)
    if unit.is_archived:
        raise ApiError(409, "UNIT_ARCHIVED", "This unit is archived")
    data = body.model_dump(exclude_unset=True)
    if "label" in data and data["label"] is not None:
        label = data["label"].strip()
        if not label:
            raise ApiError(422, "VALIDATION_ERROR", "Request validation failed", {"fields": ["label"]})
        if _unit_taken(db, unit.property_id, label, exclude_id=unit.id):
            raise ApiError(409, "UNIT_LABEL_TAKEN", "This unit label already exists in the property")
        unit.label = label
    if "unit_type" in data and data["unit_type"] is not None:
        unit.unit_type = data["unit_type"]
    if "floor" in data:
        unit.floor = _clean(data["floor"])
    if "notes" in data:
        unit.notes = _clean(data["notes"])
    db.commit()
    db.refresh(unit)
    return _unit_out(db, unit)


def archive_unit(db: Session, unit_id: int) -> dict[str, Any]:
    unit = get_unit(db, unit_id)
    if unit.is_archived:
        return _unit_out(db, unit)
    active = db.scalar(
        select(func.count()).select_from(Agreement).where(
            Agreement.unit_id == unit.id, Agreement.status == "active"
        )
    )
    if active:
        raise ApiError(409, "UNIT_HAS_ACTIVE_AGREEMENT", "This unit has an active agreement")
    unit.is_archived = True
    db.commit()
    db.refresh(unit)
    return _unit_out(db, unit)
