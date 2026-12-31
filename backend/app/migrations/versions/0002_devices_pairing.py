"""Devices and pairing codes for phone pairing (Phase 8).

Revision ID: 0002_devices_pairing
Revises: 0001_master_data
Create Date: 2026-12-29
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_devices_pairing"
down_revision = "0001_master_data"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("paired_at", sa.DateTime(), nullable=False),
        sa.Column("last_sync_at", sa.DateTime(), nullable=True),
        sa.Column("is_revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_devices"),
        sa.UniqueConstraint("token_hash", name="uq_devices_token_hash"),
    )

    op.create_table(
        "pairing_codes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_pairing_codes"),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name="fk_pairing_codes_created_by_users"
        ),
    )


def downgrade() -> None:
    op.drop_table("pairing_codes")
    op.drop_table("devices")
