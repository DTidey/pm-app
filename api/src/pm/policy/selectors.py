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
from pm.modules.teams.models import team
from pm.policy.actor import Actor


def _team_grant(actor: Actor) -> ColumnElement[bool]:
    # The retired check repeats the one in load_actor(), so a stale team ID still opens nothing.
    return (
        exists()
        .where(
            project_access_grant.c.project_id == project.c.id,
            project_access_grant.c.team_id.in_(sorted(actor.team_ids)),
            team.c.id == project_access_grant.c.team_id,
            team.c.retired.is_(False),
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
