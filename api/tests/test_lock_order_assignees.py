"""Concurrent assignee adds and a stronger `user` row lock do not deadlock -- packet 041 AC3.
Packet 045 AC6: a create with an assignee against a membership removal.

DEC-29.4 (C), ARCHITECTURE.md 4.5 step 5. Two assignee adds with opposite actor and assignee
IDs meet at a barrier right before their `user` row locks. The only write that takes a `user`
row in a mode that conflicts with FOR KEY SHARE is an operator command (`lock_profiles()`,
FOR UPDATE). It holds `disclosure_revision` FOR UPDATE first, so it is ordered with every add at
step 1. No sleeps: barriers and holds. The retry spy of packet 035 sees every database error.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable, Coroutine, Mapping
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

import pm.auth.identity as identity
import pm.modules.memberships.service as memberships_service
import pm.modules.tasks.assignees as assignees
import pm.modules.tasks.service as task_service
from access_support import TEST_ISSUER, World, value
from detail_support import INTRANET, PLATFORM
from pm.auth.bootstrap import BootstrapOutcome
from pm.modules.memberships.service import remove_member
from pm.modules.tasks.assignees import add_assignee
from pm.modules.tasks.schemas import TaskCreate
from pm.modules.tasks.service import create_task
from pm.operator.access_change import admin_bootstrap
from pm.policy.errors import InvalidReferenceError
from task_support import OVERLAP_TIMEOUT_SECONDS
from test_lock_order_concurrency import _Overlap, _spy_on_retries
from test_task_team_access import HOLD_SECONDS, Hold

# A write factory: a task group needs a coroutine, and each call makes a new one.
Write = Callable[[], Coroutine[Any, Any, Any]]


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """The runtime role, as the API uses it."""
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _new(runtime: AsyncEngine, world: World, title: str) -> uuid.UUID:
    body = TaskCreate(title=title, team_id=PLATFORM, project_id=INTRANET)
    return (await create_task(runtime, await world.actor("owner"), body)).id


async def _assignees(world: World, task_id: uuid.UUID) -> list[uuid.UUID]:
    found = await value(
        world.engine,
        "SELECT coalesce(json_agg(user_id ORDER BY user_id), '[]') FROM task_assignment"
        " WHERE task_id = :t",
        t=task_id,
    )
    return [uuid.UUID(item) for item in found]


def _barrier_before_insert(monkeypatch: pytest.MonkeyPatch) -> _Overlap:
    """A barrier before `_insert()`: each add holds the revision, the project and its task row,
    and has not yet locked a `user` row. A retry after the overlap does not wait again."""
    overlap = _Overlap()
    original = assignees._insert

    async def insert_after_barrier(*args: Any) -> bool:
        await overlap.wait()
        return bool(await original(*args))

    monkeypatch.setattr(assignees, "_insert", insert_after_barrier)
    return overlap


async def _in_order(order: list[str], writes: Mapping[str, Write], overlap: _Overlap) -> list[Any]:
    """The packet 035 `_in_order()` in a task group (round 3, Codex nit 1). Start the first write,
    wait until it waits at the barrier, then start the second. A failure cancels and joins both."""
    async with asyncio.timeout(2 * OVERLAP_TIMEOUT_SECONDS), asyncio.TaskGroup() as group:
        first = group.create_task(writes[order[0]]())
        await overlap.first_waits.wait()
        assert overlap.arrived == [first]
        second = group.create_task(writes[order[1]]())
    assert overlap.arrived == [first, second]
    return [first.result(), second.result()]


# AC3: A (owner, the lower ID) adds the contributor to task 1. B (contributor, the higher ID) adds
# the owner to task 2. Both lock the same two `user` rows at step 5, from opposite ends. Both
# request orders. Each add succeeds once, with no database error, and each task has its one
# assignee: the serial result of either order.
@pytest.mark.parametrize("order", [["a", "b"], ["b", "a"]])
async def test_opposite_assignee_adds(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, order: list[str]
) -> None:
    owner, contributor = world.users["owner"], world.users["contributor"]
    assert owner < contributor
    one, two = await _new(runtime, world, "One"), await _new(runtime, world, "Two")
    retries = _spy_on_retries(monkeypatch)
    overlap = _barrier_before_insert(monkeypatch)
    owner_actor, contributor_actor = await world.actor("owner"), await world.actor("contributor")
    writes: dict[str, Write] = {
        "a": lambda: add_assignee(runtime, owner_actor, one, contributor),
        "b": lambda: add_assignee(runtime, contributor_actor, two, owner),
    }
    results = await _in_order(order, writes, overlap)
    assert retries == []
    assert [added for _detail, added in results] == [True, True]
    assert await _assignees(world, one) == [contributor]
    assert await _assignees(world, two) == [owner]


async def _bootstrap(world: World) -> BootstrapOutcome:
    """`admin-bootstrap` of the contributor, on the owner role like the operator command."""
    async with world.engine.begin() as connection:
        return await admin_bootstrap(connection, TEST_ISSUER, "contributor", "ops-alice")


class _PidHold(Hold):
    """A hold that also records the backend PID of the holding transaction (round 2, Codex
    finding 2), so the test can wait for a backend that this one blocks."""

    pid: int | None = None


def _hold_after_with_pid(monkeypatch: pytest.MonkeyPatch, module: Any, name: str) -> _PidHold:
    """Patch `module.name(connection, ...)` to run, record the PID, then wait for `release`."""
    hold = _PidHold()
    original = getattr(module, name)

    async def run_then_hold(connection: AsyncConnection, *args: Any) -> Any:
        result = await original(connection, *args)
        driver = (await connection.get_raw_connection()).driver_connection
        assert driver is not None
        hold.pid = int(driver.info.backend_pid)
        hold.arrived.set()
        async with asyncio.timeout(HOLD_SECONDS):
            await hold.release.wait()
        return result

    monkeypatch.setattr(module, name, run_then_hold)
    return hold


BLOCKED_BY = "SELECT count(*) FROM pg_stat_activity WHERE :pid = ANY(pg_blocking_pids(pid))"


async def _wait_until_blocked_by(engine: AsyncEngine, pid: int) -> None:
    """Wait until some backend waits for a lock that the backend `pid` holds, at most 10 s."""
    for _ in range(200):
        async with engine.connect() as connection:
            if await connection.scalar(text(BLOCKED_BY), {"pid": pid}):
                return
        await asyncio.sleep(0.05)  # a poll interval, not an ordering sleep
    raise AssertionError(f"no backend waited for a lock of backend {pid}")


async def _ordered(world: World, hold: _PidHold, first: Write, second: Write) -> list[Any]:
    """`first` runs to its hold. `second` starts and must wait for a lock of `first`. Then
    `first` commits. Round 3 (Codex nit 1): the task group cancels and joins both writes on every
    exit, so a failed wait or assertion leaves no open transaction for the fixture teardown."""
    async with asyncio.TaskGroup() as group:
        holding = group.create_task(first())
        async with asyncio.timeout(HOLD_SECONDS):
            await hold.arrived.wait()
        assert hold.pid is not None
        waiting = group.create_task(second())
        await _wait_until_blocked_by(world.engine, hold.pid)
        assert not waiting.done()
        hold.release.set()
    return [holding.result(), waiting.result()]


# AC3: an assignee add and `admin-bootstrap` of the assignee, in both orders. Add first: the add
# holds its `user` locks and its insert, and the bootstrap waits for `disclosure_revision`.
# Bootstrap first: it holds the revision FOR UPDATE and the contributor's row FOR UPDATE, and the
# add waits for the revision. Both finish with no database error. The final state is the serial
# result: the contributor is an assignee and an administrator, and the revision went up by one.
@pytest.mark.parametrize("first", ["add", "bootstrap"])
async def test_assignee_add_against_bootstrap(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    task_id = await _new(runtime, world, "Contested")
    contributor = world.users["contributor"]
    revision = await value(world.engine, "SELECT value FROM disclosure_revision")
    retries = _spy_on_retries(monkeypatch)
    owner = await world.actor("owner")

    def add() -> Coroutine[Any, Any, Any]:
        return add_assignee(runtime, owner, task_id, contributor)

    def bootstrap() -> Coroutine[Any, Any, Any]:
        return _bootstrap(world)

    if first == "add":
        hold = _hold_after_with_pid(monkeypatch, assignees, "_insert")
        (_detail, added), outcome = await _ordered(world, hold, add, bootstrap)
    else:
        hold = _hold_after_with_pid(monkeypatch, identity, "lock_profiles")
        outcome, (_detail, added) = await _ordered(world, hold, bootstrap, add)
    assert retries == []
    assert added
    assert outcome is BootstrapOutcome.PROMOTED
    assert await _assignees(world, task_id) == [contributor]
    role = await value(world.engine, 'SELECT role FROM "user" WHERE id = :u', u=contributor)
    assert role == "service_administrator"
    assert await value(world.engine, "SELECT value FROM disclosure_revision") == revision + 1


async def _platform_members(world: World) -> list[uuid.UUID]:
    found = await value(
        world.engine,
        "SELECT coalesce(json_agg(user_id ORDER BY user_id), '[]') FROM team_membership"
        " WHERE team_id = :t",
        t=PLATFORM,
    )
    return [uuid.UUID(item) for item in found]


# Packet 045 AC6: an operational create that names a Platform member as assignee, and the
# removal of that member from Platform (an access change), in both orders. Create first: the
# create holds `disclosure_revision` FOR SHARE and its `user` locks, and the removal waits for
# the revision. Removal first: it holds the revision FOR UPDATE, and the create waits for it,
# then finds the person ineligible (AC-17). No database error reaches the retry check. Each
# result is the serial result of its order.
@pytest.mark.parametrize("first", ["create", "removal"])
async def test_create_with_assignee_against_member_removal(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = world.users["owner"]
    assert owner in await _platform_members(world)
    revision = await value(world.engine, "SELECT value FROM disclosure_revision")
    retries = _spy_on_retries(monkeypatch)
    creator, admin = await world.actor("contributor"), await world.actor("admin")
    body = TaskCreate(title="Contested create", team_id=PLATFORM, assignee_ids=[owner])

    async def create() -> Any:
        try:
            return await create_task(runtime, creator, body)
        except InvalidReferenceError as error:
            return error

    def removal() -> Coroutine[Any, Any, Any]:
        return remove_member(runtime, admin, PLATFORM, owner)

    if first == "create":
        hold = _hold_after_with_pid(monkeypatch, task_service, "lock_users")
        created, _removed = await _ordered(world, hold, create, removal)
        assert await _assignees(world, created.id) == [owner]
    else:
        hold = _hold_after_with_pid(monkeypatch, memberships_service, "bump_disclosure_revision")
        _removed, created = await _ordered(world, hold, removal, create)
        assert isinstance(created, InvalidReferenceError)
        titles = await value(
            world.engine, "SELECT count(*) FROM task WHERE title = :t", t="Contested create"
        )
        assert titles == 0
    assert retries == []
    assert owner not in await _platform_members(world)
    assert await value(world.engine, "SELECT value FROM disclosure_revision") == revision + 1
