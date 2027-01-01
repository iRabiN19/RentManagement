"""Fixtures for backend tests. Tests run only on a *_test database."""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.api.auth import get_throttle
from app.api.deps import get_db
from app.config import settings
from app.db.session import make_engine
from app.main import create_app
from app.security.throttle import LoginThrottle

BACKEND_DIR = Path(__file__).resolve().parents[1]
TABLES_IN_DELETE_ORDER = [
    "payment_allocations",
    "payments",
    "receipt_counters",
    "legacy_ledger_rows",
    "discounts",
    "rent_dues",
    "meter_readings",
    "pairing_codes",
    "devices",
    "rent_changes",
    "agreements",
    "units",
    "properties",
    "tenants",
    "app_settings",
    "user_sessions",
    "users",
]


def _test_url() -> str:
    url = os.environ.get("DATABASE_URL_OVERRIDE") or settings.test_database_url()
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise RuntimeError(
            f"Refusing to run tests against database '{name}': must end with _test"
        )
    return url


@pytest.fixture(scope="session")
def test_url() -> str:
    return _test_url()


@pytest.fixture(scope="session")
def alembic_config(test_url: str) -> Config:
    os.environ["DATABASE_URL_OVERRIDE"] = test_url
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "app" / "migrations"))
    return config


@pytest.fixture(scope="session")
def test_engine(test_url: str):
    engine = make_engine(test_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated_database(alembic_config: Config, test_engine):
    command.upgrade(alembic_config, "head")
    yield


@pytest.fixture(autouse=True)
def clean_tables(test_engine):
    yield
    existing = set(inspect(test_engine).get_table_names())
    with test_engine.begin() as connection:
        for table in TABLES_IN_DELETE_ORDER:
            if table in existing:
                connection.execute(text(f"DELETE FROM {table}"))


@pytest.fixture()
def app(test_engine):
    application = create_app()

    def override_get_db():
        session = Session(test_engine)
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[get_db] = override_get_db
    application.dependency_overrides[get_throttle] = lambda: LoginThrottle()
    return application


@pytest.fixture()
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db(test_engine):
    with Session(test_engine) as session:
        yield session


@pytest.fixture()
def owner(client):
    """Create the owner through /setup/owner and log in; returns user, token, password."""
    password = "test-password-1"
    created = client.post(
        "/api/v1/setup/owner",
        json={"username": "owner", "display_name": "Owner", "password": password},
    )
    assert created.status_code == 201
    logged = client.post(
        "/api/v1/auth/login", json={"username": "owner", "password": password}
    )
    assert logged.status_code == 200
    return {
        "user": created.json()["user"],
        "token": logged.json()["token"],
        "password": password,
    }


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
