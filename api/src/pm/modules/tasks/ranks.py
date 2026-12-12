"""Server-only card order (ARCHITECTURE.md 5.3, DEC-23): board column locks and bottom keys.

Ranks are fractional-index keys from one pinned library. They never leave the server: no
response, cursor or error body holds one. Part of the tasks service layer.

Lock order (DEC-29.4, step 3): one transaction-level advisory lock for each board column,
keyed by (board, scope ID, workflow state), taken in key order after the project rows and before
the task rows.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass

from fractional_indexing import generate_key_between
from sqlalchemy import ColumnElement, bindparam, func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection

# Board moved to enums.py in packet 017, so the schemas can use it. It stays importable here.
from pm.modules.tasks.enums import Board as Board
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task

# ARCHITECTURE.md 5.3 (P): a key longer than this starts a rank repair of the column.
RANK_REPAIR_LENGTH = 64


@dataclass(frozen=True, order=True)
class Column:
    """One column of one board: a project board column or a team board column."""

    board: Board
    scope_id: uuid.UUID
    state: WorkflowState

    @property
    def lock_key(self) -> int:
        """A signed 64-bit key for pg_advisory_xact_lock(). It never comes from caller text."""
        name = f"pm.board:{self.board.value}:{self.scope_id}:{self.state.value}"
        digest = hashlib.blake2b(name.encode("ascii"), digest_size=8).digest()
        return int.from_bytes(digest, "big", signed=True)


def task_columns(
    project_id: uuid.UUID | None, team_id: uuid.UUID, states: set[WorkflowState]
) -> list[Column]:
    """The columns of every board where the task appears, for each of the states."""
    columns = [Column(Board.TEAM, team_id, state) for state in states]
    if project_id is not None:
        columns += [Column(Board.PROJECT, project_id, state) for state in states]
    return columns


async def lock_columns(connection: AsyncConnection, columns: list[Column]) -> None:
    """Take the column locks in key order, each once, so opposing writes cannot deadlock."""
    for key in sorted({column.lock_key for column in columns}):
        await connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})


def _rank_and_scope(board: Board) -> tuple[ColumnElement[str], ColumnElement[uuid.UUID]]:
    if board is Board.PROJECT:
        return task.c.project_board_rank, task.c.project_id
    return task.c.team_board_rank, task.c.team_id


def _in_column(column: Column) -> ColumnElement[bool]:
    """Every task of the whole column: archived tasks and tasks that no actor reads too."""
    _rank, scope = _rank_and_scope(column.board)
    return (scope == column.scope_id) & (task.c.workflow_state == column.state.value)


async def bottom_rank(connection: AsyncConnection, column: Column) -> str:
    """A key after the last key of the whole column. Call it under the column lock.

    The whole column counts: archived tasks and tasks that the actor cannot read too, so the
    order is the same for every reader.
    """
    rank, _scope = _rank_and_scope(column.board)
    last = await connection.scalar(select(func.max(rank)).where(_in_column(column)))
    key: str = generate_key_between(last, None)
    return key


# Packet 017: the reorder helpers (KX-10, ARCHITECTURE.md 5.3 "Reorder endpoint" and "Rank
# repair"). Packet 044, review round 2: a placement reads the keys of the whole column once,
# plans the respace and the repair in memory (`rank_plan.py`), then writes each row once. A second
# UPDATE of a row in one transaction runs its foreign key checks again, and they lock the project,
# team and user rows after the task rows (DEC-29.4). Call each helper under the column lock.


async def column_keys(connection: AsyncConnection, column: Column) -> list[tuple[str, uuid.UUID]]:
    """Every (key, task ID) of the whole column in (rank, id) order: archived tasks and tasks
    that no actor reads too, so the order is the same for every reader. Review round 3: the moved
    card is in the list when it is in this column (a reorder), so its old key counts for the
    repair trigger."""
    rank, _scope = _rank_and_scope(column.board)
    statement = select(rank, task.c.id).where(_in_column(column)).order_by(rank, task.c.id)
    return [(key, task_id) for key, task_id in (await connection.execute(statement)).all()]


async def column_order(connection: AsyncConnection, column: Column) -> list[uuid.UUID]:
    """The non-archived task IDs of the column in (rank, id) order. Packet 026: a reorder compares
    it before and after its write, so a respace or a repair that keeps the order counts as no
    change.

    Archived tasks stay in every rank calculation, but no board shows them, so they are not part
    of the comparison (Codex round 3). Tasks that some actors cannot read stay in it: the order
    that a reader with access sees can change.
    """
    rank, _scope = _rank_and_scope(column.board)
    shown = _in_column(column) & task.c.archived.is_(False)
    statement = select(task.c.id).where(shown).order_by(rank, task.c.id)
    return list((await connection.scalars(statement)).all())


async def lock_task_rows(
    connection: AsyncConnection, column: Column | None, moved: uuid.UUID
) -> list[uuid.UUID]:
    """DEC-29.4 step 4 (review round 2): lock every task row that the reorder can write, once,
    in ID order, before any UPDATE: the moved task and every task of the named column.

    The respace and the repair write rows of the column, and which rows depends on keys. Locking
    the whole column is simple and correct: the column lock already serialises every rank writer
    of the column, so the rows wait only for writes that do not take the column lock. FOR NO KEY
    UPDATE is the mode of every later UPDATE, so no lock is upgraded.
    """
    rows = task.c.id == moved
    if column is not None:
        rows = rows | _in_column(column)
    statement = select(task.c.id).where(rows).order_by(task.c.id).with_for_update(key_share=True)
    return list((await connection.scalars(statement)).all())


async def write_ranks(
    connection: AsyncConnection, column: Column, keys: list[tuple[uuid.UUID, str]]
) -> None:
    """Write new keys on the column's board, one UPDATE for each row, in task ID order.
    `lock_task_rows()` locked every one of these rows first, in ID order (DEC-29.4 step 4)."""
    if not keys:
        return
    rank, _scope = _rank_and_scope(column.board)
    statement = (
        task.update().where(task.c.id == bindparam("b_id")).values({rank.key: bindparam("b_rank")})
    )
    rows = [{"b_id": task_id, "b_rank": key} for task_id, key in sorted(keys)]
    await connection.execute(statement, rows)
