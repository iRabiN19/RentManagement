"""Pairing endpoints: short-lived codes, device claiming, device management."""

import logging
import secrets
import string

logger = logging.getLogger(__name__)
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_auth, current_user, get_db, is_loopback, loopback_guard
from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.models import Device, PairingCode
from app.schemas.pairing import PAIRING_CODE_LENGTH, PairingClaimRequest
from app.security.certs import current_fingerprint
from app.security.network import lan_ipv4
from app.security.throttle import LoginThrottle
from app.security.tokens import hash_token, new_session_token

router = APIRouter(
    prefix="/api/v1", tags=["pairing"], dependencies=[Depends(loopback_guard)]
)

_pairing_throttle = LoginThrottle(max_failures=5, window_seconds=900)


def get_pairing_throttle() -> LoginThrottle:
    return _pairing_throttle


def _generate_code() -> str:
    return "".join(secrets.choice(string.digits) for _ in range(PAIRING_CODE_LENGTH))


@router.post("/pairing/sessions", status_code=201)
def create_pairing_session(
    request: Request,
    auth=Depends(current_auth),
    db: Session = Depends(get_db),
) -> dict:
    if not is_loopback(request):
        raise ApiError(403, "PAIRING_LOCAL_ONLY", "Pairing is allowed from this PC only")
    host = lan_ipv4()
    if host is None:
        raise ApiError(409, "NO_LAN_ADDRESS", "This PC is not on a Wi-Fi or LAN network")
    code = _generate_code()
    expires_at = utcnow() + timedelta(minutes=5)
    row = PairingCode(
        code_hash=hash_token(code),
        expires_at=expires_at,
        created_by=auth.user.id,
    )
    db.add(row)
    db.commit()
    logger.info("pairing session created by user %s", auth.user.id)
    port = request.url.port or 443
    return {
        "id": row.id,
        "code": code,
        "host": host,
        "port": port,
        "fingerprint": current_fingerprint(),
        "expires_at": expires_at.isoformat(),
    }


@router.post("/pairing/claim", status_code=201)
def claim_pairing(
    body: PairingClaimRequest,
    request: Request,
    db: Session = Depends(get_db),
    throttle: LoginThrottle = Depends(get_pairing_throttle),
) -> dict:
    client_host = request.client.host if request.client else "unknown"
    if not throttle.allow(client_host):
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Too many failed pairing attempts",
            {"retry_after_seconds": throttle.retry_after_seconds(client_host)},
        )

    row = db.scalar(
        select(PairingCode).where(PairingCode.code_hash == hash_token(body.code))
    )
    now = utcnow()
    if row is None:
        error = ("PAIR_CODE_INVALID", "Pairing code is invalid")
    elif row.used_at is not None:
        error = ("PAIR_CODE_USED", "Pairing code has already been used")
    elif row.expires_at <= now:
        error = ("PAIR_CODE_EXPIRED", "Pairing code has expired")
    else:
        error = None
    if error is not None:
        throttle.record_failure(client_host)
        raise ApiError(400, *error)

    token, token_hash = new_session_token()
    device = Device(name=body.device_name, token_hash=token_hash, paired_at=now)
    row.used_at = now
    db.add(device)
    db.commit()
    throttle.reset(client_host)
    logger.info("device %s paired from %s", device.id, client_host)
    return {"device_id": device.id, "device_token": token}


@router.get("/devices")
def list_devices(
    _user=Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    devices = db.scalars(select(Device).order_by(Device.paired_at.desc())).all()
    items = [
        {
            "id": d.id,
            "name": d.name,
            "paired_at": d.paired_at.isoformat() if d.paired_at else None,
            "last_sync_at": d.last_sync_at.isoformat() if d.last_sync_at else None,
            "is_revoked": d.is_revoked,
        }
        for d in devices
    ]
    return {"items": items, "total": len(items)}


@router.post("/devices/{device_id}/revoke", status_code=204)
def revoke_device(
    device_id: int,
    _user=Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    device = db.get(Device, device_id)
    if device is None:
        raise ApiError(404, "DEVICE_NOT_FOUND", "Device not found")
    if not device.is_revoked:
        device.is_revoked = True
        device.revoked_at = utcnow()
        db.commit()
        logger.info("device %s revoked", device_id)
    return Response(status_code=204)
