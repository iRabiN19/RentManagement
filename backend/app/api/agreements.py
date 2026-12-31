"""Agreement routes."""

from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, loopback_guard
from app.db.models import User
from app.schemas.agreements import AgreementCreate, AgreementTerminate, AgreementUpdate
from app.services import agreements as service

router = APIRouter(
    prefix="/api/v1", tags=["agreements"], dependencies=[Depends(loopback_guard)]
)


@router.get("/agreements")
def list_agreements(
    status: Literal["active", "terminated", "all"] = "active",
    tenant_id: int | None = None,
    unit_id: int | None = None,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.list_agreements(db, status, tenant_id, unit_id)


@router.post("/agreements", status_code=201)
def create_agreement(
    body: AgreementCreate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.create_agreement(db, user, body)


@router.get("/agreements/{agreement_id}")
def get_agreement(
    agreement_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.agreement_detail(db, service.get_agreement(db, agreement_id))


@router.patch("/agreements/{agreement_id}")
def update_agreement(
    agreement_id: int,
    body: AgreementUpdate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.update_agreement(db, agreement_id, body)


@router.post("/agreements/{agreement_id}/terminate")
def terminate_agreement(
    agreement_id: int,
    body: AgreementTerminate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.terminate_agreement(db, agreement_id, body)
