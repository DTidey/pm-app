"""Alembic revision 0011: task comments -- packet 077 AC1.

Spec 065 section i (P): table `task_comment` with `ck_task_comment_body` and
`ix_task_comment_task`, the column `task.discussion_revision` (bigint, not null, default 1) and
the activity action `task.comment_added`. The runtime role gets exactly SELECT, INSERT and UPDATE
on `task_comment`, never DELETE (ARCHITECTURE.md 5.4: comments are hidden, not deleted). The
downgrade restores the old action check as NOT VALID, so it deletes no activity history.
"""

from __future__ import annotations

import uuid

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError

from conftest import ALEMBIC_INI, RUNTIME_ROLE, with_database
from identity_support import execute, scalar
from test_access_migration import _granted
from test_identity_migration import PRIVILEGES
from test_task_detail_migration import _event, _operational_task

COLUMN = (
    "SELECT data_type, is_nullable, column_default FROM information_schema.columns"
    " WHERE table_name = 'task' AND column_name = 'discussion_revision'"
)
INSERT = (
    "INSERT INTO task_comment (id, task_id, body, created_by, updated_by)"
    " VALUES (:id, :task, :body, :user, :user)"
)


def _shape(engine: Engine) -> tuple[str, str, str] | None:
    with engine.connect() as connection:
        row = connection.exec_driver_sql(COLUMN).one_or_none()
    return None if row is None else (row[0], row[1], row[2])


def _comment(engine: Engine, user: uuid.UUID, task: uuid.UUID, body: str = "Hello") -> uuid.UUID:
    comment_id = uuid.uuid7()
    execute(engine, INSERT, id=comment_id, task=task, body=body, user=user)
    return comment_id


# AC1: the column is a bigint, not null, with the default 1, and an existing task gets 1
def test_discussion_revision_shape(clean_identity: Engine) -> None:
    assert _shape(clean_identity) == ("bigint", "NO", "1")
    _, task = _operational_task(clean_identity)
    sql = "SELECT discussion_revision FROM task WHERE id = :id"
    assert scalar(clean_identity, sql, id=task) == 1


# AC1: a new comment starts at revision 1, visible and unedited
def test_comment_defaults(clean_identity: Engine) -> None:
    user, task = _operational_task(clean_identity)
    comment_id = _comment(clean_identity, user, task)
    row = scalar(
        clean_identity,
        "SELECT json_build_object('r', revision, 'h', hidden, 'e', edited_at, 'a', hidden_at)"
        " FROM task_comment WHERE id = :id",
        id=comment_id,
    )
    assert row == {"r": 1, "h": False, "e": None, "a": None}


# AC1 (DEC-52.13, AT-37 regression): the check refuses a blank body and a body over 10,000
# characters. A body of exactly 10,000 characters is stored without truncation.
# Round 2: tabs, line breaks, form feeds and vertical tabs are blank too, as in the API.
@pytest.mark.parametrize(
    "body",
    ["", "   ", "\t\t", "\n\r\n", "\v\v", "\f", " \t\n\r\f\v ", "x" * 10001],
    ids=[
        "empty",
        "spaces",
        "tabs",
        "line-breaks",
        "vertical-tabs",
        "form-feed",
        "mixed-whitespace",
        "too-long",
    ],
)
def test_body_check(clean_identity: Engine, body: str) -> None:
    user, task = _operational_task(clean_identity)
    with pytest.raises(IntegrityError, match="ck_task_comment_body"):
        _comment(clean_identity, user, task, body)


# Round 3: the letter v is text. The check of round 2 trimmed it as if it were a vertical tab
@pytest.mark.parametrize(
    "body", ["v", "vvv", " v ", "\vv\v"], ids=["v", "vvv", "spaced", "in-tabs"]
)
def test_body_of_letter_v(clean_identity: Engine, body: str) -> None:
    user, task = _operational_task(clean_identity)
    comment_id = _comment(clean_identity, user, task, body)
    assert (
        scalar(clean_identity, "SELECT body FROM task_comment WHERE id = :id", id=comment_id)
        == body
    )


