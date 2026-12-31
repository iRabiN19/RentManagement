"""Tenant routes."""

from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, loopback_guard
from app.db.models import User
from app.schemas.tenants import TenantCreate, TenantUpdate
from app.services import tenants as service

router = APIRouter(
    prefix="/api/v1", tags=["tenants"], dependencies=[Depends(loopback_guard)]
)


@router.get("/tenants")
def list_tenants(
    status: Literal["active", "former", "all"] = "active",
    q: str | None = None,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.list_tenants(db, status, q)


@router.post("/tenants", status_code=201)
def create_tenant(
    body: TenantCreate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.create_tenant(db, body)


@router.get("/tenants/{tenant_id}")
def get_tenant(
    tenant_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.tenant_detail(db, service.get_tenant(db, tenant_id))


@router.patch("/tenants/{tenant_id}")
def update_tenant(
    tenant_id: int,
    body: TenantUpdate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.update_tenant(db, tenant_id, body)


@router.post("/tenants/{tenant_id}/archive")
def archive_tenant(
    tenant_id: int,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return service.archive_tenant(db, tenant_id)
