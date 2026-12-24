"""Alembic environment. The only module that reads the migration (owner) role URL (OI-12)."""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from pm.config import MigrationSettings
from pm.db.engine import driver_connect_args

# Every table module, so target_metadata holds all tables (packet 008 review round 2).
from pm.db.tables import include_name, metadata

SCHEMA = "public"

config = context.config
if config.config_file_name is not None:
    # Keep the existing loggers, so that a caller (for example pytest) keeps its handlers.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = metadata


def _load_settings() -> MigrationSettings:
    settings = MigrationSettings()
    # Revision 0002 grants the table privileges of the API to this role (OI-12), when it is set.
    config.attributes["pm_runtime_database_role"] = settings.runtime_database_role
    return settings


def run_migrations_offline() -> None:
    context.configure(
        url=_load_settings().migration_database_url.get_secret_value(),
        target_metadata=target_metadata,
        include_name=include_name,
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
        connection=connection,
        target_metadata=target_metadata,
        include_name=include_name,
        version_table_schema=SCHEMA,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    settings = _load_settings()
    engine = create_async_engine(
        settings.migration_database_url.get_secret_value(),
        poolclass=pool.NullPool,
        # Bound values (state, nonce, verifier, token hashes) never reach exception text.
        hide_parameters=True,
        connect_args=driver_connect_args(tls_required=settings.tls_required),
    )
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
