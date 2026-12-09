"""The project board through the policy selectors (POL-01, KB-01, KX-01, KX-04, KX-05).

Four columns in the fixed order. Each column holds the first cards in `(project_board_rank, id)`
order, or in the Sort by order (KX-11, packet 017), and its total before the limit. The counts
and the cards come from `visible_tasks()` in one snapshot (FL-01). No rank leaves the server
(ARCHITECTURE.md 5.3). Packet 017 adds a sealed cursor to each column and the column page of
Load more (KX-04). Packet 024 adds the filters (KX-03): every column, count and page reads the
filtered population, and the column cursor binds the filter.
"""

from __future__ import annotations

import datetime
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select, true
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.sealing import CursorSealer
from pm.modules.boards.errors import ColumnChangedError
from pm.modules.boards.filters import check_references, filter_conditions
from pm.modules.boards.paging import (
    ColumnContext,
    Position,
    fingerprint,
    open_cursor,
    seal_cursor,
)
from pm.modules.boards.schemas import (
    BoardColumn,
    BoardFilter,
    BoardOrder,
    BoardProject,
    ColumnPage,
    DoneScope,
    DoneWindow,
    ProjectBoard,
)
from pm.modules.boards.sorting import after_anchor, column_order
from pm.modules.projects.enums import DISPLAY_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.assignees import _candidate_page
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import CandidatePage, TaskCard
from pm.modules.tasks.service import card_statement, cards_from_rows
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import eligible_project_people, visible_projects, visible_tasks
from pm.policy.snapshot import actor_snapshot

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


@dataclass(frozen=True)
class _Scope:
    """The cards that a board request reads: the project, the filter (KX-03) and the actor."""

    actor: Actor
    project_id: uuid.UUID
    board_filter: BoardFilter


def _on_board(scope: _Scope) -> list[ColumnElement[bool]]:
    """The cards of the project board: readable tasks of the project without own archive flag,
    narrowed by the filter."""
    return [
        task.c.project_id == scope.project_id,
        task.c.archived.is_(False),
        *filter_conditions(scope.actor, scope.board_filter),
    ]


async def _column_totals(
    connection: AsyncConnection, scope: _Scope, cutoff: datetime.datetime
) -> tuple[dict[str, int], int]:
    """The total of each column, and the recent Done total (KX-05), from the selector. Packet
    024: under the filter, before pagination (KX-01, AT-61)."""
    cards = visible_tasks(scope.actor).where(*_on_board(scope)).subquery()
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


def _column_cards(
    scope: _Scope, state: WorkflowState, since: datetime.datetime | None, order: BoardOrder
) -> Select[tuple[object, ...]]:
    window = task.c.state_entered_at >= since if since is not None else true()
    return (
        card_statement(scope.actor)
        .where(*_on_board(scope), task.c.workflow_state == state.value, window)
        .order_by(*column_order(order))
    )


def _since(
    state: WorkflowState, done: DoneScope, cutoff: datetime.datetime
) -> datetime.datetime | None:
    """KX-05: only the Done column with the recent scope has a window."""
    return cutoff if state is WorkflowState.DONE and done is DoneScope.RECENT else None


def _next_cursor(
    sealer: CursorSealer,
    context: ColumnContext,
    ids: list[uuid.UUID],
    total: int,
    since: datetime.datetime | None,
) -> str | None:
    """A cursor after the last loaded card, or None when the column has no more cards."""
    if not ids or len(ids) >= total:
        return None
    position = Position(ids[-1], len(ids), fingerprint(total, ids), since)
    return seal_cursor(sealer, context, position)


async def _cards(
    connection: AsyncConnection, statement: Select[tuple[object, ...]]
) -> list[TaskCard]:
    return await cards_from_rows(connection, list((await connection.execute(statement)).all()))


def _done_window(
    done: DoneScope, cutoff: datetime.datetime, totals: dict[str, int], recent_done: int
) -> DoneWindow:
    return DoneWindow(
        scope=done,
        cutoff=cutoff,
        recent_total=recent_done,
        all_total=totals.get(WorkflowState.DONE.value, 0),
    )


