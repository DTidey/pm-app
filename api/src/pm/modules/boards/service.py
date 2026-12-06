"""The project board through the policy selectors (POL-01, KB-01, KX-01, KX-04, KX-05).

Four columns in the fixed order. Each column holds the first cards in `(project_board_rank, id)`
order and its total before the limit. The counts and the cards come from `visible_tasks()` in one
snapshot (FL-01). No rank leaves the server (ARCHITECTURE.md 5.3).
"""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select, true
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.db.engine import read_snapshot
from pm.modules.boards.schemas import (
    BoardColumn,
    BoardProject,
    DoneScope,
    DoneWindow,
    ProjectBoard,
)
from pm.modules.projects.enums import DISPLAY_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.service import card_from_row, card_statement
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects, visible_tasks

DONE_WINDOW = datetime.timedelta(days=30)  # KX-05: 30 elapsed days


async def _board_project(connection: AsyncConnection, actor: Actor, project_id: uuid.UUID) -> Any:
    """A visible project with `project.board.read`. Missing and invisible give the same 404."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.PROJECT_BOARD_READ, ProjectRecord.from_row(row)):
        raise ForbiddenError()  # AC-02: a Portfolio viewer sees the project, never its board
    return row


def _on_board(project_id: uuid.UUID) -> ColumnElement[bool]:
    """The cards of the project board: readable tasks of the project without own archive flag."""
    return (task.c.project_id == project_id) & task.c.archived.is_(False)


async def _column_totals(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID, cutoff: datetime.datetime
) -> tuple[dict[str, int], int]:
    """The total of each column, and the recent Done total (KX-05), from the selector."""
    cards = visible_tasks(actor).where(_on_board(project_id)).subquery()
    recent = func.count().filter(cards.c.state_entered_at >= cutoff)
    statement = select(cards.c.workflow_state, func.count(), recent).group_by(
        cards.c.workflow_state
    )
    totals: dict[str, int] = {}
    recent_done = 0
    for state, count, recent_count in (await connection.execute(statement)).all():
        totals[state] = int(count)
        if state == WorkflowState.DONE.value:
            recent_done = int(recent_count)
    return totals, recent_done


def _column_page(
    actor: Actor, project_id: uuid.UUID, state: WorkflowState, since: datetime.datetime | None
) -> Select[tuple[object, ...]]:
    window = task.c.state_entered_at >= since if since is not None else true()
    return (
        card_statement(actor)
        .where(_on_board(project_id), task.c.workflow_state == state.value, window)
        .order_by(task.c.project_board_rank, task.c.id)
    )


async def project_board(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, done: DoneScope, limit: int
) -> ProjectBoard:
    cutoff = datetime.datetime.now(datetime.UTC) - DONE_WINDOW
    async with read_snapshot(engine) as connection:
        row = await _board_project(connection, actor, project_id)
        totals, recent_done = await _column_totals(connection, actor, project_id, cutoff)
        columns = []
        for state in WorkflowState:
            since = cutoff if state is WorkflowState.DONE and done is DoneScope.RECENT else None
            page = _column_page(actor, project_id, state, since).limit(limit)
            cards = [card_from_row(card) for card in (await connection.execute(page)).all()]
            total = recent_done if since is not None else totals.get(state.value, 0)
            columns.append(BoardColumn(status=state, items=cards, total=total))
    window = DoneWindow(
        scope=done,
        cutoff=cutoff,
        recent_total=recent_done,
        all_total=totals.get(WorkflowState.DONE.value, 0),
    )
    board_project = BoardProject(
        id=row.id, display_id=f"{DISPLAY_PREFIX}{row.display_number}", name=row.name
    )
    return ProjectBoard(project=board_project, columns=columns, done_window=window)
