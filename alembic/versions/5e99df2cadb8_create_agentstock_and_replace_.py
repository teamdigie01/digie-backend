"""Create AgentStock and replace InventoryMovement with ledger

Revision ID: 5e99df2cadb8
Revises: d6911510c84c
Create Date: 2025-11-04 17:44:23.749289

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql  # <-- Make sure this is imported

# revision identifiers, used by Alembic.
revision: str = '5e99df2cadb8'
down_revision: str = 'd6911510c84c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ### Manually written migration ###

    # 1. Create the new 'agent_stock' table
    op.create_table('agent_stock',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('product_id', sa.UUID(), nullable=False),
        sa.Column('agent_id', sa.UUID(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False, default=0),
        sa.ForeignKeyConstraint(['agent_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('agent_id', 'product_id', name='uq_agent_product')
    )

    # 2. Drop the OLD 'inventory_movements' table
    op.drop_table('inventory_movements')

    # 3. Create the NEW 'inventory_movements' ledger table
    # We use postgresql.ENUM and set create_type=False
    # because the types already exist from the previous migration.
    op.create_table('inventory_movements',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('product_id', sa.UUID(), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        
        # --- FIX: Use postgresql.ENUM and create_type=False ---
        sa.Column('movement_type', postgresql.ENUM('INCOMING', 'MAIN_TO_HUB', 'HUB_TO_HUB', 'HUB_TO_AGENT', 'AGENT_SALE', 'WASTAGE', 'AGENT_RETURN', 'HUB_RETURN', name='inventorymovementtypeenum', create_type=False), nullable=False),
        
        sa.Column('initiated_by_user_id', sa.UUID(), nullable=False),
        sa.Column('confirmed_by_user_id', sa.UUID(), nullable=True),
        sa.Column('from_main_warehouse', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('to_main_warehouse', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('from_hub_id', sa.UUID(), nullable=True),
        sa.Column('to_hub_id', sa.UUID(), nullable=True),
        sa.Column('from_agent_id', sa.UUID(), nullable=True),
        sa.Column('to_agent_id', sa.UUID(), nullable=True),
        
        # --- FIX: Use postgresql.ENUM and create_type=False ---
        sa.Column('transfer_status', postgresql.ENUM('PENDING', 'IN_TRANSIT', 'COMPLETED', 'CANCELLED', name='inventorytransferstatusenum', create_type=False), nullable=True),
        
        sa.Column('transferred_on', sa.DateTime(), nullable=True),
        sa.Column('received_on', sa.DateTime(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['confirmed_by_user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['from_agent_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['from_hub_id'], ['hubs.id'], ),
        sa.ForeignKeyConstraint(['initiated_by_user_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['to_agent_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['to_hub_id'], ['hubs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    # ### end Alembic commands ###


def downgrade() -> None:
    # ### Manually written downgrade ###
    
    # 1. Drop the new 'inventory_movements' table
    op.drop_table('inventory_movements')

    # 2. Drop the 'agent_stock' table
    op.drop_table('agent_stock')

    # 3. Re-create the OLD 'inventory_movements' table
    # We use create_type=False because the ENUMs still exist
    # (we are not dropping them in this downgrade for simplicity)
    op.create_table('inventory_movements',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('inventory_item_id', sa.UUID(), nullable=False),
        sa.Column('movement_type', postgresql.ENUM('INCOMING', 'OUTGOING', 'TRANSFER', name='inventorymovementtypeenum', create_type=False), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('from_hub_id', sa.UUID(), nullable=True),
        sa.Column('to_hub_id', sa.UUID(), nullable=True),
        sa.Column('transfer_status', postgresql.ENUM('PENDING', 'IN_TRANSIT', 'COMPLETED', 'CANCELLED', name='inventorytransferstatusenum', create_type=False), nullable=True),
        sa.Column('transferred_on', sa.DateTime(), nullable=True),
        sa.Column('received_on', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['from_hub_id'], ['hubs.id'], ),
        sa.ForeignKeyConstraint(['inventory_item_id'], ['inventories.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['to_hub_id'], ['hubs.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    # ### end Alembic commands ###