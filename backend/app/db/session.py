"""Engine and session factory for the backend database."""

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def make_engine(url: str) -> Engine:
    """Create an engine for a given URL (used by tests)."""
    return create_engine(url, pool_pre_ping=True, echo=False)
