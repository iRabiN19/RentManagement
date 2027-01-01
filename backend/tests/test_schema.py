"""Schema and constraint tests against the test database."""

from datetime import date
from decimal import Decimal

import pytest
from alembic import command
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.db.models import Agreement, Property, Tenant, Unit

TABLES = {
    "users",
    "user_sessions",
    "app_settings",
    "properties",
    "units",
    "tenants",
    "agreements",
    "rent_changes",
}


def _agreement(session: Session, due_day_bs: int, rent: Decimal) -> Agreement:
    prop = Property(name="Test House")
    session.add(prop)
    session.flush()
    unit = Unit(property_id=prop.id, label="A1", unit_type="flat")
    tenant = Tenant(full_name="Test Tenant")
    session.add_all([unit, tenant])
    session.flush()
    agreement = Agreement(
        tenant_id=tenant.id,
        unit_id=unit.id,
        start_date_ad=date(2025, 4, 14),
        due_day_bs=due_day_bs,
        monthly_rent=rent,
    )
    session.add(agreement)
    return agreement


def test_all_tables_exist(test_engine):
    names = set(inspect(test_engine).get_table_names())
    assert TABLES <= names
    assert "alembic_version" in names


def test_alembic_current_is_0001(test_engine):
    with test_engine.connect() as connection:
        revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
    assert revision == "0006_drop_legacy_import_batch"


def test_property_unit_round_trip(test_engine):
    with Session(test_engine) as session:
        prop = Property(name="Round Trip", address="Test-1")
        session.add(prop)
        session.flush()
        session.add(Unit(property_id=prop.id, label="Flat 2B", unit_type="flat"))
        session.commit()
    with Session(test_engine) as session:
        unit = session.scalar(select(Unit).where(Unit.label == "Flat 2B"))
        assert unit is not None
        assert unit.property.name == "Round Trip"


def test_unique_unit_label_per_property(test_engine):
    with Session(test_engine) as session:
        prop = Property(name="Unique House")
        session.add(prop)
        session.flush()
        session.add_all(
            [
                Unit(property_id=prop.id, label="Flat 2B", unit_type="flat"),
                Unit(property_id=prop.id, label="Flat 2B", unit_type="flat"),
            ]
        )
        with pytest.raises(IntegrityError):
            session.commit()


def test_agreement_due_day_31_rejected(test_engine):
    with Session(test_engine) as session:
        _agreement(session, due_day_bs=31, rent=Decimal("9000.00"))
        with pytest.raises((IntegrityError, OperationalError)) as caught:
            session.commit()
    assert "due_day_bs_range" in str(caught.value)


def test_money_round_trip(test_engine):
    with Session(test_engine) as session:
        _agreement(session, due_day_bs=5, rent=Decimal("9000.55"))
        session.commit()
    with Session(test_engine) as session:
        agreement = session.scalar(select(Agreement))
        assert isinstance(agreement.monthly_rent, Decimal)
        assert agreement.monthly_rent == Decimal("9000.55")


def test_downgrade_base_then_upgrade_head(test_engine, alembic_config):
    command.downgrade(alembic_config, "base")
    names = set(inspect(test_engine).get_table_names())
    assert not (TABLES & names)

    command.upgrade(alembic_config, "head")
    names = set(inspect(test_engine).get_table_names())
    assert TABLES <= names
    assert "alembic_version" in names
