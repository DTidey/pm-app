"""Views and a Python model of project access for packet 156 (spec 147 section d, I4-09a).

A view is what the project selectors give one actor: the visible projects (archived ones too),
the projects of the counted tasks, the readable tasks and `scope_visible()` for fixed scopes.
`model_view()` computes the same view in Python from the table rows and the actor's
before-state fields. It states the rules of AC-03, AC-04, AC-17 and DEC-32.1 independently of
the SQL of `pm.policy.selectors`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select

from access_support import World
from pm.auth.models import Role
from pm.live.checks import Scope
from pm.modules.projects.enums import Visibility
from pm.modules.projects.models import project, project_access_grant
from pm.modules.tasks.models import task
from pm.modules.teams.models import team
from pm.operator.access_fixture import PROJECTS, project_id, team_id
from pm.policy.actor import Actor, ProjectGrant
from pm.policy.selectors import (
    counted_project_tasks,
    scope_visible,
    visible_projects,
    visible_tasks,
)
from task_support import insert_task

PLATFORM, DATA, LEGACY = team_id("Platform"), team_id("Data"), team_id("Legacy")
INTRANET, RESEARCH = project_id("Intranet refresh"), project_id("Research pipeline")
FINANCE, BOARD_PACK = project_id("Finance review"), project_id("Board pack")
OLD_PILOT, PRIVATE = project_id("Old pilot"), project_id("Private budget")
NAME = {fixture.id: fixture.name for fixture in PROJECTS}
NAMES = ("admin", "owner", "contributor", "viewer", "stranger", "outsider", "suspended")
# Each project with the Platform team, and the operational work of each team
SCOPES = tuple(Scope(fixture.id, PLATFORM) for fixture in PROJECTS) + tuple(
    Scope(None, team) for team in (PLATFORM, DATA, LEGACY)
)


@dataclass(frozen=True)
class View:
    projects: frozenset[str]
    counted: frozenset[str]
    tasks: frozenset[uuid.UUID]
    scopes: tuple[bool, ...]


async def seed_tasks(world: World) -> None:
    """One task in each project, and one operational task for each team."""
    admin = world.users["admin"]
    for fixture in PROJECTS:
        await insert_task(world.engine, DATA, fixture.id, title=fixture.name, created_by=admin)
    for team_id_ in (PLATFORM, DATA, LEGACY):
        await insert_task(world.engine, team_id_, None, created_by=admin)


async def sql_view(world: World, actor: Actor | None) -> View:
    """The view of the actor through the selectors of `pm.policy.selectors`."""
    async with world.engine.connect() as connection:
        names = visible_projects(actor).with_only_columns(project.c.name)
        projects = frozenset((await connection.execute(names)).scalars())
        counted = await connection.execute(counted_project_tasks(actor))
        tasks = visible_tasks(actor).with_only_columns(task.c.id)
        labelled = [
            scope_visible(actor, scope.project_id, scope.team_id).label(f"s{index}")
            for index, scope in enumerate(SCOPES)
        ]
        scopes = (await connection.execute(select(*labelled))).one()
        return View(
            projects,
            frozenset(NAME[row.project_id] for row in counted),
            frozenset((await connection.execute(tasks)).scalars()),
            tuple(bool(found) for found in scopes),
        )


@dataclass(frozen=True)
class Rows:
    """The access rows of the database: projects, grants, teams and tasks."""

    visibility: dict[uuid.UUID, Visibility]
    owners: dict[uuid.UUID, uuid.UUID]
    grants: frozenset[ProjectGrant]
    retired: frozenset[uuid.UUID]
    tasks: tuple[tuple[uuid.UUID, uuid.UUID | None, uuid.UUID, bool], ...]


async def read_rows(world: World) -> Rows:
    async with world.engine.connect() as connection:
        projects = (await connection.execute(select(project))).all()
        grant_rows = await connection.execute(
            select(
                project_access_grant.c.project_id,
                project_access_grant.c.user_id,
                project_access_grant.c.team_id,
            )
        )
        retired = await connection.execute(select(team.c.id).where(team.c.retired))
        task_rows = await connection.execute(
            select(task.c.id, task.c.project_id, task.c.team_id, task.c.archived)
        )
        return Rows(
            {row.id: Visibility(row.visibility) for row in projects},
            {row.id: row.owner_id for row in projects},
            frozenset(ProjectGrant(*row) for row in grant_rows),
            frozenset(retired.scalars()),
            tuple((row.id, row.project_id, row.team_id, row.archived) for row in task_rows),
        )


def model_projects(rows: Rows, actor: Actor | None) -> set[uuid.UUID]:
    """AC-03, AC-04 and DEC-32.1 in Python, with the before-state fields applied to the rows."""
    if actor is None or not actor.enabled:
        return set()
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return set(rows.visibility)
    visibility = rows.visibility | dict(actor.replaced_visibility)
    owners = rows.owners | dict(actor.replaced_owners)
    grants = (rows.grants | actor.restored_grants) - actor.hidden_grants
    retired = rows.retired - actor.restored_team_ids
    visible = {
        project_id_
        for project_id_ in rows.visibility
        if visibility[project_id_] is Visibility.ORGANISATION
        or owners[project_id_] == actor.user_id
    }
    for grant in grants:
        if grant.user_id == actor.user_id or (
            grant.team_id in actor.team_ids and grant.team_id not in retired
        ):
            visible.add(grant.project_id)
    return visible


def _reads_scope(actor: Actor, projects: set[uuid.UUID], scope: Scope) -> bool:
    """AC-02, AC-04, AC-08 and AC-17: a project task through its project, an operational task
    through membership of its team."""
    if not actor.is_contributor:
        return False
    if actor.role is Role.SERVICE_ADMINISTRATOR:
        return True
    if scope.project_id is not None:
        return scope.project_id in projects
    return scope.team_id in actor.team_ids


def model_view(rows: Rows, actor: Actor | None) -> View:
    projects = model_projects(rows, actor)

    def reads(scope: Scope) -> bool:
        return actor is not None and _reads_scope(actor, projects, scope)

    counted = {
        NAME[project_] for _id, project_, _t, archived in rows.tasks
        if project_ in projects and not archived
    }  # fmt: skip
    tasks = {
        task_id for task_id, project_, team_, _a in rows.tasks if reads(Scope(project_, team_))
    }
    return View(
        frozenset(NAME[project_id_] for project_id_ in projects),
        frozenset(counted),
        frozenset(tasks),
        tuple(reads(scope) for scope in SCOPES),
    )
