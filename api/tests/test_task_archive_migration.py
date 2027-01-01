"""Alembic revision 0019: the task archive and restore actions -- packet 157 AC1.

Spec 147 section i, the `0021` row (I4-12a): `ck_activity_action` adds `task.archived` and
`task.restored`. The revision number follows the merge order, so it is `0019` on `0018` (packet
155). No grant: the runtime privileges on `task` and `activity` stay exact.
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
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted
from test_project_edit_migration import CHECK, VALIDATED, _migration

NEW = {"task.archived", "task.restored"}


# AC1: no grant. The runtime role keeps exactly its privileges on `task` and `activity`
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "task") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}


# AC1: one head, and 0019 is on 0018 (packet 155, merged first). Packet 159: 0021 is on 0019
def test_revision_on_0018() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    # Packet 158: 0020 is on 0021. Packet 166: 0022 is on 0020, so 0022 is the head now
    assert len(script.get_heads()) == 1  # packet 168: 0023 is the head now
    revision = script.get_revision("0019")
    assert revision is not None and revision.down_revision == "0018"


# AC1: the action list is exactly the enum, from which the model derives the check. The old list
# is the list of revision 0017: revision 0018 does not change the check. Packet 159: revision 0021
# adds the `risk_issue.*` actions. Packet 158: revision 0020 adds four project actions on 0021
def test_lists_match_the_enum() -> None:
    migration = _migration("0019_task_archive")
    assert migration.NEW_ACTIONS == _migration("0021_risk_issue").OLD_ACTIONS
    later = {action.value for action in ActivityAction if action.value.startswith("risk_issue.")}
    later |= {
        "project.grant_added",
        "project.grant_removed",
        "project.visibility_changed",
        "project.owner_changed",
        "project.archived",  # packet 166, revision 0022
        "project.restored",
        "project.custom_values_changed",  # packet 168, revision 0023
        "risk_issue.custom_values_changed",
    }
    assert sorted(migration.NEW_ACTIONS) == sorted({a.value for a in ActivityAction} - later)
    assert migration.OLD_ACTIONS == _migration("0017_project_rag").NEW_ACTIONS
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == NEW


# AC1: the head database accepts both actions
def test_check_at_head(owner_engine: Engine) -> None:
    check = scalar(owner_engine, CHECK, name="ck_activity_action")
    assert "task.archived" in check and "task.restored" in check
    assert scalar(owner_engine, VALIDATED, name="ck_activity_action") is True


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0018, migrated with the runtime role grants."""
    name = f"pm_task_archive_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0018")
    engine = create_engine(url)
    yield config, engine
    engine.dispose()


def _task(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    user_id, team_id, task_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    execute(
        engine,
        'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " VALUES (:id, 'i', :subject, 'N', 'service_administrator')",
        id=user_id,
        subject=f"s-{user_id}",
    )
    execute(
        engine,
        "INSERT INTO team (id, name, created_by, updated_by) VALUES (:id, 'T', :u, :u)",
        id=team_id,
        u=user_id,
    )
    execute(
        engine,
        "INSERT INTO task (id, title, team_id, team_board_rank, created_by, updated_by)"
        " VALUES (:id, 'A', :team, 'a0', :u, :u)",
        id=task_id,
        team=team_id,
        u=user_id,
    )
    return user_id, task_id


def _entry(engine: Engine, user_id: uuid.UUID, task_id: uuid.UUID | None, action: str) -> None:
    execute(
        engine,
        "INSERT INTO activity (id, actor_id, action, audience, task_id, details)"
        " VALUES (gen_random_uuid(), :user, :action, 'task_readers', :task, '{}')",
        user=user_id,
        action=action,
        task=task_id,
    )


# AC1: 0018 refuses both actions. After the upgrade both are accepted. The downgrade keeps the
# history rows (NOT VALID check) and refuses new ones. The upgrade runs again with the same
# privileges
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    user_id, task_id = _task(engine)
    for action in sorted(NEW):
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _entry(engine, user_id, task_id, action)
    command.upgrade(config, "0019")
    for action in sorted(NEW):
        _entry(engine, user_id, task_id, action)
    command.downgrade(config, "0018")
    assert scalar(engine, "SELECT count(*) FROM activity") == 2
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, task_id, "task.archived")
    command.upgrade(config, "0019")
    assert _granted(engine, "task") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(engine, "activity") == {"SELECT", "INSERT"}


# AC1 adversarial: a `task.archived` entry without a task fails `ck_activity_task`, and an action
# with a near name fails `ck_activity_action`
@pytest.mark.parametrize(
    ("action", "with_task", "constraint"),
    [
        ("task.archived", False, "ck_activity_task"),
        ("task.restored", False, "ck_activity_task"),
        ("task.archive", True, "ck_activity_action"),
        ("task.unarchived", True, "ck_activity_action"),
    ],
)
def test_adversarial_entries(
    owner_engine: Engine, action: str, with_task: bool, constraint: str
) -> None:
    user_id, task_id = _task(owner_engine)
    try:
        with pytest.raises(IntegrityError, match=constraint):
            _entry(owner_engine, user_id, task_id if with_task else None, action)
    finally:
        execute(owner_engine, "DELETE FROM task WHERE id = :t", t=task_id)
        execute(owner_engine, "DELETE FROM team WHERE created_by = :u", u=user_id)
        execute(owner_engine, 'DELETE FROM "user" WHERE id = :u', u=user_id)
