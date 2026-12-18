"""The streamed bulk reads of the set-based examination -- packet 059 AC6 and AC7.

Codex R3 finding 1 of packet 056: the notification read, the membership read and the drain read
loaded and decoded their full result before the examination used the first row. The async
psycopg cursor of SQLAlchemy calls `fetchall()` inside `execute()`. Now these reads use a
server-side cursor and fetch at most 500 rows at a time (P, spec 059).

The tests count values that psycopg decodes, with a counting loader on one connection, and the
turns that the event loop gives another task. No test has a wall-clock limit.
"""

from __future__ import annotations

import asyncio
import contextlib
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from psycopg.types.numeric import IntLoader
from psycopg.types.uuid import UUIDLoader
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from access_support import World, run, value
from admin_support import PLATFORM
from inbox_support import add_notification
from pm.db.engine import read_snapshot
from pm.live import access as access_module
from pm.live import affected as affected_module
from pm.live import set_checks as set_checks_module
from pm.live.access import DRAIN_ROWS, FRAME_EVENTS, _Decision
from pm.live.affected import _starts, inboxes_affected
from pm.live.models import outbox
from pm.live.set_checks import streamed
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import INTRANET
from task_support import insert_task

DECODED = [0]  # the values that the counting loaders decoded
# Round 2 (Codex): the cap of spec 059 as a literal, so a change of the constant fails the test
CAP = 500


class CountingUUIDLoader(UUIDLoader):
    def load(self, data: Any) -> uuid.UUID:
        DECODED[0] += 1
        return super().load(data)


class CountingIntLoader(IntLoader):
    def load(self, data: Any) -> int:
        DECODED[0] += 1
        return super().load(data)


@pytest.fixture
async def counting_engine(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """A runtime engine without a pool: the counting loaders end with each connection."""
    engine = create_async_engine(identity_urls[1], poolclass=NullPool)
    yield engine
    await engine.dispose()


@contextlib.asynccontextmanager
async def counted_snapshot(engine: AsyncEngine, type_name: str) -> AsyncIterator[AsyncConnection]:
    """A read snapshot whose connection counts each decoded value of `type_name`."""
    loader = CountingUUIDLoader if type_name == "uuid" else CountingIntLoader
    async with read_snapshot(engine) as connection:
        raw = await connection.get_raw_connection()
        raw.driver_connection.adapters.register_loader(type_name, loader)  # type: ignore[union-attr]
        DECODED[0] = 0
        yield connection


async def sampled[T](work: Awaitable[T]) -> tuple[T, list[int]]:
    """Run `work`. Another task records the decoded count at each turn that the loop gives it."""
    seen: list[int] = []
    stop = asyncio.Event()

    async def sampler() -> None:
        while not stop.is_set():
            seen.append(DECODED[0])
            await asyncio.sleep(0)

    running = asyncio.create_task(sampler())
    try:
        result = await work
    finally:
        stop.set()
        await running
    return result, seen


def part_done(seen: list[int], total: int) -> set[int]:
    """The decoded counts that another task saw while only a part of the result was decoded."""
    return {count for count in seen if 0 < count < total}


# AC6: the helper fetches and decodes one part at a time. The loop runs another task between
# the parts, so it sees a count between none and all of the values
async def test_streamed_decodes_one_part_at_a_time(counting_engine: AsyncEngine) -> None:
    rows = 4 * CAP
    # A Core select, as in the examination: SQLAlchemy ignores `yield_per` for `text()`
    statement = select(func.gen_random_uuid().label("id")).select_from(
        func.generate_series(1, rows)
    )

    async def read(connection: AsyncConnection) -> list[int]:
        return [len(part) async for part in streamed(connection, statement)]

    async with counted_snapshot(counting_engine, "uuid") as connection:
        sizes, seen = await sampled(read(connection))
    assert sizes == [500, 500, 500, 500]
    assert DECODED[0] == rows
    assert len(part_done(seen, rows)) >= 3, sorted(part_done(seen, rows))


async def _frame_events(world: World, project: uuid.UUID, count: int) -> int:
    """Add `count` frame events of `project` to the outbox. Return the position before them."""
    base = int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))
    await run(
        world.engine,
        "INSERT INTO outbox (id, pos, event_type, payload)"
        " SELECT gen_random_uuid(), nextval('outbox_pos'), :kind,"
        " jsonb_build_object('project_id', CAST(:project AS text))"
        " FROM generate_series(1, :count)",
        kind=FRAME_EVENTS[0].value,
        project=str(project),
        count=count,
    )
    return base


