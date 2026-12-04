"""The database engine of the operator commands: the migration (owner) role.

The commands run like `migrate`, as one-off steps on the host. The API process never holds this
URL (OI-12). No new secret is necessary.
"""

from __future__ import annotations

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from pm.config import OperatorSettings
from pm.db.engine import driver_connect_args


def operator_engine(settings: OperatorSettings) -> AsyncEngine:
    return create_async_engine(
        settings.migration_database_url.get_secret_value(),
        poolclass=pool.NullPool,
        # Bound values (state, nonce, verifier, token hashes) never reach exception text.
        hide_parameters=True,
        connect_args=driver_connect_args(tls_required=settings.tls_required),
    )
