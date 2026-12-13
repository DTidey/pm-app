"""The database engine of the operator commands: the migration (owner) role.

The commands run like `migrate`, as one-off steps on the host. The API process never holds this
URL (OI-12). No new secret is necessary.
"""

from __future__ import annotations

from sqlalchemy import make_url, pool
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


def url_database_names(url: str) -> list[str]:
    """The database names in a URL: the path and a `dbname` query parameter (packet 046)."""
    parsed = make_url(url)
    query = parsed.query.get("dbname", ())
    names = [parsed.database, *([query] if isinstance(query, str) else query)]
    return [name for name in names if name is not None]


def target_database_names(settings: OperatorSettings) -> list[str]:
    """The database names of the migration URL. Only this module reads that URL (OI-12)."""
    return url_database_names(settings.migration_database_url.get_secret_value())
