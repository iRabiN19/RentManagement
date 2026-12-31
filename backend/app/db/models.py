"""SQLAlchemy models for the RentApp database."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedUpdated, utcnow


class User(Base, CreatedUpdated):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    device_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime)


class AppSetting(Base):
    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )
    updated_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


class Property(Base, CreatedUpdated):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    units: Mapped[list["Unit"]] = relationship(back_populates="property")


class Unit(Base, CreatedUpdated):
    __tablename__ = "units"
    __table_args__ = (
        CheckConstraint("unit_type IN ('flat', 'house', 'shop')", name="unit_type_values"),
        UniqueConstraint("property_id", "label", name="uq_units_property_label"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id"), nullable=False)
    label: Mapped[str] = mapped_column(String(40), nullable=False)
    unit_type: Mapped[str] = mapped_column(String(10), nullable=False)
    floor: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str | None] = mapped_column(Text)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    property: Mapped["Property"] = relationship(back_populates="units")
    agreements: Mapped[list["Agreement"]] = relationship(back_populates="unit")


class Tenant(Base, CreatedUpdated):
    __tablename__ = "tenants"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    alt_phone: Mapped[str | None] = mapped_column(String(20))
    id_type: Mapped[str | None] = mapped_column(String(30))
    id_number: Mapped[str | None] = mapped_column(String(40))
    address: Mapped[str | None] = mapped_column(Text)
    emergency_name: Mapped[str | None] = mapped_column(String(120))
    emergency_phone: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text)
    is_former: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    agreements: Mapped[list["Agreement"]] = relationship(back_populates="tenant")


class Agreement(Base, CreatedUpdated):
    __tablename__ = "agreements"
    __table_args__ = (
        CheckConstraint("due_day_bs BETWEEN 1 AND 30", name="due_day_bs_range"),
        CheckConstraint("status IN ('active', 'terminated')", name="status_values"),
        CheckConstraint("opening_direction IN ('owes', 'credit')", name="opening_direction_values"),
        Index("ix_agreements_unit_status", "unit_id", "status"),
        Index("ix_agreements_tenant_status", "tenant_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), nullable=False)
    start_date_ad: Mapped[date] = mapped_column(Date, nullable=False)
    due_day_bs: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    deposit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="active")
    end_date_ad: Mapped[date | None] = mapped_column(Date)
    end_reason: Mapped[str | None] = mapped_column(Text)
    opening_direction: Mapped[str | None] = mapped_column(String(8))
    opening_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    opening_note: Mapped[str | None] = mapped_column(Text)
    opening_credit_remaining: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=0
    )
    electricity_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    electricity_start_reading: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    water_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    water_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    waste_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    waste_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    tenant: Mapped["Tenant"] = relationship(back_populates="agreements")
    unit: Mapped["Unit"] = relationship(back_populates="agreements")
    rent_changes: Mapped[list["RentChange"]] = relationship(back_populates="agreement")


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    paired_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime)


class PairingCode(Base):
    __tablename__ = "pairing_codes"

    id: Mapped[int] = mapped_column(primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class RentChange(Base):
    __tablename__ = "rent_changes"
    __table_args__ = (
        CheckConstraint(
            "effective_bs_month BETWEEN 1 AND 12", name="effective_bs_month_range"
        ),
        UniqueConstraint(
            "agreement_id",
            "effective_bs_year",
            "effective_bs_month",
            name="uq_rent_changes_agreement_month",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    agreement_id: Mapped[int] = mapped_column(ForeignKey("agreements.id"), nullable=False)
    effective_bs_year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    effective_bs_month: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    new_rent: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    agreement: Mapped["Agreement"] = relationship(back_populates="rent_changes")
