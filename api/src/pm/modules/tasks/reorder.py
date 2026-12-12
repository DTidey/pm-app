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

Packet 044: the neighbour model moved to `placement.py`, so the drop of a move shares it.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.live.enums import Change
from pm.live.outbox import column_changed
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.errors import ReorderConflictError
from pm.modules.tasks.models import task
from pm.modules.tasks.placement import authorize_team_board, board_column, new_rank
from pm.modules.tasks.ranks import (
    Column,
    column_order,
    lock_columns,
    lock_task_rows,
    needs_repair,
    repair_column,
)
from pm.modules.tasks.schemas import TaskCard, TaskReorder
from pm.modules.tasks.service import _read_row, read_card
from pm.policy.actions import Action, ProjectRecord, TaskRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, InvalidReferenceError
from pm.policy.write import LockMode, WriteAuthority, lock_projects, run_protected_write


async def _conflict(connection: AsyncConnection, actor: Actor, task_id: uuid.UUID) -> Exception:
    """409 with the card as the actor sees it now (its current column)."""
    return ReorderConflictError(await read_card(connection, actor, task_id))


def _authorize(actor: Actor, locked: Any, project: ProjectRecord | None) -> None:
    record = TaskRecord(locked.id, locked.team_id, locked.archived, project)
    if not authorize(actor, Action.TASK_REORDER, record):
        raise ForbiddenError()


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
        column = board_column(seen, body.board, body.column)
        if column is not None:
            await lock_columns(connection, [column])
        await lock_task_rows(connection, column, task_id)  # step 4, before any UPDATE
        locked = await _read_row(connection, fresh, task_id)  # 404 when it is invisible now
        if (locked.project_id, locked.team_id) != (seen.project_id, seen.team_id):
            raise await _conflict(connection, fresh, task_id)  # the locked column can be wrong
        _authorize(fresh, locked, projects.get(seen.project_id))
        if body.board is Board.TEAM:
            await authorize_team_board(connection, fresh, locked.team_id)
        if column is None or WorkflowState(locked.workflow_state) is not body.column:
            raise await _conflict(connection, fresh, task_id)
        before = await column_order(connection, column)
        key = await new_rank(connection, fresh, column, task_id, body)
        if key is None:
            raise await _conflict(connection, fresh, task_id)
        await _write_rank(connection, column, task_id, key)
        if await column_order(connection, column) != before:  # AC3: no event for no change
            column_changed(
                authority.events, locked, body.column.value, Change.ORDER, on=[body.board.value]
            )
        return await read_card(connection, fresh, task_id)

    return await run_protected_write(engine, actor.user_id, {}, work)
