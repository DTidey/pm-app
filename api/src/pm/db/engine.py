"""The runtime SQLAlchemy 2.0 async engine on psycopg 3."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from pm.config import RuntimeSettings

CONNECT_TIMEOUT_SECONDS = 5


def create_runtime_engine(settings: RuntimeSettings) -> AsyncEngine:
    """Create the engine for the runtime role. It connects lazily, on first use."""
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )
