"""Recreate payment_method column on transactions using Enum

Revision ID: c72db93ee5f0
Revises: f6c6a4981c24
Create Date: 2025-11-04 09:52:09
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'c72db93ee5f0'
down_revision = 'f6c6a4981c24'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create the enum type for transactions if it doesn't exist
    payment_enum = sa.Enum(
        'CREDIT_CARD', 'AIRTEL_MONEY', 'TNM_MPAMBA', 'CASH',
        name='paymentmethodenum'
    )
    payment_enum.create(op.get_bind(), checkfirst=True)

    # Add the column
    op.add_column(
        'transactions',
        sa.Column('payment_method', payment_enum, nullable=False)
    )


def downgrade() -> None:
    # Drop the column
    op.drop_column('transactions', 'payment_method')

    # Drop the enum type (optional if no other table uses it)
    payment_enum = sa.Enum(
        'CREDIT_CARD', 'AIRTEL_MONEY', 'TNM_MPAMBA', 'CASH',
        name='paymentmethodenum'
    )
    payment_enum.drop(op.get_bind(), checkfirst=True)
