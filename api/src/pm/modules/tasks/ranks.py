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
from enum import StrEnum

from fractional_indexing import generate_key_between
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task


class Board(StrEnum):
    PROJECT = "project"
    TEAM = "team"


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


async def bottom_rank(connection: AsyncConnection, column: Column) -> str:
    """A key after the last key of the whole column. Call it under the column lock.

    The whole column counts: archived tasks and tasks that the actor cannot read too, so the
    order is the same for every reader.
    """
    if column.board is Board.PROJECT:
        rank, scope = task.c.project_board_rank, task.c.project_id
    else:
        rank, scope = task.c.team_board_rank, task.c.team_id
    last = await connection.scalar(
        select(func.max(rank)).where(
            scope == column.scope_id, task.c.workflow_state == column.state
        )
    )
    key: str = generate_key_between(last, None)
    return key
