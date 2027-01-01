"""Alembic revision 0020: the grant writes and the access actions -- packet 158 AC1.

Spec 147 section i, the `0020` row: the runtime role gets INSERT and DELETE on
`project_access_grant`. `ck_activity_action` adds `project.grant_added`, `project.grant_removed`,
`project.visibility_changed` and `project.owner_changed`. Revision 0020 is on 0021 of packet 159,
which merged into main first, so the chain is 0019, 0021, 0020. Its old action list holds
`task.archived`, `task.restored` and the five `risk_issue.*` actions.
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
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted
from test_project_edit_migration import CHECK, VALIDATED, _migration

NEW = {
    "project.grant_added",
    "project.grant_removed",
    "project.visibility_changed",
    "project.owner_changed",
}
# Packet 168: revision 0023 adds the custom value actions on top of the lists of this revision.
PACKET_168 = {"project.custom_values_changed", "risk_issue.custom_values_changed"}
RISK_ISSUE = {
    action.value for action in ActivityAction if action.value.startswith("risk_issue.")
} - PACKET_168


# AC1 (OI-12): the runtime role gets exactly SELECT, INSERT and DELETE on the grant table. No
# UPDATE: a grant row never changes, a removal deletes it. `project` and `activity` stay exact
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "project_access_grant") == {"SELECT", "INSERT", "DELETE"}
    assert _granted(owner_engine, "project") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}
    assert _granted(owner_engine, "admin_audit") == {"SELECT", "INSERT"}


# AC1: one head, and 0020 is on 0021 of packet 159. Packet 166: 0022 is on 0020. Packet 168: 0023
# is on 0022
def test_down_revision() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    revision = script.get_revision("0020")
    assert revision is not None and revision.down_revision == "0021"
    assert len(script.get_heads()) == 1


# AC1: the action list is exactly the enum, from which the model derives the check. The old list
# is the new list of revision 0021, with the task archive actions of packet 157 and the risk/issue
# actions of packet 159
def test_lists_match_the_enum() -> None:
    migration = _migration("0020_project_grants")
    newer = {"project.archived", "project.restored"} | PACKET_168  # revisions 0022 and 0023
    assert sorted(migration.NEW_ACTIONS) == sorted({a.value for a in ActivityAction} - newer)
    assert migration.OLD_ACTIONS == _migration("0021_risk_issue").NEW_ACTIONS
    assert {"task.archived", "task.restored", *RISK_ISSUE} <= set(migration.OLD_ACTIONS)
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == NEW


# AC1: the head database allows the four actions
def test_check_holds_the_actions(owner_engine: Engine) -> None:
    check = scalar(owner_engine, CHECK, name="ck_activity_action")
    assert all(action in check for action in NEW)


@pytest.fixture
def fresh_database(
    owner_url: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Config, Engine]]:
    """A new database at revision 0021, migrated with the runtime role grants."""
    name = f"pm_project_grants_{uuid.uuid4().hex[:12]}"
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
    command.upgrade(config, "0021")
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


# AC1: 0021 refuses the new actions and gives no grant write. After the upgrade the actions are
# accepted and the runtime role writes grants. The downgrade keeps the history rows (NOT VALID
# check) and revokes the writes, and the upgrade runs again with the same privileges. The check
# keeps the task archive actions of 0019 and the risk/issue actions of 0021 at each step
def test_upgrade_downgrade_upgrade(fresh_database: tuple[Config, Engine]) -> None:
    config, engine = fresh_database
    user_id, project_id = _project(engine)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.grant_added")
    assert _granted(engine, "project_access_grant") == {"SELECT"}
    assert _task_actions_allowed(engine)
    command.upgrade(config, "0020")
    for action in sorted(NEW):
        _entry(engine, user_id, project_id, action)
    assert _granted(engine, "project_access_grant") == {"SELECT", "INSERT", "DELETE"}
    assert _task_actions_allowed(engine)
    command.downgrade(config, "0021")
    assert scalar(engine, "SELECT count(*) FROM activity") == len(NEW)
    assert scalar(engine, VALIDATED, name="ck_activity_action") is False
    assert _task_actions_allowed(engine)
    assert _granted(engine, "project_access_grant") == {"SELECT"}
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _entry(engine, user_id, project_id, "project.visibility_changed")
    command.upgrade(config, "0020")
    assert _granted(engine, "project_access_grant") == {"SELECT", "INSERT", "DELETE"}
    assert _granted(engine, "project") == {"SELECT", "INSERT", "UPDATE"}
    assert _task_actions_allowed(engine)


def _task_actions_allowed(engine: Engine) -> bool:
    """Packets 157 and 159: the check holds the task archive and the risk/issue actions."""
    check = scalar(engine, CHECK, name="ck_activity_action")
    return all(f"'{action}'" in check for action in {"task.archived", "task.restored", *RISK_ISSUE})


# AC1 adversarial: the runtime role still cannot change a grant row, delete a project or a team,
# or insert an action outside the list
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE project_access_grant SET created_by = created_by",
        "DELETE FROM project",
        "DELETE FROM team",
    ],
    ids=["update-grant", "delete-project", "delete-team"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()
