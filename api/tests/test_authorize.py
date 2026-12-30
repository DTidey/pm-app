"""`authorize()`: the action table for each role and relation -- packet 008 AC5. No Docker.

AC-01, AC-02, AC-04 (C part), AC-05, AC-10, AC-12, AC-13, AC-16, AC-18, AC-19 (C part, LIF-02),
AT-38 (C part), AT-39 (C part). Packet 009 AC2: the team rules after David's decision of
2026-12-04 (to be recorded as DEC-32).
"""

from __future__ import annotations

import uuid

import pytest

from pm.auth.models import Role
from pm.modules.projects.enums import LifecycleStatus
from pm.policy.actions import Action, ProjectRecord, TeamRecord, authorize
from pm.policy.actor import Actor

ME = uuid.uuid7()
OTHER = uuid.uuid7()
TEAM = TeamRecord(id=uuid.uuid7(), retired=False)
RETIRED = TeamRecord(id=uuid.uuid7(), retired=True)

VIEWER = Role.PORTFOLIO_VIEWER
CONTRIBUTOR = Role.CONTRIBUTOR
ADMIN = Role.SERVICE_ADMINISTRATOR


def _actor(role: Role, *, enabled: bool = True, teams: tuple[uuid.UUID, ...] = ()) -> Actor:
    return Actor(ME, role, enabled, frozenset(teams), 0)


def _project(*, owner: uuid.UUID = OTHER, archived: bool = False) -> ProjectRecord:
    return ProjectRecord(
        id=uuid.uuid7(),
        owner_id=owner,
        archived=archived,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )


OWNED = _project(owner=ME)
OWNED_ARCHIVED = _project(owner=ME, archived=True)
FOREIGN = _project()
FOREIGN_ARCHIVED = _project(archived=True)

MANAGER_ACTIONS = (
    Action.PROJECT_UPDATE,
    Action.PROJECT_MANAGE_ACCESS,
    Action.PROJECT_ARCHIVE,
)
WRITE_ACTIONS = (*MANAGER_ACTIONS, Action.PROJECT_RESTORE)


# AC5 (AC-02, AC-03): every enabled actor reads a project that a selector returned
@pytest.mark.parametrize("role", list(Role))
def test_project_read(role: Role) -> None:
    assert authorize(_actor(role), Action.PROJECT_READ, FOREIGN)


# AC5 (AC-05): Contributors and administrators create projects, viewers do not
@pytest.mark.parametrize(("role", "allowed"), [(VIEWER, False), (CONTRIBUTOR, True), (ADMIN, True)])
def test_project_create(role: Role, allowed: bool) -> None:
    assert authorize(_actor(role), Action.PROJECT_CREATE) is allowed


# AC5 (AC-10, AC-12, AC-13): the owner (Contributor) and administrators manage the project
@pytest.mark.parametrize("action", MANAGER_ACTIONS)
def test_manager_actions(action: Action) -> None:
    assert authorize(_actor(CONTRIBUTOR), action, OWNED)
    assert authorize(_actor(ADMIN), action, FOREIGN)
    assert not authorize(_actor(CONTRIBUTOR), action, FOREIGN)  # visible, not the owner


# AC5 (AC-04 C, AT-38, AT-39 P part): a Portfolio viewer gets no write, also as the owner
@pytest.mark.parametrize("action", [*WRITE_ACTIONS, Action.PROJECT_CREATE])
def test_viewer_owner_gets_no_write(action: Action) -> None:
    record = None if action is Action.PROJECT_CREATE else OWNED
    restore_record = OWNED_ARCHIVED if action is Action.PROJECT_RESTORE else record
    assert not authorize(_actor(VIEWER), action, restore_record)


# AC5 (AC-04 C): suspension takes precedence over ownership and the administrator role
@pytest.mark.parametrize("role", [CONTRIBUTOR, ADMIN])
@pytest.mark.parametrize("action", list(Action))
def test_suspended_actor_denied(role: Role, action: Action) -> None:
    actor = _actor(role, enabled=False, teams=(TEAM.id,))
    for record in (None, OWNED, OWNED_ARCHIVED, TEAM):
        assert not authorize(actor, action, record)


# AC5 (AC-19 C, LIF-02): an archived project is read-only. Access, ownership and restore stay.
def test_archived_project_rules() -> None:
    owner = _actor(CONTRIBUTOR)
    assert not authorize(owner, Action.PROJECT_UPDATE, OWNED_ARCHIVED)
    assert not authorize(owner, Action.PROJECT_ARCHIVE, OWNED_ARCHIVED)
    assert authorize(owner, Action.PROJECT_MANAGE_ACCESS, OWNED_ARCHIVED)
    assert authorize(owner, Action.PROJECT_RESTORE, OWNED_ARCHIVED)
    assert not authorize(owner, Action.PROJECT_RESTORE, OWNED)
    admin = _actor(ADMIN)
    assert not authorize(admin, Action.PROJECT_UPDATE, FOREIGN_ARCHIVED)  # role alone: no bypass
    assert authorize(admin, Action.PROJECT_RESTORE, FOREIGN_ARCHIVED)


