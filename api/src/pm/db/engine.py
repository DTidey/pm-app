"""The runtime SQLAlchemy 2.1 async engine on psycopg 3."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from pm.config import RuntimeSettings

CONNECT_TIMEOUT_SECONDS = 5
# P (packet 053): the two fail-closed live checks read through their own pool, outside the request
# pool, so board loads and other requests cannot hold them past their deadlines: the access check
# (AC-27 rule 18) and the session reconciliation (DEC-45.8). Round 4: three callers can run at the
# same time, the watcher, the periodic reconciliation and the reconciliation of the `LISTEN`
# reconnect hook. Each runs one statement at a time, so one connection for each caller is enough.
LIVE_CHECK_POOL_SIZE = 3
# P (packet 055): the checks of each live connection read through a third pool, so board loads
# cannot hold them past their bounds: the deadline timer at each deadline, the subscribe check,
# the hand-off with the check before send, and the queue screen. The timer reads nothing when the
# connection opens: the handshake admission gives its first deadline (round 2). Up to three run at
# once for each of up to 1,000 connections, so one connection for each caller is not possible.
# 15 keeps the share that these callers had in the request pool before, now for them alone.
LIVE_CONNECTION_POOL_SIZE = 15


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


@asynccontextmanager
async def read_snapshot(engine: AsyncEngine) -> AsyncIterator[AsyncConnection]:
    """One read-only REPEATABLE READ transaction, so a count and its page see one snapshot
    (FL-01, POL-03)."""
    async with engine.connect() as connection:
        await connection.execution_options(
            isolation_level="REPEATABLE READ", postgresql_readonly=True
        )
        async with connection.begin():
            yield connection


def _fixed_engine(settings: RuntimeSettings, size: int) -> AsyncEngine:
    """An engine of the runtime role with `size` connections and no overflow. Pre-ping replaces a
    connection lost to a restart or a failover at the next checkout."""
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=size,
        max_overflow=0,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args=driver_connect_args(tls_required=settings.tls_required),
    )


def create_live_check_engine(settings: RuntimeSettings) -> AsyncEngine:
    """The engine of the process-wide fail-closed live checks: three connections, no overflow."""
    return _fixed_engine(settings, LIVE_CHECK_POOL_SIZE)


def create_live_connection_engine(settings: RuntimeSettings) -> AsyncEngine:
    """The engine of the checks of each live connection: 15 connections, no overflow."""
    return _fixed_engine(settings, LIVE_CONNECTION_POOL_SIZE)


def create_runtime_engine(settings: RuntimeSettings) -> AsyncEngine:
    """Create the engine for the runtime role. It connects lazily, on first use."""
    return create_async_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
        # Bound values (state, nonce, verifier, token hashes) never reach exception text.
        hide_parameters=True,
        connect_args=driver_connect_args(tls_required=settings.tls_required),
    )
