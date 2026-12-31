"""FastAPI application factory for the RentApp backend."""

from fastapi import FastAPI

from app.api import agreements, auth, pairing, properties, settings, tenants, users
from app.api.auth import API_VERSION
from app.api.errors import register_error_handlers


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
    return app


app = create_app()
