"""The team board read routes (KB-02, AC-18, KX-01-KX-05, KX-11), packet 075.

A team board holds every readable task whose responsible team is the team, with project and
operational origin together (KB-02, TK-01). Assignment plays no part. Each project task passes
the project visibility selector (AC-18, AT-16), so a task that the reader cannot read is absent
from the cards, the totals, the filter choices and the paging. "Unarchived only" applies (D-06).

The columns, counts, pages and cursors come from the shared board code in `service.py`, with the
order `(team_board_rank, id)` (KX-04, DEC-23). Entry follows `_team_board()` in the policy. A
missing team, a Portfolio viewer, a nonmember and a member of a retired team all get the same 404
(AC-02, AC-18, DEC-32.1, AT-41).
"""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.sealing import CursorSealer
from pm.modules.boards.card_fields import card_field_views, card_values, shown_fields
from pm.modules.boards.field_resolve import resolve_fields
from pm.modules.boards.filters import check_references
from pm.modules.boards.paging import ColumnContext, open_cursor
from pm.modules.boards.schemas import (
    BoardFilter,
    BoardOrder,
    DoneScope,
    TeamBoard,
    TeamBoardCard,
    TeamBoardColumn,
    TeamBoardList,
    TeamBoardProjects,
    TeamColumnPage,
)
from pm.modules.boards.service import (
    DONE_WINDOW,
    BoardScope,
    CardBuilder,
    applied_page,
    board_population,
    read_column_page,
    read_columns,
)
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.assignees import _candidate_page
from pm.modules.tasks.enums import Board
from pm.modules.tasks.schemas import CandidatePage, ProjectRef, TeamRef
from pm.modules.tasks.service import cards_from_rows
from pm.modules.teams.models import team
from pm.policy.actions import Action, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.selectors import eligible_assignees, visible_tasks, visible_teams
from pm.policy.snapshot import actor_snapshot


async def _board_team(connection: AsyncConnection, actor: Actor, team_id: uuid.UUID) -> Any:
    """A team whose board the actor can open (`team.board.read`). Every other case gives the
    answer of a missing record (AC-02, AC-18, AT-41)."""
    row = (await connection.execute(visible_teams(actor).where(team.c.id == team_id))).one_or_none()
    if row is None or not authorize(actor, Action.TEAM_BOARD_READ, TeamRecord.from_row(row)):
        raise NotFoundError()
    return row


def _people(team_id: uuid.UUID) -> Select[tuple[object, ...]]:
    """The people choices of the assignment filter: the eligible assignees of the team's
    operational work, that is the enabled Contributor and administrator members of the team
    while it is not retired (AC-17, TK-03.P)."""
    return eligible_assignees(None, team_id)


def _project_ref(row: Any) -> ProjectRef | None:
    if row.project_id is None:
        return None  # KX-02: the client shows "Operational"
    return ProjectRef(
        id=row.project_id,
        display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
        name=row.project_name,
    )


def team_cards(shown: list[Any]) -> CardBuilder[TeamBoardCard]:
    """KX-02: the cards with the project name or Operational. One row for each task, and the
    assignees in one more query, so no join multiplies a card (AT-11). Packet 102: with the values
    of the `shown` organisation fields (at most one more query, for the people)."""

    async def build(connection: AsyncConnection, rows: list[Any]) -> list[TeamBoardCard]:
        cards = await cards_from_rows(connection, rows)
        values = await card_values(connection, shown, rows)
        return [
            TeamBoardCard(**dict(card), card_values=values[card.id], project=_project_ref(row))
            for card, row in zip(cards, rows, strict=True)
        ]

    return build


