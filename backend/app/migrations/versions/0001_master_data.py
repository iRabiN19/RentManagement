"""Master-data tables: users, sessions, settings, properties, units, tenants, agreements, rent changes.

Revision ID: 0001_master_data
Revises:
Create Date: 2026-12-28
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_master_data"
down_revision = None
branch_labels = None
depends_on = None


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=30), nullable=False),
        sa.Column("display_name", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("username", name="uq_users_username"),
    )

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_user_sessions"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_user_sessions_user_id_users"
        ),
        sa.UniqueConstraint("token_hash", name="uq_user_sessions_token_hash"),
    )

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=60), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("key", name="pk_app_settings"),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["users.id"], name="fk_app_settings_updated_by_users"
        ),
    )

    op.create_table(
        "properties",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        *_timestamps(),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_properties"),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_properties_created_by_users"
        ),
    )

    op.create_table(
        "units",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("property_id", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(length=40), nullable=False),
        sa.Column("unit_type", sa.String(length=10), nullable=False),
        sa.Column("floor", sa.String(length=40), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_units"),
        sa.ForeignKeyConstraint(
            ["property_id"], ["properties.id"], name="fk_units_property_id_properties"
        ),
        sa.UniqueConstraint("property_id", "label", name="uq_units_property_label"),
        sa.CheckConstraint(
            "unit_type IN ('flat', 'house', 'shop')",
            name="unit_type_values",
        ),
    )

    op.create_table(
        "tenants",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("alt_phone", sa.String(length=20), nullable=True),
        sa.Column("id_type", sa.String(length=30), nullable=True),
        sa.Column("id_number", sa.String(length=40), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("emergency_name", sa.String(length=120), nullable=True),
        sa.Column("emergency_phone", sa.String(length=20), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_former", sa.Boolean(), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id", name="pk_tenants"),
    )

    op.create_table(
        "agreements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.Column("unit_id", sa.Integer(), nullable=False),
        sa.Column("start_date_ad", sa.Date(), nullable=False),
        sa.Column("due_day_bs", sa.SmallInteger(), nullable=False),
        sa.Column("monthly_rent", sa.Numeric(12, 2), nullable=False),
        sa.Column("deposit_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column("end_date_ad", sa.Date(), nullable=True),
        sa.Column("end_reason", sa.Text(), nullable=True),
        sa.Column("opening_direction", sa.String(length=8), nullable=True),
        sa.Column("opening_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("opening_note", sa.Text(), nullable=True),
        sa.Column("opening_credit_remaining", sa.Numeric(12, 2), nullable=False),
        sa.Column("electricity_enabled", sa.Boolean(), nullable=False),
        sa.Column("electricity_start_reading", sa.Numeric(10, 2), nullable=True),
        sa.Column("water_enabled", sa.Boolean(), nullable=False),
        sa.Column("water_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("waste_enabled", sa.Boolean(), nullable=False),
        sa.Column("waste_amount", sa.Numeric(12, 2), nullable=False),
        *_timestamps(),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_agreements"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenants.id"], name="fk_agreements_tenant_id_tenants"
        ),
        sa.ForeignKeyConstraint(
            ["unit_id"], ["units.id"], name="fk_agreements_unit_id_units"
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_agreements_created_by_users"
        ),
        sa.CheckConstraint(
            "due_day_bs BETWEEN 1 AND 30", name="due_day_bs_range"
        ),
        sa.CheckConstraint(
            "status IN ('active', 'terminated')", name="status_values"
        ),
        sa.CheckConstraint(
            "opening_direction IN ('owes', 'credit')",
            name="opening_direction_values",
        ),
    )
    op.create_index("ix_agreements_unit_status", "agreements", ["unit_id", "status"])
    op.create_index("ix_agreements_tenant_status", "agreements", ["tenant_id", "status"])

    op.create_table(
        "rent_changes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agreement_id", sa.Integer(), nullable=False),
        sa.Column("effective_bs_year", sa.SmallInteger(), nullable=False),
        sa.Column("effective_bs_month", sa.SmallInteger(), nullable=False),
        sa.Column("new_rent", sa.Numeric(12, 2), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_rent_changes"),
        sa.ForeignKeyConstraint(
            ["agreement_id"],
            ["agreements.id"],
            name="fk_rent_changes_agreement_id_agreements",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_rent_changes_created_by_users"
        ),
        sa.UniqueConstraint(
            "agreement_id",
            "effective_bs_year",
            "effective_bs_month",
            name="uq_rent_changes_agreement_month",
        ),
        sa.CheckConstraint(
            "effective_bs_month BETWEEN 1 AND 12",
            name="effective_bs_month_range",
        ),
    )


def downgrade() -> None:
    op.drop_table("rent_changes")
    op.drop_table("agreements")
    op.drop_table("tenants")
    op.drop_table("units")
    op.drop_table("properties")
    op.drop_table("app_settings")
    op.drop_table("user_sessions")
    op.drop_table("users")
