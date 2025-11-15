"""Added quantity field to Inventory model

Revision ID: 07fc1e0455ca
Revises: fa0d2809a9f1
Create Date: 2025-11-04 02:05:49.575466
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision: str = '07fc1e0455ca'
down_revision: Union[str, Sequence[str], None] = 'fa0d2809a9f1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add the 'quantity' column to 'inventories'
    op.add_column('inventories', sa.Column('quantity', sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # Remove the 'quantity' column if rolling back
    op.drop_column('inventories', 'quantity')
