"""Alembic revision 0022: the project archive actions and event -- packet 166 AC10.

Spec 147 section i, the `0022` row: `ck_activity_action` adds `project.archived` and
`project.restored`. `ck_outbox_event_type` adds `project.archive_changed`. Revision 0022 is on 0020
of packet 158, the head of main (the chain is 0019, 0021, 0020). The downgrade restores the older
checks as NOT VALID, so it deletes no history (the pattern of revisions 0006, 0013, 0015 and 0016).
No grant changes.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from pm.live.enums import EventType
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted
from test_project_edit_migration import CHECK, VALIDATED, _migration

NEW = {"project.archived", "project.restored"}
NEW_EVENT = "project.archive_changed"


# AC10: one head, and 0022 is on 0020, the head of main before this packet. Packet 168: 0023
# follows
def test_down_revision() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    revision = script.get_revision("0022")
    assert revision is not None and revision.down_revision == "0020"
    assert len(script.get_heads()) == 1


# AC10: the lists are exactly the enums, from which the models derive the checks. The old action
# list is the new list of 0020, so every action on main stays. The old event type list is the new
# list of 0016, the last revision that changed `ck_outbox_event_type`
def test_lists_match_the_enums() -> None:
    migration = _migration("0022_project_archive")
    later = set(_migration("0023_record_custom_values").NEW_ACTIONS) - set(migration.NEW_ACTIONS)
    everything = {action.value for action in ActivityAction}
    assert sorted(migration.NEW_ACTIONS) == sorted(everything - later)
    assert migration.OLD_ACTIONS == _migration("0020_project_grants").NEW_ACTIONS
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == NEW
    assert sorted(migration.NEW_EVENT_TYPES) == sorted(event.value for event in EventType)
    assert migration.OLD_EVENT_TYPES == _migration("0016_project_edit").NEW_EVENT_TYPES
    assert set(migration.NEW_EVENT_TYPES) - set(migration.OLD_EVENT_TYPES) == {NEW_EVENT}


# AC10: the head database allows the actions and the event type. The runtime privileges of the
# changed tables stay exact
def test_head_checks_and_privileges(owner_engine: Engine) -> None:
    actions = scalar(owner_engine, CHECK, name="ck_activity_action")
    assert all(f"'{action}'" in actions for action in NEW)
    events = scalar(owner_engine, CHECK, name="ck_outbox_event_type")
    assert f"'{NEW_EVENT}'" in events
    assert _granted(owner_engine, "project") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0020, migrated with the runtime role grants."""
    name = f"pm_project_archive_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0020")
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


def _entry(engine: Engine, user_id: uuid.UUID, project_id: uuid.UUID, action: str) -> None:
    execute(
        engine,
        "INSERT INTO activity (id, actor_id, action, audience, project_id, details)"
        " VALUES (gen_random_uuid(), :user, :action, 'project_owner_and_administrators',"
        " :project, '{}')",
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


def _earlier_allowed(engine: Engine) -> bool:
    """The checks keep every action and event type on main: the grant actions of 0020, the task
    archive actions of 0019 and `project.changed` of 0016."""
    actions = scalar(engine, CHECK, name="ck_activity_action")
    events = scalar(engine, CHECK, name="ck_outbox_event_type")
    kept = ("project.grant_added", "project.owner_changed", "task.archived", "risk_issue.created")
    return all(f"'{action}'" in actions for action in kept) and "'project.changed'" in events


# AC10: 0020 refuses the new actions and the new event type. After the upgrade both are accepted.
# The downgrade keeps the rows (NOT VALID checks) and refuses new ones. The upgrade runs again.
# The earlier actions and event types stay allowed at each step
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    user_id, project_id = _project(engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.archived")
    with pytest.raises(IntegrityError, match="ck_outbox_event_type"):
        _event(engine, NEW_EVENT)
    assert _earlier_allowed(engine)
    command.upgrade(config, "0022")
    for action in sorted(NEW):
        _entry(engine, user_id, project_id, action)
    _event(engine, NEW_EVENT)
    assert _earlier_allowed(engine)
    command.downgrade(config, "0020")
    assert scalar(engine, "SELECT count(*) FROM activity") == len(NEW)
    assert scalar(engine, "SELECT count(*) FROM outbox") == 1
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    assert scalar(engine, VALIDATED, name="ck_outbox_event_type") is False
    assert _earlier_allowed(engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.restored")
    with pytest.raises(IntegrityError, match="ck_outbox_event_type"):
        _event(engine, NEW_EVENT)
    command.upgrade(config, "0022")
    assert _earlier_allowed(engine)
    assert _granted(engine, "project") == {"SELECT", "INSERT", "UPDATE"}


# AC10 adversarial: the runtime role still cannot delete a project or a history entry, and cannot
# insert an action outside the list
@pytest.mark.parametrize(
    "statement",
    ["DELETE FROM project", "DELETE FROM activity", "UPDATE activity SET action = action"],
    ids=["delete-project", "delete-activity", "update-activity"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC10 adversarial: an action outside the list is refused at the head
def test_adversarial_unknown_action(owner_engine: Engine) -> None:
    user_id, project_id = _project(owner_engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(owner_engine, user_id, project_id, "project.deleted")
