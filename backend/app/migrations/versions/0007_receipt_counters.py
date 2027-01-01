"""Receipt number counter per BS year.

Revision ID: 0007_receipt_counters
Revises: 0006_drop_legacy_import_batch
Create Date: 2027-01-01
"""

from alembic import op
import sqlalchemy as sa

revision = "0007_receipt_counters"
down_revision = "0006_drop_legacy_import_batch"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "receipt_counters",
        sa.Column("bs_year", sa.SmallInteger(), nullable=False),
        sa.Column("last_seq", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("bs_year", name="pk_receipt_counters"),
    )


def downgrade() -> None:
    op.drop_table("receipt_counters")
