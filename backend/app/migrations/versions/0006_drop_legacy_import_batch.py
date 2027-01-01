"""Drop the unused import batch column from the ledger staging table.

Revision ID: 0006_drop_legacy_import_batch
Revises: 0005_payments_allocations
Create Date: 2027-01-01
"""

from alembic import op
import sqlalchemy as sa

revision = "0006_drop_legacy_import_batch"
down_revision = "0005_payments_allocations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("legacy_ledger_rows", "import_batch")


def downgrade() -> None:
    op.add_column(
        "legacy_ledger_rows", sa.Column("import_batch", sa.String(length=60), nullable=True)
    )
