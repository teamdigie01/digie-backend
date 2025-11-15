from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'f6c6a4981c24'
down_revision = '07fc1e0455ca'
branch_labels = None
depends_on = None

# Enum type — match database exactly
payment_enum = postgresql.ENUM('PAYGO', 'CASH', name='paymentmethodenum', create_type=True)

def upgrade():
    # Create the enum type (if not exists)
    payment_enum.create(op.get_bind(), checkfirst=True)

    # Add the column using PostgreSQL enum
    op.add_column(
        'products',
        sa.Column(
            'payment_method',
            payment_enum,
            nullable=False,
            server_default=sa.text("'PAYGO'")  # <-- must match enum exactly
        )
    )

def downgrade():
    op.drop_column('products', 'payment_method')
    payment_enum.drop(op.get_bind(), checkfirst=True)
  