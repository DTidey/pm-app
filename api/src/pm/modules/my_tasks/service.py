"""My tasks (MY-01, AC-21), packet 024: the tasks where the actor is a stored assignee and that
the actor can still read, through `visible_tasks()` (POL-01).

The query joins `task_assignment` for the actor only. Its key is (task, user), so each task comes
once. The default leaves out Done, archived tasks and tasks of an archived project. Packet 167
(MY-01, DEC-62.5): Include archived adds them back, after the selector decided access. The order is
display ID descending (KX-11: My tasks keeps its own sort rule). The total and the page come from
one snapshot (POL-03).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.pagination import bigint_key, decode_cursor, encode_cursor, key_parts
from pm.modules.my_tasks.schemas import (
    MyTask,
    MyTaskFilter,
    MyTaskOptions,
    MyTaskPage,
    WorkOrigin,
)
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.enums import DISPLAY_PREFIX, ArchiveSwitch, archive_labels
from pm.modules.tasks.models import task, task_assignment
from pm.modules.tasks.schemas import ProjectRef, TeamRef
from pm.modules.tasks.service import card_statement
from pm.modules.teams.models import team
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, InvalidReferenceError
from pm.policy.selectors import visible_projects, visible_teams
from pm.policy.snapshot import actor_snapshot


def _assigned(actor: Actor, switch: ArchiveSwitch) -> Select[tuple[object, ...]]:
    """The readable tasks of the actor. Under Unarchived only, unarchived tasks with an
    unarchived parent (MY-01). Include archived adds the effectively archived tasks (D-06)."""
    mine = (task_assignment.c.task_id == task.c.id) & (task_assignment.c.user_id == actor.user_id)
    statement = card_statement(actor).join(task_assignment, mine)
    if switch is ArchiveSwitch.INCLUDE_ARCHIVED:
        return statement
    return statement.where(
        task.c.archived.is_(False),
        task.c.project_id.is_(None) | project.c.archived.is_(False),
    )


def _conditions(my_filter: MyTaskFilter) -> list[ColumnElement[bool]]:
    """AND across fields, OR within one field."""
    conditions: list[ColumnElement[bool]] = [
        task.c.workflow_state.in_([state.value for state in my_filter.states])
    ]
    if my_filter.teams:
        conditions.append(task.c.team_id.in_(my_filter.teams))
    if my_filter.projects:
        conditions.append(task.c.project_id.in_(my_filter.projects))  # no operational task
    if set(my_filter.origins) == {WorkOrigin.PROJECT}:
        conditions.append(task.c.project_id.is_not(None))
    elif set(my_filter.origins) == {WorkOrigin.OPERATIONAL}:
        conditions.append(task.c.project_id.is_(None))
    return conditions


def _authorize(actor: Actor) -> None:
    if not authorize(actor, Action.MY_TASKS_READ):
        raise ForbiddenError()  # AC-21: a Portfolio viewer has no My tasks


async def _count(connection: AsyncConnection, statement: Select[tuple[object, ...]]) -> int:
    counted = select(func.count()).select_from(statement.subquery())
    return int(await connection.scalar(counted) or 0)


async def _check_references(
    connection: AsyncConnection, actor: Actor, my_filter: MyTaskFilter
) -> None:
    """422 `invalid_reference` for a team or project that the actor cannot see, or a missing one.
    One answer for every cause."""
    if my_filter.teams:
        teams = visible_teams(actor).where(team.c.id.in_(my_filter.teams))
        if await _count(connection, teams) != len(my_filter.teams):
            raise InvalidReferenceError()
    if my_filter.projects:
        projects = visible_projects(actor).where(project.c.id.in_(my_filter.projects))
        if await _count(connection, projects) != len(my_filter.projects):
            raise InvalidReferenceError()


def cursor_context(my_filter: MyTaskFilter) -> str:
    """The cursor context: the list, the archive scope (packet 167) and a digest of its filter,
    so a cursor of another filter or scope does not decode (400)."""
    canonical = [
        [state.value for state in my_filter.states],
        [str(team_id) for team_id in my_filter.teams],
        [str(project_id) for project_id in my_filter.projects],
        [origin.value for origin in my_filter.origins],
    ]
    digest = hashlib.sha256(json.dumps(canonical).encode("ascii")).hexdigest()
    return f"my-tasks:{my_filter.archive.value}:{digest}"


def _project_ref(row: Any) -> ProjectRef | None:
    if row.project_id is None:
        return None
    return ProjectRef(
        id=row.project_id,
        display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
        name=row.project_name,
    )


def _item(row: Any) -> MyTask:
    return MyTask(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        title=row.title,
        status=row.workflow_state,
        team=TeamRef(id=row.team_id, name=row.team_name),
        project=_project_ref(row),
        archive_labels=archive_labels(row.archived, row.project_archived),
    )


async def my_tasks(
    engine: AsyncEngine, actor: Actor, my_filter: MyTaskFilter, limit: int, cursor: str | None
) -> MyTaskPage:
    context = cursor_context(my_filter)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        _authorize(actor)
        after = None
        if cursor is not None:
            (key,) = key_parts(decode_cursor(cursor, context), 1)
            after = bigint_key(key, minimum=1)
        await _check_references(connection, actor, my_filter)
        statement = _assigned(actor, my_filter.archive).where(*_conditions(my_filter))
        total = await _count(connection, statement)
        page = statement.order_by(task.c.display_number.desc()).limit(limit + 1)
        if after is not None:
            page = page.where(task.c.display_number < after)
        rows = (await connection.execute(page)).all()
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(context, [rows[limit - 1].display_number])
    return MyTaskPage(
        items=[_item(row) for row in rows[:limit]], total=total, next_cursor=next_cursor
    )


def _option_statements(
    actor: Actor, switch: ArchiveSwitch
) -> tuple[Select[tuple[object, ...]], Select[tuple[object, ...]]]:
    """The team and project options of the actor's rows, through the selectors of the reference
    check. Packet 167 (D-06): under Unarchived only, no archived project is a choice."""
    rows = _assigned(actor, switch).subquery()
    usable_teams = visible_teams(actor).with_only_columns(team.c.id)
    usable_projects = visible_projects(actor).with_only_columns(project.c.id)
    teams = (
        select(rows.c.team_id, rows.c.team_name)
        .where(rows.c.team_id.in_(usable_teams))
        .distinct()
        .order_by(rows.c.team_name, rows.c.team_id)
    )
    projects = (
        select(rows.c.project_id, rows.c.project_display_number, rows.c.project_name)
        .where(rows.c.project_id.is_not(None), rows.c.project_id.in_(usable_projects))
        .distinct()
        .order_by(rows.c.project_name, rows.c.project_id)
    )
    return teams, projects


async def my_task_options(
    engine: AsyncEngine, actor: Actor, switch: ArchiveSwitch = ArchiveSwitch.UNARCHIVED_ONLY
) -> MyTaskOptions:
    """The teams and projects of the actor's rows in every state. So every option is in scope
    and gives at least one row.

    Review round 2: the options pass the same selectors as the reference check of `my_tasks()`
    (`visible_teams()`, `visible_projects()`). A readable task can name a retired team, which a
    Contributor cannot select, so an offered option is never refused."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        _authorize(actor)
        teams, projects = _option_statements(actor, switch)
        team_rows = (await connection.execute(teams)).all()
        project_rows = (await connection.execute(projects)).all()
    return MyTaskOptions(
        teams=[TeamRef(id=row.team_id, name=row.team_name) for row in team_rows],
        projects=[
            ProjectRef(
                id=row.project_id,
                display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
                name=row.project_name,
            )
            for row in project_rows
        ],
    )
