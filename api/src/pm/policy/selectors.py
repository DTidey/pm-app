"""Protected selectors (POL-01). Each returns a SQLAlchemy `Select` of authorised rows only.

Services add filters, ordering and pagination. Counts come from the same selector before
pagination (POL-03). A missing or disabled actor gets no row.

Each EXISTS correlates only `project`, so a query that also selects from project_access_grant
(project_grants) does not tie the subquery to its own grant row.
"""

from __future__ import annotations

import uuid

from sqlalchemy import ColumnElement, Select, and_, exists, false, or_, select, true

from pm.auth.models import Role, user
from pm.modules.projects.enums import Visibility
from pm.modules.projects.models import project, project_access_grant
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task, task_assignment
from pm.modules.teams.models import team, team_membership
from pm.policy.actor import Actor


def _team_grant(actor: Actor) -> ColumnElement[bool]:
    # The retired check repeats the one in load_actor(), so a stale team ID still opens nothing.
    # Packet 028 round 2: the live state before a retirement restores the named teams.
    active: ColumnElement[bool] = team.c.retired.is_(False)
    if actor.restored_team_ids:
        active = or_(active, team.c.id.in_(sorted(actor.restored_team_ids)))
    return (
        exists()
        .where(
            project_access_grant.c.project_id == project.c.id,
            project_access_grant.c.team_id.in_(sorted(actor.team_ids)),
            team.c.id == project_access_grant.c.team_id,
            active,
        )
        .correlate(project)
    )


def project_visible(actor: Actor | None) -> ColumnElement[bool]:
    """AC-03 and AC-04: the condition that a project row is visible to the actor.

    Suspension takes precedence over every route. Administrators see every project. The other
    routes are additive: organisation visibility, ownership, a named grant, a team grant.
    """
    if actor is None or not actor.enabled:
        return false()
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return true()
    routes: list[ColumnElement[bool]] = [
        project.c.visibility == Visibility.ORGANISATION.value,
        project.c.owner_id == actor.user_id,
        exists()
        .where(
            project_access_grant.c.project_id == project.c.id,
            project_access_grant.c.user_id == actor.user_id,
        )
        .correlate(project),
    ]
    if actor.team_ids:
        routes.append(_team_grant(actor))
    return or_(*routes)


def visible_projects(actor: Actor | None) -> Select[tuple[object, ...]]:
    """Every project that the actor can see. No archive filter (the service adds D-06)."""
    return select(project).where(project_visible(actor))


def visible_teams(actor: Actor | None) -> Select[tuple[object, ...]]:
    """Administrators see every team. Other enabled actors see the teams that are not retired.

    A retired team gives no access (David's decision 2026-12-04, to be recorded as DEC-32).
    """
    if actor is None or not actor.enabled:
        return select(team).where(false())
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return select(team)
    return select(team).where(team.c.retired.is_(False))


def _task_visible(actor: Actor) -> ColumnElement[bool]:
    """A Contributor reads a project task through its project (AC-04, AC-08) and an operational
    task through membership of its team (AC-17). `team_ids` holds no retired team (DEC-32.1)."""
    project_task = and_(task.c.project_id.is_not(None), project_visible(actor))
    if not actor.team_ids:
        return project_task
    operational = and_(task.c.project_id.is_(None), task.c.team_id.in_(sorted(actor.team_ids)))
    return or_(project_task, operational)


def visible_tasks(actor: Actor | None) -> Select[tuple[object, ...]]:
    """Every task record that the actor can read, with an outer join to `project`.

    Portfolio viewers read no task record (AC-02). Administrators read every task. The service
    adds the board, archive and order filters.
    """
    statement = select(task).outerjoin(project, project.c.id == task.c.project_id)
    if actor is None or not actor.is_contributor:
        return statement.where(false())
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return statement
    return statement.where(_task_visible(actor))


def scope_visible(
    actor: Actor | None, project_id: uuid.UUID | None, team_id: uuid.UUID
) -> ColumnElement[bool]:
    """Packet 028: the condition that the actor can read a task with this project link and this
    responsible team, whatever the task row holds now. The live check of an old scope (AC-27
    rule 12). The same rules as `visible_tasks()`: AC-02, AC-04, AC-08 and AC-17."""
    if actor is None or not actor.is_contributor:
        return false()
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return true()
    if project_id is not None:
        return exists().where(project.c.id == project_id, project_visible(actor))
    return true() if team_id in actor.team_ids else false()


def counted_project_tasks(actor: Actor | None) -> Select[tuple[object, ...]]:
    """The project and status of each task that the project task counts include (PR-03).

    D-03.C: every reader of a visible project sees its counts, viewers included, without task
    records. Each task counts once (D-03.P). Tasks with their own archive flag and operational
    tasks are not counted. Invisible projects add nothing (POL-03).
    """
    return (
        select(task.c.project_id, task.c.workflow_state)
        .join(project, project.c.id == task.c.project_id)
        .where(project_visible(actor), task.c.archived.is_(False))
    )


def _reads_project(project_id: uuid.UUID) -> ColumnElement[bool]:
    """AC-03, AC-04: the condition that the outer `user` row can read the project now, through a
    route other than the administrator role. A retired team opens nothing (DEC-32.1)."""
    return exists().where(project.c.id == project_id, _project_routes()).correlate(user)


def _project_routes() -> ColumnElement[bool]:
    """The routes of `_reads_project()`, correlated to the outer `project` and `user` rows."""
    person_grant = (
        exists()
        .where(
            project_access_grant.c.project_id == project.c.id,
            project_access_grant.c.user_id == user.c.id,
        )
        .correlate(project, user)
    )
    team_grant = (
        exists()
        .where(
            project_access_grant.c.project_id == project.c.id,
            team_membership.c.team_id == project_access_grant.c.team_id,
            team_membership.c.user_id == user.c.id,
            team.c.id == project_access_grant.c.team_id,
            team.c.retired.is_(False),
        )
        .correlate(project, user)
    )
    return or_(
        project.c.visibility == Visibility.ORGANISATION.value,
        project.c.owner_id == user.c.id,
        person_grant,
        team_grant,
    )


def project_audiences(project_ids: list[uuid.UUID]) -> Select[tuple[object, ...]]:
    """Packet 077 (spec 065 section b, AT-105): the effective audience of a task in each project,
    as (`project_id`, `user_id`) rows in that order. The users who read a task there: enabled
    Contributors and administrators who can read the project now (AC-02, AC-04), the rule of
    `eligible_project_people()`."""
    administrator = user.c.role == Role.SERVICE_ADMINISTRATOR.value
    return (
        select(project.c.id.label("project_id"), user.c.id.label("user_id"))
        .select_from(project)
        .join(user, true())
        .where(project.c.id.in_(project_ids), _writer(), or_(administrator, _project_routes()))
        .order_by(project.c.id, user.c.id)
    )


def team_audience(team_id: uuid.UUID) -> Select[tuple[object, ...]]:
    """Packet 077: the effective audience of an operational task of the team (AC-17). Enabled
    Contributor members of the team, which is not retired (DEC-32.1), and administrators."""
    member = (
        exists()
        .where(
            team_membership.c.user_id == user.c.id,
            team_membership.c.team_id == team_id,
            team.c.id == team_membership.c.team_id,
            team.c.retired.is_(False),
        )
        .correlate(user)
    )
    administrator = user.c.role == Role.SERVICE_ADMINISTRATOR.value
    return select(user.c.id).where(_writer(), or_(administrator, member)).order_by(user.c.id)


