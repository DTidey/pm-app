"""Alembic revision 0018: the progress update tables -- packet 155 AC1.

The `0018` row of spec 147 section i (I4-05), on revision `0017` of packet 154. Tables
`progress_update` and
`progress_update_revision`, the check `ck_progress_update_body` and the index
`ix_progress_update_project`. The runtime role gets exactly SELECT, INSERT and UPDATE on
`progress_update` and SELECT and INSERT on `progress_update_revision`. `ck_activity_action` and
`ck_outbox_event_type` do not change.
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
from test_project_edit_migration import CHECK, _migration

INDEX = (
    "SELECT indexdef FROM pg_indexes WHERE tablename = 'progress_update'"
    " AND indexname = 'ix_progress_update_project'"
)
TABLE = "SELECT to_regclass(:name)::text"


# AC1: the exact runtime privileges. A withdrawal keeps the row, so no DELETE. The revisions are
# append-only, so no UPDATE and no DELETE (PUB-01)
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "progress_update") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(owner_engine, "progress_update_revision") == {"SELECT", "INSERT"}


# AC1: one head, and 0018 is on 0017 (packet 154). Packets 157, 159 and 158: 0019, 0021 and 0020
# follow. Packet 166: 0022 is on 0020. Packet 168: 0023 is on 0022, and 0023 is the head now
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert script.get_heads() == ["0023"]
    revision = script.get_revision("0018")
    assert revision is not None and revision.down_revision == "0017"


# AC1: the grant list of the migration is the spec row. The activity actions and the outbox event
# types stay those of revision 0017
def test_grants_and_lists() -> None:
    migration = _migration("0018_progress_update")
    assert migration.RUNTIME_GRANTS == {
        "progress_update": "SELECT, INSERT, UPDATE",
        "progress_update_revision": "SELECT, INSERT",
    }
    assert migration.BODY_MAX == 10000
    assert not hasattr(migration, "NEW_ACTIONS") and not hasattr(migration, "NEW_EVENT_TYPES")


# AC1: the head database has the index on (project_id, progress_published_at, id) and the body
# check
def test_index_and_check(owner_engine: Engine) -> None:
    assert "(project_id, progress_published_at, id)" in scalar(owner_engine, INDEX)
    check = scalar(owner_engine, CHECK, name="ck_progress_update_body")
    assert "btrim" in check and "10000" in check


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0017 (packet 154), migrated with the runtime role grants."""
    name = f"pm_progress_update_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0017")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


def _project(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, project_id = uuid.uuid4(), uuid.uuid4()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " VALUES (:id, 'i', :subject, 'N', 'service_administrator')",
        id=user_id,
        subject=f"s-{user_id}",
    )
    execute(
        engine,
        "INSERT INTO project (id, name, owner_id, created_by, updated_by)"
        " VALUES (:id, 'P', :user, :user, :user)",
        id=project_id,
        user=user_id,
    )
    return user_id, project_id


def _update(engine: Engine, user_id: uuid.UUID, project_id: uuid.UUID, body: str) -> uuid.UUID:
    update_id = uuid.uuid4()
    execute(
        engine,
        "INSERT INTO progress_update (id, project_id, author_id, body, updated_by)"
        " VALUES (:id, :project, :user, :body, :user)",
        id=update_id,
        project=project_id,
        user=user_id,
        body=body,
    )
    return update_id


# AC1: 0017 has no tables. The upgrade creates them with the exact grants. The downgrade drops
# them (spec 147 section i: an image rollback only, once an update exists), and the upgrade runs
# again with the same grants
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    assert scalar(engine, TABLE, name="progress_update") is None
    command.upgrade(config, "0018")
    user_id, project_id = _project(engine)
    update_id = _update(engine, user_id, project_id, "Body")
    execute(
        engine,
        "INSERT INTO progress_update_revision (id, progress_update_id, kind, body, actor_id)"
        " VALUES (gen_random_uuid(), :u, 'published', 'Body', :a)",
        u=update_id,
        a=user_id,
    )
    published = scalar(
        engine,
        "SELECT progress_published_at IS NOT NULL FROM progress_update WHERE id = :id",
        id=update_id,
    )
    assert published is True
    assert _granted(engine, "progress_update") == {"SELECT", "INSERT", "UPDATE"}
    command.downgrade(config, "0017")
    assert scalar(engine, TABLE, name="progress_update") is None
    assert scalar(engine, TABLE, name="progress_update_revision") is None
    command.upgrade(config, "0018")
    assert _granted(engine, "progress_update") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(engine, "progress_update_revision") == {"SELECT", "INSERT"}
    assert "(project_id, progress_published_at, id)" in scalar(engine, INDEX)


# AC1 adversarial: the check refuses a blank body (ASCII whitespace too) and a body of 10,001
# characters. 10,000 characters are accepted
@pytest.mark.parametrize("body", ["", " \t\n\r\f\x0b", "x" * 10001])
def test_adversarial_body_check(owner_engine: Engine, body: str) -> None:
    user_id, project_id = _project(owner_engine)
    try:
        with pytest.raises(IntegrityError, match="ck_progress_update_body"):
            _update(owner_engine, user_id, project_id, body)
        _update(owner_engine, user_id, project_id, "x" * 10000)
    finally:
        execute(owner_engine, "DELETE FROM progress_update WHERE project_id = :p", p=project_id)
        execute(owner_engine, "DELETE FROM project WHERE id = :p", p=project_id)
        execute(owner_engine, 'DELETE FROM "user" WHERE id = :id', id=user_id)
