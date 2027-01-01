"""Alembic revision 0016: the project history actions and the project change event -- packet 150
AC10.

Spec 147 section i, the `0016` row: `ck_activity_action` adds `project.edited` and
`project.lifecycle_changed`, the new check `ck_activity_project`, the new index
`ix_activity_project` and `project.changed` in `ck_outbox_event_type`. No grant: the runtime
privileges on `activity` and `outbox` stay exact.
"""

from __future__ import annotations

import importlib.util
import uuid
from collections.abc import Iterator
from types import ModuleType

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from pm.live.enums import EventType
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted

PROJECT_INDEX = (
    "SELECT indexdef FROM pg_indexes WHERE tablename = 'activity'"
    " AND indexname = 'ix_activity_project'"
)
CHECK = "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = :name"
VALIDATED = "SELECT convalidated FROM pg_constraint WHERE conname = :name"


def _migration(name: str) -> ModuleType:
    path = ALEMBIC_INI.parent / f"src/pm/db/migrations/versions/{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# AC10: no grant. The runtime role keeps exactly SELECT and INSERT on `activity` and INSERT,
# SELECT and DELETE on `outbox`
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}
    assert _granted(owner_engine, "outbox") == {"SELECT", "INSERT", "DELETE"}


# AC10: one head, and 0016 is on 0015. Packet 154: 0017 is the head now
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0016")
    assert revision is not None and revision.down_revision == "0015"


# AC10: the action and event type lists of the migration are exactly the enum values, from which
# the models derive the checks. The old lists are the lists of revisions 0013 and 0015. Packet
# 154: revision 0017 adds `project.rag_changed`, so the actions are those of 0017 before it
def test_lists_match_the_enums() -> None:
    migration = _migration("0016_project_edit")
    assert migration.NEW_ACTIONS == _migration("0017_project_rag").OLD_ACTIONS
    newer = {  # packets 154, 157, 158 and 166
        "project.rag_changed",
        "task.archived",
        "task.restored",
        "project.grant_added",
        "project.grant_removed",
        "project.visibility_changed",
        "project.owner_changed",
        "project.archived",
        "project.restored",
        "project.custom_values_changed",  # packet 168, revision 0023
        "risk_issue.custom_values_changed",
    }
    # Packet 159 (revision 0021): the risk/issue history actions.
    newer |= {action.value for action in ActivityAction if action.value.startswith("risk_issue.")}
    assert sorted(migration.NEW_ACTIONS) == sorted(set(ActivityAction) - newer)
    assert migration.OLD_ACTIONS == _migration("0013_assignee_replaced").NEW_ACTIONS
    # Packet 166: revision 0022 adds `project.archive_changed`.
    later_events = {"project.archive_changed"}
    assert sorted(migration.NEW_EVENT_TYPES) == sorted({e.value for e in EventType} - later_events)
    assert migration.OLD_EVENT_TYPES == _migration("0015_field_change").NEW_EVENT_TYPES


# AC10: the head database has the index on (project_id, audience, occurred_at, id) and the checks
def test_index_and_checks(owner_engine: Engine) -> None:
    index = scalar(owner_engine, PROJECT_INDEX)
    assert "(project_id, audience, occurred_at, id)" in index
    actions = scalar(owner_engine, CHECK, name="ck_activity_action")
    assert "project.edited" in actions and "project.lifecycle_changed" in actions
    assert "project.%" in scalar(owner_engine, CHECK, name="ck_activity_project")
    assert "project.changed" in scalar(owner_engine, CHECK, name="ck_outbox_event_type")


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0015, migrated with the runtime role grants."""
    name = f"pm_project_edit_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0015")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


def _project(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, project_id = uuid.uuid4(), uuid.uuid4()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " VALUES (:id, 'i', 's', 'N', 'service_administrator')",
        id=user_id,
    )
    execute(
        engine,
        "INSERT INTO project (id, name, owner_id, created_by, updated_by)"
        " VALUES (:id, 'P', :user, :user, :user)",
        id=project_id,
        user=user_id,
    )
    return user_id, project_id


def _entry(engine: Engine, user_id: uuid.UUID, project_id: uuid.UUID | None, action: str) -> None:
    execute(
        engine,
        "INSERT INTO activity (id, actor_id, action, audience, project_id)"
        " VALUES (gen_random_uuid(), :user, :action, 'project_owner_and_administrators', :project)",
        user=user_id,
        action=action,
        project=project_id,
    )


def _event(engine: Engine, event_type: str) -> None:
    execute(
        engine,
        "INSERT INTO outbox (id, pos, event_type, payload)"
        " VALUES (gen_random_uuid(), nextval('outbox_pos'), :type, '{}')",
        type=event_type,
    )


# AC10: 0015 refuses the new action and event type. After the upgrade they are accepted. The
# downgrade keeps the rows (NOT VALID checks), drops the index and the project check, and the
# upgrade runs again with the same privileges
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    user_id, project_id = _project(engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.edited")
    with pytest.raises(IntegrityError, match="ck_outbox_event_type"):
        _event(engine, "project.changed")
    command.upgrade(config, "0016")
    _entry(engine, user_id, project_id, "project.edited")
    _entry(engine, user_id, project_id, "project.lifecycle_changed")
    _event(engine, "project.changed")
    command.downgrade(config, "0015")
    assert scalar(engine, "SELECT count(*) FROM activity") == 2
    assert scalar(engine, "SELECT count(*) FROM outbox") == 1
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    assert scalar(engine, VALIDATED, name="ck_outbox_event_type") is False
    assert scalar(engine, PROJECT_INDEX) is None
    assert scalar(engine, CHECK, name="ck_activity_project") is None
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.edited")
    command.upgrade(config, "0016")
    assert _granted(engine, "activity") == {"SELECT", "INSERT"}
    assert _granted(engine, "outbox") == {"SELECT", "INSERT", "DELETE"}


# AC10 adversarial: a project history entry without a project is refused, for each new action
@pytest.mark.parametrize("action", ["project.edited", "project.lifecycle_changed"])
def test_adversarial_project_entry_needs_project(owner_engine: Engine, action: str) -> None:
    user_id = uuid.uuid4()
    execute(
        owner_engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " VALUES (:id, 'i', :subject, 'N', 'service_administrator')",
        id=user_id,
        subject=f"s-{user_id}",
    )
    try:
        with pytest.raises(IntegrityError, match="ck_activity_project"):
            _entry(owner_engine, user_id, None, action)
    finally:
        execute(owner_engine, 'DELETE FROM "user" WHERE id = :id', id=user_id)
