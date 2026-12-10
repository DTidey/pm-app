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

from access_support import World
from detail_support import DATA, FINANCE, INTRANET, PLATFORM
from lock_support import (
    ADVISORY,
    EXCLUSIVE,
    LockRecorder,
    Transaction,
    assert_dec_29_4,
    assert_lock_order,
    recording,
)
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
    TaskMove,
    TaskReorder,
    TaskUpdate,
    TaskView,
)
from pm.modules.tasks.service import create_task, move_task
from task_support import board_order, insert_task, task_row

TODO, IN_PROGRESS, DONE = WorkflowState.TODO, WorkflowState.IN_PROGRESS, WorkflowState.DONE
REVISION = "disclosure_revision"
# The first modes that pgrowlocks reports, and the advisory locks.
SHARE, UPDATE, KEY_SHARE = "For Share", "For Update", "For Key Share"
NO_KEY_UPDATE = "For No Key Update"
# The one statement with a known step 5 order gap (David, PM-40 A, 2026-12-10).
ASSIGNMENT_INSERT = "INSERT INTO task_assignment"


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


async def _assign(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> Transaction:
    created = await _new(runtime, world, "Assigned")
    recorder.clear()
    await add_assignee(runtime, await world.actor("owner"), created.id, world.users["contributor"])
    write = _only_write(recorder)
    first = [*_start(), (2, "project", INTRANET, SHARE), (4, "task", created.id, NO_KEY_UPDATE)]
    assert write.records()[:3] == first
    return write


# Not an acceptance criterion of packet 035: the fix packet of PM-40 A owns it (David, PM-44 A,
# 2026-12-10). AC2 leaves this path out. The full DEC-29.4 check fails today:
# the INSERT INTO task_assignment checks two `user` foreign keys in constraint order, not in ID
# order (ARCHITECTURE.md 4.5, step 5). A separate fix packet locks both rows first. Strict: the
# test fails as soon as the fix lands, so the mark comes off with it.
@pytest.mark.xfail(strict=True, reason="known gap, PM-40 A, separate fix packet")
async def test_assignee_add(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    assert_dec_29_4(await _assign(world, runtime, recorder))


# The current behaviour of the known gap, stated explicitly so that a change is seen. Steps 1 to
# 4 hold and nothing is upgraded. The two `user` rows come from one statement whose order is not
# fixed: this test does not claim any order for them, only which rows and which statement.
async def test_assignee_add_known_gap(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    write = await _assign(world, runtime, recorder)
    assert set(write.keys(5, "user")) == {world.users["owner"], world.users["contributor"]}
    assert [lock.table for lock in write.locks[3:]] == ["user", "user", ADVISORY]
    assert write.records()[-1] == OUTBOX[0]
    assert {lock.mode for lock in write.locks if lock.table == "user"} == {KEY_SHARE}
    assert write.upgrades == []
    (gap,) = write.unordered
    assert gap.startswith("2 user rows: " + ASSIGNMENT_INSERT), gap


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
