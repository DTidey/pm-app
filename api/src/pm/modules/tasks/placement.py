"""The placement of a card in one column of one board (KX-10, ARCHITECTURE.md 5.3).

Packet 017 built these helpers for the reorder. Packet 044 moves them here, so the drag to another
column with a drop position (KX-04, DEC-27) uses the same neighbour model and the same answers.
Call every rank helper under the column lock, after the task rows that it can write are locked
(DEC-29.4 steps 3 and 4). Review round 2: the placement plans its keys in memory and writes nothing.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.models import task
from pm.modules.tasks.rank_plan import RankPlan, between_key, edge_key, finish, respaced
from pm.modules.tasks.ranks import Column, column_keys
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


async def _readable(
    connection: AsyncConnection, actor: Actor, neighbour: uuid.UUID | None
) -> uuid.UUID | None:
    """The neighbour when the actor reads it and it is not archived, else None. A neighbour that
    the actor cannot read counts as left (AC-08 note 12, P): the same answer as a missing card."""
    if neighbour is None:
        return None
    readable = visible_tasks(actor).where(task.c.id == neighbour, task.c.archived.is_(False))
    return neighbour if (await connection.execute(readable)).one_or_none() is not None else None


async def plan_placement(
    connection: AsyncConnection, actor: Actor, column: Column, moved: uuid.UUID, body: Placement
) -> RankPlan | None:
    """The final keys of the placement, or None when every named neighbour left the column.

    Review round 2: nothing is written here. The respace and the repair are planned in memory, so
    the caller writes each row once (`write_ranks()`, and the move UPDATE for the moved card).
    """
    every = await column_keys(connection, column)
    # Round 3: a reorder keeps the old key of the moved card for the repair trigger. A drop to
    # another column has no old key in the destination column.
    old = next((key for key, task_id in every if task_id == moved), None)
    original = [(key, task_id) for key, task_id in every if task_id != moved]
    if body.to is not None:
        new_key = edge_key(original, top=body.to is ReorderEdge.TOP)
        return finish(original, original, moved, new_key, old)
    keys = {task_id: key for key, task_id in original}
    named = [await _readable(connection, actor, n) for n in (body.before_id, body.after_id)]
    before_id, after_id = [n if n in keys else None for n in named]  # left the column: None
    if before_id is None and after_id is None:
        return None
    planned = original
    for neighbour in (before_id, after_id):
        if neighbour is not None:
            planned = respaced(planned, {task_id: key for key, task_id in planned}[neighbour])
    current = {task_id: key for key, task_id in planned}
    before = current[before_id] if before_id is not None else None
    after = current[after_id] if after_id is not None else None
    return finish(original, planned, moved, between_key(planned, before, after), old)
