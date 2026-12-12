"""The per-recipient check and `scope_visible()` -- packet 028 AC5.

C (AC-27 rules 5 and 12): a recipient gets a frame about a task only when it can read the task
now or in its old scope. The check uses the policy functions of the REST reads (POL-01). The
tests run as the runtime role.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from access_support import World
from admin_support import DATA, LEGACY, PLATFORM
from pm.live.checks import Check, Scope, permitted
from pm.policy.actor import load_actor
from pm.policy.selectors import scope_visible
from subscription_support import INTRANET, PRIVATE, RESEARCH
from task_support import insert_task


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _results(
    runtime: AsyncEngine, world: World, name: str, checks: list[Check | None]
) -> list[bool]:
    async with runtime.connect() as connection:
        actor = await load_actor(connection, world.users[name])
        return await permitted(connection, actor, checks)


# AC5: the old scope opens an operational task to a former team member, and nothing else does
async def test_old_scope(world: World, runtime: AsyncEngine) -> None:
    moved = await insert_task(world.engine, DATA, None, created_by=world.users["admin"])
    checks: list[Check | None] = [
        Check(task=moved),  # contributor is not in Data
        Check(task=moved, old_scope=Scope(None, PLATFORM)),  # but was in Platform
        Check(task=moved, old_scope=Scope(None, LEGACY)),  # a retired team opens nothing
        None,  # a control frame
    ]
    assert await _results(runtime, world, "contributor", checks) == [False, True, False, True]
    assert await _results(runtime, world, "admin", checks) == [True, True, True, True]
    assert await _results(runtime, world, "viewer", checks) == [False, False, False, True]


# AC5: a board needs the project and project.board.read. A viewer reads no board (AC-02)
async def test_board_and_inbox(world: World, runtime: AsyncEngine) -> None:
    checks: list[Check | None] = [
        Check(board=INTRANET),
        Check(board=RESEARCH),
        Check(board=PRIVATE),
        Check(board=uuid.uuid7()),
        Check(inbox=world.users["contributor"]),
        Check(inbox=world.users["owner"]),
    ]
    assert await _results(runtime, world, "contributor", checks) == [
        True,
        True,
        False,
        False,
        True,
        False,
    ]
    assert await _results(runtime, world, "viewer", checks) == [False] * 6


# AC5: an inbox event that names a task also needs the task
async def test_inbox_with_task(world: World, runtime: AsyncEngine) -> None:
    hidden = await insert_task(world.engine, PLATFORM, PRIVATE, created_by=world.users["owner"])
    shown = await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["owner"])
    inbox = world.users["contributor"]
    checks: list[Check | None] = [Check(inbox=inbox, task=hidden), Check(inbox=inbox, task=shown)]
    assert await _results(runtime, world, "contributor", checks) == [False, True]


# AC5: scope_visible() follows visible_tasks() for project and operational scopes
async def test_scope_visible(world: World, runtime: AsyncEngine) -> None:
    scopes = [(INTRANET, DATA), (PRIVATE, PLATFORM), (None, PLATFORM), (None, DATA)]
    expected = {
        "contributor": [True, False, True, False],
        "owner": [True, True, True, False],
        "admin": [True, True, True, True],
        "viewer": [False, False, False, False],
    }
    for name, wanted in expected.items():
        async with runtime.connect() as connection:
            actor = await load_actor(connection, world.users[name])
            conditions = [
                scope_visible(actor, p, t).label(f"s{i}") for i, (p, t) in enumerate(scopes)
            ]
            row = (await connection.execute(select(*conditions))).one()
        assert [bool(item) for item in row] == wanted, name


# Round 4 (finding 3): the access query runs in batches. 1,200 task IDs, two of them readable,
# give the same results as one check each
async def test_permitted_in_batches(world: World, runtime: AsyncEngine) -> None:
    shown = await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["owner"])
    hidden = await insert_task(world.engine, PLATFORM, PRIVATE, created_by=world.users["owner"])
    missing = [uuid.uuid7() for _ in range(1200)]
    checks: list[Check | None] = [Check(task=item) for item in missing]
    checks[100] = Check(task=shown)
    checks[1100] = Check(task=hidden)
    checks[700] = Check(task=shown, old_scope=Scope(None, PLATFORM))
    results = await _results(runtime, world, "contributor", checks)
    assert [index for index, ok in enumerate(results) if ok] == [100, 700]
