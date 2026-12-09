"""Alembic revision 0007: the outbox table, the sequence and the runtime grants -- packet 026 AC1.

OI-12: the runtime role gets exactly INSERT, SELECT and DELETE on `outbox` and USAGE on
`outbox_pos`. No SELECT on the sequence: the hub reads max(pos) from the table (spec 025, build
plan 026).
"""

from __future__ import annotations

import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted

SEQUENCE_PRIVILEGES = ("USAGE", "SELECT", "UPDATE")
INSERT = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " VALUES (:id, nextval('outbox_pos'), :type, CAST(:payload AS jsonb))"
)


def _sequence_granted(engine: Engine) -> set[str]:
    return {
        privilege
        for privilege in SEQUENCE_PRIVILEGES
        if scalar(
            engine,
            "SELECT has_sequence_privilege(:role, 'outbox_pos', :privilege)",
            role=RUNTIME_ROLE,
            privilege=privilege,
        )
    }


def _insert(engine: Engine, event_type: str = "task.changed", payload: str = "{}") -> None:
    execute(engine, INSERT, id=uuid.uuid7(), type=event_type, payload=payload)


def _table_granted(engine: Engine) -> set[str]:
    """`_granted()` plus PostgreSQL 17 `MAINTAIN` (round 4, finding 5)."""
    maintain = scalar(
        engine,
        "SELECT has_table_privilege(:role, 'outbox', 'MAINTAIN')",
        role=RUNTIME_ROLE,
    )
    return _granted(engine, "outbox") | ({"MAINTAIN"} if maintain else set())


# AC1 (OI-12): exactly INSERT, SELECT, DELETE on the table and USAGE on the sequence. No
# MAINTAIN (PostgreSQL 17: VACUUM, ANALYZE, CLUSTER, REINDEX, REFRESH and LOCK TABLE).
def test_runtime_role_outbox_privileges(owner_engine: Engine) -> None:
    assert _table_granted(owner_engine) == {"SELECT", "INSERT", "DELETE"}
    assert _sequence_granted(owner_engine) == {"USAGE"}


# AC1: the runtime role writes, reads and deletes an outbox row, and nextval() works for it
def test_runtime_role_uses_outbox(identity_urls: tuple[str, str]) -> None:
    engine = create_engine(identity_urls[1])
    try:
        _insert(engine)
        assert scalar(engine, "SELECT count(*) FROM outbox") >= 1
        execute(engine, "DELETE FROM outbox WHERE created_at < now() - interval '1 day'")
    finally:
        engine.dispose()


# AC1 adversarial: the runtime role cannot change rows, empty the table or read or move the
# sequence position
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE outbox SET payload = '{}'",
        "TRUNCATE outbox",
        "SELECT last_value FROM outbox_pos",
        "SELECT setval('outbox_pos', 1)",
    ],
    ids=["update", "truncate", "read-sequence", "setval"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC1: the checks refuse an unknown event type and a payload that is not a JSON object
@pytest.mark.parametrize(
    ("event_type", "payload", "constraint"),
    [
        ("task.renamed", "{}", "ck_outbox_event_type"),
        ("task.changed", "[]", "ck_outbox_payload"),
        ("task.changed", '"text"', "ck_outbox_payload"),
    ],
)
def test_outbox_checks(
    clean_identity: Engine, event_type: str, payload: str, constraint: str
) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        _insert(clean_identity, event_type, payload)


# AC1: one pos for one row
def test_unique_pos(clean_identity: Engine) -> None:
    insert = (
        "INSERT INTO outbox (id, pos, event_type, payload) VALUES (:id, :pos, 'task.changed', '{}')"
    )
    pos = int(scalar(clean_identity, "SELECT nextval('outbox_pos')"))
    execute(clean_identity, insert, id=uuid.uuid7(), pos=pos)
    with pytest.raises(IntegrityError, match="uq_outbox_pos"):
        execute(clean_identity, insert, id=uuid.uuid7(), pos=pos)


# AC1: downgrade to 0006 drops the table and the sequence. Upgrade restores both with the grants.
def test_downgrade_removes_outbox(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_outbox_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_outbox_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    objects = "SELECT count(*) FROM pg_class WHERE relname IN ('outbox', 'outbox_pos')"
    try:
        _insert(engine)
        command.downgrade(config, "0006")
        assert scalar(engine, objects) == 0
        command.upgrade(config, "head")
        assert scalar(engine, objects) == 2
        assert _table_granted(engine) == {"SELECT", "INSERT", "DELETE"}
        assert _sequence_granted(engine) == {"USAGE"}
    finally:
        engine.dispose()
