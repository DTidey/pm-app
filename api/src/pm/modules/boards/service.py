"""The project board through the policy selectors (POL-01, KB-01, KX-01, KX-04, KX-05).

Four columns in the fixed order. Each column holds the first cards in `(project_board_rank, id)`
order, or in the Sort by order (KX-11, packet 017), and its total before the limit. The counts
and the cards come from `visible_tasks()` in one snapshot (FL-01). No rank leaves the server
(ARCHITECTURE.md 5.3). Packet 017 adds a sealed cursor to each column and the column page of
Load more (KX-04). Packet 024 adds the filters (KX-03): every column, count and page reads the
filtered population, and the column cursor binds the filter.

Packet 075 generalises the scope to a board kind and a scope ID, so the team board
(`team_board.py`) reads its columns, pages, counts and cursors through the same code.
"""

from __future__ import annotations

import dataclasses
import datetime
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, Select, func, or_, select, true
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.sealing import CursorSealer
from pm.modules.boards.card_fields import card_field_views, card_values, shown_fields
from pm.modules.boards.errors import ColumnChangedError
from pm.modules.boards.field_resolve import resolve_fields
from pm.modules.boards.filters import check_references, filter_conditions
from pm.modules.boards.paging import (
    ColumnContext,
    Position,
    fingerprint,
    open_cursor,
    seal_cursor,
)
from pm.modules.boards.schemas import (
    BoardCard,
    BoardColumn,
    BoardFilter,
    BoardOrder,
    BoardProject,
    ColumnPage,
    DoneScope,
    DoneWindow,
    FieldNotice,
    ProjectBoard,
)
from pm.modules.boards.sorting import after_anchor, column_order
from pm.modules.projects.enums import DISPLAY_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.assignees import _candidate_page
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import CandidatePage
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
class BoardScope:
    """The cards that a board request reads: the board kind, its project or team, the filter
    (KX-03) and the actor. Packet 075: the project board scope became a board kind and an ID."""

    actor: Actor
    board: Board
    scope_id: uuid.UUID
    board_filter: BoardFilter


def board_population(scope: BoardScope) -> list[ColumnElement[bool]]:
    """The cards of the board before the filter, on a `visible_tasks()` statement.

    Project board: readable tasks of the project without own archive flag. Team board (KB-02,
    D-06 "Unarchived only"): readable tasks of the team, project and operational together,
    without own archive flag and without an archived project. Packet 157 (D-06, AT-26.2): the
    project board of an archived project holds no task either."""
    if scope.board is Board.TEAM:
        return [
            task.c.team_id == scope.scope_id,
            task.c.archived.is_(False),
            or_(task.c.project_id.is_(None), project.c.archived.is_(False)),
        ]
    return [
        task.c.project_id == scope.scope_id,
        task.c.archived.is_(False),
        project.c.archived.is_(False),
    ]


def _on_board(scope: BoardScope) -> list[ColumnElement[bool]]:
    """The cards of the board, narrowed by the filter."""
    return [*board_population(scope), *filter_conditions(scope.actor, scope.board_filter)]