# AC5 (AC-02): no project board for viewers. Contributors and administrators open it.
@pytest.mark.parametrize(("role", "allowed"), [(VIEWER, False), (CONTRIBUTOR, True), (ADMIN, True)])
def test_project_board(role: Role, allowed: bool) -> None:
    assert authorize(_actor(role), Action.PROJECT_BOARD_READ, FOREIGN) is allowed


# AC5 (AC-16): only administrators manage users, teams and memberships
@pytest.mark.parametrize(
    ("action", "record"),
    [
        (Action.TEAM_MANAGE, None),
        (Action.TEAM_MANAGE, TEAM),
        (Action.TEAM_MEMBERSHIP_MANAGE, TEAM),
        (Action.USER_MANAGE, None),
    ],
)
def test_administration_actions(action: Action, record: TeamRecord | None) -> None:
    assert authorize(_actor(ADMIN), action, record)
    member = _actor(CONTRIBUTOR, teams=(TEAM.id,))
    assert not authorize(member, action, record)
    assert not authorize(_actor(VIEWER), action, record)


# Packet 009 AC2 (DEC-32 to record): every enabled role lists teams and reads the teams that
# are not retired. Only administrators read a retired team, also against a stale member actor.
@pytest.mark.parametrize("role", [VIEWER, CONTRIBUTOR, ADMIN])
def test_team_list_and_read(role: Role) -> None:
    for actor in (_actor(role), _actor(role, teams=(TEAM.id, RETIRED.id))):
        assert authorize(actor, Action.TEAM_LIST)
        assert authorize(actor, Action.TEAM_READ, TEAM)
        assert authorize(actor, Action.TEAM_READ, RETIRED) is (role is ADMIN)


# Packet 009 AC2: a suspended actor and a missing actor still list and read no team
@pytest.mark.parametrize("role", [VIEWER, CONTRIBUTOR, ADMIN])
def test_team_list_and_read_need_enabled_actor(role: Role) -> None:
    suspended = _actor(role, enabled=False, teams=(TEAM.id,))
    for actor in (suspended, None):
        assert not authorize(actor, Action.TEAM_LIST)
        assert not authorize(actor, Action.TEAM_READ, TEAM)


# Packet 009 AC2 (AC-16, AC-18): a viewer who is a team member gets no other team action
@pytest.mark.parametrize(
    ("action", "record"),
    [
        (Action.TEAM_MANAGE, None),
        (Action.TEAM_MANAGE, TEAM),
        (Action.TEAM_MEMBERSHIP_MANAGE, TEAM),
        (Action.TEAM_BOARD_READ, TEAM),
        (Action.USER_MANAGE, None),
    ],
)
def test_viewer_member_gets_no_other_team_action(action: Action, record: TeamRecord | None) -> None:
    assert not authorize(_actor(VIEWER, teams=(TEAM.id,)), action, record)


# AC5 (AC-18): Contributor members of the team and administrators open its board
def test_team_board() -> None:
    assert authorize(_actor(CONTRIBUTOR, teams=(TEAM.id,)), Action.TEAM_BOARD_READ, TEAM)
    assert not authorize(_actor(CONTRIBUTOR), Action.TEAM_BOARD_READ, TEAM)
    assert not authorize(_actor(VIEWER, teams=(TEAM.id,)), Action.TEAM_BOARD_READ, TEAM)
    assert not authorize(_actor(CONTRIBUTOR, teams=(RETIRED.id,)), Action.TEAM_BOARD_READ, RETIRED)
    assert authorize(_actor(ADMIN), Action.TEAM_BOARD_READ, TEAM)


# AC5 (POL-01): unknown actions deny, also for an administrator, and also near-miss spellings
@pytest.mark.parametrize(
    "action", ["project.delete", "PROJECT.READ", "project.read ", "", "project", "*"]
)
def test_unknown_action_denies(action: str) -> None:
    assert not authorize(_actor(ADMIN), action, OWNED)
    assert not authorize(_actor(ADMIN), action)


# AC5 (POL-01): a missing actor denies every action
@pytest.mark.parametrize("action", list(Action))
def test_missing_actor_denies(action: Action) -> None:
    assert not authorize(None, action, OWNED)
    assert not authorize(None, action)


