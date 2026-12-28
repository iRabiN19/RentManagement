"""Session tokens: send the raw token once; store only its sha256 hash."""

import hashlib
import secrets


def hash_token(token: str) -> str:
    """Return the sha256 hex digest stored in user_sessions.token_hash."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_session_token() -> tuple[str, str]:
    """Return (raw_token, token_hash) for a new session."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)