async def _column_totals(
    connection: AsyncConnection, scope: BoardScope, cutoff: datetime.datetime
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
    scope: BoardScope, state: WorkflowState, since: datetime.datetime | None, order: BoardOrder
) -> Select[tuple[object, ...]]:
    window = task.c.state_entered_at >= since if since is not None else true()
    return (
        card_statement(scope.actor)
        .where(*_on_board(scope), task.c.workflow_state == state.value, window)
        .order_by(*column_order(order, scope.board))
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


type CardBuilder[C: BoardCard] = Callable[[AsyncConnection, list[Any]], Awaitable[list[C]]]


def project_cards(shown: list[Any]) -> CardBuilder[BoardCard]:
    """The project board cards with the assignees (one more query, AT-11). Packet 102: with the
    values of the `shown` fields (at most one more query, for the people)."""

    async def build(connection: AsyncConnection, rows: list[Any]) -> list[BoardCard]:
        cards = await cards_from_rows(connection, rows)
        values = await card_values(connection, shown, rows)
        return [BoardCard(**dict(card), card_values=values[card.id]) for card in cards]

    return build


async def _rows(connection: AsyncConnection, statement: Select[tuple[object, ...]]) -> list[Any]:
    return list((await connection.execute(statement)).all())


def _done_window(
    done: DoneScope, cutoff: datetime.datetime, totals: dict[str, int], recent_done: int
) -> DoneWindow:
    return DoneWindow(
        scope=done,
        cutoff=cutoff,
        recent_total=recent_done,
        all_total=totals.get(WorkflowState.DONE.value, 0),
    )


@dataclass(frozen=True)
class ColumnRead[C: BoardCard]:
    """One column or column page of any board, before its response schema."""

    status: WorkflowState
    items: list[C]
    total: int
    next_cursor: str | None


def _context(
    scope: BoardScope, state: WorkflowState, order: BoardOrder, done: DoneScope
) -> ColumnContext:
    return ColumnContext(
        scope.scope_id, state, order, done, scope.actor.user_id, scope.board_filter, scope.board
    )


async def read_columns[C: BoardCard](
    connection: AsyncConnection,
    scope: BoardScope,
    *,
    done: DoneScope,
    limit: int,
    order: BoardOrder,
    sealer: CursorSealer,
    cutoff: datetime.datetime,
    build: CardBuilder[C],
) -> tuple[list[ColumnRead[C]], DoneWindow]:
    """The first page of each column in the fixed order, with the totals (KX-01, KX-04).

    Packet 102: the cards of every column are built together, so the assignees and the people of
    the card fields take one query each for the whole answer."""
    totals, recent_done = await _column_totals(connection, scope, cutoff)
    pages: list[list[Any]] = []
    for state in WorkflowState:
        since = _since(state, done, cutoff)
        statement = _column_cards(scope, state, since, order).limit(limit)
        pages.append(await _rows(connection, statement))
    built = iter(await build(connection, [row for rows in pages for row in rows]))
    columns: list[ColumnRead[C]] = []
    for state, rows in zip(WorkflowState, pages, strict=True):
        since = _since(state, done, cutoff)
        cards = [next(built) for _row in rows]
        total = recent_done if since is not None else totals.get(state.value, 0)
        context = _context(scope, state, order, done)
        cursor = _next_cursor(sealer, context, [card.id for card in cards], total, since)
        columns.append(ColumnRead(state, cards, total, cursor))
    return columns, _done_window(done, cutoff, totals, recent_done)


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
        row = await _board_project(connection, actor, project_id)
        people = eligible_project_people(project_id)
        await check_references(connection, actor, people, board_filter)
        record = ProjectRecord.from_row(row)
        fields = await resolve_fields(connection, actor, record, board_filter, order)
        scope = BoardScope(actor, Board.PROJECT, project_id, fields.board_filter)
        shown = await shown_fields(connection, actor, row)
        columns, window = await read_columns(
            connection,
            scope,
            done=done,
            limit=limit,
            order=fields.order,
            sealer=sealer,
            cutoff=cutoff,
            build=project_cards(shown),
        )
    board_project = BoardProject(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        name=row.name,
        archived=row.archived,
    )
    return ProjectBoard(
        project=board_project,
        columns=[BoardColumn(**vars(column)) for column in columns],
        done_window=window,
        field_notice=fields.notice,
        card_fields=card_field_views(shown),
    )


async def _loaded_ids(
    connection: AsyncConnection, statement: Select[tuple[object, ...]], count: int
) -> list[uuid.UUID]:
    """The IDs of the first `count` cards, in the column order."""
    return [row.id for row in (await connection.execute(statement.limit(count))).all()]


async def read_column_page[C: BoardCard](
    connection: AsyncConnection,
    scope: BoardScope,
    page: ColumnContext,
    position: Position | None,
    limit: int,
    sealer: CursorSealer,
    build: CardBuilder[C],
) -> tuple[ColumnRead[C], DoneWindow | None]:
    """KX-04: the first page of one column (a reload of the loaded range), or the next page after
    a position. A changed column gives 409 (DEC-40).

    Packet 024 (DEC-40 with filters): the fingerprint covers the filtered loaded range and the
    filtered total. A change only to cards outside the filter keeps both, so it gives no 409."""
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
        statement = statement.where(after_anchor(page.order, position.anchor, scope.board))
    cards = await build(connection, await _rows(connection, statement.limit(limit)))
    ids = loaded + [card.id for card in cards]
    window = None
    if page.status is WorkflowState.DONE:
        window = _done_window(page.done, cutoff, totals, recent_done)
    cursor = _next_cursor(sealer, page, ids, total, since)
    return ColumnRead(page.status, cards, total, cursor), window


async def applied_page(
    connection: AsyncConnection, actor: Actor, project: ProjectRecord | None, page: ColumnContext
) -> tuple[ColumnContext, FieldNotice | None]:
    """Packet 097: the page context with the checked custom field filters and sort, and the
    notice of the ignored fields (ARCHITECTURE.md 5.3)."""
    fields = await resolve_fields(connection, actor, project, page.board_filter, page.order)
    applied = dataclasses.replace(page, order=fields.order, board_filter=fields.board_filter)
    return applied, fields.notice


async def column_page(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    page: ColumnContext,
    limit: int,
    cursor: str | None,
    sealer: CursorSealer,
) -> ColumnPage:
    """KX-04: one page of one project board column. A cursor of another context gives 400. A
    changed column gives 409.

    Packet 097: the cursor binds the filter and the sort that the board applies after the custom
    field check, so the binding is checked after the project read. A token that does not open
    still gives 400 first, as before (packet 039 round 2)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        if cursor is not None:
            sealer.open(cursor)
        row = await _board_project(connection, actor, project_id)
        people = eligible_project_people(project_id)
        await check_references(connection, actor, people, page.board_filter)
        record = ProjectRecord.from_row(row)
        page, notice = await applied_page(connection, actor, record, page)
        position = open_cursor(sealer, cursor, page) if cursor is not None else None
        scope = BoardScope(actor, Board.PROJECT, project_id, page.board_filter)
        shown = await shown_fields(connection, actor, row)
        column, window = await read_column_page(
            connection, scope, page, position, limit, sealer, project_cards(shown)
        )
    return ColumnPage(
        **vars(column),
        done_window=window,
        field_notice=notice,
        card_fields=card_field_views(shown),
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
