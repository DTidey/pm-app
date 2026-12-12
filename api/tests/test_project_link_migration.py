"""Alembic revision 0009: the activity action of the project-link change -- packet 043 AC9.

ACT-01 (C): the move writes `task.project_changed`. The check `ck_activity_action` allows it and
still refuses an unknown action. A downgrade keeps the rows of the new action (NOT VALID), as
revision 0006 does. The revision grants nothing: the runtime role already writes `activity` and
`task` (revision 0004).
"""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import scalar
from test_access_migration import _granted
from test_task_detail_migration import _event, _operational_task


# AC9: the check allows the new action and still refuses an unknown one
def test_project_link_action(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    _event(clean_identity, creator, task, "task.project_changed")
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _event(clean_identity, creator, task, "task.project_moved")


# AC9: the runtime grants of the tables that the move writes do not change
def test_runtime_role_privileges_unchanged(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}
    assert {"SELECT", "INSERT", "UPDATE"} <= _granted(owner_engine, "task")


# AC9: downgrade to 0008 keeps the rows of the new action and refuses new ones. Upgrade allows
# them again.
def test_downgrade_keeps_history(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_project_link_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_project_link_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    try:
        creator, task = _operational_task(engine)
        _event(engine, creator, task, "task.project_changed")
        command.downgrade(config, "0008")
        assert scalar(engine, "SELECT count(*) FROM activity") == 1
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _event(engine, creator, task, "task.project_changed")
        _event(engine, creator, task, "task.team_changed")
        command.upgrade(config, "head")
        _event(engine, creator, task, "task.project_changed")
        assert scalar(engine, "SELECT count(*) FROM activity") == 3
    finally:
        engine.dispose()
