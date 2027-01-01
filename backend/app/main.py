"""FastAPI application factory for the RentApp backend."""

import logging

from fastapi import FastAPI

from app.api import (
    agreements,
    auth,
    dues,
    legacy_ledger,
    pairing,
    payments,
    properties,
    settings,
    tenants,
    users,
)
from app.api.auth import API_VERSION
from app.api.errors import register_error_handlers

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(title="RentApp API", version=API_VERSION)
    register_error_handlers(app)
    app.include_router(auth.router)
    app.include_router(users.router)
    app.include_router(settings.router)
    app.include_router(pairing.router)
    app.include_router(properties.router)
    app.include_router(tenants.router)
    app.include_router(agreements.router)
    app.include_router(dues.router)
    app.include_router(legacy_ledger.router)
    app.include_router(payments.router)

    @app.on_event("startup")
    def _ensure_dues_on_startup() -> None:
        import os

        if os.environ.get("PYTEST_CURRENT_TEST"):
            return
        from app.db.session import SessionLocal
        from app.services.dues import ensure_dues

        try:
            with SessionLocal() as db:
                ensure_dues(db)
        except Exception as exc:  # dues must never block login
            logger.warning("Could not generate dues on startup: %s", exc)

    return app


app = create_app()
