"""Who reads what in the scale profile, computed from the generated data only (FIX-03).

These rules restate AC-02, AC-03, AC-04, AC-17 and DEC-32.1 in plain Python. They never call the
production selectors, so a test can compare the two.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from pm.auth.models import Role
from pm.operator.scale import profile as p
from pm.operator.scale.people import People, role_of


@dataclass
class ProjectAccess:
    """The access state of one project, by account number and team index."""

    organisation: bool
    owner: int
    user_grants: set[int] = field(default_factory=set)
    team_grants: set[int] = field(default_factory=set)


def reads_project(number: int, project: ProjectAccess, people: People) -> bool:
    """AC-03, AC-04: suspension first, then the administrator role, then the additive routes.
    A retired team opens nothing (DEC-32.1): `active_teams` never holds it."""
    if number in p.SUSPENDED:
        return False
    if role_of(number) is Role.SERVICE_ADMINISTRATOR or project.organisation:
        return True
    if number == project.owner or number in project.user_grants:
        return True
    return bool(project.team_grants & people.active_teams.get(number, set()))


def readable_tasks(
    number: int, tasks: list[tuple[int | None, int]], readable: set[int], people: People
) -> int:
    """AC-02, AC-04, AC-17: the task records that an account reads. `tasks` holds the project
    index (None for operational work) and the team index of each task. `readable` holds the
    project indexes that the account reads."""
    if number in p.SUSPENDED or role_of(number) is Role.PORTFOLIO_VIEWER:
        return 0
    if role_of(number) is Role.SERVICE_ADMINISTRATOR:
        return len(tasks)
    teams = people.active_teams.get(number, set())
    return sum(
        1
        for project, team in tasks
        if (project in readable if project is not None else team in teams)
    )
