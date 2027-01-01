"""Legacy ledger review routes."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import current_user, get_db, loopback_guard
from app.db.models import User
from app.schemas.legacy_ledger import LegacyLedgerUpdate
from app.services import legacy_ledger as legacy_service

router = APIRouter(prefix="/api/v1", tags=["legacy-ledger"], dependencies=[Depends(loopback_guard)])


@router.get("/legacy-ledger")
def list_legacy_ledger(
    status: Literal["confirmed", "unconfirmed"] | None = None,
    page: int | None = Query(None, ge=1),
    q: str | None = None,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return legacy_service.list_rows(db, status, page, q)


@router.patch("/legacy-ledger/{row_id}")
def update_legacy_ledger(
    row_id: int,
    body: LegacyLedgerUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    return legacy_service.update_row(db, row_id, body.model_dump(exclude_unset=True), user)
