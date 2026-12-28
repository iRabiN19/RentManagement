"""User management routes (all require authentication)."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import current_user, ensure_strong_password, get_db, loopback_guard
from app.api.errors import ApiError
from app.db.base import utcnow
from app.db.models import User, UserSession
from app.schemas.users import ResetPasswordRequest, UserCreate, UserUpdate
from app.security.passwords import hash_password

router = APIRouter(
    prefix="/api/v1", tags=["users"], dependencies=[Depends(loopback_guard)]
)


def public_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def revoke_sessions(db: Session, user_id: int, except_session_id: int | None = None) -> None:
    now = utcnow()
    sessions = db.scalars(
        select(UserSession).where(
            UserSession.user_id == user_id, UserSession.revoked_at.is_(None)
        )
    ).all()
    for session_row in sessions:
        if except_session_id is not None and session_row.id == except_session_id:
            continue
        session_row.revoked_at = now


@router.get("/users")
def list_users(
    _user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    users = db.scalars(select(User).order_by(User.username)).all()
    return {"items": [public_user(user) for user in users], "total": len(users)}


@router.post("/users", status_code=201)
def create_user(
    body: UserCreate,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    ensure_strong_password(body.password)
    if db.scalar(select(User).where(User.username == body.username)) is not None:
        raise ApiError(409, "USERNAME_TAKEN", "Username is already taken")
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
        raise ApiError(409, "USERNAME_TAKEN", "Username is already taken") from None
    db.refresh(user)
    return {"user": public_user(user)}


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    body: UserUpdate,
    current: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "USER_NOT_FOUND", "User not found")
    if body.display_name is not None:
        user.display_name = body.display_name
    if body.is_active is not None:
        if user.id == current.id and body.is_active is False:
            raise ApiError(400, "CANNOT_DISABLE_SELF", "You cannot disable your own account")
        user.is_active = body.is_active
        if body.is_active is False:
            revoke_sessions(db, user.id)
    db.commit()
    db.refresh(user)
    return {"user": public_user(user)}


@router.post("/users/{user_id}/reset-password", status_code=204)
def reset_password(
    user_id: int,
    body: ResetPasswordRequest,
    _user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> Response:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "USER_NOT_FOUND", "User not found")
    ensure_strong_password(body.new_password)
    user.password_hash = hash_password(body.new_password)
    revoke_sessions(db, user.id)
    db.commit()
    return Response(status_code=204)
