"""Merge payment method branches

Revision ID: c9d13fab7720
Revises: b666c344262e, c70374e29a01
Create Date: 2025-11-04 12:59:03.356479

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9d13fab7720'
down_revision: Union[str, Sequence[str], None] = ('b666c344262e', 'c70374e29a01')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
