"""The event collector and the commit step of `run_protected_write()` -- packet 026 AC2.

ARCHITECTURE.md 6.2 and DEC-37.10 (C): just before the commit, SET CONSTRAINTS ALL IMMEDIATE,
the outbox advisory lock with a 2-second lock_timeout, one INSERT per event with pos from
`outbox_pos` in the order raised, then NOTIFY outbox. No events: no lock. The tests call the
helper on the runtime role.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import World, value
from outbox_support import (
    highest_pos,
    listener,
    outbox_after,
    received,
    running_hub,
    tag_of,
    tagged,
)
from pm.live import outbox as outbox_module
from pm.live.enums import EventType
from pm.live.hub import HubEvent
from pm.live.outbox import OUTBOX_LOCK_KEY, OutboxEvents
from pm.policy import write
from pm.policy.errors import NotFoundError, WriteRetryExhaustedError
from pm.policy.write import WriteAuthority, run_protected_write


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


def _record(engine: AsyncEngine) -> list[str]:
    statements: list[str] = []

    def before(_conn: Any, _cursor: Any, statement: str, *_: Any) -> None:
        statements.append(" ".join(statement.split()))

    event.listen(engine.sync_engine, "before_cursor_execute", before)
    return statements


def _adds(*names: str) -> Any:
    async def work(_connection: AsyncConnection, authority: WriteAuthority) -> None:
        for name in names:
            authority.events.add(EventType.TASK_CHANGED, tagged(name))

    return work


# AC2: the events commit in the order raised, with rising pos, and one NOTIFY outbox
async def test_events_commit_in_order(
    world: World, runtime: AsyncEngine, identity_urls: tuple[str, str]
) -> None:
    start = await highest_pos(world.engine)
    async with listener(identity_urls[0], "outbox") as listening:
        await run_protected_write(runtime, world.users["owner"], {}, _adds("a", "b", "c"))
        assert await received(listening) == [("outbox", "")]
    rows = await outbox_after(world.engine, start)
    assert [tag_of(row["payload"]) for row in rows] == ["a", "b", "c"]
    positions = [row["pos"] for row in rows]
    assert positions == sorted(positions) and len(set(positions)) == 3


# AC2 (DEC-37.10): the commit step is the last part of the transaction, in the documented order
async def test_commit_step_order(world: World, runtime: AsyncEngine) -> None:
    statements = _record(runtime)
    await run_protected_write(runtime, world.users["owner"], {}, _adds("a", "b"))
    tail = statements[-6:]
    assert tail[0] == "SET CONSTRAINTS ALL IMMEDIATE"
    assert tail[1] == "SET LOCAL lock_timeout = '2s'"
    assert tail[2].startswith("SELECT pg_advisory_xact_lock(")
    inserts = tail[3:5]
    assert all(s.startswith("INSERT INTO outbox") and "nextval('outbox_pos')" in s for s in inserts)
    assert tail[5].startswith("SELECT pg_notify(")


# AC2 (DEC-37.10): a write with no events takes no outbox lock and sends no notification
async def test_no_events_no_lock(
    world: World, runtime: AsyncEngine, identity_urls: tuple[str, str]
) -> None:
    start = await highest_pos(world.engine)
    statements = _record(runtime)
    async with listener(identity_urls[0], "outbox") as listening:
        await run_protected_write(runtime, world.users["owner"], {}, _adds())
        assert await received(listening) == []
    assert not any("pg_advisory" in s or "pg_notify" in s or "outbox" in s for s in statements)
    assert await outbox_after(world.engine, start) == []


# AC2 (AT-120 groundwork): a rejected write after its events writes no row and wakes nobody
async def test_rejected_write_writes_nothing(
    world: World, runtime: AsyncEngine, identity_urls: tuple[str, str]
) -> None:
    async def add_then_refuse(connection: AsyncConnection, authority: WriteAuthority) -> None:
        await _adds("refused")(connection, authority)
        raise NotFoundError()

    start = await highest_pos(world.engine)
    async with listener(identity_urls[0], "outbox") as listening:
        with pytest.raises(NotFoundError):
            await run_protected_write(runtime, world.users["owner"], {}, add_then_refuse)
        assert await received(listening) == []
    assert await outbox_after(world.engine, start) == []


# AC2 adversarial: a disabled actor fails before the work, so nothing is collected or written
async def test_disabled_actor_writes_nothing(world: World, runtime: AsyncEngine) -> None:
    start = await highest_pos(world.engine)
    with pytest.raises(NotFoundError):
        await run_protected_write(runtime, world.users["suspended"], {}, _adds("never"))
    assert await outbox_after(world.engine, start) == []


# AC2 adversarial: a retried attempt does not keep the events of the failed attempt. Attempt 1
# times out on a row lock after it collected its event. Only attempt 2's event commits.
async def test_retry_keeps_only_last_attempt(world: World, runtime: AsyncEngine) -> None:
    attempts: list[int] = []
    blocker = await world.engine.connect()
    start = await highest_pos(world.engine)
    try:
        await blocker.begin()
        await blocker.execute(text("SELECT id FROM team ORDER BY id LIMIT 1 FOR UPDATE"))

        async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
            attempts.append(1)
            authority.events.add(EventType.TASK_CHANGED, tagged(f"attempt {len(attempts)}"))
            if len(attempts) == 1:
                await connection.execute(text("SET LOCAL lock_timeout = '100ms'"))
            else:
                await blocker.rollback()
            await connection.execute(text("SELECT id FROM team ORDER BY id LIMIT 1 FOR SHARE"))

        await run_protected_write(runtime, world.users["owner"], {}, work)
    finally:
        await blocker.close()
    rows = await outbox_after(world.engine, start)
    assert [tag_of(row["payload"]) for row in rows] == ["attempt 2"]


# AC2: a held outbox lock gives lock_timeout (55P03) after 2 seconds. The write rolls back,
# retries and ends in WriteRetryExhaustedError (503). No row is written.
async def test_outbox_lock_timeout(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(write, "MAX_RETRIES", 1)
    start = await highest_pos(world.engine)
    holder = await world.engine.connect()
    try:
        await holder.begin()
        await holder.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": OUTBOX_LOCK_KEY})
        loop = asyncio.get_running_loop()
        began = loop.time()
        with pytest.raises(WriteRetryExhaustedError):
            await run_protected_write(runtime, world.users["owner"], {}, _adds("blocked"))
        assert loop.time() - began >= 2 * 2.0 - 0.1  # two attempts, each waits 2 seconds
    finally:
        await holder.rollback()
        await holder.close()
    assert await outbox_after(world.engine, start) == []


# ---- Codex round 2, finding 2: two concurrent publishers (AC2, AC7, DEC-37.10) ----

WAIT_SECONDS = 10.0
ADVISORY_WAIT = (
    "SELECT count(*) FROM pg_stat_activity"
    " WHERE wait_event_type = 'Lock' AND wait_event = 'advisory'"
    " AND datname = current_database()"
)


class _Rollback(Exception):
    """Publisher A ends with this error after its outbox insert, so its transaction rolls back."""


async def _wait_for_advisory_wait(world: World) -> None:
    async with asyncio.timeout(WAIT_SECONDS):
        while not await value(world.engine, ADVISORY_WAIT):
            await asyncio.sleep(0.02)


def _hold_publisher_a(monkeypatch: pytest.MonkeyPatch, *, roll_back: bool) -> Any:
    """Patch the commit step: publisher A (payload tag "A") runs it, then waits with the outbox
    lock and its rows held, and commits or rolls back. Publisher B runs it unchanged."""
    original = outbox_module.publish
    arrived, release = asyncio.Event(), asyncio.Event()

    async def held(connection: AsyncConnection, events: OutboxEvents) -> None:
        await original(connection, events)
        if events.items and tag_of(events.items[0][1]) == "A":
            arrived.set()
            async with asyncio.timeout(WAIT_SECONDS):
                await release.wait()
            if roll_back:
                raise _Rollback()

    monkeypatch.setattr(write, "publish", held)
    return arrived, release


@pytest.mark.parametrize("roll_back", [False, True], ids=["a-commits", "a-rolls-back"])
async def test_concurrent_publishers(
    world: World, runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, roll_back: bool
) -> None:
    """AC2 and AC7: B waits on the outbox lock that A holds and cannot commit first. The hub then
    gives A's events and B's events in pos order. When A rolls back, the hub skips A's gap and
    gives B's events once."""
    arrived, release = _hold_publisher_a(monkeypatch, roll_back=roll_back)
    start = await highest_pos(world.engine)
    async with running_hub(runtime) as probe:
        user = world.users["owner"]
        first = asyncio.ensure_future(run_protected_write(runtime, user, {}, _adds("A", "A2")))
        async with asyncio.timeout(WAIT_SECONDS):
            await arrived.wait()
        second = asyncio.ensure_future(run_protected_write(runtime, user, {}, _adds("B", "B2")))
        await _wait_for_advisory_wait(world)
        assert not second.done()
        assert await outbox_after(world.engine, start) == []  # nothing visible before A ends
        release.set()
        async with asyncio.timeout(WAIT_SECONDS):
            results = await asyncio.gather(first, second, return_exceptions=True)
        expected = ["B", "B2"] if roll_back else ["A", "A2", "B", "B2"]
        await probe.until(lambda: len(_hub_names(probe)) >= len(expected))
    if roll_back:
        assert isinstance(results[0], _Rollback)
    else:
        assert results[0] is None
    assert results[1] is None
    rows = await outbox_after(world.engine, start)
    assert [tag_of(row["payload"]) for row in rows] == expected
    positions = [row["pos"] for row in rows]
    assert positions == sorted(positions)
    assert _hub_names(probe) == expected


def _hub_names(probe: Any) -> list[str]:
    tags = [tag_of(m.payload) for m in probe.messages if isinstance(m, HubEvent)]
    return [tag for tag in tags if tag is not None]


# AC6 (Codex round 3, finding 3): the collector uses the same key list as the hub. A payload with
# an extra key or with `pos` at any level is a defect and raises before any write.
@pytest.mark.parametrize(
    "payload",
    [{"title": "x"}, {"pos": 1}, {"fields": [{"pos": 1}]}],
    ids=["extra-key", "pos", "nested-pos"],
)
def test_collector_refuses_bad_payload(payload: dict[str, Any]) -> None:
    events = OutboxEvents()
    with pytest.raises(ValueError, match="payload keys not allowed for task.changed"):
        events.add(EventType.TASK_CHANGED, {**tagged("x"), **payload})
    assert events.items == []
