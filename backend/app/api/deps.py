"""FastAPI dependencies: database session, loopback gate and current user."""

from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.db.models import Device, User, UserSession
from app.security.passwords import MIN_PASSWORD_LENGTH
from app.security.tokens import hash_token


bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Paste the token returned by POST /api/v1/auth/login.",
)


def get_db():
    """Yield a database session and close it after the request."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def is_loopback(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in {"127.0.0.1", "::1", "testclient"}


ALLOWED_NON_LOOPBACK_PATHS = {"/api/v1/pairing/claim"}


def loopback_guard(request: Request, db: Session = Depends(get_db)) -> None:
    """Non-local callers need a valid, non-revoked device token."""
    if is_loopback(request):
        return
    if request.url.path in ALLOWED_NON_LOOPBACK_PATHS:
        return
    token = request.headers.get("X-Device-Token")
    if not token:
        raise ApiError(
            401, "DEVICE_TOKEN_REQUIRED", "Device token required for non-local requests"
        )
    device = db.scalar(select(Device).where(Device.token_hash == hash_token(token)))
    if device is None or device.is_revoked:
        raise ApiError(403, "DEVICE_REVOKED", "This device is no longer paired")
    request.state.device = device


@dataclass
class AuthContext:
    user: User
    session: UserSession


def current_auth(
    request: Request,
    db: Session = Depends(get_db),
    _: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthContext:
    """Resolve the Bearer token to a live session and its active user."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ApiError(401, "NOT_AUTHENTICATED", "Authentication required")
    token = header[len("Bearer "):].strip()
    if not token:
        raise ApiError(401, "NOT_AUTHENTICATED", "Authentication required")

    session_row = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_token(token))
    )
    if session_row is None or session_row.revoked_at is not None:
        raise ApiError(401, "NOT_AUTHENTICATED", "Authentication required")
    if session_row.expires_at <= utcnow():
        raise ApiError(401, "SESSION_EXPIRED", "Session has expired")
    user = db.get(User, session_row.user_id)
    if user is None or not user.is_active:
        raise ApiError(401, "NOT_AUTHENTICATED", "Authentication required")
    return AuthContext(user=user, session=session_row)


def current_user(auth: AuthContext = Depends(current_auth)) -> User:
    return auth.user


def ensure_strong_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ApiError(
            400, "WEAK_PASSWORD", f"Password must be at least {MIN_PASSWORD_LENGTH} characters"
        )
