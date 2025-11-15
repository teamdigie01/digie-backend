"""update tokens table with unit_number and period_days

Revision ID: 8a28acd729fa
Revises: 1e3f4d94b160
Create Date: 2025-11-04 01:52:44.742065
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# Revision identifiers, used by Alembic.
revision: str = '8a28acd729fa'
down_revision: Union[str, Sequence[str], None] = '1e3f4d94b160'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add new columns
    op.add_column('tokens', sa.Column('unit_number', sa.String(length=255), nullable=False))
    op.add_column('tokens', sa.Column('period_days', sa.Integer(), nullable=False))

    # Drop the old 'period' column
    op.drop_column('tokens', 'period')

    # Ensure 'token_value' has an index and remains unique
    op.create_index(op.f('ix_tokens_token_value'), 'tokens', ['token_value'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    # Restore the old 'period' column
    op.add_column('tokens', sa.Column('period', sa.String(length=50), nullable=False))

    # Drop the newly added columns
    op.drop_column('tokens', 'period_days')
    op.drop_column('tokens', 'unit_number')

    # Drop the index if rolling back
    op.drop_index(op.f('ix_tokens_token_value'), table_name='tokens')
