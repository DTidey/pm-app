"""`authorize()` for `task.create` and `task.move` -- packet 012 AC3. No Docker.

AC-06, AC-07, AC-08, AC-17 (C), LIF-01, LIF-02 and AC-19 (C parts), AC-02 and AC-04 (C parts).
"""

from __future__ import annotations

import uuid

import pytest

from pm.auth.models import Role
from pm.modules.projects.enums import LifecycleStatus
from pm.policy.actions import (
    Action,
    ProjectRecord,
    TaskCreateRecord,
    TaskRecord,
    TeamRecord,
    authorize,
)
from pm.policy.actor import Actor

TEAM = TeamRecord(id=uuid.uuid7(), retired=False)
RETIRED = TeamRecord(id=uuid.uuid7(), retired=True)
VIEWER, CONTRIBUTOR, ADMIN = Role.PORTFOLIO_VIEWER, Role.CONTRIBUTOR, Role.SERVICE_ADMINISTRATOR


def _actor(role: Role, *, enabled: bool = True, member: bool = False) -> Actor:
    teams = frozenset({TEAM.id}) if member else frozenset()
    return Actor(uuid.uuid7(), role, enabled, teams, 0)


def _project(
    status: LifecycleStatus = LifecycleStatus.ACTIVE, *, archived: bool = False
) -> ProjectRecord:
    return ProjectRecord(uuid.uuid7(), uuid.uuid7(), archived, status)


def _task(project: ProjectRecord | None, *, archived: bool = False) -> TaskRecord:
    return TaskRecord(uuid.uuid7(), TEAM.id, archived, project)


OPEN = [LifecycleStatus.PLANNED, LifecycleStatus.ACTIVE, LifecycleStatus.ON_HOLD]
CLOSED = [LifecycleStatus.COMPLETED, LifecycleStatus.CANCELLED]


# AC3 (AC-06, AC-08, LIF-01): Contributors and administrators create and move project tasks in
# an open project, whatever their team. Viewers never do.
@pytest.mark.parametrize("status", OPEN)
@pytest.mark.parametrize(("role", "allowed"), [(VIEWER, False), (CONTRIBUTOR, True), (ADMIN, True)])
def test_open_project(role: Role, allowed: bool, status: LifecycleStatus) -> None:
    project = _project(status)
    actor = _actor(role)
    assert authorize(actor, Action.TASK_CREATE, TaskCreateRecord(project, TEAM)) is allowed
    assert authorize(actor, Action.TASK_MOVE, _task(project)) is allowed


# AC3 (LIF-01, LIF-02, AC-19): closed or archived projects and archived tasks deny, also for
# administrators
@pytest.mark.parametrize("role", [CONTRIBUTOR, ADMIN])
def test_closed_and_archived(role: Role) -> None:
    actor = _actor(role, member=True)
    for project in [_project(status) for status in CLOSED] + [_project(archived=True)]:
        assert not authorize(actor, Action.TASK_CREATE, TaskCreateRecord(project, TEAM))
        assert not authorize(actor, Action.TASK_MOVE, _task(project))
    assert not authorize(actor, Action.TASK_MOVE, _task(_project(), archived=True))
    assert not authorize(actor, Action.TASK_MOVE, _task(None, archived=True))


# AC3 (AC-07, AC-17): operational tasks need membership of the team or the administrator role
@pytest.mark.parametrize(
    ("role", "member", "allowed"),
    [
        (CONTRIBUTOR, True, True),
        (CONTRIBUTOR, False, False),
        (ADMIN, False, True),
        (VIEWER, True, False),
    ],
)
def test_operational(role: Role, member: bool, allowed: bool) -> None:
    actor = _actor(role, member=member)
    assert authorize(actor, Action.TASK_CREATE, TaskCreateRecord(None, TEAM)) is allowed
    assert authorize(actor, Action.TASK_MOVE, _task(None)) is allowed


# AC3 (01-work-management 5.1): a retired team never becomes a responsible team
@pytest.mark.parametrize("project", [_project(), None])
def test_retired_team(project: ProjectRecord | None) -> None:
    actor = _actor(ADMIN)
    assert not authorize(actor, Action.TASK_CREATE, TaskCreateRecord(project, RETIRED))


# AC3 (AC-04 C): suspension takes precedence over every route
@pytest.mark.parametrize("role", [CONTRIBUTOR, ADMIN])
def test_suspended(role: Role) -> None:
    actor = _actor(role, enabled=False, member=True)
    assert not authorize(actor, Action.TASK_CREATE, TaskCreateRecord(_project(), TEAM))
    assert not authorize(actor, Action.TASK_MOVE, _task(_project()))
    assert not authorize(None, Action.TASK_MOVE, _task(_project()))


# AC3 adversarial: a record of the wrong type denies, so a project record cannot pass a task
# check, and a task action never runs without its record
@pytest.mark.parametrize(
    ("action", "record"),
    [
        (Action.TASK_CREATE, None),
        (Action.TASK_CREATE, _project()),
        (Action.TASK_CREATE, TEAM),
        (Action.TASK_MOVE, None),
        (Action.TASK_MOVE, TaskCreateRecord(_project(), TEAM)),
        (Action.TASK_MOVE, _project()),
        (Action.PROJECT_BOARD_READ, _task(_project())),
    ],
)
def test_adversarial_wrong_record_type(action: Action, record: object) -> None:
    assert not authorize(_actor(ADMIN, member=True), action, record)


# Packet 017 AC3 (AC-08 note 9, LIF-01, LIF-02, LIF-03, AC-17): `task.reorder` gives the same
# answer as `task.move` for every role, lifecycle state, archive flag and team relation
REORDER_CASES = [
    (role, member, enabled, record)
    for role in (VIEWER, CONTRIBUTOR, ADMIN)
    for member in (False, True)
    for enabled in (False, True)
    for record in (
        [_task(_project(status)) for status in OPEN + CLOSED]
        + [_task(_project(archived=True)), _task(_project(), archived=True)]
        + [_task(None), _task(None, archived=True)]
    )
]


@pytest.mark.parametrize(("role", "member", "enabled", "record"), REORDER_CASES)
def test_reorder_matches_move(role: Role, member: bool, enabled: bool, record: TaskRecord) -> None:
    actor = _actor(role, enabled=enabled, member=member)
    assert authorize(actor, Action.TASK_REORDER, record) is authorize(
        actor, Action.TASK_MOVE, record
    )


# Packet 017 AC3 adversarial: a reorder never runs on a record of another type
@pytest.mark.parametrize("record", [None, _project(), TEAM, TaskCreateRecord(_project(), TEAM)])
def test_adversarial_reorder_wrong_record(record: object) -> None:
    assert not authorize(_actor(ADMIN, member=True), Action.TASK_REORDER, record)
