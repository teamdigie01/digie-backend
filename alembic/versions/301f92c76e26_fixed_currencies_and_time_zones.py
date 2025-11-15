"""Fixed currencies and time zones

Revision ID: 301f92c76e26
Revises: 5b3c129463d3
Create Date: 2025-11-07 20:19:11.665896

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql # <-- Import postgresql

# revision identifiers, used by Alembic.
revision: str = '301f92c76e26'
down_revision: Union[str, Sequence[str], None] = '5b3c129463d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# --- Define the new, correct ENUM types ---
new_currency_enum = postgresql.ENUM(
    'MWK', 'ZMW', 
    name='currencyenum'
)
new_timezone_enum = postgresql.ENUM(
    'Africa/Blantyre', 'Africa/Lusaka',
    name='timezoneenum'
)

# --- Define the old, (full) ENUM types ---
old_currency_enum = postgresql.ENUM(
    'MWK', 'USD', 'ZAR', 
    name='currencyenum'
)
old_timezone_enum = postgresql.ENUM(
    'Africa/Blantyre', 'Africa/Nairobi', 'UTC',
    name='timezoneenum'
)


def upgrade() -> None:
    # --- Currency ---
    # 1. Update any existing data to a safe default
    op.execute("UPDATE tenant_settings SET currency = 'MWK' WHERE currency IN ('USD', 'ZAR')")
    # 2. Alter column to use temporary TEXT
    op.alter_column('tenant_settings', 'currency',
           existing_type=old_currency_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='currency::text')
    # 3. Drop