# AC6: the drain read of 10 closing subscriptions with 200 events each streams. The loop runs
# another task while only a part of the 2,000 positions is decoded. Each drain keeps its rows
async def test_drains_stream_before_the_result_is_decoded(
    world: World, counting_engine: AsyncEngine
) -> None:
    base = await _frame_events(world, INTRANET, DRAIN_ROWS)
    try:
        topic = Topic(TopicKind.PROJECT_BOARD, INTRANET)
        closing = [Subscription(f"s{n}", topic, 0, base) for n in range(10)]
        async with counted_snapshot(counting_engine, "int8") as connection:
            decision = _Decision(connection, {}, base + DRAIN_ROWS, base)
            drains, seen = await sampled(decision._frame_rows(closing))
    finally:
        await run(world.engine, "DELETE FROM outbox WHERE pos > :base", base=base)
    total = 10 * DRAIN_ROWS
    assert DECODED[0] == total  # one `pos` for each row
    assert part_done(seen, total), seen[:5]
    for subscription in closing:
        positions = [pos for pos, _kind, _payload in drains[id(subscription)]]
        assert positions == list(range(base + 1, base + DRAIN_ROWS + 1))


async def _many_teams(world: World, count: int) -> None:
    """Make the contributor a member of `count` new teams."""
    await run(
        world.engine,
        "WITH made AS (INSERT INTO team (id, name, created_by, updated_by)"
        " SELECT gen_random_uuid(), 'Stream team ' || n, :owner, :owner"
        " FROM generate_series(1, :count) AS n RETURNING id)"
        " INSERT INTO team_membership (team_id, user_id, created_by)"
        " SELECT id, :user, :owner FROM made",
        owner=world.users["owner"],
        user=world.users["contributor"],
        count=count,
    )


# AC6: the membership read of the inbox decision streams. The contributor is in more than 1,200
# teams, so the read has three parts. The loop runs another task between them
async def test_memberships_stream_before_the_result_is_decoded(
    world: World, counting_engine: AsyncEngine
) -> None:
    await _many_teams(world, 3 * CAP)
    actor = await world.actor("contributor")
    async with counted_snapshot(counting_engine, "uuid") as connection:
        (before,), seen = await sampled(_starts(connection, [], [(actor, 0)]))
    membership_values = 2 * len(before.members)  # a user ID and a team ID for each row
    assert len(before.members) > 3 * CAP
    assert DECODED[0] >= membership_values  # the retired team read can add a few
    # A turn while only a part of the membership rows is decoded, not only after them
    assert part_done(seen, membership_values), sorted(set(seen))[:5]


# AC6: the notification read and the membership read of `inboxes_affected()` go through the
# streamed helper, each once, and the decision does not change
async def test_inbox_reads_stream(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    contributor = world.users["contributor"]
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=contributor,
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    tables: list[set[str]] = []
    real: Callable[..., Any] = streamed

    def recording(connection: AsyncConnection, statement: Any) -> Any:
        tables.append({table.name for table in statement.get_final_froms()})
        return real(connection, statement)

    monkeypatch.setattr(affected_module, "streamed", recording)
    actor = await world.actor("contributor")
    change = {"kind": "team.retired", "team_id": str(uuid.uuid7())}
    async with read_snapshot(app.state.engine) as connection:
        found = await inboxes_affected(connection, [change], [(actor, 0)])
    assert found == [False]  # an unknown team: nothing changes
    assert tables == [{"notification"}, {"team_membership"}]


# AC7: a streamed read runs inside the snapshot of its connection. A row that another transaction
# commits after the snapshot started is not in it
async def test_stream_stays_in_the_snapshot(world: World, counting_engine: AsyncEngine) -> None:
    base = int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))
    statement = select(outbox.c.pos).where(outbox.c.pos > base).order_by(outbox.c.pos)
    try:
        async with read_snapshot(counting_engine) as connection:
            await connection.execute(text("SELECT 1"))  # the snapshot starts here
            await _frame_events(world, INTRANET, 3)
            parts = [part async for part in streamed(connection, statement)]
        assert parts == []
    finally:
        await run(world.engine, "DELETE FROM outbox WHERE pos > :base", base=base)


