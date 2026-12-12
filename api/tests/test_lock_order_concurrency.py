"""Opposing writes on the same board column and task do not deadlock -- packet 035 AC5, AC6.

N-002 (DEC-37.13), DEC-29.4 (C). Two writes run in opposite request order on the same column
and task. A barrier or a hold makes them overlap at the lock steps, without sleeps. Both must
finish with no deadlock: `run_protected_write()` retries a deadlock (SQLSTATE 40P01) silently,
so a spy on its retry check records every database error. The final state must be one of the
serial results. AT-106 parts.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from typing import Any

import pytest
from psycopg import errors as pg_errors
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

import pm.modules.tasks.edit as edit_module
import pm.modules.tasks.reorder as reorder_module
import pm.modules.tasks.service as task_service
from access_support import World
from detail_support import DATA, INTRANET, PLATFORM
from pm.modules.tasks.edit import update_task
from pm.modules.tasks.enums import Board, WorkflowState
from pm.modules.tasks.errors import RevisionConflictError
from pm.modules.tasks.ranks import Column
from pm.modules.tasks.reorder import reorder_task
from pm.modules.tasks.schemas import (
    ReorderEdge,
    TaskCreate,
    TaskDrop,
    TaskMove,
    TaskReorder,
    TaskUpdate,
)
from pm.modules.tasks.service import create_task, move_task
from pm.policy import write
from task_support import OVERLAP_TIMEOUT_SECONDS, board_order, task_row
from test_admin_concurrency import _wait_for_any_lock_wait
from test_task_team_access import HOLD_SECONDS, _hold_after

TODO, IN_PROGRESS, DONE = WorkflowState.TODO, WorkflowState.IN_PROGRESS, WorkflowState.DONE
Write = Callable[[], Awaitable[Any]]


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """The runtime role, as the API uses it."""
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


def _spy_on_retries(monkeypatch: pytest.MonkeyPatch) -> list[str | None]:
    """The SQLSTATE of every database error that reaches the retry check of the write helper.
    A deadlock (40P01) or a lock timeout (55P03) would retry and then pass unseen."""
    seen: list[str | None] = []
    original = write._retryable

    def spy(error: DBAPIError) -> bool:
        seen.append(getattr(error.orig, "sqlstate", None))
        return original(error)

    monkeypatch.setattr(write, "_retryable", spy)
    return seen


class _Overlap:
    """A barrier just before the column locks (step 3) of two writes, after their revision and
    project locks, so they reach the column and task locks together.

    Round 2 (Codex finding 5): it records which write arrives, so a test can start the second
    write only after the first one waits at the barrier, and assert the arrival order. A retry
    after both passed does not wait again, so a deadlock shows in the retry spy, not as a timeout.
    """

    def __init__(self) -> None:
        self.barrier = asyncio.Barrier(2)
        self.arrived: list[asyncio.Task[Any] | None] = []
        self.first_waits = asyncio.Event()

    async def wait(self) -> None:
        if len(self.arrived) >= 2:
            return  # a retry after the overlap
        self.arrived.append(asyncio.current_task())
        self.first_waits.set()
        async with asyncio.timeout(OVERLAP_TIMEOUT_SECONDS):
            await self.barrier.wait()


def _barrier_before_columns(monkeypatch: pytest.MonkeyPatch, *modules: Any) -> _Overlap:
    overlap = _Overlap()
    for module in modules:
        original = module.lock_columns

        async def lock_after_barrier(
            connection: Any, columns: Any, original: Any = original
        ) -> None:
            await overlap.wait()
            await original(connection, columns)

        monkeypatch.setattr(module, "lock_columns", lock_after_barrier)
    return overlap


async def _new(runtime: AsyncEngine, world: World, title: str) -> uuid.UUID:
    body = TaskCreate(title=title, team_id=PLATFORM, project_id=INTRANET)
    return (await create_task(runtime, await world.actor("owner"), body)).id


async def _move(
    runtime: AsyncEngine, world: World, task_id: uuid.UUID, status: WorkflowState
) -> Any:
    row = await task_row(world.engine, task_id)
    body = TaskMove(
        status=status,
        expected_workflow_revision=row["workflow_revision"],
        expected_scope_revision=row["scope_revision"],
    )
    return await move_task(runtime, await world.actor("owner"), task_id, body)


async def _columns(world: World, *states: WorkflowState) -> dict[str, list[str]]:
    """The titles of each column on the project board and the Platform team board."""
    found = {}
    for board, scope in (("project", INTRANET), ("team", PLATFORM)):
        for state in states:
            found[f"{board}:{state.value}"] = await board_order(world.engine, board, scope, state)
    return found


async def _in_order(order: list[str], writes: Mapping[str, Write], overlap: _Overlap) -> list[Any]:
    """Start the first write and wait until it waits at the barrier. Only then start the second.
    So the request order decides the arrival order, and the test asserts it."""
    async with asyncio.timeout(2 * OVERLAP_TIMEOUT_SECONDS):
        first = asyncio.ensure_future(writes[order[0]]())
        await overlap.first_waits.wait()
        assert overlap.arrived == [first]
        second = asyncio.ensure_future(writes[order[1]]())
        results = list(await asyncio.gather(first, second))
    assert overlap.arrived == [first, second]
    return results


# AC5: two moves in opposite directions across the same two columns (A: To Do to In Progress,
# B: In Progress to To Do). Each takes both column locks on both boards. Without the key order
# this is the classic deadlock. Both serial orders give the same final columns.
@pytest.mark.parametrize("order", [["a", "b"], ["b", "a"]])
async def test_opposite_moves_across_two_columns(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, order: list[str]
) -> None:
    a, b = await _new(runtime, world, "A"), await _new(runtime, world, "B")
    await _move(runtime, world, b, IN_PROGRESS)
    retries = _spy_on_retries(monkeypatch)
    overlap = _barrier_before_columns(monkeypatch, task_service)
    moves: dict[str, Write] = {
        "a": lambda: _move(runtime, world, a, IN_PROGRESS),
        "b": lambda: _move(runtime, world, b, TODO),
    }
    cards = await _in_order(order, moves, overlap)
    assert retries == []
    assert [card.status for card in cards] == [
        IN_PROGRESS if name == "a" else TODO for name in order
    ]
    serial = {"project:todo": ["B"], "project:in_progress": ["A"]}
    serial |= {"team:todo": ["B"], "team:in_progress": ["A"]}
    assert await _columns(world, TODO, IN_PROGRESS) == serial


# AC5: a reorder in the To Do column and a move out of it, on the same column. The reorder locks
# the column, then every task row of the column (the moved card too). The move locks the column,
# then its own task row. Both serial orders give To Do [C, A] and Done [B].
@pytest.mark.parametrize("order", [["reorder", "move"], ["move", "reorder"]])
async def test_reorder_against_move_on_one_column(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, order: list[str]
) -> None:
    _a, b, c = [await _new(runtime, world, title) for title in ("A", "B", "C")]
    retries = _spy_on_retries(monkeypatch)
    overlap = _barrier_before_columns(monkeypatch, task_service, reorder_module)
    body = TaskReorder(board=Board.PROJECT, column=TODO, to=ReorderEdge.TOP)
    owner = await world.actor("owner")
    writes: dict[str, Write] = {
        "reorder": lambda: reorder_task(runtime, owner, c, body),
        "move": lambda: _move(runtime, world, b, DONE),
    }
    await _in_order(order, writes, overlap)
    assert retries == []
    columns = await _columns(world, TODO, DONE)
    assert (columns["project:todo"], columns["project:done"]) == (["C", "A"], ["B"])
    assert (columns["team:todo"], columns["team:done"]) == (["A", "C"], ["B"])


class _PidHold:
    """Run `lock_task_rows()`, record the backend PID of its transaction, then wait for
    `release`. The transaction keeps every lock that it took."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, module: Any) -> None:
        self.arrived = asyncio.Event()
        self.release = asyncio.Event()
        self.pid: int | None = None
        original = module.lock_task_rows

        async def run_then_hold(connection: Any, *args: Any) -> Any:
            result = await original(connection, *args)
            if self.pid is None:  # a retry does not hold again
                self.pid = await connection.scalar(text("SELECT pg_backend_pid()"))
                self.arrived.set()
                async with asyncio.timeout(HOLD_SECONDS):
                    await self.release.wait()
            return result

        monkeypatch.setattr(module, "lock_task_rows", run_then_hold)


