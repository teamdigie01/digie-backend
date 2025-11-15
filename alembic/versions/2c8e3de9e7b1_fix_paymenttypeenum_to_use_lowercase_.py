"""Fix paymenttypeenum to use lowercase values

Revision ID: 2c8e3de9e7b1
Revises: d7ee0d1cf735
Create Date: 2025-11-06 13:51:14.225643

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql # <-- Import postgresql

# revision identifiers, used by Alembic.
revision: str = '2c8e3de9e7b1'
down_revision: Union[str, Sequence[str], None] = 'd7ee0d1cf735'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# --- Define the new, correct (lowercase) ENUM type ---
new_enum = postgresql.ENUM(
    'pay_go', 'full_payment', 'lease', 
    name='paymenttypeenum'
)

# --- Define the old, incorrect (uppercase) ENUM type ---
old_enum = postgresql.ENUM(
    'PAY_GO', 'FULL_PAYMENT', 'LEASE', 
    name='paymenttypeenum'
)


def upgrade() -> None:
    # 1. Alter the column to use a temporary type (TEXT)
    op.alter_column('sales', 'payment_type',
           existing_type=old_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='payment_type::text') # Cast old enum to text

    # 2. Drop the old, incorrect (uppercase) ENUM
    op.execute('DROP TYPE IF EXISTS paymenttypeenum CASCADE')

    # 3. Create the new, correct (lowercase) ENUM
    new_enum.create(op.get_bind())

    # 4. Alter the column again to use the new lowercase ENUM
    op.alter_column('sales', 'payment_type',
           existing_type=sa.Text(),
           type_=new_enum,
           existing_nullable=False,
           postgresql_using='payment_type::paymenttypeenum') # Cast text back to new enum


def downgrade() -> None:
    # 1. Alter the column to use a temporary type (TEXT)
    op.alter_column('sales', 'payment_type',
           existing_type=new_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='payment_type::text')

    # 2. Drop the new (lowercase) ENUM
    new_enum.drop(op.get_bind())

    # 3. Re-create the old (uppercase) ENUM
    old_enum.create(op.get_bind())

    # 4. Alter the column back to the old (uppercase) ENUM
    op.alter_column('sales', 'payment_type',
           existing_type=sa.Text(),
           type_=old_enum,
           existing_nullable=False,
           postgresql_using='payment_type::paymenttypeenum')