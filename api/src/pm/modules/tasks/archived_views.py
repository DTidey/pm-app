"""Packet 167 (I4-13, spec 147 section e, DEC-62.6): the archived view (D-04 "Browse archived
work", D-06 Archived only) with two entry points.

- The project entry point: a project that the actor can read, for Contributors and administrators
  only (AC-02). A missing or hidden project gives 404. A Portfolio viewer gets 403, as on the
  project board.
- The team entry point: `team.board.read` (AC-18). Every denied case gives the 404 of a missing
  team, as on the team board (AT-41).

Both read through `visible_tasks()`, so AC-04, AC-08, AC-17 and the project visibility filter
apply before the archive condition, the total and the paging (POL-01, POL-03). Only effectively
archived tasks are rows: the own flag, an archived project, or both (D-06). The order is display
ID descending, newest first. The total and the page come from one snapshot.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ColumnElement, Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.pagination import bigint_key, decode_cursor, encode_cursor, key_parts
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.enums import LifecycleStatus
from pm.modules.projects.models import project
from pm.modules.tasks.archived_schemas import ArchivedTask, ArchivedTaskPage
from pm.modules.tasks.enums import DISPLAY_PREFIX, archive_labels
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import ProjectRef, TeamRef
from pm.modules.tasks.service import card_statement
from pm.modules.teams.models import team
from pm.policy.actions import Action, ProjectRecord, TaskRecord, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects, visible_teams
from pm.policy.snapshot import actor_snapshot


def effectively_archived() -> ColumnElement[bool]:
    """D-06: the own archive flag or the archive flag of the parent project."""
    return or_(task.c.archived.is_(True), project.c.archived.is_(True))


def cursor_context(kind: str, scope_id: uuid.UUID) -> str:
    """A cursor is valid only for its entry point and its project or team."""
    return f"archived-tasks:{kind}:{scope_id}"


async def _project_entry(connection: AsyncConnection, actor: Actor, project_id: uuid.UUID) -> None:
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.PROJECT_BOARD_READ, ProjectRecord.from_row(row)):
        raise ForbiddenError()  # AC-02: a Portfolio viewer reads no task record


async def _team_entry(connection: AsyncConnection, actor: Actor, team_id: uuid.UUID) -> None:
    row = (await connection.execute(visible_teams(actor).where(team.c.id == team_id))).one_or_none()
    if row is None or not authorize(actor, Action.TEAM_BOARD_READ, TeamRecord.from_row(row)):
        raise NotFoundError()  # AC-18, AT-41: one answer for every denied case


def _rows(actor: Actor, condition: ColumnElement[bool]) -> Select[tuple[object, ...]]:
    return (
        card_statement(actor)
        .add_columns(
            project.c.owner_id.label("project_owner_id"),
            project.c.lifecycle_status.label("project_lifecycle"),
        )
        .where(condition, effectively_archived())
    )


def _can_restore(actor: Actor, row: Any) -> bool:
    """AC-14, AC-17 through the policy. Only the own flag can be restored (LIF-02)."""
    if not row.archived:
        return False
    parent = None
    if row.project_id is not None:
        parent = ProjectRecord(
            id=row.project_id,
            owner_id=row.project_owner_id,
            archived=row.project_archived,
            lifecycle_status=LifecycleStatus(row.project_lifecycle),
        )
    record = TaskRecord(id=row.id, team_id=row.team_id, archived=row.archived, project=parent)
    return authorize(actor, Action.TASK_RESTORE, record)


def _item(actor: Actor, row: Any) -> ArchivedTask:
    project_ref = None
    if row.project_id is not None:
        project_ref = ProjectRef(
            id=row.project_id,
            display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
            name=row.project_name,
        )
    return ArchivedTask(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        title=row.title,
        status=row.workflow_state,
        team=TeamRef(id=row.team_id, name=row.team_name),
        project=project_ref,
        archive_labels=archive_labels(row.archived, row.project_archived),
        scope_revision=row.scope_revision,
        can_restore=_can_restore(actor, row),
    )


async def _page(
    connection: AsyncConnection,
    actor: Actor,
    statement: Select[tuple[object, ...]],
    context: str,
    page: tuple[int, str | None],
) -> ArchivedTaskPage:
    limit, cursor = page
    after = None
    if cursor is not None:
        (key,) = key_parts(decode_cursor(cursor, context), 1)
        after = bigint_key(key, minimum=1)
    total = await connection.scalar(select(func.count()).select_from(statement.subquery()))
    ordered = statement.order_by(task.c.display_number.desc()).limit(limit + 1)
    if after is not None:
        ordered = ordered.where(task.c.display_number < after)
    rows = (await connection.execute(ordered)).all()
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(context, [rows[limit - 1].display_number])
    items = [_item(actor, row) for row in rows[:limit]]
    return ArchivedTaskPage(items=items, total=int(total or 0), next_cursor=next_cursor)


async def project_archived_tasks(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, limit: int, cursor: str | None
) -> ArchivedTaskPage:
    """The effectively archived tasks of one project."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _project_entry(connection, actor, project_id)
        statement = _rows(actor, task.c.project_id == project_id)
        context = cursor_context("project", project_id)
        return await _page(connection, actor, statement, context, (limit, cursor))


async def team_archived_tasks(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, limit: int, cursor: str | None
) -> ArchivedTaskPage:
    """The effectively archived tasks whose responsible team is the team, project and
    operational together (KB-02)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _team_entry(connection, actor, team_id)
        statement = _rows(actor, task.c.team_id == team_id)
        context = cursor_context("team", team_id)
        return await _page(connection, actor, statement, context, (limit, cursor))


async def check_team_entry(engine: AsyncEngine, actor: Actor, team_id: uuid.UUID) -> None:
    """The team entry check alone, for the route dependency that runs before the query checks,
    as on the team board: a denied reader gets 404 before any 400 or 422."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _team_entry(connection, actor, team_id)
