"""Rent dues, meter readings and discounts (Phase 10).

Revision ID: 0003_dues_readings_discounts
Revises: 0002_devices_pairing
Create Date: 2026-12-31
"""

from alembic import op
import sqlalchemy as sa

revision = "0003_dues_readings_discounts"
down_revision = "0002_devices_pairing"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "meter_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agreement_id", sa.Integer(), nullable=False),
        sa.Column("bs_year", sa.SmallInteger(), nullable=False),
        sa.Column("bs_month", sa.SmallInteger(), nullable=False),
        sa.Column("previous_reading", sa.Numeric(12, 2), nullable=False),
        sa.Column("new_reading", sa.Numeric(12, 2), nullable=False),
        sa.Column("units_used", sa.Numeric(12, 2), nullable=False),
        sa.Column("rate_per_unit", sa.Numeric(12, 2), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("client_uuid", sa.String(length=36), nullable=True),
        sa.Column("recorded_offline", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by_device_id", sa.Integer(), nullable=True),
        sa.Column("entered_by", sa.Integer(), nullable=True),
        sa.Column("corrected_by", sa.Integer(), nullable=True),
        sa.Column("corrected_at", sa.DateTime(), nullable=True),
        sa.Column("correction_reason", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_meter_readings"),
        sa.ForeignKeyConstraint(
            ["agreement_id"], ["agreements.id"], name="fk_meter_readings_agreement_id_agreements"
        ),
        sa.ForeignKeyConstraint(
            ["created_by_device_id"], ["devices.id"], name="fk_meter_readings_device_id_devices"
        ),
        sa.ForeignKeyConstraint(["entered_by"], ["users.id"], name="fk_meter_readings_entered_by_users"),
        sa.ForeignKeyConstraint(
            ["corrected_by"], ["users.id"], name="fk_meter_readings_corrected_by_users"
        ),
        sa.UniqueConstraint("client_uuid", name="uq_meter_readings_client_uuid"),
        sa.UniqueConstraint(
            "agreement_id", "bs_year", "bs_month", name="uq_meter_readings_agreement_month"
        ),
        sa.CheckConstraint("bs_month BETWEEN 1 AND 12", name="meter_reading_bs_month_range"),
        sa.CheckConstraint("previous_reading >= 0", name="meter_reading_previous_non_negative"),
        sa.CheckConstraint("new_reading >= 0", name="meter_reading_new_non_negative"),
        sa.CheckConstraint("units_used >= 0", name="meter_reading_units_non_negative"),
        sa.CheckConstraint("rate_per_unit >= 0", name="meter_reading_rate_non_negative"),
        sa.CheckConstraint("amount >= 0", name="meter_reading_amount_non_negative"),
    )

    op.create_table(
        "rent_dues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agreement_id", sa.Integer(), nullable=False),
        sa.Column("bs_year", sa.SmallInteger(), nullable=False),
        sa.Column("bs_month", sa.SmallInteger(), nullable=False),
        sa.Column("due_date_ad", sa.Date(), nullable=False),
        sa.Column("rent_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("electricity_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("water_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("waste_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("meter_reading_id", sa.Integer(), nullable=True),
        sa.Column("opening_applied", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_rent_dues"),
        sa.ForeignKeyConstraint(
            ["agreement_id"], ["agreements.id"], name="fk_rent_dues_agreement_id_agreements"
        ),
        sa.ForeignKeyConstraint(
            ["meter_reading_id"], ["meter_readings.id"], name="fk_rent_dues_meter_reading_id_meter_readings"
        ),
        sa.UniqueConstraint("agreement_id", "bs_year", "bs_month", name="uq_rent_dues_agreement_month"),
        sa.CheckConstraint("bs_month BETWEEN 1 AND 12", name="rent_due_bs_month_range"),
    )
    op.create_index("ix_rent_dues_year_month", "rent_dues", ["bs_year", "bs_month"])
    op.create_index("ix_rent_dues_due_date", "rent_dues", ["due_date_ad"])

    op.create_table(
        "discounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("rent_due_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("reason", sa.String(length=300), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("voided_at", sa.DateTime(), nullable=True),
        sa.Column("voided_by", sa.Integer(), nullable=True),
        sa.Column("void_reason", sa.String(length=300), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_discounts"),
        sa.ForeignKeyConstraint(
            ["rent_due_id"], ["rent_dues.id"], name="fk_discounts_rent_due_id_rent_dues"
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], name="fk_discounts_created_by_users"),
        sa.ForeignKeyConstraint(["voided_by"], ["users.id"], name="fk_discounts_voided_by_users"),
        sa.CheckConstraint("amount > 0", name="discount_amount_positive"),
    )


def downgrade() -> None:
    op.drop_table("discounts")
    op.drop_index("ix_rent_dues_due_date", table_name="rent_dues")
    op.drop_index("ix_rent_dues_year_month", table_name="rent_dues")
    op.drop_table("rent_dues")
    op.drop_table("meter_readings")