# ---- round 3 (Codex, `access.py:374`): a cancel closes the cursor inside the snapshot ----

STALL_AT_ROW = 600  # inside the second fetch of 500 rows


@pytest.fixture
async def one_connection(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    """A runtime engine with one pooled connection: the next checkout reuses the cancelled one."""
    engine = create_async_engine(identity_urls[1], pool_size=1, max_overflow=0)
    yield engine
    await engine.dispose()


def record_stream_closes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, Any]]:
    """Wrap the streamed helper of `union_stream()`. Each wrapper records when its stream ends,
    and the task that ends it."""
    events: list[tuple[str, Any]] = []
    real = set_checks_module.streamed

    async def wrapped(connection: AsyncConnection, statement: Any) -> AsyncIterator[Any]:
        try:
            async with contextlib.aclosing(real(connection, statement)) as parts:
                async for part in parts:
                    yield part
        finally:
            events.append(("stream closed", asyncio.current_task()))

    monkeypatch.setattr(set_checks_module, "streamed", wrapped)
    return events


def stall_in_the_pacer(monkeypatch: pytest.MonkeyPatch) -> asyncio.Event:
    """The pacer of the drain read waits for ever at row STALL_AT_ROW. Return the event that tells
    the test that the examination is there, between two fetches of a stream."""
    reached = asyncio.Event()

    class StallingPacer(set_checks_module.Pacer):
        rows = 0

        async def step(self, units: int = 1) -> None:
            StallingPacer.rows += 1
            if StallingPacer.rows == STALL_AT_ROW:
                reached.set()
                await asyncio.Event().wait()
            await super().step(units)

    monkeypatch.setattr(access_module, "Pacer", StallingPacer)
    return reached


# Round 3 (Codex, AC15): the examination is cancelled in the pacer step of the drain read, while
# its server-side cursor is open. The stream closes before the snapshot ends, not later in the
# finalizer of the async generator. The one pooled connection then serves the next query, and the
# loop reports no error of an async generator
async def test_cancel_mid_stream_closes_the_cursor_in_the_snapshot(
    world: World, one_connection: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    events = record_stream_closes(monkeypatch)
    reached = stall_in_the_pacer(monkeypatch)
    loop = asyncio.get_running_loop()
    errors: list[dict[str, Any]] = []
    loop.set_exception_handler(lambda _loop, context: errors.append(context))
    base = await _frame_events(world, INTRANET, DRAIN_ROWS)
    topic = Topic(TopicKind.PROJECT_BOARD, INTRANET)
    closing = [Subscription(f"s{n}", topic, 0, base) for n in range(10)]

    open_cursors: list[int] = []

    async def examine() -> None:
        try:
            async with read_snapshot(one_connection) as connection:
                decision = _Decision(connection, {}, base + DRAIN_ROWS, base)
                try:
                    await decision._frame_rows(closing)
                finally:
                    # Round 4 (Codex): PostgreSQL itself, before the snapshot rollback
                    found = await connection.scalar(text("SELECT count(*) FROM pg_cursors"))
                    open_cursors.append(int(found or 0))
        finally:
            events.append(("snapshot ended", asyncio.current_task()))

    try:
        running = asyncio.create_task(examine())
        await asyncio.wait_for(reached.wait(), 30)
        running.cancel()
        with pytest.raises(asyncio.CancelledError):
            await running
        # The examination task itself closes the stream, before its snapshot ends. Without the
        # scoped close, the finalizer of the async generator closes it later in another task
        assert events == [("stream closed", running), ("snapshot ended", running)], events
        # Round 4 (Codex): the server-side cursor is gone too, before the rollback. A close of the
        # generator alone skipped `AsyncResult.close()`, so PostgreSQL kept the cursor open
        assert open_cursors == [0], open_cursors
        async with asyncio.timeout(10), one_connection.connect() as connection:
            assert await connection.scalar(select(func.count()).select_from(outbox)) is not None
        for _ in range(5):
            await asyncio.sleep(0)
        assert not [c for c in errors if "generator" in str(c.get("message", ""))], errors
    finally:
        loop.set_exception_handler(None)
        await run(world.engine, "DELETE FROM outbox WHERE pos > :base", base=base)
