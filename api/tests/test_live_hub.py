"""The live hub core: LISTEN, cursor, ordered batch read, gap skip and reconnect -- packet 026 AC6
and AC7.

DEC-45.3 (C), spec 025 section c: the hub in the API process listens on PostgreSQL and reads the
outbox directly, as the runtime role. DEC-37.10 (C): a missing pos is a permanent gap. RT-07
(C): no replay at start. AC-27 rule 14 (C): no pos leaves the hub (R-001 groundwork). The test
interface is `LiveHub.add_receiver()`.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from access_support import World, value
from conftest import RUNTIME_ROLE
from detail_support import new_task
from outbox_support import HubProbe, outbox_after, running_hub, tag_of, tagged
from pm.live import hub as hub_module
from pm.live import outbox as outbox_module
from pm.live.enums import Channel, EventType
from pm.live.hub import HubEvent, HubSignal

INSERT = (
    "INSERT INTO outbox (id, pos, event_type, payload)"
    " VALUES (:id, nextval('outbox_pos'), 'task.changed', CAST(:payload AS jsonb))"
)
LISTEN_BACKEND = (
    "SELECT pid FROM pg_stat_activity"
    " WHERE usename = :role AND datname = current_database() AND query LIKE 'LISTEN %'"
)


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _insert(world: World, *numbers: int, notify: bool = True) -> list[uuid.UUID]:
    """Commit one outbox row for each number, in order, on the owner role."""
    ids = [uuid.uuid7() for _ in numbers]
    async with world.engine.begin() as connection:
        for event_id, number in zip(ids, numbers, strict=True):
            payload = json.dumps(tagged(number))
            await connection.execute(text(INSERT), {"id": event_id, "payload": payload})
        if notify:
            await connection.execute(text("SELECT pg_notify('outbox', '')"))
    return ids


def _events(probe: HubProbe) -> list[HubEvent]:
    return [message for message in probe.messages if isinstance(message, HubEvent)]


def _numbers(probe: HubProbe) -> list[int]:
    tags = [tag_of(event.payload) for event in _events(probe)]
    return [int(tag) for tag in tags if tag is not None]


# AC7 (RT-07): the hub starts at the highest committed pos. Earlier rows are not given. A
# publishing write through the API, as the runtime role, reaches the hub with the outbox row.
async def test_start_and_publishing_write(app: FastAPI, world: World, runtime: AsyncEngine) -> None:
    await _insert(world, 1, 2)
    async with running_hub(runtime) as probe:
        before = int(await value(world.engine, "SELECT max(pos) FROM outbox"))
        created = await new_task(await world.browser(app, "owner"))
        await probe.until(lambda: len(_events(probe)) == 1)
    (event,) = _events(probe)
    (row,) = await outbox_after(world.engine, before)
    assert (event.event_type, dict(event.payload)) == (row["event_type"], row["payload"])
    assert event.payload["task_id"] == created["id"]


# AC7: every later event once, in pos order, also with notifications and timed reads together
async def test_order_and_once(world: World, runtime: AsyncEngine) -> None:
    async with running_hub(runtime) as probe:
        await _insert(world, 1, 2)
        await _insert(world, 3)
        await _insert(world, 4, 5, 6)
        await probe.until(lambda: len(_numbers(probe)) >= 6)
        await asyncio.sleep(1.5)  # at least one more timed read: no copy
    assert _numbers(probe) == [1, 2, 3, 4, 5, 6]


# AC7 (P, ARCHITECTURE.md 6.2): a commit without NOTIFY arrives through the 1-second read
async def test_read_without_notification(world: World, runtime: AsyncEngine) -> None:
    async with running_hub(runtime) as probe:
        await _insert(world, 7, notify=False)
        await probe.until(lambda: _numbers(probe) == [7], timeout=3.0)


# AC7 (DEC-37.10): a pos from a rolled-back transaction is a permanent gap. The hub skips it.
async def test_gap_skip(world: World, runtime: AsyncEngine) -> None:
    async with running_hub(runtime) as probe:
        async with world.engine.connect() as connection:
            transaction = await connection.begin()
            payload = json.dumps(tagged(0))
            await connection.execute(text(INSERT), {"id": uuid.uuid7(), "payload": payload})
            await transaction.rollback()
        await _insert(world, 1)
        await _insert(world, 2)
        await probe.until(lambda: len(_numbers(probe)) >= 2)
    assert _numbers(probe) == [1, 2]


# AC7: more than one batch of 500 after the cursor arrives complete and in pos order
async def test_batches(world: World, runtime: AsyncEngine) -> None:
    total = 2 * hub_module.BATCH_SIZE + 1
    async with running_hub(runtime) as probe:
        await _insert(world, *range(total))
        await probe.until(lambda: len(_numbers(probe)) >= total)
    assert _numbers(probe) == list(range(total))


# AC7 (P, ARCHITECTURE.md 6.5): after its LISTEN connection ends, the hub reconnects and gives the
# events that committed during the loss, before new ones
async def test_reconnect_reads_missed_range(world: World, runtime: AsyncEngine) -> None:
    async with running_hub(runtime) as probe:
        first = await value(world.engine, LISTEN_BACKEND, role=RUNTIME_ROLE)
        assert first is not None
        await value(world.engine, "SELECT pg_terminate_backend(:pid)", pid=first)
        await probe.until(lambda: not probe.hub.listening)
        await _insert(world, 1)  # nobody listens: the notification is lost
        await probe.until(lambda: probe.hub.listening)
        await _insert(world, 2)
        await probe.until(lambda: len(_numbers(probe)) >= 2)
        second = await value(world.engine, LISTEN_BACKEND, role=RUNTIME_ROLE)
    assert _numbers(probe) == [1, 2]
    assert second not in (None, first)


# AC7: disclosure_changed and session_ended reach the test interface as signals. The outbox
# notification is not a signal.
async def test_signals(world: World, runtime: AsyncEngine) -> None:
    session_id = str(uuid.uuid7())
    async with running_hub(runtime) as probe:
        async with world.engine.begin() as connection:
            await connection.execute(text("SELECT pg_notify('disclosure_changed', '')"))
            await connection.execute(
                text("SELECT pg_notify('session_ended', :id)"), {"id": session_id}
            )
            await connection.execute(text("SELECT pg_notify('outbox', '')"))
        await probe.until(lambda: len(probe.messages) >= 2)
        await asyncio.sleep(0.3)
    assert probe.messages == [
        HubSignal(Channel.DISCLOSURE_CHANGED, ""),
        HubSignal(Channel.SESSION_ENDED, session_id),
    ]


# AC6 (AC-27 rule 14, R-001 groundwork): no message that leaves the hub holds pos
async def test_no_pos_leaves_the_hub(world: World, runtime: AsyncEngine) -> None:
    assert {field.name for field in dataclasses.fields(HubEvent)} == {
        "event_id",
        "event_type",
        "payload",
    }
    assert {field.name for field in dataclasses.fields(HubSignal)} == {"channel", "payload"}
    async with running_hub(runtime) as probe:
        await _insert(world, 1, 2)
        await probe.until(lambda: len(_numbers(probe)) >= 2)
    for event in _events(probe):
        assert "pos" not in event.payload
        assert not hasattr(event, "pos")


# ---- Codex round 3, finding 2: a silent stall of the LISTEN connection (AC7) ----


# AC7: the liveness query on the LISTEN connection never answers (a half-open socket). The hub
# logs the loss, leaves `listening`, reconnects within the bound, and gives the event that
# committed during the stall exactly once.
async def test_stalled_listener_reconnects(
    world: World,
    runtime: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(hub_module, "LIVENESS_INTERVAL_SECONDS", 0.1)
    monkeypatch.setattr(hub_module, "LIVENESS_TIMEOUT_SECONDS", 0.3)
    monkeypatch.setattr(hub_module, "FIRST_RETRY_SECONDS", 0.5)
    original = hub_module._ping
    stall, hanging = asyncio.Event(), asyncio.Event()
    stalls: list[int] = []

    async def ping(connection: Any) -> None:
        if stall.is_set() and not stalls:
            stalls.append(1)
            hanging.set()
            await asyncio.Event().wait()  # never answers, like a dead peer
        await original(connection)

    monkeypatch.setattr(hub_module, "_ping", ping)
    caplog.set_level(logging.INFO, logger="pm.live.hub")
    async with running_hub(runtime) as probe:
        stall.set()
        async with asyncio.timeout(5):
            await hanging.wait()
        await _insert(world, 1)  # commits while the hub waits on the stalled connection
        await probe.until(lambda: not probe.hub.listening, timeout=5)
        await probe.until(lambda: probe.hub.listening, timeout=5)
        await probe.until(lambda: _numbers(probe) == [1], timeout=5)
        await _insert(world, 2)
        await probe.until(lambda: len(_numbers(probe)) >= 2, timeout=5)
    assert _numbers(probe) == [1, 2]
    lost = [r.getMessage() for r in caplog.records if "lost the database" in r.getMessage()]
    assert lost == ["Live hub lost the database (ListenerStalledError). Retry in 0.5 s"]


# AC7: the LISTEN connection asks libpq for TCP keepalives. The pooled engine does not change.
async def test_listener_keepalives(runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, Any]] = []
    connect = psycopg.AsyncConnection.connect

    async def recording(*args: Any, **kwargs: Any) -> Any:
        seen.append(kwargs)
        return await connect(*args, **kwargs)

    monkeypatch.setattr(psycopg.AsyncConnection, "connect", recording)
    async with running_hub(runtime):
        pass
    assert seen and all(
        seen[0][key] == value for key, value in hub_module.LISTEN_KEEPALIVES.items()
    )
    assert seen[0]["keepalives"] == 1
    assert "keepalives" not in runtime.dialect.create_connect_args(runtime.url)[1]


# ---- Codex round 3, finding 3: the hub boundary check (AC6, AC-27 rule 14) ----

BAD_TITLE = "Never leaves the hub"


async def _insert_raw(world: World, event_type: str, payload: dict[str, Any]) -> uuid.UUID:
    event_id = uuid.uuid7()
    statement = (
        "INSERT INTO outbox (id, pos, event_type, payload)"
        " VALUES (:id, nextval('outbox_pos'), :type, CAST(:payload AS jsonb))"
    )
    async with world.engine.begin() as connection:
        await connection.execute(
            text(statement), {"id": event_id, "type": event_type, "payload": json.dumps(payload)}
        )
        await connection.execute(text("SELECT pg_notify('outbox', '')"))
    return event_id


def _errors(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]


# AC6: a payload with `pos` (top level or nested), an extra key, or an event type without a key
# set is not given to receivers. The hub logs the event ID and type only, moves past it, and
# still gives the next valid event.
async def test_boundary_drops_bad_events(
    world: World,
    runtime: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.delitem(outbox_module.PAYLOAD_KEYS, EventType.TASK_LEFT_BOARD)
    caplog.set_level(logging.INFO, logger="pm.live.hub")
    async with running_hub(runtime) as probe:
        bad = [
            await _insert_raw(world, "task.changed", {**tagged(1), "pos": 7}),
            await _insert_raw(world, "task.changed", {**tagged(2), "fields": [{"pos": 7}]}),
            await _insert_raw(world, "task.changed", {**tagged(3), "title": BAD_TITLE}),
            await _insert_raw(world, "task.left_board", {"task_id": str(uuid.uuid7())}),
        ]
        await _insert(world, 9)
        await probe.until(lambda: _numbers(probe) == [9])
        await asyncio.sleep(1.2)  # one more timed read: the cursor is past the bad rows
    assert [m for m in probe.messages if isinstance(m, HubEvent)][0].payload["fields"] == ["tag:9"]
    errors = _errors(caplog)
    assert len(errors) == 4
    for event_id, line in zip(bad, errors, strict=True):
        assert str(event_id) in line
    assert not any(BAD_TITLE in line for line in errors)


# AC6: a malformed signal payload is not given to receivers. The next valid signals arrive.
async def test_boundary_drops_bad_signals(
    world: World, runtime: AsyncEngine, caplog: pytest.LogCaptureFixture
) -> None:
    session_id = str(uuid.uuid7())
    caplog.set_level(logging.INFO, logger="pm.live.hub")
    async with running_hub(runtime) as probe:
        async with world.engine.begin() as connection:
            for channel, payload in [
                ("disclosure_changed", "42"),
                ("session_ended", "not-a-session-id"),
                ("session_ended", ""),
                ("disclosure_changed", ""),
                ("session_ended", session_id),
            ]:
                await connection.execute(
                    text("SELECT pg_notify(:c, :p)"), {"c": channel, "p": payload}
                )
        await probe.until(lambda: len(probe.messages) >= 2)
        await asyncio.sleep(0.3)
    assert probe.messages == [
        HubSignal(Channel.DISCLOSURE_CHANGED, ""),
        HubSignal(Channel.SESSION_ENDED, session_id),
    ]
    errors = _errors(caplog)
    assert len(errors) == 3
    assert not any("not-a-session-id" in line for line in errors)


# ---- Round 4, finding 3: shut-down during a liveness probe (AC7, AC9) ----


# AC7: the hub stops while its liveness probe waits. No probe task is left, and the hub no
# longer reports that it listens.
async def test_stop_during_probe(runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hub_module, "LIVENESS_INTERVAL_SECONDS", 0.0)
    monkeypatch.setattr(hub_module, "LIVENESS_TIMEOUT_SECONDS", 60.0)
    probing = asyncio.Event()
    probes: list[asyncio.Task[Any]] = []

    async def ping(_connection: Any) -> None:
        current = asyncio.current_task()
        assert current is not None
        probes.append(current)
        probing.set()
        await asyncio.Event().wait()  # the probe is still running when the hub stops

    monkeypatch.setattr(hub_module, "_ping", ping)
    probe = HubProbe(runtime)
    await probe.start()
    async with asyncio.timeout(5):
        await probing.wait()
    await probe.stop()
    await asyncio.sleep(0)  # give a cancelled task one turn to finish
    assert probes and all(task.done() for task in probes)
    assert not probe.hub.listening
