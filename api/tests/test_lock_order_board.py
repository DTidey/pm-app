"""The DEC-29.4 lock order of every write that locks a board column or a task row -- packet 035.

N-002 (DEC-37.13), Increment 2 evidence. DEC-29.4 (C): `disclosure_revision`, then project
rows, then board columns, then task rows, then other rows, then the outbox lock, and no lock
upgrade. Each test runs one write path on the runtime role and compares the locks that
PostgreSQL reports (`lock_support.LockRecorder`) with the exact list in spec 035. AT-106 parts.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

import pm.modules.tasks.assignment as assignment_module
from access_support import World
from detail_support import DATA, FINANCE, INTRANET, PLATFORM, PRIVATE
from identity_support import execute, scalar
from lock_support import (
    ADVISORY,
    EXCLUSIVE,
    LockRecorder,
    Transaction,
    assert_dec_29_4,
    assert_lock_order,
    recording,
)
from pm.auth.models import Role
from pm.live.outbox import OUTBOX_LOCK_KEY
from pm.modules.tasks.assignees import add_assignee, remove_assignee
from pm.modules.tasks.edit import update_task
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.errors import ReorderConflictError
from pm.modules.tasks.ranks import RANK_REPAIR_LENGTH, Column
from pm.modules.tasks.reorder import reorder_task
from pm.modules.tasks.schemas import (
    ReorderEdge,
    TaskCreate,
    TaskDrop,
    TaskMove,
    TaskReorder,
    TaskUpdate,
    TaskView,
)
from pm.modules.tasks.service import create_task, move_task
from pm.operator.access_change import dev_seed
from pm.operator.dev_seed import DEV_USERS, DEX_ISSUER
from pm.policy.errors import ForbiddenError, InvalidReferenceError
from task_support import board_order, insert_task, task_row
from test_operator_access import (
    DEMO_COLUMN_KEYS,
    FIXTURE_PROJECT_IDS,
    FIXTURE_TEAM_IDS,
    _damage_for_restore,
    _dev_user,
)

TODO, IN_PROGRESS, DONE = WorkflowState.TODO, WorkflowState.IN_PROGRESS, WorkflowState.DONE
REVISION = "disclosure_revision"
# The first modes that pgrowlocks reports, and the advisory locks.
SHARE, UPDATE, KEY_SHARE = "For Share", "For Update", "For Key Share"
NO_KEY_UPDATE = "For No Key Update"


@pytest.fixture
def pgrowlocks(owner_engine: Engine) -> Iterator[None]:
    """The contrib extension that the recorder reads row locks with. Dropped after the test."""
    with owner_engine.begin() as connection:
        connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS pgrowlocks")
    yield
    with owner_engine.begin() as connection:
        connection.exec_driver_sql("DROP EXTENSION IF EXISTS pgrowlocks")


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """The runtime role, as the API uses it."""
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


@pytest.fixture
def recorder(
    world: World, runtime: AsyncEngine, owner_engine: Engine, pgrowlocks: None
) -> Iterator[LockRecorder]:
    with recording(owner_engine, runtime) as found:
        yield found


async def _new(
    runtime: AsyncEngine, world: World, title: str, project: uuid.UUID | None = INTRANET
) -> TaskView:
    actor = await world.actor("owner" if project is not None else "admin")
    return await create_task(
        runtime, actor, TaskCreate(title=title, team_id=PLATFORM, project_id=project)
    )


def _columns(project: uuid.UUID | None, team: uuid.UUID, *states: WorkflowState) -> list[Any]:
    """The step 3 locks of these columns, in key order.

    The expected columns come from the fixture's boards, scopes and states. They do not come
    from `task_columns()`, the helper that the application uses to choose its locks. So a
    helper bug, for example the team ID as the project board scope, fails the test.
    """
    columns = {Column(Board.TEAM, team, state) for state in states}
    if project is not None:
        columns |= {Column(Board.PROJECT, project, state) for state in states}
    keys = sorted({column.lock_key for column in columns})
    return [(3, ADVISORY, key, EXCLUSIVE) for key in keys]


def _only_write(recorder: LockRecorder) -> Transaction:
    (write,) = recorder.writes()
    assert write.end == "commit"
    return write


def _start(mode: str = SHARE) -> list[Any]:
    return [(1, REVISION, "row", mode)]


OUTBOX = [(6, ADVISORY, OUTBOX_LOCK_KEY, EXCLUSIVE)]


def _check(write: Transaction, expected: list[Any]) -> None:
    """The DEC-29.4 checks, then the exact lock records: step, table, key and the first mode of
    every lock (round 3, Codex finding 4)."""
    assert_dec_29_4(write)
    assert write.records() == expected


# AC2 (create, project task): revision FOR SHARE, the project FOR SHARE, the To Do column of
# both boards in key order, then the foreign key rows of the new task. No existing task row.
async def test_create_project_task(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await _new(runtime, world, "Created")
    owner = world.users["owner"]
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        *_columns(INTRANET, PLATFORM, TODO),
        (5, "team", PLATFORM, KEY_SHARE),
        (5, "user", owner, KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC2 (create, operational task): no project row, the To Do column of the team board only
async def test_create_operational_task(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await _new(runtime, world, "Operational", project=None)
    expected = [
        *_start(),
        *_columns(None, PLATFORM, TODO),
        (5, "team", PLATFORM, KEY_SHARE),
        (5, "user", world.users["admin"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# Packet 045 AC5: a create with assignees locks the actor and assignee `user` rows FOR KEY SHARE
# at step 5 in ascending ID order, in one statement, after the columns and before the task
# insert. The foreign key check of the insert then adds the team row only. Both ID orders of
# actor and assignee, several assignees, and an actor who assigns themself (one row).
@pytest.mark.parametrize(
    ("actor", "people"),
    [
        ("owner", ["contributor"]),
        ("contributor", ["owner"]),
        ("contributor", ["contributor", "owner", "stranger"]),
        ("owner", ["owner"]),
    ],
    ids=["actor-lower-id", "actor-higher-id", "several", "self"],
)
async def test_create_with_assignees(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, actor: str, people: list[str]
) -> None:
    assert world.users["owner"] < world.users["contributor"]  # the ids above name a real order
    ids = [world.users[name] for name in people]
    body = TaskCreate(title="Assigned", team_id=PLATFORM, project_id=INTRANET, assignee_ids=ids)
    created = await create_task(runtime, await world.actor(actor), body)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        *_columns(INTRANET, PLATFORM, TODO),
        *[(5, "user", user_id, KEY_SHARE) for user_id in sorted({world.users[actor], *ids})],
        (5, "team", PLATFORM, KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)
    assert created.status is TODO


# Packet 045 AC5 adversarial: a create that names an ineligible person (no access to the
# restricted project) fails before the column locks. It takes no column and no `user` lock.
async def test_create_ineligible_assignee_locks_no_user(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    ids = [world.users["contributor"], world.users["stranger"]]
    body = TaskCreate(title="Refused", team_id=PLATFORM, project_id=PRIVATE, assignee_ids=ids)
    with pytest.raises(InvalidReferenceError):
        await create_task(runtime, await world.actor("owner"), body)
    (write,) = recorder.writes()
    assert write.end == "rollback"
    _check(write, [*_start(), (2, "project", PRIVATE, SHARE)])


async def _move(
    runtime: AsyncEngine, world: World, task: Any, status: WorkflowState, revision: int = 1
) -> Any:
    body = TaskMove(status=status, expected_workflow_revision=revision, expected_scope_revision=1)
    return await move_task(runtime, await world.actor("owner"), task.id, body)


# AC2 (move): the columns of the old and the new state on both boards, in key order, before the
# task row FOR NO KEY UPDATE. The later UPDATE takes no new lock: no upgrade.
async def test_move(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Moved")
    recorder.clear()
    await _move(runtime, world, created, IN_PROGRESS)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        *_columns(INTRANET, PLATFORM, TODO, IN_PROGRESS),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    assert len(_columns(INTRANET, PLATFORM, TODO, IN_PROGRESS)) == 4
    _check(_only_write(recorder), expected)


# AC2 (move out of Done, packet 023): the team row FOR SHARE comes after the task row (step 5)
async def test_move_out_of_done(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Reopened")
    done = await _move(runtime, world, created, DONE)
    recorder.clear()
    await _move(runtime, world, created, TODO, done.workflow_revision)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        *_columns(INTRANET, PLATFORM, TODO, DONE),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "team", PLATFORM, SHARE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


async def _reorder(runtime: AsyncEngine, world: World, task: Any, board: Board) -> None:
    body = TaskReorder(board=board, column=TODO, to=ReorderEdge.TOP)
    await reorder_task(runtime, await world.actor("owner"), task.id, body)


# AC2 (reorder, both boards): one column lock, then every task row of the named column in one
# statement with ORDER BY id, FOR NO KEY UPDATE. The rank UPDATE takes no new lock.
@pytest.mark.parametrize("board", [Board.PROJECT, Board.TEAM])
async def test_reorder(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, board: Board
) -> None:
    made = [await _new(runtime, world, title) for title in ("one", "two", "three")]
    recorder.clear()
    await _reorder(runtime, world, made[-1], board)
    scope = INTRANET if board is Board.PROJECT else PLATFORM
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        (3, ADVISORY, Column(board, scope, TODO).lock_key, EXCLUSIVE),
        *[(4, "task", task.id, NO_KEY_UPDATE) for task in sorted(made, key=lambda task: task.id)],
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC2 (reorder of an operational task on the project board, round 3, Codex finding 2): the task is
# on no project board, so the reorder takes no project and no column lock. It takes the revision
# FOR SHARE and the task row FOR NO KEY UPDATE, then answers 409 and rolls back.
async def test_reorder_operational_on_project_board(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    created = await _new(runtime, world, "Operational", project=None)
    recorder.clear()
    body = TaskReorder(board=Board.PROJECT, column=TODO, to=ReorderEdge.TOP)
    with pytest.raises(ReorderConflictError):
        await reorder_task(runtime, await world.actor("admin"), created.id, body)
    (write,) = recorder.writes()
    assert write.end == "rollback"
    _check(write, [*_start(), (4, "task", created.id, NO_KEY_UPDATE)])


# AC2 (reorder in a stale column, round 4, Codex finding 2): the request names To Do, a valid
# column, but the target card moved to In Progress first. The reorder locks the named column, then
# the target and every card of the named column in one ordered statement, before it sees the stale
# column. Then it answers 409 and rolls back. The target's row lock is part of the exact list.
async def test_reorder_stale_column(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    target = await _new(runtime, world, "Target")
    others = [(await _new(runtime, world, title)).id for title in ("Stays 1", "Stays 2")]
    await _move(runtime, world, target, IN_PROGRESS)
    recorder.clear()
    body = TaskReorder(board=Board.PROJECT, column=TODO, to=ReorderEdge.TOP)
    with pytest.raises(ReorderConflictError):
        await reorder_task(runtime, await world.actor("owner"), target.id, body)
    (write,) = recorder.writes()
    assert write.end == "rollback"
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        (3, ADVISORY, Column(Board.PROJECT, INTRANET, TODO).lock_key, EXCLUSIVE),
        *[(4, "task", row, NO_KEY_UPDATE) for row in sorted([target.id, *others])],
    ]
    _check(write, expected)
    assert (await task_row(world.engine, target.id))["workflow_state"] == IN_PROGRESS.value


async def _team_column(runtime: AsyncEngine, world: World, ranks: list[str]) -> list[uuid.UUID]:
    """The moved card (readable, created through the service at the bottom of the empty Platform
    To Do column), then one row for each rank, in rising ID order. The last row is in Finance
    review, a project that `owner` cannot read: an unreadable card of the same team column."""
    moved = (await _new(runtime, world, "Moved")).id
    rows = []
    for index, rank in enumerate(ranks):
        project = FINANCE if index == len(ranks) - 1 else INTRANET
        rows.append(
            await insert_task(
                world.engine,
                PLATFORM,
                project,
                title=f"Row {index}",
                rank=rank,
                created_by=world.users["admin"],
            )
        )
    return [moved, *rows]


def _reorder_locks(project: uuid.UUID, column: Column, rows: list[uuid.UUID]) -> list[Any]:
    return [
        *_start(),
        (2, "project", project, SHARE),
        (3, ADVISORY, column.lock_key, EXCLUSIVE),
        *[(4, "task", row, NO_KEY_UPDATE) for row in sorted(rows)],
        *OUTBOX,
    ]


# AC2 (reorder with a respace, round 2, Codex finding 4): the neighbour shares its key with the
# unreadable card. The respace rewrites the unreadable card, so its row must be in the one ordered
# task row statement. A lock query that skipped unreadable rows would fail the exact list.
async def test_reorder_respace(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    moved, neighbour, hidden = await _team_column(runtime, world, ["a1", "a1"])
    owner = await world.actor("owner")
    recorder.clear()
    body = TaskReorder(board=Board.TEAM, column=TODO, before_id=neighbour)
    await reorder_task(runtime, owner, moved, body)
    column = Column(Board.TEAM, PLATFORM, TODO)
    expected = _reorder_locks(INTRANET, column, [moved, neighbour, hidden])
    _check(_only_write(recorder), expected)
    assert (await task_row(world.engine, neighbour))["team_board_rank"] == "a1"
    assert (await task_row(world.engine, hidden))["team_board_rank"] != "a1"  # respaced


# AC2 (reorder with a rank repair, round 2, Codex finding 4): the unreadable card has a key longer
# than RANK_REPAIR_LENGTH, so the reorder rewrites every key of the column, the unreadable card's
# key too. Every row of the column is in the one ordered task row statement.
async def test_reorder_repair(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    long_key = "a1" + "V" * RANK_REPAIR_LENGTH
    moved, readable, hidden = await _team_column(runtime, world, ["a1", long_key])
    recorder.clear()
    body = TaskReorder(board=Board.TEAM, column=TODO, to=ReorderEdge.BOTTOM)
    await reorder_task(runtime, await world.actor("owner"), moved, body)
    column = Column(Board.TEAM, PLATFORM, TODO)
    expected = _reorder_locks(INTRANET, column, [moved, readable, hidden])
    _check(_only_write(recorder), expected)
    repaired = (await task_row(world.engine, hidden))["team_board_rank"]
    assert repaired != long_key and len(repaired) <= RANK_REPAIR_LENGTH  # repaired
    order = await board_order(world.engine, "team", PLATFORM, TODO.value)
    assert order == ["Row 0", "Row 1", "Moved"]


def _drop_locks(project: uuid.UUID, rows: list[uuid.UUID]) -> list[Any]:
    """Packet 044: a move from To Do to In Progress with a drop position. The four columns of the
    move, then the moved task and every task of the destination column on the drop board in one
    ordered statement, FOR NO KEY UPDATE. The later task row lock of the move is the same lock."""
    return [
        *_start(),
        (2, "project", project, SHARE),
        *_columns(project, PLATFORM, TODO, IN_PROGRESS),
        *[(4, "task", row, NO_KEY_UPDATE) for row in sorted(rows)],
        (5, "user", None, KEY_SHARE),
        *OUTBOX,
    ]


def _with_owner(expected: list[Any], world: World) -> list[Any]:
    return [
        (step, table, world.users["owner"], mode) if table == "user" else (step, table, key, mode)
        for step, table, key, mode in expected
    ]


async def _drop(runtime: AsyncEngine, world: World, moved: uuid.UUID, drop: TaskDrop) -> Any:
    body = TaskMove(
        status=IN_PROGRESS, expected_workflow_revision=1, expected_scope_revision=1, drop=drop
    )
    return await move_task(runtime, await world.actor("owner"), moved, body)


# Packet 044 AC8 (move with a drop position, both boards): the destination column of the drop
# board is locked row by row, after the column locks and before any UPDATE. No lock upgrade.
@pytest.mark.parametrize("board", [Board.PROJECT, Board.TEAM])
async def test_move_drop(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, board: Board
) -> None:
    moved, first, second = [(await _new(runtime, world, title)).id for title in ("M", "X", "Y")]
    for task_id in (first, second):
        body = TaskMove(status=IN_PROGRESS, expected_workflow_revision=1, expected_scope_revision=1)
        await move_task(runtime, await world.actor("owner"), task_id, body)
    recorder.clear()
    await _drop(runtime, world, moved, TaskDrop(board=board, before_id=first, after_id=second))
    expected = _with_owner(_drop_locks(INTRANET, [moved, first, second]), world)
    _check(_only_write(recorder), expected)
    scope = INTRANET if board is Board.PROJECT else PLATFORM
    assert await board_order(world.engine, board.value, scope, IN_PROGRESS.value) == ["X", "M", "Y"]


async def _progress_column(runtime: AsyncEngine, world: World, ranks: list[str]) -> list[uuid.UUID]:
    """The moved card in To Do, then one In Progress row for each rank, in rising ID order. The
    last row is in Finance review, which `owner` cannot read: an unreadable card of the Platform
    team column In Progress."""
    moved = (await _new(runtime, world, "Moved")).id
    rows = []
    for index, rank in enumerate(ranks):
        project = FINANCE if index == len(ranks) - 1 else INTRANET
        rows.append(
            await insert_task(
                world.engine,
                PLATFORM,
                project,
                title=f"Row {index}",
                rank=rank,
                state=IN_PROGRESS.value,
                created_by=world.users["admin"],
            )
        )
    return [moved, *rows]


# Packet 044 AC8 (drop with a respace): the named neighbour shares its key with an unreadable card
# of the team column. The respace rewrites that card, so its row is in the one ordered statement.
async def test_move_drop_respace(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    moved, neighbour, hidden = await _progress_column(runtime, world, ["a1", "a1"])
    recorder.clear()
    await _drop(runtime, world, moved, TaskDrop(board=Board.TEAM, before_id=neighbour))
    expected = _with_owner(_drop_locks(INTRANET, [moved, neighbour, hidden]), world)
    _check(_only_write(recorder), expected)
    assert (await task_row(world.engine, neighbour))["team_board_rank"] == "a1"
    assert (await task_row(world.engine, hidden))["team_board_rank"] != "a1"  # respaced
    order = await board_order(world.engine, "team", PLATFORM, IN_PROGRESS.value)
    assert order == ["Row 0", "Moved", "Row 1"]


# Packet 044 AC8 (drop with a rank repair): the unreadable card has a key longer than
# RANK_REPAIR_LENGTH, so the drop rewrites every key of the destination column on the drop board.
async def test_move_drop_repair(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    long_key = "a1" + "V" * RANK_REPAIR_LENGTH
    moved, readable, hidden = await _progress_column(runtime, world, ["a1", long_key])
    recorder.clear()
    await _drop(runtime, world, moved, TaskDrop(board=Board.TEAM, before_id=readable))
    expected = _with_owner(_drop_locks(INTRANET, [moved, readable, hidden]), world)
    _check(_only_write(recorder), expected)
    repaired = (await task_row(world.engine, hidden))["team_board_rank"]
    assert repaired != long_key and len(repaired) <= RANK_REPAIR_LENGTH  # repaired
    order = await board_order(world.engine, "team", PLATFORM, IN_PROGRESS.value)
    assert order == ["Row 0", "Moved", "Row 1"]


def _no_row_lock_after_tasks(write: Transaction) -> None:
    """No project or team row lock comes after the first task row lock (DEC-29.4)."""
    order = [(step, table) for step, table, _key in write.order()]
    first_task = next(index for index, (_step, table) in enumerate(order) if table == "task")
    late = [table for _step, table in order[first_task:] if table in {"project", "team"}]
    assert late == [], order


TWIN_KEY = "a1" + "V" * (RANK_REPAIR_LENGTH + 6)  # equal and too long: a respace, then a repair


# Packet 044 AC8, review round 2 (Codex finding 1): the destination team column holds two equal,
# overlong keys of two projects (Intranet refresh and Finance review). The drop respaces the run
# and repairs the column. The plan is made in memory, so each row is written once. A second write
# of a row would run its foreign key checks again and lock the Finance project and the team row
# after the task rows.
async def test_move_drop_respace_and_repair(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    moved, neighbour, twin = await _progress_column(runtime, world, [TWIN_KEY, TWIN_KEY])
    recorder.clear()
    await _drop(runtime, world, moved, TaskDrop(board=Board.TEAM, before_id=neighbour))
    write = _only_write(recorder)
    _check(write, _with_owner(_drop_locks(INTRANET, [moved, neighbour, twin]), world))
    _no_row_lock_after_tasks(write)
    order = await board_order(world.engine, "team", PLATFORM, IN_PROGRESS.value)
    assert order == ["Row 0", "Moved", "Row 1"]
    keys = [(await task_row(world.engine, row))["team_board_rank"] for row in (neighbour, twin)]
    assert all(len(key) <= RANK_REPAIR_LENGTH for key in keys)


# Packet 044 review round 2 (generalising check): the reorder had the same double write. The same
# column in To Do, with the moved card there. Each row is written once, so the exact list holds
# no project, team or user lock after the task rows.
async def test_reorder_respace_and_repair(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    moved, neighbour, twin = await _team_column(runtime, world, [TWIN_KEY, TWIN_KEY])
    recorder.clear()
    body = TaskReorder(board=Board.TEAM, column=TODO, before_id=neighbour)
    await reorder_task(runtime, await world.actor("owner"), moved, body)
    write = _only_write(recorder)
    column = Column(Board.TEAM, PLATFORM, TODO)
    _check(write, _reorder_locks(INTRANET, column, [moved, neighbour, twin]))
    _no_row_lock_after_tasks(write)
    assert await board_order(world.engine, "team", PLATFORM, TODO.value) == [
        "Row 0",
        "Moved",
        "Row 1",
    ]


# AC2 (text edit): no column lock. The project, then the task row.
async def test_text_edit(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Edited")
    recorder.clear()
    await update_task(runtime, await world.actor("owner"), created.id, 1, TaskUpdate(title="New"))
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC3 (team change, spec 025 section d3): the shared attempt takes only the revision FOR SHARE
# and rolls back. The access change then takes the revision FOR UPDATE first, then the project,
# the four columns of the new team board in key order, and the task row. The increment takes no
# new lock and upgrades nothing.
@pytest.mark.parametrize("project", [INTRANET, None])
async def test_team_change(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, project: uuid.UUID | None
) -> None:
    created = await _new(runtime, world, "Team change", project)
    actor = await world.actor("owner" if project is not None else "admin")
    recorder.clear()
    await update_task(runtime, actor, created.id, 1, TaskUpdate(team_id=DATA))
    shared, change = recorder.writes()
    assert shared.end == "rollback"
    assert shared.records() == _start(SHARE)
    new_columns = sorted(Column(Board.TEAM, DATA, state).lock_key for state in WorkflowState)
    expected = [
        *_start(UPDATE),
        *([(2, "project", project, SHARE)] if project is not None else []),
        *[(3, ADVISORY, key, EXCLUSIVE) for key in new_columns],
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "team", DATA, KEY_SHARE),
        (5, "user", actor.user_id, KEY_SHARE),
        *OUTBOX,
    ]
    assert change.end == "commit"
    _check(change, expected)


# Packet 043 AC11 (DEC-29.4): a project-link change rolls back its shared attempt, then restarts
# with disclosure_revision FOR UPDATE, the source and the destination project rows FOR SHARE in
# ID order, the four columns of the destination project board, the task row, the `user` row of
# `updated_by` and the outbox lock. Each AC-15 direction.
@pytest.mark.parametrize(
    ("source", "destination"),
    [(None, INTRANET), (INTRANET, None), (PRIVATE, INTRANET)],
    ids=["attach", "detach", "between"],
)
async def test_project_link(
    world: World,
    runtime: AsyncEngine,
    recorder: LockRecorder,
    source: uuid.UUID | None,
    destination: uuid.UUID | None,
) -> None:
    owner = await world.actor("owner")
    created = await create_task(
        runtime, owner, TaskCreate(title="Link", team_id=PLATFORM, project_id=source)
    )
    recorder.clear()
    await update_task(runtime, owner, created.id, 1, TaskUpdate(project_id=destination))
    shared, change = recorder.writes()
    assert shared.end == "rollback"
    assert shared.records() == _start(SHARE)
    projects = sorted({project for project in (source, destination) if project is not None})
    columns = (
        sorted(Column(Board.PROJECT, destination, state).lock_key for state in WorkflowState)
        if destination is not None
        else []
    )
    expected = [
        *_start(UPDATE),
        *[(2, "project", project, SHARE) for project in projects],
        *[(3, ADVISORY, key, EXCLUSIVE) for key in columns],
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", owner.user_id, KEY_SHARE),
        *OUTBOX,
    ]
    assert change.end == "commit"
    _check(change, expected)


def _assign_start(task_id: uuid.UUID) -> list[Any]:
    return [*_start(), (2, "project", INTRANET, SHARE), (4, "task", task_id, NO_KEY_UPDATE)]


# Packet 041 AC1 (PM-40 A, closes the packet 035 gap): the add locks the actor and the assignee
# `user` rows FOR KEY SHARE at step 5 in ascending ID order, in one statement, before the
# INSERT INTO task_assignment. The foreign key checks of the insert then take no new lock. Both
# ID orders of actor and assignee, and an actor who assigns themself (one row).
@pytest.mark.parametrize(
    ("actor", "assignee"),
    [("owner", "contributor"), ("contributor", "owner"), ("owner", "owner")],
    ids=["actor-lower-id", "actor-higher-id", "self"],
)
async def test_assignee_add(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, actor: str, assignee: str
) -> None:
    assert world.users["owner"] < world.users["contributor"]  # the ids above name a real order
    created = await _new(runtime, world, "Assigned")
    recorder.clear()
    target = world.users[assignee]
    _detail, added = await add_assignee(runtime, await world.actor(actor), created.id, target)
    assert added
    users = sorted({world.users[actor], target})
    expected = [
        *_assign_start(created.id),
        *[(5, "user", user_id, KEY_SHARE) for user_id in users],
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# Packet 041 AC2 adversarial: the user lock comes right before the insert. An add that inserts
# nothing takes no `user` lock: an ineligible person (a Portfolio viewer), an unknown user ID
# (both 422 and a rollback) and a person who is an assignee already (no change, no event).
@pytest.mark.parametrize("case", ["ineligible", "unknown", "existing"])
async def test_assignee_add_without_insert_locks_no_user(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, case: str
) -> None:
    created = await _new(runtime, world, "Not assigned")
    owner = await world.actor("owner")
    target = {"ineligible": world.users["viewer"], "unknown": uuid.uuid7()}.get(
        case, world.users["contributor"]
    )
    if case == "existing":
        await add_assignee(runtime, owner, created.id, target)
    recorder.clear()
    if case == "existing":
        _detail, added = await add_assignee(runtime, owner, created.id, target)
        assert not added
    else:
        with pytest.raises(InvalidReferenceError):
            await add_assignee(runtime, owner, created.id, target)
    (write,) = recorder.writes()
    assert write.end == ("commit" if case == "existing" else "rollback")
    _check(write, _assign_start(created.id))


# Packet 041 adversarial: an operational task (no project). The add skips step 2, and the `user`
# rows still come at step 5 in ascending ID order. The actor (contributor) has the higher ID.
async def test_assignee_add_operational_task(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    created = await _new(runtime, world, "Operational", project=None)
    owner, contributor = world.users["owner"], world.users["contributor"]
    actor = await world.actor("contributor")
    recorder.clear()
    _detail, added = await add_assignee(runtime, actor, created.id, owner)
    assert added
    expected = [
        *_start(),
        (4, "task", created.id, NO_KEY_UPDATE),
        *[(5, "user", user_id, KEY_SHARE) for user_id in sorted([owner, contributor])],
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# Packet 041 adversarial: the actor can read the task but has no assign right, because the task is
# archived (AC-08, LIF-01). The add answers 403 after the task row lock and before any `user`
# lock, and rolls back. (A Portfolio viewer reads no task record, so the add answers 404 first.)
async def test_assignee_add_forbidden_actor_locks_no_user(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    created = await _new(runtime, world, "Forbidden")
    async with world.engine.begin() as connection:
        archive = text("UPDATE task SET archived = true WHERE id = :t")
        await connection.execute(archive, {"t": created.id})
    owner = await world.actor("owner")
    recorder.clear()
    with pytest.raises(ForbiddenError):
        await add_assignee(runtime, owner, created.id, world.users["contributor"])
    (write,) = recorder.writes()
    assert write.end == "rollback"
    _check(write, _assign_start(created.id))


class _AfterInsert(Exception):
    """Raised by a patched step after the `task_assignment` insert."""


# Packet 041 adversarial: a failure after the insert (the activity row raises). The transaction
# rolls back after the ordered `user` locks. No assignment row stays, and the locks are gone: a
# second transaction takes both `user` rows FOR UPDATE NOWAIT.
async def test_assignee_add_failure_after_insert_releases_user_locks(
    world: World, runtime: AsyncEngine, recorder: LockRecorder, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = await _new(runtime, world, "Fails")
    owner, contributor = world.users["owner"], world.users["contributor"]

    async def fail(*_args: Any, **_kwargs: Any) -> None:
        raise _AfterInsert

    # Packet 045: the add writes its activity through the shared `assignment.py`.
    monkeypatch.setattr(assignment_module, "record_task_activity", fail)
    recorder.clear()
    with pytest.raises(_AfterInsert):
        await add_assignee(runtime, await world.actor("owner"), created.id, contributor)
    (write,) = recorder.writes()
    assert write.end == "rollback"
    users = [(5, "user", user_id, KEY_SHARE) for user_id in sorted([owner, contributor])]
    _check(write, [*_assign_start(created.id), *users])
    async with world.engine.begin() as connection:
        rows = await connection.execute(
            text('SELECT id FROM "user" WHERE id IN (:a, :b) ORDER BY id FOR UPDATE NOWAIT'),
            {"a": owner, "b": contributor},
        )
        assert [row.id for row in rows] == sorted([owner, contributor])
        count = text("SELECT count(*) FROM task_assignment WHERE task_id = :t")
        assert await connection.scalar(count, {"t": created.id}) == 0


# AC2 (assignee remove): the DELETE locks the assignment row at step 5
async def test_assignee_remove(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Unassigned")
    owner, contributor = world.users["owner"], world.users["contributor"]
    await add_assignee(runtime, await world.actor("owner"), created.id, contributor)
    recorder.clear()
    await remove_assignee(runtime, await world.actor("owner"), created.id, contributor)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "task_assignment", f"({created.id},{contributor})", "Update"),  # the DELETE
        (5, "user", owner, KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# ---- Packet 041 AC4: dev-seed through the recorder (packet 035 follow-up, Codex finding 3) ----


@pytest.fixture
def seed_recorder(
    clean_identity: Engine, owner_async_engine: AsyncEngine, pgrowlocks: None
) -> Iterator[LockRecorder]:
    """Records `dev_seed()` on the owner role, as the operator command runs it."""
    with recording(clean_identity, owner_async_engine) as found:
        yield found


async def _dev_seed(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await dev_seed(connection, DEX_ISSUER, "ops-alice")


COLUMNS_OF_DEMO = [(3, ADVISORY, key, EXCLUSIVE) for key in sorted(DEMO_COLUMN_KEYS)]


# Packet 041 AC4: the first seed on an empty database. Every profile, project, team and task is a
# new row of the transaction, so the recorder sees no row lock on it. The exact records: the
# revision FOR UPDATE, the 14 demo column locks in key order, the outbox lock. No upgrade.
async def test_dev_seed_seed_lock_modes(
    owner_async_engine: AsyncEngine, seed_recorder: LockRecorder
) -> None:
    await _dev_seed(owner_async_engine)
    (write,) = seed_recorder.writes()
    assert write.end == "commit"
    _check(write, [*_start(UPDATE), *COLUMNS_OF_DEMO, *OUTBOX])


# Packet 041 AC4: a restore run on existing projects, teams and profiles. The exact records with
# their first modes: the revision FOR UPDATE, the 8 fixture projects FOR KEY SHARE, the 14 column
# locks, the 4 synthetic profiles FOR UPDATE, the 3 fixture teams FOR KEY SHARE, the outbox lock.
# The role writes and the foreign key checks of the restored rows upgrade no row lock.
async def test_dev_seed_restore_lock_modes(
    clean_identity: Engine, owner_async_engine: AsyncEngine, seed_recorder: LockRecorder
) -> None:
    await _dev_seed(owner_async_engine)
    _damage_for_restore(clean_identity)
    for name, role in (("admin", Role.CONTRIBUTOR), ("owner", Role.PORTFOLIO_VIEWER)):
        sql = 'UPDATE "user" SET role = :role WHERE id = :id'
        execute(clean_identity, sql, role=role.value, id=_dev_user(clean_identity, name))
    profiles = sorted(_dev_user(clean_identity, name) for name in DEV_USERS)
    seed_recorder.clear()
    await _dev_seed(owner_async_engine)
    (write,) = seed_recorder.writes()
    assert write.end == "commit"
    expected = [
        *_start(UPDATE),
        *[(2, "project", key, KEY_SHARE) for key in FIXTURE_PROJECT_IDS],
        *COLUMNS_OF_DEMO,
        *[(5, "user", key, UPDATE) for key in profiles],
        *[(5, "team", key, KEY_SHARE) for key in FIXTURE_TEAM_IDS],
        *OUTBOX,
    ]
    _check(write, expected)
    roles = {name: _role(clean_identity, name) for name in ("admin", "owner")}
    assert roles == {"admin": "service_administrator", "owner": "contributor"}  # restored


def _role(engine: Engine, name: str) -> str:
    return str(scalar(engine, 'SELECT role FROM "user" WHERE id = :id', id=_dev_user(engine, name)))


# ---- AC4: the recorder itself fails on a wrong order, an upgrade and an unordered statement ----


async def _raw(engine: AsyncEngine, *statements: str, **ids: Any) -> None:
    async with engine.begin() as connection:
        for statement in statements:
            await connection.execute(text(statement), ids)


async def _two_tasks(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> tuple[uuid.UUID, uuid.UUID]:
    """Two task rows in ID order. The setup transactions are not part of the record."""
    low, high = sorted([(await _new(runtime, world, "a")).id, (await _new(runtime, world, "b")).id])
    recorder.clear()
    return low, high


@pytest.fixture
def owner_recorder(world: World, owner_engine: Engine, pgrowlocks: None) -> Iterator[LockRecorder]:
    with recording(owner_engine, world.engine) as found:
        yield found


TASK_FOR_UPDATE = "SELECT id FROM task WHERE id = :{name} FOR NO KEY UPDATE"


# AC4 adversarial: a project row after a task row breaks the step order
async def test_recorder_fails_on_project_after_task(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder
) -> None:
    low, _high = await _two_tasks(world, runtime, owner_recorder)
    await _raw(
        world.engine,
        TASK_FOR_UPDATE.format(name="low"),
        "SELECT id FROM project WHERE id = :project FOR SHARE",
        low=low,
        project=INTRANET,
    )
    (write,) = owner_recorder.transactions
    assert write.order() == [(4, "task", low), (2, "project", INTRANET)]
    with pytest.raises(AssertionError):
        assert_dec_29_4(write)


# AC4 adversarial: two task rows in falling ID order, and a column lock after a task row
async def test_recorder_fails_on_key_order(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder
) -> None:
    low, high = await _two_tasks(world, runtime, owner_recorder)
    column = Column(Board.PROJECT, INTRANET, TODO).lock_key
    await _raw(
        world.engine,
        TASK_FOR_UPDATE.format(name="high"),
        TASK_FOR_UPDATE.format(name="low"),
        low=low,
        high=high,
    )
    await _raw(
        world.engine,
        TASK_FOR_UPDATE.format(name="low"),
        "SELECT pg_advisory_xact_lock(:key)",
        low=low,
        key=column,
    )
    falling, late_column = owner_recorder.transactions
    assert falling.order() == [(4, "task", high), (4, "task", low)]
    assert late_column.order() == [(4, "task", low), (3, ADVISORY, column)]
    for write in (falling, late_column):
        with pytest.raises(AssertionError):
            assert_dec_29_4(write)


# AC4 adversarial: FOR SHARE, then UPDATE of the same row, is an upgrade. This is the upgrade
# that packet 036 avoids for the revision row, and the one DEC-29.4 forbids for a task row.
@pytest.mark.parametrize(
    ("first", "then"),
    [
        (
            "SELECT value FROM disclosure_revision FOR SHARE",
            "UPDATE disclosure_revision SET value = value + 1",
        ),
        (
            "SELECT id FROM task WHERE id = :low FOR SHARE",
            "UPDATE task SET title = 'upgraded' WHERE id = :low",
        ),
    ],
)
async def test_recorder_fails_on_upgrade(
    world: World, runtime: AsyncEngine, owner_recorder: LockRecorder, first: str, then: str
) -> None:
    low, _high = await _two_tasks(world, runtime, owner_recorder)
    await _raw(world.engine, first, then, low=low)
    (write,) = owner_recorder.transactions
    assert_lock_order(write.order())  # the order alone is fine
    assert [(old, new) for _table, _key, old, new in write.upgrades] == [
        ("For Share", "No Key Update")
    ]
    with pytest.raises(AssertionError):
        assert_dec_29_4(write)


TWO_ROWS = "SELECT task.id FROM task WHERE task.id IN (:low, :high)"


# AC4 adversarial (round 2, Codex finding 2): one statement that locks two task rows has a fixed
# ID order only with a top-level ascending sort on the ID alone. A missing sort, DESC, another
# leading key and a sort inside a subquery are each reported. The last case is the good form.
@pytest.mark.parametrize(
    ("statement", "reported"),
    [
        (f"{TWO_ROWS} FOR NO KEY UPDATE", True),
        (f"{TWO_ROWS} ORDER BY task.id DESC FOR NO KEY UPDATE", True),
        (f"{TWO_ROWS} ORDER BY task.title, task.id FOR NO KEY UPDATE", True),
        (
            "SELECT task.id FROM task WHERE task.id IN"
            f" ({TWO_ROWS} ORDER BY task.id) FOR NO KEY UPDATE",
            True,
        ),
        (f"{TWO_ROWS} ORDER BY task.id FOR NO KEY UPDATE", False),
    ],
    ids=["no-sort", "desc", "other-key-first", "subquery-sort", "ascending-id"],
)
async def test_recorder_requires_ascending_id_sort(
    world: World,
    runtime: AsyncEngine,
    owner_recorder: LockRecorder,
    statement: str,
    reported: bool,
) -> None:
    low, high = await _two_tasks(world, runtime, owner_recorder)
    await _raw(world.engine, statement, low=low, high=high)
    (write,) = owner_recorder.transactions
    assert write.keys(4, "task") == [low, high] or reported
    assert len(write.unordered) == (1 if reported else 0), write.unordered
    if reported:
        with pytest.raises(AssertionError):
            assert_dec_29_4(write)
    else:
        assert_dec_29_4(write)
