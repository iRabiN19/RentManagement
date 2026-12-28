"""Fixtures for backend database tests. Tests run only on a *_test database."""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url

from app.config import settings
from app.db.session import make_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
TABLES_IN_DELETE_ORDER = [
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