# Round 2: text with whitespace around it is not blank
def test_body_with_whitespace_around_text(clean_identity: Engine) -> None:
    user, task = _operational_task(clean_identity)
    comment_id = _comment(clean_identity, user, task, "\t text \n")
    assert scalar(
        clean_identity, "SELECT body FROM task_comment WHERE id = :id", id=comment_id
    ) == ("\t text \n")


def test_body_at_limit(clean_identity: Engine) -> None:
    user, task = _operational_task(clean_identity)
    comment_id = _comment(clean_identity, user, task, "x" * 10000)
    sql = "SELECT char_length(body) FROM task_comment WHERE id = :id"
    assert scalar(clean_identity, sql, id=comment_id) == 10000


# AC1: the index serves the oldest-first page of one task
def test_index(clean_identity: Engine) -> None:
    sql = "SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_task_comment_task'"
    assert scalar(clean_identity, sql).endswith("(task_id, created_at, id)")


# AC1 (spec 065 section i): the exact runtime privileges. SELECT, INSERT and UPDATE on
# `task_comment`, no DELETE. The grants on `task` and `activity` do not change.
def test_runtime_role_privileges(clean_identity: Engine) -> None:
    assert "DELETE" in PRIVILEGES
    assert _granted(clean_identity, "task_comment") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(clean_identity, "task") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(clean_identity, "activity") == {"SELECT", "INSERT"}


# AC1 adversarial: the runtime role cannot delete a comment or change the table
def test_runtime_role_cannot_delete(clean_identity: Engine, identity_urls: tuple[str, str]) -> None:
    user, task = _operational_task(clean_identity)
    comment_id = _comment(clean_identity, user, task)
    runtime = create_engine(identity_urls[1])
    try:
        execute(runtime, "UPDATE task_comment SET hidden = true WHERE id = :id", id=comment_id)
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(runtime, "DELETE FROM task_comment WHERE id = :id", id=comment_id)
        with pytest.raises(DBAPIError, match="must be owner"):
            execute(runtime, "ALTER TABLE task_comment DROP COLUMN body")
    finally:
        runtime.dispose()
    assert scalar(clean_identity, "SELECT count(*) FROM task_comment") == 1


# AC1: the check allows the new action and still refuses an unknown one
def test_comment_action(clean_identity: Engine) -> None:
    creator, task = _operational_task(clean_identity)
    _event(clean_identity, creator, task, "task.comment_added")
    with pytest.raises(IntegrityError, match="ck_activity_action"):
        _event(clean_identity, creator, task, "task.comment_deleted")


# AC1: Alembic has one head, and 0011 is on 0010. Packet 084: the head is 0012
def test_single_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert len(script.get_heads()) == 1
    revision = script.get_revision("0011")
    assert revision is not None
    assert revision.down_revision == "0010"


# AC1: a downgrade to 0010 drops the comments and the column, keeps the activity rows of the new
# action (NOT VALID) and refuses new ones. An upgrade restores the table and the grants.
def test_upgrade_and_downgrade(owner_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_comment_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_comment_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "0010")
    engine = create_engine(url)
    try:
        creator, task = _operational_task(engine)
        command.upgrade(config, "head")
        assert scalar(engine, "SELECT discussion_revision FROM task WHERE id = :id", id=task) == 1
        _comment(engine, creator, task)
        _event(engine, creator, task, "task.comment_added")
        command.downgrade(config, "0010")
        assert _shape(engine) is None
        assert scalar(engine, "SELECT to_regclass('task_comment') IS NULL") is True
        assert scalar(engine, "SELECT count(*) FROM activity") == 1
        with pytest.raises(IntegrityError, match="ck_activity_action"):
            _event(engine, creator, task, "task.comment_added")
        command.upgrade(config, "head")
        assert _shape(engine) == ("bigint", "NO", "1")
        assert _granted(engine, "task_comment") == {"SELECT", "INSERT", "UPDATE"}
        _event(engine, creator, task, "task.comment_added")
        assert scalar(engine, "SELECT count(*) FROM activity") == 2
    finally:
        engine.dispose()
