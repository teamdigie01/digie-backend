"""Fix settingenum values to lowercase

Revision ID: 2d371f9c7ae0
Revises: 301f92c76e26
Create Date: 2025-11-08 07:41:50.596774

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '2d371f9c7ae0'
down_revision: Union[str, Sequence[str], None] = '301f92c76e26'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# --- Define ALL ENUM types needed for this migration ---

# For tenant_integrations (NEW)
paymentgatewayenum = postgresql.ENUM(
    'none', 'paystack', 'flutterwave', 'airtel_money', 'tnm_mpamba', 
    'stripe', 'paypal', 'paychangu', 
    name='paymentgatewayenum'
)

# For locations (OLD and NEW)
old_settingenum = postgresql.ENUM('RURAL', 'URBAN', 'SEMI_URBAN', name='settingenum')
new_settingenum = postgresql.ENUM('rural', 'urban', 'semi_urban', name='settingenum')

# For tenant_settings (OLD and NEW)
old_currencyenum = postgresql.ENUM('MWK', 'USD', 'ZAR', name='currencyenum')
new_currencyenum = postgresql.ENUM('MWK', 'ZMW', name='currencyenum')

old_timezoneenum = postgresql.ENUM('Africa/Blantyre', 'Africa/Nairobi', 'UTC', name='timezoneenum')
new_timezoneenum = postgresql.ENUM('Africa/Blantyre', 'Africa/Lusaka', name='timezoneenum')


def upgrade() -> None:
    # --- 1. Create new ENUMs that don't exist yet ---
    paymentgatewayenum.create(op.get_bind(), checkfirst=True)

    # --- 2. Create the new tenant_integrations table ---
    op.create_table('tenant_integrations',
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('sms_sender_id', sa.String(length=11), nullable=True),
        sa.Column('payment_gateway', postgresql.ENUM('none', 'paystack', 'flutterwave', 'airtel_money', 'tnm_mpamba', 'stripe', 'paypal', 'paychangu', name='paymentgatewayenum', create_type=False), nullable=False, server_default='paychangu'),
        sa.Column('payment_public_key', sa.Text(), nullable=True),
        sa.Column('payment_secret_key', sa.Text(), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id')
    )

    # --- 3. Fix locations.setting ENUM ---
    op.alter_column('locations', 'setting',
           existing_type=old_settingenum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='setting::text')
    op.execute('DROP TYPE IF EXISTS settingenum CASCADE')
    new_settingenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('locations', 'setting',
           existing_type=sa.Text(),
           type_=new_settingenum,
           existing_nullable=False,
           # --- THIS IS THE FIX: Convert the existing text to lowercase before casting ---
           postgresql_using='LOWER(setting)::settingenum')

    # --- 4. Fix tenant_settings.currency ENUM ---
    op.execute("UPDATE tenant_settings SET currency = 'MWK' WHERE currency::text NOT IN ('MWK', 'ZMW')")
    op.execute('DROP TYPE IF EXISTS currencyenum CASCADE')
    new_currencyenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('tenant_settings', 'currency',
           existing_type=sa.TEXT(), # <-- Your log shows it's TEXT
           type_=new_currencyenum,
           existing_nullable=False,
           postgresql_using='currency::currencyenum',
           server_default='MWK')

    # --- 5. Fix tenant_settings.timezone ENUM ---
    op.execute("UPDATE tenant_settings SET timezone = 'Africa/Blantyre' WHERE timezone::text NOT IN ('Africa/Blantyre', 'Africa/Lusaka')")
    op.alter_column('tenant_settings', 'timezone',
           existing_type=old_timezoneenum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='timezone::text')
    op.execute('DROP TYPE IF EXISTS timezoneenum CASCADE')
    new_timezoneenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('tenant_settings', 'timezone',
           existing_type=sa.Text(),
           type_=new_timezoneenum,
           existing_nullable=False,
           postgresql_using='timezone::timezoneenum',
           server_default='Africa/Blantyre')


def downgrade() -> None:
    # --- 1. Drop the new table ---
    op.drop_table('tenant_integrations')

    # --- 2. Revert locations.setting ENUM ---
    op.alter_column('locations', 'setting',
           existing_type=new_settingenum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='setting::text')
    op.execute('DROP TYPE IF EXISTS settingenum CASCADE')
    old_settingenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('locations', 'setting',
           existing_type=sa.Text(),
           type_=old_settingenum,
           existing_nullable=False,
           postgresql_using='UPPER(setting)::settingenum') # Convert back to uppercase
           
    # --- 3. Revert tenant_settings.currency ENUM ---
    op.alter_column('tenant_settings', 'currency',
           existing_type=new_currencyenum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='currency::text')
    op.execute('DROP TYPE IF EXISTS currencyenum CASCADE')
    old_currencyenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('tenant_settings', 'currency',
           existing_type=sa.Text(),
           type_=old_currencyenum,
           existing_nullable=False,
           postgresql_using='currency::currencyenum',
           server_default='MWK')
           
    # --- 4. Revert tenant_settings.timezone ENUM ---
    op.alter_column('tenant_settings', 'timezone',
           existing_type=new_timezoneenum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='timezone::text')
    op.execute('DROP TYPE IF EXISTS timezoneenum CASCADE')
    old_timezoneenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('tenant_settings', 'timezone',
           existing_type=sa.Text(),
           type_=old_timezoneenum,
           existing_nullable=False,
           postgresql_using='timezone::timezoneenum',
           server_default='Africa/Blantyre')

    # --- 5. Drop the new ENUM ---
    paymentgatewayenum.drop(op.get_bind(), checkfirst=True)