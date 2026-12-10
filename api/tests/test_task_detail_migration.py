"""Alembic revision 0006: task assignees, notification records and the new activity actions --
packet 019 AC1.

OI-12: the runtime role gets exactly the privileges of `RUNTIME_GRANTS`. The downgrade keeps the
activity rows of the new actions (the old check comes back NOT VALID).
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
from test_access_migration import _granted, _team, _user
from test_task_migration import _task

NEW_ACTIONS = ("task.edited", "task.team_changed", "task.assignee_added", "task.assignee_removed")


def _event(engine: Engine, actor: uuid.UUID, task: uuid.UUID, action: str) -> uuid.UUID:
    event_id = uuid.uuid7()
    execute(
        engine,
        "INSERT INTO activity (id, actor_id, action, audience, task_id)"
        " VALUES (:id, :a, :action, 'task_readers', :t)",
        id=event_id,
        a=actor,
        action=action,
        t=task,
    )
    return event_id


def _operational_task(engine: Engine) -> tuple[uuid.UUID, uuid.UUID]:
    creator = _user(engine)
    return creator, _task(engine, creator, _team(engine, creator), None)


# AC1 (OI-12): the runtime role adds and removes assignees and writes notification records.
# Packet 031 (revision 0008) adds DELETE and UPDATE (read_at) on `notification`, so the head
# state of that table is in test_inbox_migration.py.
def test_runtime_role_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "task_assignment") == {"SELECT", "INSERT", "DELETE"}
    assert {"SELECT", "INSERT"} <= _granted(owner_engine, "notification")


# AC1 adversarial: the runtime role cannot change notification records or rewrite assignments.
# Packet 031: `read_at` and DELETE are allowed at head, so the notification case names another
# column.
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE notification SET recipient_id = recipient_id",
        "UPDATE task_assignment SET created_at = now()",
        "TRUNCATE task_assignment",
    ],
    ids=["update-notification", "update-assignment", "truncate"],
)
def test_adversarial_runtime_role_limits(identity_urls: tuple[str, str], statement: str) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC1 (TK-03, ARCHITECTURE.md 5.1): one row for each (task, user) pair
def test_unique_assignment(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    insert = "INSERT INTO task_assignment (task_id, user_id, created_by) VALUES (:t, :u, :u)"
    execute(clean_identity, insert, t=task, u=creator)
    with pytest.raises(IntegrityError, match="task_assignment_pkey"):
        execute(clean_identity, insert, t=task, u=creator)


# AC1 (NT-02): one notification for each (recipient, event) pair
def test_unique_recipient_event(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    event = _event(clean_identity, creator, task, "task.assignee_added")
    insert = (
        "INSERT INTO notification (id, recipient_id, task_id, activity_id) VALUES (:id, :r, :t, :e)"
    )
    execute(clean_identity, insert, id=uuid.uuid7(), r=creator, t=task, e=event)
    with pytest.raises(IntegrityError, match="uq_notification_recipient_event"):
        execute(clean_identity, insert, id=uuid.uuid7(), r=creator, t=task, e=event)
    assert scalar(clean_identity, "SELECT read_at IS NULL FROM notification") is True


# AC1 (ACT-01): the check allows the new actions and still refuses an unknown one
def test_activity_actions(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    for action in NEW_ACTIONS:
        _event(clean_identity, creator, task, action)
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _event(clean_identity, creator, task, "task.renamed")


# AC1: downgrade to 0005 drops both tables, keeps the activity rows of the new actions, and
# refuses new rows of those actions. Upgrade restores everything.
def test_downgrade_keeps_history(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_task_detail_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_task_detail_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    tables = "SELECT count(*) FROM pg_tables WHERE tablename IN ('task_assignment', 'notification')"
    try:
        creator, task = _operational_task(engine)
        _event(engine, creator, task, "task.edited")
        command.downgrade(config, "0005")
        assert scalar(engine, tables) == 0
        assert scalar(engine, "SELECT count(*) FROM activity") == 1
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _event(engine, creator, task, "task.edited")
        command.upgrade(config, "head")
        assert scalar(engine, tables) == 2
        assert _granted(engine, "task_assignment") == {"SELECT", "INSERT", "DELETE"}
        _event(engine, creator, task, "task.assignee_added")
    finally:
        engine.dispose()
