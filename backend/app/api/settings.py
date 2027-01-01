"""Settings routes: a whitelisted key/value store in app_settings."""

import json
import logging
from typing import Any

from fastapi import APIRouter, Body, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

import socket

from app.api.deps import current_user, get_db, loopback_guard
from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.models import AppSetting, User
from app.security.certs import current_fingerprint
from app.security.network import lan_ipv4
from app.config import settings as app_settings

from app.schemas.settings import DEFAULTS, validate_setting

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1", tags=["settings"], dependencies=[Depends(loopback_guard)]
)


def read_settings(db: Session) -> dict[str, Any]:
    """Return defaults overlaid with valid stored values; a bad row falls back to the default."""
    result = dict(DEFAULTS)
    for row in db.scalars(select(AppSetting)).all():
        if row.key not in DEFAULTS:
            continue
        try:
            value = json.loads(row.value)
        except ValueError:
            value = None
        clean, reason = validate_setting(row.key, value)
        if reason is not None:
            logger.warning("Ignoring invalid stored setting %s", row.key)
            continue
        result[row.key] = clean
    return result


@router.get("/settings/server-info")
def server_info(
    _user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    stored = read_settings(db)
    allow_lan = bool(stored.get("allow_lan", False))
    ip = lan_ipv4()
    return {
        "lan_ip": ip,
        "port": app_settings.api_port,
        "fingerprint": current_fingerprint(),
        "allow_lan": allow_lan,
        "lan_bound": bool(allow_lan and ip is not None),
        "server_name": socket.gethostname(),
    }


@router.get("/settings")
def get_settings(
    _user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    return {"settings": read_settings(db)}


@router.put("/settings")
def update_settings(
    body: dict[str, Any] = Body(default={}),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    changes: dict[str, Any] = {}
    for key, value in body.items():
        if key not in DEFAULTS:
            raise ApiError(400, "UNKNOWN_SETTING", "Unknown setting", {"key": key})
        clean, reason = validate_setting(key, value)
        if reason is not None:
            raise ApiError(
                400,
                "INVALID_SETTING_VALUE",
                "Invalid setting value",
                {"key": key, "reason": reason},
            )
        changes[key] = clean

    now = utcnow()
    for key, value in changes.items():
        row = db.get(AppSetting, key)
        stored = json.dumps(value)
        if row is None:
            db.add(AppSetting(key=key, value=stored, updated_at=now, updated_by=user.id))
        else:
            row.value = stored
            row.updated_at = now
            row.updated_by = user.id
    db.commit()
    return {"settings": read_settings(db)}
