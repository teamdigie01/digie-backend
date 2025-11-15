"""update products table with unit_number and warranty_period_days

Revision ID: fa0d2809a9f1
Revises: 8a28acd729fa
Create Date: 2025-11-04 01:57:04.423296
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision: str = 'fa0d2809a9f1'
down_revision: Union[str, Sequence[str], None] = '8a28acd729fa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add new columns to 'products'
    op.add_column('products', sa.Column('unit_number', sa.String(length=255), nullable=False))
    op.add_column('products', sa.Column('warranty_period_days', sa.Integer(), nullable=True))

    # Drop the old 'warranty_period' column
    op.drop_column('products', 'warranty_period')


def downgrade() -> None:
    """Downgrade schema."""
    # Restore the old 'warranty_period' column
    op.add_column('products', sa.Column('warranty_period', sa.String(length=50), nullable=True))

    # Drop the newly added columns
    op.drop_column('products', 'warranty_period_days')
    op.drop_column('products', 'unit_number')
