"""Probes and migrations against PostgreSQL 17 in testcontainers -- packet 002-api-web-skeleton.

AC4, AC5, AC6. The `postgres` fixture skips or fails these tests when Docker is missing (AC7).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from asgi_client import get
from identity_support import identity_settings
from pm.config import RuntimeSettings
from pm.main import create_app

ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"


def _settings(url: str) -> RuntimeSettings:
    return RuntimeSettings(database_url=url)


def _alembic_versions(url: str) -> list[str]:
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            rows = connection.execute(text("SELECT version_num FROM public.alembic_version"))
            return [row[0] for row in rows]
    finally:
        engine.dispose()


# AC4: /healthz answers with a live database too
async def test_healthz_with_database(runtime_url: str) -> None:
    app = create_app(_settings(runtime_url), identity_settings())
    try:
        status, body = await get(app, "/healthz")
    finally:
        await app.state.engine.dispose()
    assert (status, json.loads(body)) == (200, {"status": "ok"})


# AC5: /readyz answers 200 through the runtime role, and the connection really uses TLS
async def test_readyz_ready_over_tls(runtime_url: str) -> None:
    app = create_app(_settings(runtime_url), identity_settings())
    try:
        status, body = await get(app, "/readyz")
        async with app.state.engine.connect() as connection:
            user = await connection.scalar(text("SELECT current_user"))
            ssl = await connection.scalar(
                text("SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")
            )
    finally:
        await app.state.engine.dispose()
    assert (status, json.loads(body)) == (200, {"status": "ready"})
    assert user == "pm_runtime"
    assert ssl is True


# AC6: upgrade head and downgrade base run with the migration URL, in the public schema.
# Packet 008 AC1: head is revision 0003. Packet 012 AC1: head is revision 0004. Packet 018 AC1:
# head is revision 0005. Packet 019 AC1: head is revision 0006. Packet 026 AC1: head is 0007.
# Packet 031 AC7: head is 0008. Packet 043 AC9: head is 0009. Packet 030 AC1: head is 0010.
# Packet 077 AC1: head is 0011. Packet 084 AC1: head is 0012. Packet 087 AC8: head is 0013.
# Packet 104 AC2: head is 0014. Packet 110 AC1: head is 0015. Packet 150 AC10: head is 0016.
# Packet 154 AC1: head is 0017.
# Packet 155 AC1: head is 0018.
# Packet 157 AC1: head is 0019. Packet 159 AC1: head is 0021 (on 0019).
# Packet 158 AC1: head is 0020 (on 0021). Packet 166 AC1: head is 0022 (on 0020).
# Packet 168 AC1: head is 0023 (on 0022).
def test_alembic_upgrade_and_downgrade(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", owner_url)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    assert _alembic_versions(owner_url) == ["0023"]
    command.downgrade(config, "base")
    assert _alembic_versions(owner_url) == []


# AC6 adversarial: Alembic never falls back to the runtime URL
def test_alembic_ignores_runtime_url(runtime_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PM_DATABASE_URL", runtime_url)
    with pytest.raises(ValidationError, match="migration_database_url"):
        command.upgrade(Config(str(ALEMBIC_INI)), "head")


# AC6 adversarial: the runtime role cannot run DDL in public (PostgreSQL 15 and later)
def test_runtime_role_cannot_create_tables(runtime_url: str) -> None:
    engine = create_engine(runtime_url)  # the psycopg dialect also runs synchronously
    try:
        with pytest.raises(ProgrammingError, match="permission denied"):
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE public.not_allowed (id int)"))
    finally:
        engine.dispose()
