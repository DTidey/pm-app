"""Database set-up for one spike test database."""

from __future__ import annotations

from importlib import resources

import psycopg
from procrastinate import App, PsycopgConnector

OUTBOX_LOCK_KEY = 80080001  # pg_advisory_xact_lock key of the outbox order (ARCHITECTURE 6.2)
RELAY_LOCK_KEY = 80080002  # pg_advisory_lock key that keeps one relay active


def apply_schema(dsn: str) -> None:
    """Create the spike tables and the Procrastinate schema."""
    sql = resources.files("spike0008").joinpath("schema.sql").read_text()
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(sql)  # type: ignore[arg-type]
    app = App(connector=PsycopgConnector(conninfo=dsn))
    with app.open():
        app.schema_manager.apply_schema()


def sqlalchemy_url(dsn: str) -> str:
    """The SQLAlchemy URL for a psycopg conninfo URL (one driver for the whole stack)."""
    return dsn.replace("postgresql://", "postgresql+psycopg://", 1)
