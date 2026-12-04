"""The runtime SQLAlchemy 2.1 async engine on psycopg 3."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from pm.config import RuntimeSettings

CONNECT_TIMEOUT_SECONDS = 5


def driver_connect_args(*, tls_required: bool) -> dict[str, Any]:
    """psycopg connect arguments for the runtime engine and the Alembic engine.

    They override the URL query and the PG* environment variables.
    """
    args: dict[str, Any] = {"connect_timeout": CONNECT_TIMEOUT_SECONDS}
    if tls_required:
        # libpq tries GSSAPI encryption before TLS when Kerberos credentials exist, whatever
        # sslmode says. Then TLS and the certificate check do not happen (DEC-31.5).
        args["gssencmode"] = "disable"
    return args


def create_runtime_engine(settings: RuntimeSettings) -> AsyncEngine:
    """Create the engine for the runtime role. It connects lazily, on first use."""
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        # Bound values (state, nonce, verifier, token hashes) never reach exception text.
        hide_parameters=True,
        connect_args=driver_connect_args(tls_required=settings.tls_required),
    )
