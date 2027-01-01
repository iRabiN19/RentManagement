"""Staging table for transcribed paper ledger rows.

Revision ID: 0004_legacy_ledger_rows
Revises: 0003_dues_readings_discounts
Create Date: 2027-01-01
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_legacy_ledger_rows"
down_revision = "0003_dues_readings_discounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "legacy_ledger_rows",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_page", sa.SmallInteger(), nullable=False),
        sa.Column("source_row", sa.SmallInteger(), nullable=False),
        sa.Column("tenant_label_raw", sa.String(length=120), nullable=True),
        sa.Column("date_raw", sa.String(length=60), nullable=True),
        sa.Column("rent_raw", sa.String(length=80), nullable=True),
        sa.Column("unit_reading_raw", sa.String(length=80), nullable=True),
        sa.Column("batti_raw", sa.String(length=80), nullable=True),
        sa.Column("fohor_raw", sa.String(length=80), nullable=True),
        sa.Column("final_column_raw", sa.String(length=80), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("verified_date_bs", sa.String(length=60), nullable=True),
        sa.Column("verified_rent", sa.String(length=80), nullable=True),
        sa.Column("verified_unit_reading", sa.String(length=80), nullable=True),
        sa.Column("verified_batti", sa.String(length=80), nullable=True),
        sa.Column("verified_fohor", sa.String(length=80), nullable=True),
        sa.Column("verified_by", sa.String(length=120), nullable=True),
        sa.Column("verified_at", sa.String(length=40), nullable=True),
        sa.Column("import_batch", sa.String(length=60), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_legacy_ledger_rows"),
        sa.UniqueConstraint("source_page", "source_row", name="uq_legacy_ledger_page_row"),
    )


def downgrade() -> None:
    op.drop_table("legacy_ledger_rows")
