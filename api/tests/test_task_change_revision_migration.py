"""Alembic revision 0010: the task change counter `task.change_revision` -- packet 030 AC1.

DEC-45.9 (C): packet 030 adds the counter. Spec 025, section e (P): `bigint`, not null, default
1, and no new grant. An existing task gets 1. The downgrade drops the column, and Alembic keeps
one head.
"""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted
from test_task_detail_migration import _operational_task

COLUMN = (
    "SELECT data_type, is_nullable, column_default FROM information_schema.columns"
    " WHERE table_name = 'task' AND column_name = 'change_revision'"
)


def _shape(engine: Engine) -> tuple[str, str, str] | None:
    with engine.connect() as connection:
        row = connection.exec_driver_sql(COLUMN).one_or_none()
    return None if row is None else (row[0], row[1], row[2])


# AC1: the column is a bigint, not null, with the default 1
def test_column_shape(owner_engine: Engine) -> None:
    assert _shape(owner_engine) == ("bigint", "NO", "1")


# AC1: a new task gets 1, and the column refuses null
def test_new_task_starts_at_one(clean_identity: Engine) -> None:
    _, task = _operational_task(clean_identity)
    assert scalar(clean_identity, "SELECT change_revision FROM task WHERE id = :id", id=task) == 1
    with pytest.raises(IntegrityError, match="change_revision"):
        execute(clean_identity, "UPDATE task SET change_revision = NULL WHERE id = :id", id=task)


# AC1 (OI-12): the runtime grants on `task` do not change. The runtime role can raise the counter
# through its existing UPDATE grant.
def test_runtime_grants_unchanged(clean_identity: Engine, identity_urls: tuple[str, str]) -> None:
    assert _granted(clean_identity, "task") == {"SELECT", "INSERT", "UPDATE"}
    _, task = _operational_task(clean_identity)
    runtime = create_engine(identity_urls[1])
    try:
        sql = "UPDATE task SET change_revision = change_revision + 1 WHERE id = :id"
        execute(runtime, sql, id=task)
        with pytest.raises(DBAPIError, match="must be owner of table task"):
            execute(runtime, "ALTER TABLE task DROP COLUMN change_revision")
    finally:
        runtime.dispose()
    assert scalar(clean_identity, "SELECT change_revision FROM task WHERE id = :id", id=task) == 2


# AC1: Alembic has one line, and 0010 follows 0009. Packet 077 moved the head to 0011, which
# test_comment_migration.py checks.
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0010")
    assert revision is not None
    assert revision.down_revision == "0009"


# AC1: an upgrade from 0009 gives an existing task 1. A downgrade drops the column, and the
# existing rows stay. An upgrade adds the column again.
def test_upgrade_and_downgrade(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_change_revision_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_change_revision_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0009")
    engine = create_engine(url)
    try:
        assert _shape(engine) is None
        _, task = _operational_task(engine)
        command.upgrade(config, "head")
        assert scalar(engine, "SELECT change_revision FROM task WHERE id = :id", id=task) == 1
        command.downgrade(config, "0009")
        assert _shape(engine) is None
        assert scalar(engine, "SELECT count(*) FROM task") == 1
        command.upgrade(config, "head")
        assert _shape(engine) == ("bigint", "NO", "1")
        assert _granted(engine, "task") == {"SELECT", "INSERT", "UPDATE"}
    finally:
        engine.dispose()
