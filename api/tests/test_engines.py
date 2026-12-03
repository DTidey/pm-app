"""Connect arguments of the runtime and the Alembic engine.

Packets 002-api-web-skeleton (AC3) and 004-dependency-lines (AC9).

libpq tries GSSAPI encryption before TLS when Kerberos credentials exist, whatever sslmode says.
Both engines must force gssencmode=disable when TLS is required. No database is needed: a
do_connect listener captures the arguments and stops before the connection.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from psycopg import pq
from psycopg.conninfo import make_conninfo
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine

from pm.config import RuntimeSettings
from pm.db.engine import create_runtime_engine

ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"
TLS_URL = "postgresql+psycopg://u:p@db.example.internal:5432/pm?sslmode=require"
PLAIN_URL = "postgresql+psycopg://u:p@db.example.internal:5432/pm?sslmode=disable"


class _Captured(Exception):
    """Stops the connection after the listener has the arguments."""


@pytest.fixture
def captured() -> Iterator[list[dict[str, Any]]]:
    """Capture the keyword arguments that every engine passes to psycopg."""
    calls: list[dict[str, Any]] = []

    def listener(_dialect: Any, _record: Any, _cargs: Any, cparams: dict[str, Any]) -> None:
        calls.append(dict(cparams))
        raise _Captured

    event.listen(Engine, "do_connect", listener)
    try:
        yield calls
    finally:
        event.remove(Engine, "do_connect", listener)


def effective_gssencmode(cparams: dict[str, Any]) -> str:
    """The gssencmode that libpq uses, with the PG* environment variables applied."""
    # Keep the libpq keys only. The async dialect also passes psycopg's own `context` argument.
    libpq_keys = {opt.keyword.decode() for opt in pq.Conninfo.get_defaults()}
    conninfo = make_conninfo("", **{k: str(v) for k, v in cparams.items() if k in libpq_keys})
    pgconn = pq.PGconn.connect_start(conninfo.encode())
    try:
        values = {opt.keyword: opt.val for opt in pgconn.info}
    finally:
        pgconn.finish()
    value = values[b"gssencmode"]
    assert value is not None
    return value.decode()


async def _runtime_cparams(
    captured: list[dict[str, Any]], url: str, test_env: bool
) -> dict[str, Any]:
    settings = RuntimeSettings(
        database_url=url,
        environment="test" if test_env else "production",
        database_tls_disabled_for_tests=test_env,
    )
    engine = create_runtime_engine(settings)
    try:
        with pytest.raises(_Captured):
            async with engine.connect():
                pass
    finally:
        await engine.dispose()
    (cparams,) = captured
    return cparams


def _migration_cparams(
    captured: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch, url: str, test_env: bool
) -> dict[str, Any]:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    if test_env:
        monkeypatch.setenv("PM_ENVIRONMENT", "test")
        monkeypatch.setenv("PM_DATABASE_TLS_DISABLED_FOR_TESTS", "true")
    with pytest.raises(_Captured):
        command.upgrade(Config(str(ALEMBIC_INI)), "head")
    (cparams,) = captured
    return cparams


# AC3: the runtime engine forces gssencmode=disable, also against PGGSSENCMODE=prefer
async def test_runtime_engine_disables_gssapi_encryption(
    captured: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PGGSSENCMODE", "prefer")
    cparams = await _runtime_cparams(captured, TLS_URL, test_env=False)
    assert cparams["gssencmode"] == "disable"
    assert cparams["sslmode"] == "require"
    assert effective_gssencmode(cparams) == "disable"


# AC3, AC6: the Alembic engine forces gssencmode=disable, also against PGGSSENCMODE=prefer
def test_migration_engine_disables_gssapi_encryption(
    captured: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PGGSSENCMODE", "prefer")
    cparams = _migration_cparams(captured, monkeypatch, TLS_URL, test_env=False)
    assert cparams["gssencmode"] == "disable"
    assert cparams["sslmode"] == "require"
    assert effective_gssencmode(cparams) == "disable"


# AC3 adversarial: mutation check. An engine that does not set the key gets the environment
# value, so the two tests above fail for whichever engine drops it
def test_adversarial_engine_without_key_gets_environment_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PGGSSENCMODE", "prefer")
    cparams = {"host": "db.example.internal", "port": 5432, "sslmode": "require"}
    assert effective_gssencmode(cparams) == "prefer"
    assert effective_gssencmode({**cparams, "gssencmode": "disable"}) == "disable"


# AC3: with the test-only TLS setting, neither engine forces the key
async def test_runtime_engine_leaves_gssencmode_when_tls_disabled_for_tests(
    captured: list[dict[str, Any]],
) -> None:
    cparams = await _runtime_cparams(captured, PLAIN_URL, test_env=True)
    assert "gssencmode" not in cparams


def test_migration_engine_leaves_gssencmode_when_tls_disabled_for_tests(
    captured: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    cparams = _migration_cparams(captured, monkeypatch, PLAIN_URL, test_env=True)
    assert "gssencmode" not in cparams


# Packet 004 AC9: the database name that psycopg gets is the name in the URL, for both engines.
# A future decoding change in SQLAlchemy fails these tests.
DBNAME_URL = "postgresql+psycopg://u:p@db.example.internal:5432/pm_app_dev?sslmode=require"


async def test_runtime_engine_passes_database_name_unchanged(
    captured: list[dict[str, Any]],
) -> None:
    cparams = await _runtime_cparams(captured, DBNAME_URL, test_env=False)
    assert cparams["dbname"] == "pm_app_dev"


def test_migration_engine_passes_database_name_unchanged(
    captured: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    cparams = _migration_cparams(captured, monkeypatch, DBNAME_URL, test_env=False)
    assert cparams["dbname"] == "pm_app_dev"


# Packet 004 AC9 adversarial: SQLAlchemy 2.1 decodes "pm%2Dapp" to "pm-app" before psycopg.
# The settings check refuses such URLs. If this test fails, SQLAlchemy changed the rule again.
def test_adversarial_sqlalchemy_decodes_escaped_database_name() -> None:
    engine = create_engine(
        "postgresql+psycopg://u:p@db.example.internal:5432/pm%2Dapp?sslmode=require"
    )
    try:
        _args, kwargs = engine.dialect.create_connect_args(engine.url)
    finally:
        engine.dispose()
    assert kwargs["dbname"] == "pm-app"
