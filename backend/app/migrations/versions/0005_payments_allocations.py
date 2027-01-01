"""Payments and payment allocations for the ledger.

Revision ID: 0005_payments_allocations
Revises: 0004_legacy_ledger_rows
Create Date: 2027-01-01
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_payments_allocations"
down_revision = "0004_legacy_ledger_rows"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("client_uuid", sa.String(length=36), nullable=True),
        sa.Column("receipt_no", sa.String(length=40), nullable=True),
        sa.Column("bs_receipt_year", sa.SmallInteger(), nullable=True),
        sa.Column("receipt_seq", sa.Integer(), nullable=True),
        sa.Column("agreement_id", sa.Integer(), nullable=False),
        sa.Column("payment_date_ad", sa.Date(), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("method", sa.String(length=20), nullable=False, server_default="cash"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("received_by", sa.Integer(), nullable=True),
        sa.Column("created_by_device_id", sa.Integer(), nullable=True),
        sa.Column("recorded_offline", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("voided_at", sa.DateTime(), nullable=True),
        sa.Column("voided_by", sa.Integer(), nullable=True),
        sa.Column("void_reason", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_payments"),
        sa.ForeignKeyConstraint(
            ["agreement_id"], ["agreements.id"], name="fk_payments_agreement_id_agreements"
        ),
        sa.ForeignKeyConstraint(["received_by"], ["users.id"], name="fk_payments_received_by_users"),
        sa.ForeignKeyConstraint(["voided_by"], ["users.id"], name="fk_payments_voided_by_users"),
        sa.ForeignKeyConstraint(
            ["created_by_device_id"], ["devices.id"], name="fk_payments_device_id_devices"
        ),
        sa.UniqueConstraint("client_uuid", name="uq_payments_client_uuid"),
        sa.UniqueConstraint("receipt_no", name="uq_payments_receipt_no"),
    )
    op.create_index("ix_payments_agreement_date", "payments", ["agreement_id", "payment_date_ad"])
    op.create_index("ix_payments_date", "payments", ["payment_date_ad"])

    op.create_table(
        "payment_allocations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("payment_id", sa.Integer(), nullable=False),
        sa.Column("rent_due_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_payment_allocations"),
        sa.ForeignKeyConstraint(
            ["payment_id"], ["payments.id"], name="fk_payment_allocations_payment_id_payments"
        ),
        sa.ForeignKeyConstraint(
            ["rent_due_id"], ["rent_dues.id"], name="fk_payment_allocations_rent_due_id_rent_dues"
        ),
        sa.UniqueConstraint(
            "payment_id", "rent_due_id", name="uq_payment_allocations_payment_due"
        ),
        sa.CheckConstraint("amount > 0", name="payment_allocation_amount_positive"),
    )
    op.create_index("ix_payment_allocations_due", "payment_allocations", ["rent_due_id"])
    op.create_index("ix_payment_allocations_payment", "payment_allocations", ["payment_id"])


def downgrade() -> None:
    op.drop_table("payment_allocations")
    op.drop_table("payments")
