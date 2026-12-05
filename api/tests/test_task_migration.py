"""Alembic revision 0004: the PR-02 project columns, the task table and the grants -- packet 012
AC1.

ARCHITECTURE.md 5.1, 5.3 and 5.4, CON-01, DEC-26, OI-12.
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
from test_access_migration import _granted, _project, _team, _user

SEQUENCES = ("project_display_number_seq", "task_display_number_seq")


def _sequence_usage(engine: Engine, sequence: str) -> bool:
    return bool(
        scalar(
            engine,
            "SELECT has_sequence_privilege(:role, :sequence, 'USAGE')",
            role=RUNTIME_ROLE,
            sequence=sequence,
        )
    )


def _task(
    engine: Engine, creator: uuid.UUID, team: uuid.UUID, project: uuid.UUID | None, **values: str
) -> uuid.UUID:
    task_id = uuid.uuid7()
    row = {"title": "T", "state": "todo", "prank": "a0" if project else None, "rank": "a0"}
    row.update(values)
    execute(
        engine,
        "INSERT INTO task (id, title, team_id, project_id, workflow_state, project_board_rank,"
        " team_board_rank, created_by, updated_by)"
        " VALUES (:id, :title, :team, :project, :state, :prank, :rank, :c, :c)",
        id=task_id,
        team=team,
        project=project,
        c=creator,
        **row,
    )
    return task_id


# AC1 (OI-12): the runtime role reads, creates and updates tasks, creates projects and draws
# display numbers. It never deletes.
def test_runtime_role_task_privileges(owner_engine: Engine) -> None:
    assert _granted(owner_engine, "task") == {"SELECT", "INSERT", "UPDATE"}
    assert _granted(owner_engine, "project") == {"SELECT", "INSERT", "UPDATE"}
    assert all(_sequence_usage(owner_engine, sequence) for sequence in SEQUENCES)
    # Packet 012 AC20: activity is append-only.
    assert _granted(owner_engine, "activity") == {"SELECT", "INSERT"}


# AC1 adversarial: the runtime role cannot delete or truncate tasks or projects
@pytest.mark.parametrize(
    "statement", ["DELETE FROM task", "TRUNCATE task", "DELETE FROM project", "TRUNCATE project"]
)
def test_adversarial_runtime_role_cannot_delete(
    identity_urls: tuple[str, str], statement: str
) -> None:
    engine = create_engine(identity_urls[1])
    try:
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()


# AC1 (CON-01, DEC-04, DEC-26): task defaults and display numbers from the task sequence
def test_task_defaults_and_display_numbers(clean_identity: Engine) -> None:
    owner = _user(clean_identity)
    team = _team(clean_identity, owner)
    project = _project(clean_identity, owner)
    first = _task(clean_identity, owner, team, project)
    second = _task(clean_identity, owner, team, None)
    row = scalar(
        clean_identity,
        "SELECT json_build_object('s', workflow_state, 'a', archived, 'd', detail_revision,"
        " 'w', workflow_revision, 'c', scope_revision, 'e', state_entered_at IS NOT NULL)"
        " FROM task WHERE id = :id",
        id=first,
    )
    assert row == {"s": "todo", "a": False, "d": 1, "w": 1, "c": 1, "e": True}
    numbers = [
        scalar(clean_identity, "SELECT display_number FROM task WHERE id = :id", id=task)
        for task in (first, second)
    ]
    assert numbers[1] > numbers[0]
    with pytest.raises(IntegrityError, match="task_display_number_key"):
        execute(clean_identity, "UPDATE task SET display_number = :n WHERE id = :id",
                n=numbers[0], id=second)  # fmt: skip
    # PR-02: existing and new projects get the default priority Medium.
    assert scalar(clean_identity, "SELECT priority FROM project WHERE id = :id", id=project) == (
        "medium"
    )


# AC1: the task checks
@pytest.mark.parametrize(
    ("values", "operational", "constraint"),
    [
        ({"title": "   "}, False, "ck_task_title"),
        ({"title": "x" * 251}, False, "ck_task_title"),
        ({"state": "archived"}, False, "ck_task_workflow_state"),
        ({"prank": ""}, True, "ck_task_project_rank"),  # operational task with a project rank
    ],
)
def test_task_checks(
    clean_identity: Engine, values: dict[str, str], operational: bool, constraint: str
) -> None:
    owner = _user(clean_identity)
    team = _team(clean_identity, owner)
    project = None if operational else _project(clean_identity, owner)
    with pytest.raises(IntegrityError, match=constraint):
        _task(clean_identity, owner, team, project, **values)


def test_project_task_needs_project_rank(clean_identity: Engine) -> None:
    owner = _user(clean_identity)
    team, project = _team(clean_identity, owner), _project(clean_identity, owner)
    with pytest.raises(IntegrityError, match="ck_task_project_rank"):
        execute(
            clean_identity,
            "INSERT INTO task (id, title, team_id, project_id, team_board_rank, created_by,"
            " updated_by) VALUES (:id, 'T', :t, :p, 'a0', :o, :o)",
            id=uuid.uuid7(),
            t=team,
            p=project,
            o=owner,
        )


# AC1 (TK-02): a task needs a team that exists
def test_task_needs_team(clean_identity: Engine) -> None:
    owner = _user(clean_identity)
    with pytest.raises(IntegrityError):
        _task(clean_identity, owner, uuid.uuid7(), None)
    with pytest.raises(IntegrityError, match="team_id"):
        execute(
            clean_identity,
            "INSERT INTO task (id, title, team_board_rank, created_by, updated_by)"
            " VALUES (:id, 'T', 'a0', :o, :o)",
            id=uuid.uuid7(),
            o=owner,
        )


# AC1 (PR-02, DEC-04): the project checks on dates, priority and description
@pytest.mark.parametrize(
    ("assignment", "constraint"),
    [
        ("start_date = '2027-02-01', target_date = '2027-01-01'", "ck_project_dates"),
        ("priority = 'urgent'", "ck_project_priority"),
        ("description = repeat('x', 20001)", "ck_project_description"),
    ],
)
def test_project_checks(clean_identity: Engine, assignment: str, constraint: str) -> None:
    project = _project(clean_identity, _user(clean_identity))
    with pytest.raises(IntegrityError, match=constraint):
        execute(clean_identity, f"UPDATE project SET {assignment} WHERE id = :id", id=project)


# AC1 (ARCHITECTURE.md 5.3): both rank columns compare byte by byte
def test_rank_collation(owner_engine: Engine) -> None:
    collations = scalar(
        owner_engine,
        "SELECT json_object_agg(column_name, collation_name) FROM information_schema.columns"
        " WHERE table_name = 'task' AND column_name LIKE '%rank'",
    )
    assert collations == {"project_board_rank": "C", "team_board_rank": "C"}


# AC1: downgrade to 0003 removes the task table, its sequence, the project columns and the
# grants of 0004. Upgrade restores them.
def test_downgrade_removes_demo_slice(
    owner_url: str, runtime_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = create_engine(owner_url, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql("CREATE DATABASE pm_task_downgrade")
    finally:
        admin.dispose()
    url = with_database(owner_url, "pm_task_downgrade")
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    monkeypatch.setenv("PM_RUNTIME_DATABASE_ROLE", RUNTIME_ROLE)
    config = Config(str(ALEMBIC_INI))
    command.upgrade(config, "head")
    engine = create_engine(url)
    columns = (
        "SELECT count(*) FROM information_schema.columns WHERE table_name = 'project'"
        " AND column_name IN ('description', 'start_date', 'target_date', 'priority')"
    )
    tables = (
        "SELECT count(*) FROM pg_class"
        " WHERE relname IN ('task', 'task_display_number_seq', 'activity')"
    )
    try:
        assert (scalar(engine, columns), scalar(engine, tables)) == (4, 3)
        command.downgrade(config, "0003")
        assert (scalar(engine, columns), scalar(engine, tables)) == (0, 0)
        assert _granted(engine, "project") == {"SELECT", "UPDATE"}
        assert not _sequence_usage(engine, "project_display_number_seq")
        assert scalar(engine, "SELECT version_num FROM alembic_version") == "0003"
        command.upgrade(config, "head")
        assert _granted(engine, "task") == {"SELECT", "INSERT", "UPDATE"}
        assert _granted(engine, "activity") == {"SELECT", "INSERT"}
        assert all(_sequence_usage(engine, sequence) for sequence in SEQUENCES)
    finally:
        engine.dispose()