def eligible_assignees(
    project_id: uuid.UUID | None, team_id: uuid.UUID
) -> Select[tuple[object, ...]]:
    """Packet 019 (TK-03.P, AC-17): the users who can become a new assignee of a task now.

    An enabled Contributor or administrator. A project task: the user can read the project, with
    no team membership needed. An operational task: the user is a member of the responsible team,
    and the team is not retired. The users are not filtered by the actor: an actor who can assign
    on the task can see who is eligible (01-work-management, section 6.2, selectable people).
    """
    if project_id is not None:
        return eligible_project_people(project_id)
    member = (
        exists()
        .where(
            team_membership.c.user_id == user.c.id,
            team_membership.c.team_id == team_id,
            team.c.id == team_membership.c.team_id,
            team.c.retired.is_(False),
        )
        .correlate(user)
    )
    return select(user.c.id, user.c.name).where(_writer(), member)


def _writer() -> ColumnElement[bool]:
    return task_reader()


def task_reader() -> ColumnElement[bool]:
    """The condition that the outer `user` row can read task records at all: an enabled
    Contributor or administrator (AC-01, AC-02, AC-04). Packet 043 uses it for the destination
    audience of a project-link change."""
    return and_(
        user.c.suspended.is_(False),
        user.c.role.in_([Role.CONTRIBUTOR.value, Role.SERVICE_ADMINISTRATOR.value]),
    )


def eligible_project_people(project_id: uuid.UUID) -> Select[tuple[object, ...]]:
    """Packet 024 (KX-03, TK-03.P): the eligible people of a project. An enabled Contributor or
    administrator who can read the project now. The assignee candidates of a project task and the
    "selected people" of the project board filter."""
    administrator = user.c.role == Role.SERVICE_ADMINISTRATOR.value
    return select(user.c.id, user.c.name).where(
        _writer(), or_(administrator, _reads_project(project_id))
    )


def needs_active_assignee() -> ColumnElement[bool]:
    """Packet 096 (ON-03, DEC-52.9): the condition that the outer task is not Done and no stored
    assignee is currently eligible. Eligible is the rule of `eligible_assignees()` (ON-02 P
    sentence, TK-03.P, AC-17): an enabled Contributor or administrator who can read the project
    of a project task now, or a member of the responsible team, not retired, for an operational
    task. A task without assignees is also true (ON-03: the conditions overlap). It correlates
    `task` and the outer-joined `project` of `visible_tasks()`."""
    administrator = user.c.role == Role.SERVICE_ADMINISTRATOR.value
    member = (
        exists()
        .where(
            team_membership.c.user_id == user.c.id,
            team_membership.c.team_id == task.c.team_id,
            team.c.id == team_membership.c.team_id,
            team.c.retired.is_(False),
        )
        .correlate(user, task)
    )
    reads = or_(
        and_(task.c.project_id.is_not(None), or_(administrator, _project_routes())),
        and_(task.c.project_id.is_(None), member),
    )
    eligible = (
        exists()
        .where(
            task_assignment.c.task_id == task.c.id,
            user.c.id == task_assignment.c.user_id,
            task_reader(),
            reads,
        )
        .correlate(task, project)
    )
    return and_(task.c.workflow_state != WorkflowState.DONE.value, ~eligible)


def project_grants(actor: Actor | None, project_id: uuid.UUID) -> Select[tuple[object, ...]]:
    """The grants of one project, with the grantee names, for a manager only (AC-12).

    A manager is an enabled administrator, or the owner with the Contributor role (AC-04).
    """
    if actor is None or not actor.is_contributor:
        manager: ColumnElement[bool] = false()
    elif actor.role is Role.SERVICE_ADMINISTRATOR:
        manager = true()
    else:
        manager = project.c.owner_id == actor.user_id
    grantee_user = user.alias("grantee_user")
    grantee_team = team.alias("grantee_team")
    return (
        select(
            project_access_grant.c.id,
            project_access_grant.c.user_id,
            grantee_user.c.name.label("user_name"),
            project_access_grant.c.team_id,
            grantee_team.c.name.label("team_name"),
        )
        .join(project, project.c.id == project_access_grant.c.project_id)
        .outerjoin(grantee_user, grantee_user.c.id == project_access_grant.c.user_id)
        .outerjoin(grantee_team, grantee_team.c.id == project_access_grant.c.team_id)
        .where(project.c.id == project_id, and_(manager, project_visible(actor)))
    )
