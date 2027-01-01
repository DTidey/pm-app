"""Packet 166 (I4-12b, spec 147 section e): the project archive and restore.

AC-13, AT-27: the owner with the Contributor role or an administrator (`project.archive`,
`project.restore`), in every lifecycle state (LIF-03). A user who cannot read the project gets
404, another reader 403 (AC-02, AT-38). `If-Match` holds the expected `project.revision` (CON-01).

D-04, LIF-02: the project flag is separate from the lifecycle status and from the task flags. An
archive changes the project row only: no task row, no task flag and no rank (AT-25). So its
exclusive section is short at every project size.

Decision 13 A: a restore runs in one access-change transaction. In the DEC-29.4 lock order it takes
`disclosure_revision` FOR UPDATE, re-reads the actor, locks the project row and checks
`project.restore` (AC-28 rules 1 and 2). Then it takes the column locks of both boards in key
order, then the returning task rows in ID order. Only the tasks whose own flag is clear return
(AT-26). Each goes to the bottom of its column on the project board and on its team board, in the
old relative order (AT-95 bullet 6, P ARCHITECTURE.md 5.3). Then the flag clears.

AC-25 rule 20: both bump the disclosure revision. Both write one project history entry and one
`project.archive_changed` outbox row (Decision 8). Decision 15: `Timeouts(lock="2s",
statement="10s")`, so a long shared holder gives a retryable 503 and nothing commits.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from fractional_indexing import generate_n_keys_between
from sqlalchemy import bindparam, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import PROJECT_ALREADY_ARCHIVED, PROJECT_NOT_ARCHIVED, ConflictError
from pm.live.outbox import project_archive_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_project_activity
from pm.modules.projects.grants import ACCESS_TIMEOUTS
from pm.modules.projects.models import project
from pm.modules.projects.schemas import ProjectManagerView
from pm.modules.projects.service import manager_view
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import Board, Column, lock_columns
from pm.policy.actions import Action, ProjectRecord, authorize, is_manager
from pm.policy.errors import ForbiddenError
from pm.policy.write import LockMode, WriteAuthority, bump_disclosure_revision, run_protected_write


def _refuse_no_change(row: Any, archive: bool) -> None:
    """422 for a request that changes nothing, as the task archive of packet 157."""
    if archive and row.archived:
        raise ConflictError(PROJECT_ALREADY_ARCHIVED)
    if not archive and not row.archived:
        raise ConflictError(PROJECT_NOT_ARCHIVED)


def _columns(rows: Sequence[Any]) -> set[Column]:
    """The project board column and the team board column of each returning task."""
    columns: set[Column] = set()
    for row in rows:
        state = WorkflowState(row.workflow_state)
        columns.add(Column(Board.PROJECT, row.project_id, state))
        columns.add(Column(Board.TEAM, row.team_id, state))
    return columns


def _returning(project_id: uuid.UUID) -> Any:
    """AT-26, D-04: the tasks of the project whose own archive flag is clear, in ID order."""
    columns = (
        task.c.id,
        task.c.project_id,
        task.c.team_id,
        task.c.workflow_state,
        task.c.project_board_rank,
        task.c.team_board_rank,
    )
    where = (task.c.project_id == project_id) & task.c.archived.is_(False)
    return select(*columns).where(where).order_by(task.c.id)


async def _last_key(connection: AsyncConnection, column: Column) -> str | None:
    """The last key of the whole column: archived tasks, tasks of archived projects and the
    returning tasks too, so every reader sees the same order (`ranks.bottom_rank()`)."""
    if column.board is Board.PROJECT:
        rank, scope = task.c.project_board_rank, task.c.project_id
    else:
        rank, scope = task.c.team_board_rank, task.c.team_id
    where = (scope == column.scope_id) & (task.c.workflow_state == column.state.value)
    last: str | None = await connection.scalar(select(func.max(rank)).where(where))
    return last


async def _bottom_keys(
    connection: AsyncConnection, rows: list[Any], board: Board
) -> dict[uuid.UUID, str]:
    """AT-95 bullet 6: the new key of each returning task on one board. The tasks of one column
    get keys after the last key of the column, in their old (rank, id) order."""
    by_column: dict[Column, list[Any]] = {}
    for row in rows:
        scope = row.project_id if board is Board.PROJECT else row.team_id
        column = Column(board, scope, WorkflowState(row.workflow_state))
        by_column.setdefault(column, []).append(row)
    keys: dict[uuid.UUID, str] = {}
    for column in sorted(by_column):
        members = by_column[column]
        if board is Board.PROJECT:
            members.sort(key=lambda row: (row.project_board_rank, row.id))
        else:
            members.sort(key=lambda row: (row.team_board_rank, row.id))
        fresh = generate_n_keys_between(await _last_key(connection, column), None, len(members))
        keys.update({row.id: str(key) for row, key in zip(members, fresh, strict=True)})
    return keys


async def _lock_returning(connection: AsyncConnection, project_id: uuid.UUID) -> list[Any]:
    """DEC-29.4 steps 3 and 4: the column locks of both boards in key order, then the returning
    task rows in ID order, FOR NO KEY UPDATE (the mode of the later UPDATE).

    The first read finds the columns. The exclusive `disclosure_revision` lock orders every other
    protected write after this one, so the locked read finds the same tasks."""
    seen = (await connection.execute(_returning(project_id))).all()
    columns = _columns(seen)
    await lock_columns(connection, list(columns))
    statement = _returning(project_id).with_for_update(of=task, key_share=True)
    rows = list((await connection.execute(statement)).all())
    if not _columns(rows) <= columns:
        raise RuntimeError("a returning task left the locked columns")
    return rows


async def _restore_ranks(connection: AsyncConnection, project_id: uuid.UUID) -> int:
    """Move every returning task to the bottom of its columns, one UPDATE for each row in ID
    order. Return the number of tasks."""
    rows = await _lock_returning(connection, project_id)
    if not rows:
        return 0
    project_keys = await _bottom_keys(connection, rows, Board.PROJECT)
    team_keys = await _bottom_keys(connection, rows, Board.TEAM)
    statement = (
        task.update()
        .where(task.c.id == bindparam("b_id"))
        .values(project_board_rank=bindparam("b_project"), team_board_rank=bindparam("b_team"))
    )
    values = [
        {"b_id": row.id, "b_project": project_keys[row.id], "b_team": team_keys[row.id]}
        for row in rows
    ]
    await connection.execute(statement, values)
    return len(rows)


async def _apply(
    connection: AsyncConnection, authority: WriteAuthority, project_id: uuid.UUID, archive: bool
) -> None:
    """The flag, the revision, the history entry, the bump and the outbox row."""
    actor_id = authority.actor.user_id
    await connection.execute(
        project.update()
        .where(project.c.id == project_id)
        .values(
            archived=archive,
            revision=project.c.revision + 1,  # CON-01
            updated_at=func.now(),
            updated_by=actor_id,
        )
    )
    action = ActivityAction.PROJECT_ARCHIVED if archive else ActivityAction.PROJECT_RESTORED
    await record_project_activity(
        connection, actor_id=actor_id, action=action, project_id=project_id, details={}
    )
    change = {"kind": action.value, "project_id": project_id}
    await bump_disclosure_revision(connection, authority.events, change)  # AC-25 rule 20
    project_archive_changed(authority.events, project_id, archive)


async def change_archive(
    engine: AsyncEngine, actor_id: uuid.UUID, project_id: uuid.UUID, expected: int, archive: bool
) -> ProjectManagerView:
    """Archive (`archive=True`) or restore one project. A stale `If-Match` (`expected`) gives 409
    with the current project, and nothing changes."""
    action = Action.PROJECT_ARCHIVE if archive else Action.PROJECT_RESTORE

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> ProjectManagerView:
        fresh = authority.actor
        # AC-13, AC-28 rules 1 and 2: the fresh actor and the locked row. 403 before 409 before
        # 422, the order of packet 157. The action rule then holds the flag check too.
        if not is_manager(fresh, authority.projects[project_id]):
            raise ForbiddenError()
        row = (await connection.execute(select(project).where(project.c.id == project_id))).one()
        if row.revision != expected:
            raise RevisionConflictError(await manager_view(connection, fresh, project_id))
        _refuse_no_change(row, archive)
        if not authorize(fresh, action, ProjectRecord.from_row(row)):
            raise ForbiddenError()
        if not archive:
            await _restore_ranks(connection, project_id)
        await _apply(connection, authority, project_id, archive)
        return await manager_view(connection, fresh, project_id)

    return await run_protected_write(
        engine,
        actor_id,
        {project_id: LockMode.UPDATE},
        work,
        access_change=True,
        timeouts=ACCESS_TIMEOUTS,
    )
