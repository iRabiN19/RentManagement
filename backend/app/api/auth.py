"""Health, first-run setup and authentication routes."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import (
    AuthContext,
    current_auth,
    ensure_strong_password,
    get_db,
    is_loopback,
    loopback_guard,
)
from app.api.errors import ApiError
from app.api.users import public_user, revoke_sessions
from app.db.base import utcnow
from app.db.models import User, UserSession
from app.schemas.auth import ChangePasswordRequest, LoginRequest
from app.schemas.users import OwnerSetupRequest
from app.security.passwords import DUMMY_PASSWORD_HASH, hash_password, verify_password
from app.security.throttle import LoginThrottle
from app.security.tokens import new_session_token

API_VERSION = "0.1.0"
SESSION_DAYS = 30

router = APIRouter(
    prefix="/api/v1", tags=["auth"], dependencies=[Depends(loopback_guard)]
)

_default_throttle = LoginThrottle()


def get_throttle() -> LoginThrottle:
    return _default_throttle


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    revision = db.scalar(text("SELECT version_num FROM alembic_version"))
    setup_required = db.scalar(select(func.count()).select_from(User)) == 0
    return {
        "status": "ok",
        "api_version": API_VERSION,
        "schema_version": revision,
        "setup_required": setup_required,
        "time": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/setup/owner", status_code=201)
def setup_owner(
    body: OwnerSetupRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    if not is_loopback(request):
        raise ApiError(403, "SETUP_LOCAL_ONLY", "Owner setup is allowed from this PC only")
    existing = db.scalar(select(func.count()).select_from(User))
    if existing:
        raise ApiError(403, "SETUP_ALREADY_DONE", "The owner account already exists")
    ensure_strong_password(body.password)
    user = User(
        username=body.username,
        display_name=body.display_name,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ApiError(403, "SETUP_ALREADY_DONE", "The owner account already exists") from None
    db.refresh(user)
    return {"user": public_user(user)}


@router.post("/auth/login")
def login(
    body: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
    throttle: LoginThrottle = Depends(get_throttle),
) -> dict:
    client_host = request.client.host if request.client else "unknown"
    key = (body.username.lower(), client_host)
    if not throttle.allow(key):
        raise ApiError(
            429,
            "RATE_LIMITED",
            "Too many failed login attempts",
            {"retry_after_seconds": throttle.retry_after_seconds(key)},
        )

    user = db.scalar(select(User).where(User.username == body.username.lower()))
    stored_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
    password_ok = verify_password(body.password, stored_hash)
    if user is None or not password_ok:
        throttle.record_failure(key)
        raise ApiError(401, "INVALID_CREDENTIALS", "Invalid username or password")
    if not user.is_active:
        raise ApiError(403, "USER_DISABLED", "User is disabled")

    throttle.reset(key)
    token, token_hash = new_session_token()
    now = utcnow()
    expires_at = now + timedelta(days=SESSION_DAYS)
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=token_hash,
            created_at=now,
            expires_at=expires_at,
        )
    )
    db.commit()
    return {
        "token": token,
        "expires_at": expires_at.isoformat(),
        "user": {
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "is_active": user.is_active,
        },
    }


@router.post("/auth/logout", status_code=204)
def logout(
    auth: AuthContext = Depends(current_auth), db: Session = Depends(get_db)
) -> Response:
    auth.session.revoked_at = utcnow()
    db.commit()
    return Response(status_code=204)


@router.post("/auth/change-password", status_code=204)
def change_password(
    body: ChangePasswordRequest,
    auth: AuthContext = Depends(current_auth),
    db: Session = Depends(get_db),
) -> Response:
    if not verify_password(body.old_password, auth.user.password_hash):
        raise ApiError(400, "WRONG_PASSWORD", "Old password is incorrect")
    ensure_strong_password(body.new_password)
    auth.user.password_hash = hash_password(body.new_password)
    revoke_sessions(db, auth.user.id, except_session_id=auth.session.id)
    db.commit()
    return Response(status_code=204)


@router.get("/auth/me")
def me(auth: AuthContext = Depends(current_auth)) -> dict:
    return {
        "user": public_user(auth.user),
        "expires_at": auth.session.expires_at.isoformat(),
    }
