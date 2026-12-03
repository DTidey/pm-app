"""Alembic environment. The only module that reads the migration (owner) role URL (OI-12)."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from pm.config import MigrationSettings

SCHEMA = "public"

config = context.config
if config.config_file_name is not None:
    # Keep the existing loggers, so that a caller (for example pytest) keeps its handlers.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# No models yet. A later packet sets the metadata for autogenerate.
target_metadata = None


def _migration_url() -> str:
    return MigrationSettings().migration_database_url.get_secret_value()


def run_migrations_offline() -> None:
    context.configure(
        url=_migration_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=SCHEMA,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    # The owner role can have its own schema first in search_path. Pin it to public.
    connection.exec_driver_sql(f"SET search_path TO {SCHEMA}")
    context.configure(
        connection=connection, target_metadata=target_metadata, version_table_schema=SCHEMA
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    engine = create_async_engine(_migration_url(), poolclass=pool.NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(do_run_migrations)
            await connection.commit()
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_async_migrations())
