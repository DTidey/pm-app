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

from fractional_indexing import generate_key_between, generate_n_keys_between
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
# repair"). Call each of them under the column lock. `exclude` is the card that moves: its old
# key does not count.


async def rank_of(connection: AsyncConnection, column: Column, task_id: uuid.UUID) -> str | None:
    """The key of a task on the column's board, or None when the task is not in the column."""
    rank, _scope = _rank_and_scope(column.board)
    found: str | None = await connection.scalar(
        select(rank).where(_in_column(column), task.c.id == task_id)
    )
    return found


async def edge_rank(
    connection: AsyncConnection, column: Column, exclude: uuid.UUID, *, first: bool
) -> str | None:
    """The first (or last) key of the whole column, for Move to top (or bottom)."""
    rank, _scope = _rank_and_scope(column.board)
    edge = func.min(rank) if first else func.max(rank)
    found: str | None = await connection.scalar(
        select(edge).where(_in_column(column), task.c.id != exclude)
    )
    return found


async def next_rank(
    connection: AsyncConnection, column: Column, after: str, exclude: uuid.UUID
) -> str | None:
    """The smallest key of the whole column that is larger than `after`."""
    rank, _scope = _rank_and_scope(column.board)
    found: str | None = await connection.scalar(
        select(func.min(rank)).where(_in_column(column), rank > after, task.c.id != exclude)
    )
    return found


async def previous_rank(
    connection: AsyncConnection, column: Column, before: str, exclude: uuid.UUID
) -> str | None:
    """The largest key of the whole column that is smaller than `before`."""
    rank, _scope = _rank_and_scope(column.board)
    found: str | None = await connection.scalar(
        select(func.max(rank)).where(_in_column(column), rank < before, task.c.id != exclude)
    )
    return found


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


async def _write_ranks(
    connection: AsyncConnection, column: Column, keys: list[tuple[uuid.UUID, str]]
) -> None:
    """Write new keys in task ID order. `lock_task_rows()` locked every one of these rows first,
    in ID order (DEC-29.4 step 4)."""
    if not keys:
        return
    rank, _scope = _rank_and_scope(column.board)
    statement = (
        task.update().where(task.c.id == bindparam("b_id")).values({rank.key: bindparam("b_rank")})
    )
    rows = [{"b_id": task_id, "b_rank": key} for task_id, key in sorted(keys)]
    await connection.execute(statement, rows)


async def respace_run(
    connection: AsyncConnection, column: Column, key: str, exclude: uuid.UUID
) -> None:
    """ARCHITECTURE.md 5.3: respace a run of equal keys before a card is placed next to it.

    The first task of the run, in ID order, keeps the key. The others get keys between it and the
    next larger key, in ID order, so the (rank, id) order stays the same.
    """
    rank, _scope = _rank_and_scope(column.board)
    run = (
        await connection.scalars(
            select(task.c.id)
            .where(_in_column(column), rank == key, task.c.id != exclude)
            .order_by(task.c.id)
        )
    ).all()
    if len(run) < 2:
        return
    upper = await next_rank(connection, column, key, exclude)
    fresh = generate_n_keys_between(key, upper, len(run) - 1)
    await _write_ranks(connection, column, list(zip(run[1:], fresh, strict=True)))


async def needs_repair(connection: AsyncConnection, column: Column, new_key: str) -> bool:
    """True when the new key or the longest key of the column is longer than the limit."""
    if len(new_key) > RANK_REPAIR_LENGTH:
        return True
    rank, _scope = _rank_and_scope(column.board)
    longest = await connection.scalar(
        select(func.max(func.char_length(rank))).where(_in_column(column))
    )
    return longest is not None and int(longest) > RANK_REPAIR_LENGTH


async def repair_column(
    connection: AsyncConnection,
    column: Column,
    moved: uuid.UUID,
    new_key: str,
    *,
    write_moved: bool = True,
) -> str:
    """ARCHITECTURE.md 5.3 "Rank repair", inline: rewrite every key of the column in the current
    (rank, id) order, with the moved card at its new key. The visible order stays the same.

    Returns the repaired key of the moved card. Packet 044: a move writes that key in its own
    UPDATE (`write_moved=False`), so the moved row is updated once in the transaction."""
    rank, _scope = _rank_and_scope(column.board)
    rows = (
        await connection.execute(
            select(rank, task.c.id)
            .where(_in_column(column), task.c.id != moved)
            .order_by(rank, task.c.id)
        )
    ).all()
    # The new key lies strictly between its neighbours, so no other key equals it.
    order = sorted([(key, task_id) for key, task_id in rows] + [(new_key, moved)])
    fresh = generate_n_keys_between(None, None, len(order))
    keys = [(task_id, key) for (_old, task_id), key in zip(order, fresh, strict=True)]
    await _write_ranks(
        connection,
        column,
        [(task_id, key) for task_id, key in keys if write_moved or task_id != moved],
    )
    moved_key: str = next(key for task_id, key in keys if task_id == moved)
    return moved_key