# AC5 adversarial: a record of the wrong type denies, so a team record cannot pass a project
# check and a project action never runs without its record
@pytest.mark.parametrize(
    ("action", "record"),
    [
        (Action.PROJECT_READ, None),
        (Action.PROJECT_UPDATE, TEAM),
        (Action.PROJECT_MANAGE_ACCESS, "project-id"),
        (Action.TEAM_READ, OWNED),
        (Action.PROJECT_CREATE, OWNED),
        (Action.USER_MANAGE, TEAM),
    ],
)
def test_adversarial_wrong_record_type(action: Action, record: object) -> None:
    assert not authorize(_actor(ADMIN), action, record)


# AC5: the plain string of an action works the same as the enum member
def test_action_string_matches_enum() -> None:
    assert authorize(_actor(CONTRIBUTOR), "project.update", OWNED)
    assert not authorize(_actor(CONTRIBUTOR), "project.update", FOREIGN)


# Packet 024 AC9 (AC-21, MY-01): My tasks for Contributors and administrators only, with no record
# Packet 031 (AC-21): Contributors and administrators use their own inbox. No record.
def test_inbox_use() -> None:
    assert authorize(_actor(CONTRIBUTOR), Action.INBOX_USE)
    assert authorize(_actor(ADMIN), Action.INBOX_USE)
    assert not authorize(_actor(VIEWER), Action.INBOX_USE)
    assert not authorize(_actor(CONTRIBUTOR), Action.INBOX_USE, OWNED)


def test_my_tasks_read() -> None:
    assert authorize(_actor(CONTRIBUTOR), Action.MY_TASKS_READ)
    assert authorize(_actor(ADMIN), Action.MY_TASKS_READ)
    assert not authorize(_actor(VIEWER), Action.MY_TASKS_READ)
    assert not authorize(_actor(CONTRIBUTOR), Action.MY_TASKS_READ, OWNED)


# Packet 155 AC2-AC5 (AC-10, AC-20, PUB-01, LIF-03): the owner with the Contributor role and
# administrators publish, but not on an archived project. They correct and withdraw in every
# state. Only administrators restore and read revisions, in every state. A viewer owner, a
# Contributor who is not the owner and a viewer get none of them
def test_progress_update_actions() -> None:
    owner, admin = _actor(CONTRIBUTOR), _actor(ADMIN)
    viewer_owner = _actor(VIEWER)
    publish, correct = Action.PROGRESS_UPDATE_PUBLISH, Action.PROGRESS_UPDATE_CORRECT
    administrator_only = (Action.PROGRESS_UPDATE_RESTORE, Action.PROGRESS_UPDATE_REVISIONS_READ)
    assert authorize(owner, publish, OWNED) and authorize(admin, publish, FOREIGN)
    assert not authorize(owner, publish, OWNED_ARCHIVED)
    assert not authorize(admin, publish, FOREIGN_ARCHIVED)
    for record in (OWNED, OWNED_ARCHIVED):
        assert authorize(owner, correct, record)
        assert not any(authorize(owner, action, record) for action in administrator_only)
    for record in (FOREIGN, FOREIGN_ARCHIVED):
        assert authorize(admin, correct, record)
        assert all(authorize(admin, action, record) for action in administrator_only)
        assert not authorize(owner, correct, record)
    for action in (publish, correct, *administrator_only):
        assert not authorize(viewer_owner, action, OWNED)


# Packet 159 AC2-AC7 (AC-11, AC-20, PUB-01, LIF-03, CF-12): the owner with the Contributor role
# and administrators create and edit, but not on an archived project. They correct and withdraw,
# read the history and the candidates in every state. Only administrators restore and read
# revisions. A viewer owner and a Contributor who is not the owner get none of them
def test_risk_issue_actions() -> None:
    owner, admin, viewer_owner = _actor(CONTRIBUTOR), _actor(ADMIN), _actor(VIEWER)
    managed = Action.RISK_ISSUE_WRITE
    every_state = (
        Action.RISK_ISSUE_CORRECT,
        Action.RISK_ISSUE_HISTORY_READ,
        Action.RISK_ISSUE_CANDIDATES_READ,
    )
    administrator_only = (Action.RISK_ISSUE_RESTORE, Action.RISK_ISSUE_REVISIONS_READ)
    assert authorize(owner, managed, OWNED) and authorize(admin, managed, FOREIGN)
    assert not authorize(owner, managed, OWNED_ARCHIVED)
    assert not authorize(admin, managed, FOREIGN_ARCHIVED)
    for record in (OWNED, OWNED_ARCHIVED):
        assert all(authorize(owner, action, record) for action in every_state)
        assert not any(authorize(owner, action, record) for action in administrator_only)
    for record in (FOREIGN, FOREIGN_ARCHIVED):
        assert all(authorize(admin, action, record) for action in every_state)
        assert all(authorize(admin, action, record) for action in administrator_only)
        assert not any(authorize(owner, action, record) for action in every_state)
    for action in (managed, *every_state, *administrator_only):
        assert not authorize(viewer_owner, action, OWNED)
