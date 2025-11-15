"""Normalize product payment methods

Revision ID: b666c344262e
Revises: c72db93ee5f0
Create Date: 2025-11-04 10:41:43.682613
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy import text # Make sure text is imported

# revision identifiers, used by Alembic.
revision = 'b666c344262e'
down_revision = 'c72db93ee5f0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()

    # --- FIX 1: Check if ENUM type exists ---
    existing_types = conn.execute(
        text("SELECT 1 FROM pg_type WHERE typname = 'productpaymentmethodenum'")
    ).scalar()

    if not existing_types:
        product_payment_enum = postgresql.ENUM("paygo", "cash", name="productpaymentmethodenum")
        product_payment_enum.create(conn)


    # --- FIX 2: Check if TABLE exists ---
    table_exists = conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'product_payment_methods')")
    ).scalar()

    if not table_exists:
        op.create_table(
            "product_payment_methods",
            sa.Column("product_id", sa.UUID(as_uuid=True), sa.ForeignKey("products.id"), primary_key=True),
            sa.Column("payment_method", postgresql.ENUM("paygo", "cash", name="productpaymentmethodenum"), primary_key=True),
        )


def downgrade() -> None:
    conn = op.get_bind()

    # Check if table exists before dropping
    table_exists = conn.execute(
        text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'product_payment_methods')")
    ).scalar()

    if table_exists:
        op.drop_table("product_payment_methods")

    # Safely drop the type
    conn.execute(text("DROP TYPE IF EXISTS productpaymentmethodenum;"))