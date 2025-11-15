"""Added company settings

Revision ID: 5b3c129463d3
Revises: e61c8e687421
Create Date: 2025-11-07 17:32:17.809896

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql # <-- Make sure this is imported

# revision identifiers, used by Alembic.
revision: str = '5b3c129463d3'
down_revision: Union[str, Sequence[str], None] = 'e61c8e687421'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# --- Define the ENUM types ---
currency_enum = postgresql.ENUM(
    'MWK', 'USD', 'ZAR', 
    name='currencyenum'
)
timezone_enum = postgresql.ENUM(
    'Africa/Blantyre', 'Africa/Nairobi', 'UTC', 
    name='timezoneenum'
)

def upgrade() -> None:
    """Upgrade schema."""
    
    # --- 1. Create the ENUM types FIRST, with checkfirst=True ---
    # This makes the script idempotent (safe to re-run)
    currency_enum.create(op.get_bind(), checkfirst=True)
    timezone_enum.create(op.get_bind(), checkfirst=True)
    
    
    op.create_table('tenant_settings',
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        
        # --- 2. THE FIX: Use postgresql.ENUM and create_type=False ---
        sa.Column('currency', postgresql.ENUM('MWK', 'USD', 'ZAR', name='currencyenum', create_type=False), nullable=False, server_default='MWK'),
        sa.Column('timezone', postgresql.ENUM('Africa/Blantyre', 'Africa/Nairobi', 'UTC', name='timezoneenum', create_type=False), nullable=False, server_default='Africa/Blantyre'),
        
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id')
    )
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('tenant_settings')
    
    # --- 3. Drop the ENUM types ---
    currency_enum.drop(op.get_bind(), checkfirst=True)
    timezone_enum.drop(op.get_bind(), checkfirst=True)
    # ### end Alembic commands ###