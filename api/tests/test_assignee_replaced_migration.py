"""Alembic revision 0013: the activity action `task.assignee_replaced` -- packet 087 AC9.

Spec 065 section i, the `0012` row (I3-09). The revision number follows the merge order (the
`0005` rule): main ends at 0012 (packet 084), so this migration is 0013. It adds the action to
`ck_activity_action` and nothing else. No grant: revision 0004 grants SELECT and INSERT on
`activity` to the runtime role.
"""

from __future__ import annotations

import importlib.util

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import scalar
from pm.modules.activity.enums import ActivityAction
from test_access_migration import _granted
from test_task_detail_migration import _event, _operational_task


# AC9: the check allows the new action and still refuses an unknown one
def test_activity_action(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    _event(clean_identity, creator, task, "task.assignee_replaced")
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _event(clean_identity, creator, task, "task.assignee_swapped")


# AC9 (spec 065 section i, "no grant"): the runtime role keeps exactly SELECT and INSERT on
# `activity`
def test_runtime_role_privileges(clean_identity: Engine) -> None:
    assert _granted(clean_identity, "activity") == {"SELECT", "INSERT"}


# AC9: Alembic has one head, and 0013 is on 0012. Packet 104 adds 0014 on 0013.
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0013")
    assert revision is not None
    assert revision.down_revision == "0012"


# AC9: a downgrade to 0012 keeps the rows of the new action (NOT VALID) and refuses new ones. An
# upgrade allows the action again
def test_upgrade_and_downgrade(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_replaced_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_replaced_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0012")
    engine = create_engine(url)
    try:
        creator, task = _operational_task(engine)
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _event(engine, creator, task, "task.assignee_replaced")
        command.upgrade(config, "head")
        _event(engine, creator, task, "task.assignee_replaced")
        command.downgrade(config, "0012")
        assert scalar(engine, "SELECT count(*) FROM activity") == 1
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _event(engine, creator, task, "task.assignee_replaced")
        _event(engine, creator, task, "task.custom_values_changed")  # 0012 actions stay
        command.upgrade(config, "head")
        _event(engine, creator, task, "task.assignee_replaced")
        assert scalar(engine, "SELECT count(*) FROM activity") == 3
        assert _granted(engine, "activity") == {"SELECT", "INSERT"}
    finally:
        engine.dispose()


# AC9 (round 2, after the rebase on packet 086): the actions of migration 0013 are exactly the
# `ActivityAction` values, from which the model derives `ck_activity_action`. Packet 150: the
# `project.*` actions come with revision 0016, so this compares the `task.*` actions. Packet 157:
# revision 0019 adds `task.archived` and `task.restored`
def test_actions_match_the_enum() -> None:
    path = ALEMBIC_INI.parent / "src/pm/db/migrations/versions/0013_assignee_replaced.py"
    spec = importlib.util.spec_from_file_location("migration_0013", path)
    assert spec is not None and spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    newer = {"task.archived", "task.restored"}
    task_actions = [a.value for a in ActivityAction if a.startswith("task.") and a not in newer]
    assert sorted(migration.NEW_ACTIONS) == sorted(task_actions)
    assert len(set(migration.NEW_ACTIONS)) == len(migration.NEW_ACTIONS)
    assert set(migration.NEW_ACTIONS) - set(migration.OLD_ACTIONS) == {"task.assignee_replaced"}
