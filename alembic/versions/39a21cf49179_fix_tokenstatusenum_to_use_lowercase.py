"""Fix tokenstatusenum to use lowercase

Revision ID: 39a21cf49179
Revises: 449103bc4ddc
Create Date: 2025-11-15 17:37:32.097372

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '39a21cf49179'
down_revision: Union[str, Sequence[str], None] = '449103bc4ddc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# --- Define the new, correct (lowercase) ENUM type ---
new_enum = postgresql.ENUM(
    'active', 'assigned', 'revoked', 
    name='tokenstatusenum'
)

# --- Define the old, incorrect (uppercase) ENUM type ---
old_enum = postgresql.ENUM(
    'ACTIVE', 'INACTIVE', 'REVOKED', 
    name='tokenstatusenum'
)


def upgrade() -> None:
    # 1. Alter the column to use a temporary type (TEXT)
    op.alter_column('tokens', 'status',
           existing_type=old_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='status::text') # Cast old enum to text

    # 2. Drop the old, incorrect (uppercase) ENUM
    op.execute('DROP TYPE IF EXISTS tokenstatusenum CASCADE')

    # 3. Create the new, correct (lowercase) ENUM
    new_enum.create(op.get_bind(), checkfirst=True)

    # 4. Alter the column again, this time mapping the old values to the new ones
    op.alter_column('tokens', 'status',
           existing_type=sa.Text(),
           type_=new_enum,
           existing_nullable=False,
           # --- THIS IS THE FIX: ---
           # It converts all old values to the new lowercase/renamed values
           postgresql_using="CASE "
                            "WHEN status = 'ACTIVE' THEN 'active' "
                            "WHEN status = 'INACTIVE' THEN 'assigned' " # Map INACTIVE to ASSIGNED
                            "WHEN status = 'REVOKED' THEN 'revoked' "
                            "ELSE 'active' " # Default fallback
                            "END::tokenstatusenum",
           server_default='active' # Set the new default
           )


def downgrade() -> None:
    # 1. Alter the column to use a temporary type (TEXT)
    op.alter_column('tokens', 'status',
           existing_type=new_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='status::text')

    # 2. Drop the new (lowercase) ENUM
    new_enum.drop(op.get_bind(), checkfirst=True)

    # 3. Re-create the old (uppercase) ENUM
    old_enum.create(op.get_bind(), checkfirst=True)

    # 4. Alter the column back, mapping the values back to uppercase
    op.alter_column('tokens', 'status',
           existing_type=sa.Text(),
           type_=old_enum,
           existing_nullable=False,
           # --- This reverts the logic ---
           postgresql_using="CASE "
                            "WHEN status = 'active' THEN 'ACTIVE' "
                            "WHEN status = 'assigned' THEN 'INACTIVE' " # Map ASSIGNED back to INACTIVE
                            "WHEN status = 'revoked' THEN 'REVOKED' "
                            "ELSE 'ACTIVE' "
                            "END::tokenstatusenum",
           server_default='ACTIVE' # Revert to the old default
           )