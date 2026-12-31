"""Property and unit routes."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, loopback_guard
from app.db.models import User
from app.schemas.properties import PropertyCreate, PropertyUpdate, UnitCreate, UnitUpdate
from app.services import properties as service

router = APIRouter(
    prefix="/api/v1", tags=["properties"], dependencies=[Depends(loopback_guard)]
)


@router.get("/properties")
def list_properties(
    include_archived: bool = False,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.list_properties(db, include_archived)


@router.post("/properties", status_code=201)
def create_property(
    body: PropertyCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.create_property(db, user, body)


@router.patch("/properties/{property_id}")
def update_property(
    property_id: int,
    body: PropertyUpdate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.update_property(db, property_id, body)


@router.post("/properties/{property_id}/archive")
def archive_property(
    property_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.archive_property(db, property_id)


@router.get("/properties/{property_id}/units")
def list_property_units(
    property_id: int,
    include_archived: bool = False,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.list_property_units(db, property_id, include_archived)


@router.post("/properties/{property_id}/units", status_code=201)
def create_unit(
    property_id: int,
    body: UnitCreate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.create_unit(db, property_id, body)


@router.get("/units")
def list_units(
    status: Literal["vacant", "occupied"] | None = None,
    property_id: int | None = None,
    include_archived: bool = False,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.list_units(db, status, property_id, include_archived)


@router.patch("/units/{unit_id}")
def update_unit(
    unit_id: int,
    body: UnitUpdate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.update_unit(db, unit_id, body)


@router.post("/units/{unit_id}/archive")
def archive_unit(
    unit_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.archive_unit(db, unit_id)
