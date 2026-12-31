"""Packet 157 (I4-12a, spec 147 section e): the task archive and restore.

AC-14 and AC-17: a Contributor or administrator who can read the task, in every lifecycle state
(LIF-03). A Portfolio viewer reads no task record (AC-02), so a viewer and a user who cannot
read the task get the 404 of a missing task. `If-Match` holds the expected `scope_revision`
(CON-01).

AC-25 rule 20: each write is an access change. It takes `disclosure_revision` FOR UPDATE first and
bumps it in the same transaction, with `Timeouts(lock="2s", statement="10s")` (DEC-62.15). Lock
order (DEC-29.4): `disclosure_revision`, the project row FOR SHARE, the board columns of a restore
in key order, then the task row.

D-04, LIF-02: the archive flag of the task is separate from its state and from the project flag.
An archive keeps the ranks. A restore with an unarchived parent puts the task at the bottom of its
column on each board where it returns (AT-95.14, DEC-50.4, P ARCHITECTURE.md 5.3). A restore inside
an archived project clears the flag only: the task enters no board and its ranks stay (AT-26).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import TASK_ALREADY_ARCHIVED, TASK_NOT_ARCHIVED, ConflictError
from pm.live.enums import Change, EventType
from pm.live.outbox import OutboxEvents, boards, column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_task_activity
from pm.modules.tasks.detail import read_detail
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.models import task
from pm.modules.tasks.ranks import Board, Column, bottom_rank, lock_columns, task_columns
from pm.modules.tasks.schemas import TaskDetail
from pm.modules.tasks.service import _lock_task, _read_row
from pm.policy.actions import Action, ProjectRecord, TaskRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.write import (
    LockMode,
    Timeouts,
    WriteAuthority,
    bump_disclosure_revision,
    lock_projects,
    run_protected_write,
)

# DEC-62.15: every access-change write of Increment 4.
ARCHIVE_TIMEOUTS = Timeouts(lock="2s", statement="10s")
ARCHIVE_FIELDS = ["archived"]  # the `fields` of `task.changed {archive}`


def _entry_columns(seen: Any, parent: ProjectRecord | None) -> list[Column]:
    """The columns where a restored task returns: its team board, and its project board when the
    project is not archived. None inside an archived project (LIF-02, AT-26)."""
    if parent is not None and parent.archived:
        return []
    state = {WorkflowState(seen.workflow_state)}
    return task_columns(seen.project_id, seen.team_id, state)


async def _restore_ranks(connection: AsyncConnection, columns: list[Column]) -> dict[str, Any]:
    """AT-95.14: the bottom of the column on each board, under the column locks."""
    values: dict[str, Any] = {}
    for column in columns:
        rank = await bottom_rank(connection, column)
        key = "project_board_rank" if column.board is Board.PROJECT else "team_board_rank"
        values[key] = rank
    return values


def _check(fresh: Actor, locked: Any, parent: ProjectRecord | None, action: Action) -> None:
    """AC-14, AC-17: 403 without the authority."""
    record = TaskRecord(locked.id, locked.team_id, locked.archived, parent)
    if not authorize(fresh, action, record):
        raise ForbiddenError()


def _refuse_no_change(locked: Any, archive: bool) -> None:
    """422 for a request that changes nothing, the pattern of `rag_unchanged` (packet 154)."""
    if archive and locked.archived:
        raise ConflictError(TASK_ALREADY_ARCHIVED)
    if not archive and not locked.archived:
        raise ConflictError(TASK_NOT_ARCHIVED)


def _live_events(events: OutboxEvents, locked: Any, archive: bool, columns: list[Column]) -> None:
    """DEC-29.1: an archive leaves the boards of the task (`task.left_board`). Spec 147 section h:
    a restore gives `column.changed {archive}` on each board where the task returns. Both give
    `task.changed {archive}` on the task page. The hub maps the project board events to the
    project page counts (packet 153).

    A restore inside an archived project enters no board, but it changes the counts of the project
    (`counted_project_tasks()` reads the task flag only). So it gives `column.changed {archive}` on
    the project board alone: the counts mapping turns it into the counts frame of the project page,
    and the empty board of an archived project (D-06) only reads its columns again."""
    if archive:
        payload = {
            "task_id": locked.id,
            "project_id": locked.project_id,
            "team_id": locked.team_id,
            "boards": boards(locked.project_id),
        }
        events.add(EventType.TASK_LEFT_BOARD, payload)
    elif columns:
        entered = sorted({column.board.value for column in columns})
        column_changed(events, locked, locked.workflow_state, Change.ARCHIVE, on=entered)
    elif locked.project_id is not None:
        column_changed(
            events, locked, locked.workflow_state, Change.ARCHIVE, on=[Board.PROJECT.value]
        )
    task_changed(events, locked, Change.ARCHIVE, ARCHIVE_FIELDS)


async def _apply(
    connection: AsyncConnection,
    authority: WriteAuthority,
    locked: Any,
    archive: bool,
    columns: list[Column],
) -> None:
    """Write the flag, the ranks of a restore, the activity, the bump and the live events."""
    values: dict[str, Any] = await _restore_ranks(connection, columns) if not archive else {}
    actor = authority.actor
    await connection.execute(
        task.update()
        .where(task.c.id == locked.id)
        .values(
            archived=archive,
            scope_revision=task.c.scope_revision + 1,  # CON-01: an archive change is a scope change
            change_revision=task.c.change_revision + 1,  # DEC-45.9
            updated_at=func.now(),
            updated_by=actor.user_id,
            **values,
        )
    )
    action = ActivityAction.TASK_ARCHIVED if archive else ActivityAction.TASK_RESTORED
    await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=action,
        task_id=locked.id,
        project_id=locked.project_id,
        details={},
    )
    change = {
        "kind": action.value,
        "task_id": locked.id,
        "project_id": locked.project_id,
        "team_id": locked.team_id,
    }
    await bump_disclosure_revision(connection, authority.events, change)  # AC-25 rule 20
    _live_events(authority.events, locked, archive, columns)


async def change_archive(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, expected: int, archive: bool
) -> TaskDetail:
    """Archive (`archive=True`) or restore one task. A stale `If-Match` (`expected`) gives 409 with
    the current detail, and nothing changes."""
    action = Action.TASK_ARCHIVE if archive else Action.TASK_RESTORE

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TaskDetail:
        fresh = authority.actor
        # AC-02 (AT-27.10, AT-38.36): a Portfolio viewer reads no task, so the read gives the 404
        # of a missing task. The exclusive `disclosure_revision` lock orders this read after every
        # committed write.
        seen = await _read_row(connection, fresh, task_id)
        parent = None
        if seen.project_id is not None:
            locked_projects = await lock_projects(
                connection, fresh, {seen.project_id: LockMode.SHARE}
            )
            parent = locked_projects[seen.project_id]
        columns = [] if archive or not seen.archived else _entry_columns(seen, parent)
        await lock_columns(connection, columns)
        locked = await _lock_task(connection, fresh, task_id)
        _check(fresh, locked, parent, action)
        if locked.scope_revision != expected:
            raise RevisionConflictError(await read_detail(connection, fresh, task_id))
        _refuse_no_change(locked, archive)
        await _apply(connection, authority, locked, archive, columns)
        return await read_detail(connection, fresh, task_id)

    return await run_protected_write(
        engine, actor.user_id, {}, work, access_change=True, timeouts=ARCHIVE_TIMEOUTS
    )