async def project_board(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    done: DoneScope,
    limit: int,
    order: BoardOrder,
    sealer: CursorSealer,
    board_filter: BoardFilter,
) -> ProjectBoard:
    cutoff = datetime.datetime.now(datetime.UTC) - DONE_WINDOW
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        scope = _Scope(actor, project_id, board_filter)
        row = await _board_project(connection, actor, project_id)
        await check_references(connection, actor, project_id, board_filter)
        totals, recent_done = await _column_totals(connection, scope, cutoff)
        columns = []
        for state in WorkflowState:
            since = _since(state, done, cutoff)
            statement = _column_cards(scope, state, since, order).limit(limit)
            cards = await _cards(connection, statement)
            total = recent_done if since is not None else totals.get(state.value, 0)
            context = ColumnContext(project_id, state, order, done, actor.user_id, board_filter)
            cursor = _next_cursor(sealer, context, [card.id for card in cards], total, since)
            columns.append(BoardColumn(status=state, items=cards, total=total, next_cursor=cursor))
    board_project = BoardProject(
        id=row.id, display_id=f"{DISPLAY_PREFIX}{row.display_number}", name=row.name
    )
    window = _done_window(done, cutoff, totals, recent_done)
    return ProjectBoard(project=board_project, columns=columns, done_window=window)


async def _loaded_ids(
    connection: AsyncConnection, statement: Select[tuple[object, ...]], count: int
) -> list[uuid.UUID]:
    """The IDs of the first `count` cards, in the column order."""
    return [row.id for row in (await connection.execute(statement.limit(count))).all()]


async def column_page(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    page: ColumnContext,
    limit: int,
    cursor: str | None,
    sealer: CursorSealer,
) -> ColumnPage:
    """KX-04: the first page of one column (a reload of the loaded range), or the next page after
    a cursor. A cursor of another context gives 400. A changed column gives 409.

    Packet 024 (DEC-40 with filters): the fingerprint covers the filtered loaded range and the
    filtered total. A change only to cards outside the filter keeps both, so it gives no 409."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        position = open_cursor(sealer, cursor, page) if cursor is not None else None
        scope = _Scope(actor, project_id, page.board_filter)
        await _board_project(connection, actor, project_id)
        await check_references(connection, actor, project_id, page.board_filter)
        now_cutoff = datetime.datetime.now(datetime.UTC) - DONE_WINDOW
        cutoff = position.cutoff if position and position.cutoff else now_cutoff
        totals, recent_done = await _column_totals(connection, scope, cutoff)
        since = _since(page.status, page.done, cutoff)
        total = recent_done if since is not None else totals.get(page.status.value, 0)
        statement = _column_cards(scope, page.status, since, page.order)
        loaded: list[uuid.UUID] = []
        if position is not None:
            loaded = await _loaded_ids(connection, statement, position.loaded)
            if fingerprint(total, loaded) != position.fingerprint:
                raise ColumnChangedError()
            statement = statement.where(after_anchor(page.order, position.anchor))
        cards = await _cards(connection, statement.limit(limit))
    ids = loaded + [card.id for card in cards]
    window = None
    if page.status is WorkflowState.DONE:
        window = _done_window(page.done, cutoff, totals, recent_done)
    return ColumnPage(
        status=page.status,
        items=cards,
        total=total,
        next_cursor=_next_cursor(sealer, page, ids, total, since),
        done_window=window,
    )


def people_context(project_id: uuid.UUID) -> str:
    return f"board-people:{project_id}"


async def board_people(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, limit: int, cursor: str | None
) -> CandidatePage:
    """Packet 024 (KX-03): the eligible people that the assignment filter offers, for a board
    reader. Names only, never email. The same people as the assignee candidates of a task of the
    project (TK-03.P)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _board_project(connection, actor, project_id)
        statement = eligible_project_people(project_id)
        return await _candidate_page(
            connection, statement, people_context(project_id), limit, cursor
        )