async def _column_waiter(world: World, column: Column) -> tuple[int, list[int]]:
    """The backend that waits for the advisory lock of `column`, and the PIDs that block it
    (`pg_blocking_pids`). Polls for at most 10 seconds. Round 3 (Codex finding 6): it matches the
    lock key, not any advisory waiter of the database."""
    unsigned = column.lock_key & 0xFFFFFFFFFFFFFFFF
    query = text(
        "SELECT pid, pg_blocking_pids(pid) FROM pg_locks"
        " WHERE locktype = 'advisory' AND NOT granted AND objsubid = 1"
        " AND classid::bigint = :high AND objid::bigint = :low"
        " AND database = (SELECT oid FROM pg_database WHERE datname = current_database())"
    )
    params = {"high": unsigned >> 32, "low": unsigned & 0xFFFFFFFF}
    async with asyncio.timeout(HOLD_SECONDS):
        while True:
            async with world.engine.connect() as connection:
                rows = (await connection.execute(query, params)).all()
            if rows:
                ((pid, blockers),) = rows
                return pid, list(blockers)
            await asyncio.sleep(0.05)


# Packet 044 AC9: a drop between X and Y in In Progress and a reorder of Z to the top of the same
# column, on the project board. Review round 2 (Codex finding 5): the first write holds after it
# has the destination column lock and every task row of that column. Round 3 (finding 6): the
# test finds the backend that waits for the advisory lock of that column. It checks that
# `pg_blocking_pids()` names exactly the first write, then releases it. So each
# order runs in its own lock order. Both give In Progress [Z, X, A, Y] on the project board, and
# the drop puts A at the bottom of the team column (DEC-27). No deadlock and no retry.
@pytest.mark.parametrize("first", ["drop", "reorder"])
async def test_drop_against_reorder_in_destination(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    a, x, y, z = [await _new(runtime, world, title) for title in ("A", "X", "Y", "Z")]
    for task_id in (x, y, z):
        await _move(runtime, world, task_id, IN_PROGRESS)
    retries = _spy_on_retries(monkeypatch)
    held = task_service if first == "drop" else reorder_module  # each module binds the helper
    hold = _PidHold(monkeypatch, held)
    owner = await world.actor("owner")
    drop = TaskMove(
        status=IN_PROGRESS,
        expected_workflow_revision=1,
        expected_scope_revision=1,
        drop=TaskDrop(board=Board.PROJECT, before_id=x, after_id=y),
    )
    top = TaskReorder(board=Board.PROJECT, column=IN_PROGRESS, to=ReorderEdge.TOP)
    writes: dict[str, Write] = {
        "drop": lambda: move_task(runtime, owner, a, drop),
        "reorder": lambda: reorder_task(runtime, owner, z, top),
    }
    holding = asyncio.ensure_future(writes[first]())
    waiting: asyncio.Future[Any] | None = None
    try:
        async with asyncio.timeout(HOLD_SECONDS):
            await hold.arrived.wait()
        waiting = asyncio.ensure_future(writes["reorder" if first == "drop" else "drop"]())
        destination = Column(Board.PROJECT, INTRANET, IN_PROGRESS)
        second, blockers = await _column_waiter(world, destination)
        assert (second != hold.pid, blockers) == (True, [hold.pid])  # the first write blocks it
        assert not waiting.done()
        hold.release.set()
        results = await asyncio.gather(holding, waiting, return_exceptions=True)
    finally:
        hold.release.set()
        pending = [task for task in (holding, waiting) if task is not None and not task.done()]
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    assert not any(isinstance(result, BaseException) for result in results), results
    assert retries == []
    columns = await _columns(world, TODO, IN_PROGRESS)
    assert columns["project:in_progress"] == ["Z", "X", "A", "Y"]
    assert columns["team:in_progress"] == ["X", "Y", "Z", "A"]
    assert columns["project:todo"] == columns["team:todo"] == []


# AC6 (spec 025 section d3): a move and a team change of the same task, in both orders. The
# first write holds every lock up to its task row. The second must wait for a lock, then run.
# Team change first: the move gets 409 (the scope revision changed), and the task stays in To Do
# on the Data board. Move first: both succeed. Each result is the serial result of its order.
@pytest.mark.parametrize("first", ["move", "team_change"])
async def test_move_against_team_change(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    task_id = await _new(runtime, world, "Contested")
    retries = _spy_on_retries(monkeypatch)
    held = task_service if first == "move" else edit_module  # each module binds _lock_task
    hold = _hold_after(monkeypatch, held, "_lock_task")
    owner = await world.actor("owner")
    writes: dict[str, Write] = {
        "move": lambda: _move(runtime, world, task_id, IN_PROGRESS),
        "team_change": lambda: update_task(runtime, owner, task_id, 1, TaskUpdate(team_id=DATA)),
    }
    second = "team_change" if first == "move" else "move"
    holding = asyncio.ensure_future(writes[first]())
    async with asyncio.timeout(HOLD_SECONDS):
        await hold.arrived.wait()
    waiting = asyncio.ensure_future(writes[second]())
    await _wait_for_any_lock_wait(world.engine)
    assert not waiting.done()
    hold.release.set()
    results = await asyncio.gather(holding, waiting, return_exceptions=True)
    assert retries == []
    row = await task_row(world.engine, task_id)
    serial = {"move": (str(DATA), IN_PROGRESS.value), "team_change": (str(DATA), TODO.value)}
    assert (row["team_id"], row["workflow_state"]) == serial[first]
    if first == "team_change":
        assert isinstance(results[1], RevisionConflictError)
    else:
        assert not any(isinstance(result, BaseException) for result in results), results


# AC5 adversarial: the same barrier with two column locks in opposite order does deadlock. So
# the overlap of the tests above is real, and PostgreSQL reports a wrong order as 40P01.
async def test_adversarial_opposite_column_order_deadlocks(world: World) -> None:
    keys = [Column(Board.PROJECT, INTRANET, state).lock_key for state in (TODO, IN_PROGRESS)]
    barrier = asyncio.Barrier(2)
    lock = text("SELECT pg_advisory_xact_lock(:key)")

    async def take(first: int, then: int) -> None:
        async with world.engine.begin() as connection:
            await connection.execute(lock, {"key": first})
            async with asyncio.timeout(OVERLAP_TIMEOUT_SECONDS):
                await barrier.wait()
            await connection.execute(lock, {"key": then})

    results = await asyncio.gather(
        take(keys[0], keys[1]), take(keys[1], keys[0]), return_exceptions=True
    )
    errors = [result for result in results if isinstance(result, DBAPIError)]
    assert len(errors) == 1, results
    assert isinstance(errors[0].orig, pg_errors.DeadlockDetected)
