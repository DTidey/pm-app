"""The placement of a card in one column of one board (KX-10, ARCHITECTURE.md 5.3).

Packet 017 built these helpers for the reorder. Packet 044 moves them here, so the drag to another
column with a drop position (KX-04, DEC-27) uses the same neighbour model and the same answers.
Call every rank helper under the column lock, after the task rows that it can write are locked
(DEC-29.4 steps 3 and 4).
"""

from __future__ import annotations

import uuid
from typing import Any

from fractional_indexing import generate_key_between
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import Column, edge_rank, next_rank, previous_rank, rank_of, respace_run
from pm.modules.tasks.schemas import ReorderEdge, TaskDrop, TaskReorder
from pm.modules.teams.models import team
from pm.policy.actions import Action, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.selectors import visible_tasks, visible_teams

Placement = TaskReorder | TaskDrop


def board_column(row: Any, board: Board, state: WorkflowState) -> Column | None:
    """The column of `state` on the named board of the task. None when the task is on no board
    of that kind."""
    if board is Board.PROJECT:
        if row.project_id is None:
            return None  # an operational task is never on a project board
        return Column(Board.PROJECT, row.project_id, state)
    return Column(Board.TEAM, row.team_id, state)


async def authorize_team_board(connection: AsyncConnection, actor: Actor, team_id: Any) -> None:
    """AC-08 note 10 and AC-18: a placement on a team board also needs the team board."""
    row = (await connection.execute(visible_teams(actor).where(team.c.id == team_id))).one_or_none()
    if row is None or not authorize(actor, Action.TEAM_BOARD_READ, TeamRecord.from_row(row)):
        raise ForbiddenError()


async def _neighbour_rank(
    connection: AsyncConnection, actor: Actor, column: Column, neighbour: uuid.UUID | None
) -> str | None:
    """The key of a named neighbour that is still in the column, or None when it left.

    A neighbour that the actor cannot read, an archived one, or one in another column or scope
    counts as left (AC-08 note 12, P): the answer is the same as for a missing card.
    """
    if neighbour is None:
        return None
    readable = visible_tasks(actor).where(task.c.id == neighbour, task.c.archived.is_(False))
    if (await connection.execute(readable)).one_or_none() is None:
        return None
    return await rank_of(connection, column, neighbour)


async def _respaced(
    connection: AsyncConnection, column: Column, neighbour: uuid.UUID | None, moved: uuid.UUID
) -> str | None:
    """Respace the run of equal keys at the neighbour (if any), then read its key again."""
    if neighbour is None:
        return None
    key = await rank_of(connection, column, neighbour)
    if key is None:
        return None
    await respace_run(connection, column, key, moved)
    return await rank_of(connection, column, neighbour)


async def new_rank(
    connection: AsyncConnection, actor: Actor, column: Column, moved: uuid.UUID, body: Placement
) -> str | None:
    """The new key of the moved card, or None when every named neighbour left the column."""
    if body.to is not None:
        top = body.to is ReorderEdge.TOP
        edge = await edge_rank(connection, column, moved, first=top)
        key: str = generate_key_between(None, edge) if top else generate_key_between(edge, None)
        return key
    before_id = body.before_id
    if await _neighbour_rank(connection, actor, column, before_id) is None:
        before_id = None
    after_id = body.after_id
    if await _neighbour_rank(connection, actor, column, after_id) is None:
        after_id = None
    before = await _respaced(connection, column, before_id, moved)
    after = await _respaced(connection, column, after_id, moved)
    if before is not None and after is not None and before < after:
        key = generate_key_between(before, after)
    elif before is not None:  # before only, or a stale view with the neighbours out of order
        key = generate_key_between(before, await next_rank(connection, column, before, moved))
    elif after is not None:
        key = generate_key_between(await previous_rank(connection, column, after, moved), after)
    else:
        return None  # every named neighbour left the column
    return key
