import sys
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool

# --- Add project root to sys.path ---
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

# --- Import your SQLAlchemy base and engine ---
from app.models.base_model import Base
from app.db.session import engine

# --- Alembic Config object ---
config = context.config

# --- Setup logging ---
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# --- Metadata for autogenerate support ---
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = str(engine.url)
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine  # ✅ use your FastAPI engine directly

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