async def check_entry(engine: AsyncEngine, actor: Actor, team_id: uuid.UUID) -> None:
    """The entry check alone, for the route dependency that runs before every other input check
    (round 2). A denied reader gets 404 before any 400 or 422 of a cursor, a filter, a limit, a
    sort or a Done scope. Each service function checks entry again in its own snapshot."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _board_team(connection, actor, team_id)


async def _enter(
    connection: AsyncConnection, actor: Actor, team_id: uuid.UUID, board_filter: BoardFilter
) -> Any:
    row = await _board_team(connection, actor, team_id)
    await check_references(connection, actor, _people(team_id), board_filter)
    return row


async def team_board(
    engine: AsyncEngine,
    actor: Actor,
    team_id: uuid.UUID,
    done: DoneScope,
    limit: int,
    order: BoardOrder,
    sealer: CursorSealer,
    board_filter: BoardFilter,
) -> TeamBoard:
    """The first page of each column and the column totals."""
    cutoff = datetime.datetime.now(datetime.UTC) - DONE_WINDOW
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = await _enter(connection, actor, team_id, board_filter)
        # Packet 097 (KX-11, CF-06): organisation task fields only, so no project.
        fields = await resolve_fields(connection, actor, None, board_filter, order)
        scope = BoardScope(actor, Board.TEAM, team_id, fields.board_filter)
        shown = await shown_fields(connection, actor, None)  # AC-24 rule 7: no project field
        columns, window = await read_columns(
            connection,
            scope,
            done=done,
            limit=limit,
            order=fields.order,
            sealer=sealer,
            cutoff=cutoff,
            build=team_cards(shown),
        )
    return TeamBoard(
        team=TeamRef(id=row.id, name=row.name),
        columns=[TeamBoardColumn(**vars(column)) for column in columns],
        done_window=window,
        field_notice=fields.notice,
        card_fields=card_field_views(shown),
    )


async def team_column_page(
    engine: AsyncEngine,
    actor: Actor,
    page: ColumnContext,
    limit: int,
    cursor: str | None,
    sealer: CursorSealer,
) -> TeamColumnPage:
    """KX-04: Load more and the column reload of one team board column. A cursor of another
    context gives 400. A changed column gives 409 (DEC-40).

    Packet 097 round 2: a token that does not open gives 400 before the custom field check, as on
    the project board column page."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _board_team(connection, actor, page.scope_id)  # 404 before any 400 or 422
        if cursor is not None:
            sealer.open(cursor)
        page, notice = await applied_page(connection, actor, None, page)
        position = open_cursor(sealer, cursor, page) if cursor is not None else None
        await check_references(connection, actor, _people(page.scope_id), page.board_filter)
        scope = BoardScope(actor, Board.TEAM, page.scope_id, page.board_filter)
        shown = await shown_fields(connection, actor, None)
        column, window = await read_column_page(
            connection, scope, page, position, limit, sealer, team_cards(shown)
        )
    return TeamColumnPage(
        **vars(column),
        done_window=window,
        field_notice=notice,
        card_fields=card_field_views(shown),
    )


def team_people_context(team_id: uuid.UUID) -> str:
    return f"team-board-people:{team_id}"


async def team_board_people(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, limit: int, cursor: str | None
) -> CandidatePage:
    """KX-03: the people that the assignment filter offers. Names only, never email."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _board_team(connection, actor, team_id)
        context = team_people_context(team_id)
        return await _candidate_page(connection, _people(team_id), context, limit, cursor)


async def team_board_projects(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID
) -> TeamBoardProjects:
    """KX-03, D-06: the readable unarchived projects that hold a task of this board that the
    actor can read. A project without such a task is no choice (AT-16)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        await _board_team(connection, actor, team_id)
        scope = BoardScope(actor, Board.TEAM, team_id, BoardFilter())
        cards = visible_tasks(actor).where(*board_population(scope)).subquery()
        statement = (
            select(project.c.id, project.c.display_number, project.c.name)
            .where(project.c.id.in_(select(cards.c.project_id)))
            .order_by(project.c.name, project.c.id)
        )
        rows = (await connection.execute(statement)).all()
    return TeamBoardProjects(
        items=[
            ProjectRef(id=row.id, display_id=f"{PROJECT_PREFIX}{row.display_number}", name=row.name)
            for row in rows
        ]
    )


async def team_boards(engine: AsyncEngine, actor: Actor) -> TeamBoardList:
    """The teams whose board the actor can open, for the navigation, in name order. A Contributor
    gets the member teams, an administrator every team that is not retired. A Portfolio viewer
    gets none (AC-18)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        statement = (
            visible_teams(actor).where(team.c.retired.is_(False)).order_by(team.c.name, team.c.id)
        )
        rows = (await connection.execute(statement)).all()
    allowed = [
        row for row in rows if authorize(actor, Action.TEAM_BOARD_READ, TeamRecord.from_row(row))
    ]
    return TeamBoardList(items=[TeamRef(id=row.id, name=row.name) for row in allowed])
