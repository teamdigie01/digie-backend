"""Fix transaction enums to use lowercase

Revision ID: 33a0e15269f1
Revises: 870e0451fd96
Create Date: 2025-11-08 22:57:52.660194

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '33a0e15269f1'
down_revision: Union[str, Sequence[str], None] = '870e0451fd96'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# --- Define ALL ENUM types needed for this migration ---

# --- Enums for Transaction (NEW) ---
new_status_enum = postgresql.ENUM('pending', 'completed', 'failed', name='transactionstatusenum')
new_method_enum = postgresql.ENUM('credit_card', 'airtel_money', 'tnm_mpamba', 'cash', name='paymentmethodenum')
new_recon_enum = postgresql.ENUM('n_a', 'unreconciled', 'reconciled', 'discrepancy', name='reconciliationstatusenum')

# --- Enums for Transaction (OLD) ---
old_status_enum = postgresql.ENUM('PENDING', 'COMPLETED', 'FAILED', name='transactionstatusenum')
old_method_enum = postgresql.ENUM('PAYGO', 'CASH', name='paymentmethodenum')
old_recon_enum = postgresql.ENUM('NOT_APPLICABLE', 'UNRECONCILED', 'RECONCILED', 'DISCREPANCY', name='reconciliationstatusenum')

# --- Enums for other tables ---
paymentenvironmentenum = postgresql.ENUM('none', 'test', 'live', name='paymentenvironmentenum')
old_settingenum = postgresql.ENUM('RURAL', 'URBAN', 'SEMI_URBAN', name='settingenum')
new_settingenum = postgresql.ENUM('rural', 'urban', 'semi_urban', name='settingenum')
old_currencyenum = postgresql.ENUM('MWK', 'USD', 'ZAR', name='currencyenum')
new_currencyenum = postgresql.ENUM('MWK', 'ZMW', name='currencyenum')
old_timezoneenum = postgresql.ENUM('Africa/Blantyre', 'Africa/Nairobi', 'UTC', name='timezoneenum')
new_timezoneenum = postgresql.ENUM('Africa/Blantyre', 'Africa/Lusaka', name='timezoneenum')


def upgrade() -> None:
    
    # === 1. Fix tenant_integrations (from previous migration) ===
    # This ENUM type *should* already exist from the previous migration (870e0451fd96)
    # The COLUMN 'payment_environment' also already exists (per the error)
    # We will just ensure the ENUM exists
    paymentenvironmentenum.create(op.get_bind(), checkfirst=True)
    
    # --- THIS LINE WAS CAUSING THE ERROR, IT IS NOW COMMENTED OUT ---
    # op.add_column('tenant_integrations', 
    #     sa.Column('payment_environment', 
    #               paymentenvironmentenum, 
    #               nullable=False, 
    #               server_default='none'
    #     )
    # )
    
    # === 2. Fix locations.setting (from previous migration) ===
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
           postgresql_using='LOWER(setting)::settingenum')

    # === 3. Fix tenant_settings.currency (from previous migration) ===
    op.execute("UPDATE tenant_settings SET currency = 'MWK' WHERE currency::text NOT IN ('MWK', 'ZMW')")
    op.execute('DROP TYPE IF EXISTS currencyenum CASCADE')
    new_currencyenum.create(op.get_bind(), checkfirst=True)
    op.alter_column('tenant_settings', 'currency',
           existing_type=sa.TEXT(), 
           type_=new_currencyenum,
           existing_nullable=False,
           postgresql_using='currency::currencyenum',
           server_default='MWK')

    # === 4. Fix tenant_settings.timezone (from previous migration) ===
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

    # === 5. Fix transactions.status (NEW) ===
    op.alter_column('transactions', 'status',
           existing_type=old_status_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='status::text')
    op.execute('DROP TYPE IF EXISTS transactionstatusenum CASCADE')
    new_status_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('transactions', 'status',
           existing_type=sa.Text(),
           type_=new_status_enum,
           existing_nullable=False,
           postgresql_using='LOWER(status)::transactionstatusenum')

    # === 6. Fix transactions.payment_method (NEW) ===
    op.alter_column('transactions', 'payment_method',
           existing_type=old_method_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='payment_method::text')
    op.execute('DROP TYPE IF EXISTS paymentmethodenum CASCADE')
    new_method_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('transactions', 'payment_method',
           existing_type=sa.Text(),
           type_=new_method_enum,
           existing_nullable=False,
           postgresql_using="CASE "
                            "WHEN LOWER(payment_method) = 'cash' THEN 'cash' "
                            "WHEN LOWER(payment_method) = 'paygo' THEN 'airtel_money' " 
                            "ELSE 'cash' " 
                            "END::paymentmethodenum")
                            
    # === 7. Fix transactions.reconciliation_status (NEW) ===
    op.alter_column('transactions', 'reconciliation_status',
           existing_type=old_recon_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='reconciliation_status::text')
    op.execute('DROP TYPE IF EXISTS reconciliationstatusenum CASCADE')
    new_recon_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('transactions', 'reconciliation_status',
           existing_type=sa.Text(),
           type_=new_recon_enum,
           existing_nullable=False,
           postgresql_using="LOWER(REPLACE(reconciliation_status, '_', ''))::reconciliationstatusenum")


def downgrade() -> None:
    
    # --- 1. Revert transactions.payment_method ---
    op.alter_column('transactions', 'payment_method',
           existing_type=new_method_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='payment_method::text')
    op.execute('DROP TYPE IF EXISTS paymentmethodenum CASCADE')
    old_method_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('transactions', 'payment_method',
           existing_type=sa.Text(),
           type_=old_method_enum,
           existing_nullable=False,
           postgresql_using='UPPER(payment_method)::paymentmethodenum')

    # --- 2. Revert transactions.status ---
    op.alter_column('transactions', 'status',
           existing_type=new_status_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='status::text')
    op.execute('DROP TYPE IF EXISTS transactionstatusenum CASCADE')
    old_status_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('transactions', 'status',
           existing_type=sa.Text(),
           type_=old_status_enum,
           existing_nullable=False,
           postgresql_using='UPPER(status)::transactionstatusenum')
           
    # --- 3. Revert transactions.reconciliation_status ---
    op.alter_column('transactions', 'reconciliation_status',
           existing_type=new_recon_enum,
           type_=sa.Text(),
           existing_nullable=False,
           postgresql_using='reconciliation_status::text')
    op.execute('DROP TYPE IF EXISTS reconciliationstatusenum CASCADE')
    old_recon_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('transactions', 'reconciliation_status',
           existing_type=sa.Text(),
           type_=old_recon_enum,
           existing_nullable=False,
           postgresql_using="REPLACE(UPPER(reconciliation_status), 'A', '_A')::reconciliationstatusenum")

    # --- 4. Revert tenant_settings.timezone ---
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
           postgresql_using='timezone::timezoneenum')

    # --- 5. Revert tenant_settings.currency ---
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
           postgresql_using='currency::currencyenum')

    # --- 6. Revert locations.setting ---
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
           postgresql_using='UPPER(setting)::settingenum')

    # --- 7. Drop tenant_integrations column & enum ---
    op.drop_column('tenant_integrations', 'payment_environment')
    paymentenvironmentenum.drop(op.get_bind(), checkfirst=True)