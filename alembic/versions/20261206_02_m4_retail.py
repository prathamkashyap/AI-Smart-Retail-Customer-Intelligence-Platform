"""Add M4 retail intelligence tables (UCI Online Retail II fact + dims).

Revision ID: 20261206_02
Revises: 20261201_01
Create Date: 2026-12-06
"""

from alembic import op
import sqlalchemy as sa

revision = "20261206_02"
down_revision = "20261201_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "retail_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("invoice_no", sa.String(20), nullable=False),
        sa.Column("stock_code", sa.String(50), nullable=False),
        sa.Column("row_index", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("line_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("invoice_ts", sa.DateTime(), nullable=False),
        sa.Column("customer_id", sa.String(20), nullable=True),
        sa.Column("country", sa.String(100), nullable=True),
        sa.Column("doc_type", sa.String(10), nullable=False, server_default="sale"),
        sa.Column("source", sa.String(30), nullable=False, server_default="uci_online_retail_ii"),
        sa.CheckConstraint("doc_type IN ('sale', 'return', 'adjustment')", name="ck_retail_txn_doc_type"),
        sa.CheckConstraint("quantity != 0", name="ck_retail_txn_quantity"),
        sa.UniqueConstraint("invoice_no", "stock_code", "row_index", name="uq_retail_txn_natural"),
    )
    op.create_index("ix_retail_txn_invoice_ts", "retail_transactions", ["invoice_ts"])
    op.create_index("ix_retail_txn_stock_code", "retail_transactions", ["stock_code"])
    op.create_index("ix_retail_txn_customer", "retail_transactions", ["customer_id"])
    op.create_table(
        "retail_products",
        sa.Column("stock_code", sa.String(50), primary_key=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("n_lines", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "retail_customers",
        sa.Column("customer_id", sa.String(20), primary_key=True),
        sa.Column("first_invoice_ts", sa.DateTime(), nullable=True),
        sa.Column("last_invoice_ts", sa.DateTime(), nullable=True),
        sa.Column("n_invoices", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_table("retail_customers")
    op.drop_table("retail_products")
    op.drop_index("ix_retail_txn_customer", table_name="retail_transactions")
    op.drop_index("ix_retail_txn_stock_code", table_name="retail_transactions")
    op.drop_index("ix_retail_txn_invoice_ts", table_name="retail_transactions")
    op.drop_table("retail_transactions")
