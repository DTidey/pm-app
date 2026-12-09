"""Manual reorder within one board column (KX-10, DEC-23, ARCHITECTURE.md 5.3), packet 017.

A narrow operation (CON-01): it changes only the rank of the named board. It never checks or
changes `detail_revision`, `workflow_revision`, `scope_revision`, `updated_at` or `updated_by`. It
writes no activity event (KX-10, ACT-01). Packet 026: it writes one `column.changed {order}` for
the named board only, never a rank (AC-08 note 13), and only when the non-archived order of the
column changed. A reorder to the place where the card already is publishes nothing, also when it
passes an archived card.

Lock order (DEC-29.4): `disclosure_revision` FOR SHARE (the write helper), the project row FOR
SHARE, the advisory lock of the named column, then the task rows FOR NO KEY UPDATE in ID order:
the moved task and every task of the named column, because the respace and the repair can write
any of them (review round 2). A reorder touches one column of one board, so it takes one column
lock. No row is written before it is locked, and no lock is upgraded.
"""

from __future__ import annotations

import uuid
from typing import Any

from fractional_indexing import generate_key_between
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.enums import Change
from pm.live.outbox import column_changed
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.errors import ReorderConflictError
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import (
    Column,
    column_order,
    edge_rank,
    lock_columns,
    lock_task_rows,
    needs_repair,
    next_rank,
    previous_rank,
    rank_of,
    repair_column,
    respace_run,
)
from pm.modules.tasks.schemas import ReorderEdge, TaskCard, TaskReorder
from pm.modules.tasks.service import _read_row, read_card
from pm.modules.teams.models import team
from pm.policy.actions import Action, ProjectRecord, TaskRecord, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, InvalidReferenceError
from pm.policy.selectors import visible_tasks, visible_teams
from pm.policy.write import LockMode, WriteAuthority, lock_projects, run_protected_write


def _named_column(row: Any, body: TaskReorder) -> Column | None:
    """The column that the user saw. None when the task is on no board of that kind."""
    if body.board is Board.PROJECT:
        if row.project_id is None:
            return None  # an operational task is never on a project board
        return Column(Board.PROJECT, row.project_id, body.column)
    return Column(Board.TEAM, row.team_id, body.column)


async def _conflict(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> Exception:
    """409 with the card as the actor sees it now (its current column)."""
    return ReorderConflictError(await read_card(connection, actor, task_id))


def _authorize(actor: Actor, locked: Any, project: ProjectRecord | None) -> None:
    record = TaskRecord(locked.id, locked.team_id, locked.archived, project)
    if not authorize(actor, Action.TASK_REORDER, record):
        raise ForbiddenError()


async def _authorize_team_board(connection: AsyncConnection, actor: Actor, team_id: Any) -> None:
    """AC-08 note 10 and AC-18: a team board reorder also needs the team board."""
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


async def _new_rank(
    connection: AsyncConnection, actor: Actor, column: Column, moved: uuid.UUID, body: TaskReorder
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


async def _write_rank(
    connection: AsyncConnection, column: Column, moved: uuid.UUID, key: str
) -> None:
    """Write the new key on the named board only. Repair the column when a key is too long."""
    if await needs_repair(connection, column, key):
        await repair_column(connection, column, moved, key)
        return
    rank = task.c.project_board_rank if column.board is Board.PROJECT else task.c.team_board_rank
    await connection.execute(task.update().where(task.c.id == moved).values({rank.key: key}))


async def reorder_task(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, body: TaskReorder
) -> TaskCard:
    """KX-10: place the card within the column that the user saw, on one board."""
    if task_id in (body.before_id, body.after_id):
        raise InvalidReferenceError()  # a card is never its own neighbour (422)

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskCard:
        fresh = authority.actor
        seen = await _read_row(connection, fresh, task_id)  # no lock yet: it names the column
        projects: dict[uuid.UUID, ProjectRecord] = {}
        if seen.project_id is not None:
            projects = await lock_projects(connection, fresh, {seen.project_id: LockMode.SHARE})
        column = _named_column(seen, body)
        if column is not None:
            await lock_columns(connection, [column])
        await lock_task_rows(connection, column, task_id)  # step 4, before any UPDATE
        locked = await _read_row(connection, fresh, task_id)  # 404 when it is invisible now
        if (locked.project_id, locked.team_id) != (seen.project_id, seen.team_id):
            raise await _conflict(connection, fresh, task_id)  # the locked column can be wrong
        _authorize(fresh, locked, projects.get(seen.project_id))
        if body.board is Board.TEAM:
            await _authorize_team_board(connection, fresh, locked.team_id)
        if column is None or WorkflowState(locked.workflow_state) is not body.column:
            raise await _conflict(connection, fresh, task_id)
        before = await column_order(connection, column)
        key = await _new_rank(connection, fresh, column, task_id, body)
        if key is None:
            raise await _conflict(connection, fresh, task_id)
        await _write_rank(connection, column, task_id, key)
        if await column_order(connection, column) != before:  # AC3: no event for no change
            column_changed(
                authority.events, locked, body.column.value, Change.ORDER, on=[body.board.value]
            )
        return await read_card(connection, fresh, task_id)

    return await run_protected_write(engine, actor.user_id, {}, work)
