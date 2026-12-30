"""Alembic revision 0015: the CF-10 change requests -- packet 110 AC1.

Spec 065 section i, the `0015` row: table `field_change`, the partial unique index
`uq_field_change_active`, `runs` and `job_attempt` with default 0, the two new outbox event types
and the exact runtime grants. No data row.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted

ACTIVE_INDEX = (
    "SELECT indexdef FROM pg_indexes WHERE tablename = 'field_change'"
    " AND indexname = 'uq_field_change_active'"
)
EVENT_CHECK = (
    "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'ck_outbox_event_type'"
)


# AC1: the runtime role gets SELECT, INSERT and UPDATE on `field_change`, and nothing more
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "field_change") == {"SELECT", "INSERT", "UPDATE"}


# AC1: one head, and 0015 is on 0014. Packet 150: 0016 is the head now
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0015")
    assert revision is not None and revision.down_revision == "0014"


# AC1: the partial unique index covers the three active states only. The check of the outbox
# event types adds the two new types
def test_index_and_event_types(owner_engine: Engine) -> None:
    index = scalar(owner_engine, ACTIVE_INDEX)
    assert "UNIQUE INDEX" in index
    for state in ("pending_dispatch", "dispatched", "running"):
        assert state in index
    assert "done" not in index and "failed" not in index
    check = scalar(owner_engine, EVENT_CHECK)
    assert "field.change_requested" in check and "field.values_changed" in check


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0014, migrated with the runtime role grants."""
    name = f"pm_change_{uuid.uuid4().hex[:12]}"
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql(f"CREATE DATABASE {name}")
    finally:
        admin.dispose()
    url = with_database(owner_url, name)
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0014")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


def _change(engine: Engine, field_id: uuid.UUID, user_id: uuid.UUID, state: str) -> None:
    execute(
        engine,
        "INSERT INTO field_change (id, field_id, kind, request, state, actor_id)"
        " VALUES (:id, :field, 'convert', '{}', :state, :actor)",
        id=uuid.uuid4(),
        field=field_id,
        state=state,
        actor=user_id,
    )


def _field(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, field_id = uuid.uuid4(), uuid.uuid4()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " VALUES (:id, 'i', 's', 'N', 'service_administrator')",
        id=user_id,
    )
    execute(
        engine,
        "INSERT INTO field_definition (id, key, tier, record_type, label, type, display_order,"
        " created_by, updated_by) VALUES (:id, 'f_aaaaaa', 'organisation', 'task', 'L', 'text',"
        " 0, :user, :user)",
        id=field_id,
        user=user_id,
    )
    return field_id, user_id


# AC1: upgrade, then downgrade and upgrade again. The defaults are 0, a second active change of
# a field is refused, a done change does not block. The downgrade removes the table and keeps the
# outbox rows of the new types. The migration writes no relay cursor
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    command.upgrade(config, "0015")
    assert scalar(engine, "SELECT count(*) FROM outbox_relay_progress") == 0
    field_id, user_id = _field(engine)
    _change(engine, field_id, user_id, "done")
    _change(engine, field_id, user_id, "running")
    with pytest.raises(IntegrityError, match="uq_field_change_active"):
        _change(engine, field_id, user_id, "pending_dispatch")
    assert scalar(engine, "SELECT min(runs) + min(job_attempt) FROM field_change") == 0
    execute(
        engine,
        "INSERT INTO outbox (id, pos, event_type, payload) VALUES"
        " (gen_random_uuid(), nextval('outbox_pos'), 'field.change_requested', '{}')",
    )
    command.downgrade(config, "0014")
    assert scalar(engine, "SELECT to_regclass('field_change')") is None
    assert scalar(engine, "SELECT count(*) FROM outbox") == 1
    command.upgrade(config, "0015")
    assert _granted(engine, "field_change") == {"SELECT", "INSERT", "UPDATE"}


# AC1 adversarial: the runtime role cannot delete a change request
def test_adversarial_runtime_role_cannot_delete(identity_urls: tuple[str, str]) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(Exception, match="permission denied"):
            execute(engine, "DELETE FROM field_change")
    finally:
        engine.dispose()
