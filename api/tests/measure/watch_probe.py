"""Test-only timing of the live access check (packet 053). It changes no file in api/src/.

The probe wraps the engine of the `AccessWatcher` (`watcher.engine`). It keeps:
- the wait for a pool connection: the time until `engine.connect()` gives a connection
- each `disclosure_revision` read and each examination: the time, the open connections, the
  examined users and subscriptions, and the pool wait inside it
- each fail-closed moment of AC-27 rule 18.
The query time of an examination is its time minus its pool waits.

Packet 055: `connection_pool_timed()` times each checkout of the live connection pool (the
deadline timer, the subscribe check, the hand-off and the queue screen) with the same wrapper.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from typing import Any

from measure.stats import Summary
from pm.live import access
from pm.live.access import AccessWatcher, Entry, Examination
from pm.live.registry import LiveRegistry


@dataclass(frozen=True)
class Examined:
    """One examination of the watcher."""

    ended: float  # monotonic
    ms: float
    pool_wait_ms: float
    connections: int
    users: int
    subscriptions: int
    completed: bool


@dataclass
class WatchSamples:
    pool_waits: list[tuple[float, float]] = field(default_factory=list)  # (ended, ms)
    reads: list[tuple[float, float]] = field(default_factory=list)  # (ended, ms)
    examinations: list[Examined] = field(default_factory=list)
    failed_closed: list[float] = field(default_factory=list)  # monotonic
    # (ended, ms) of a pool wait that the bound cancelled before it got a connection
    unfinished_pool_waits: list[tuple[float, float]] = field(default_factory=list)
    # (ended, ms) of the event loop lag: how late a 50 ms sleep of the server loop woke up
    loop_lag: list[tuple[float, float]] = field(default_factory=list)
    # (ended, ms) of each examination snapshot: pool wait, actor read and decision. Packet 056:
    # one snapshot for each examination, for every user (before: one for each user)
    user_snapshots: list[tuple[float, float]] = field(default_factory=list)

    def report(self, start: float, end: float) -> dict[str, Any]:
        """The numbers of one phase window."""
        examined = [e for e in self.examinations if start <= e.ended < end]
        done = [e for e in examined if e.completed]
        return {
            "pool_wait": Summary.of(
                [ms for at, ms in self.pool_waits if start <= at < end]
            ).as_dict(),
            "revision_read": Summary.of(
                [ms for at, ms in self.reads if start <= at < end]
            ).as_dict(),
            "examination": Summary.of([e.ms for e in done]).as_dict(),
            "examination_queries": Summary.of([e.ms - e.pool_wait_ms for e in done]).as_dict(),
            "examination_pool_wait": Summary.of([e.pool_wait_ms for e in done]).as_dict(),
            "per_connection": Summary.of(
                [e.ms / e.connections for e in done if e.connections]
            ).as_dict(),
            "unfinished_pool_wait": Summary.of(
                [ms for at, ms in self.unfinished_pool_waits if start <= at < end]
            ).as_dict(),
            "loop_lag": Summary.of([ms for at, ms in self.loop_lag if start <= at < end]).as_dict(),
            "unfinished_examination_pool_wait": Summary.of(
                [e.pool_wait_ms for e in examined if not e.completed]
            ).as_dict(),
            "user_snapshot": Summary.of(
                [ms for at, ms in self.user_snapshots if start <= at < end]
            ).as_dict(),
            "examinations": len(examined),
            "unfinished_examinations": len(examined) - len(done),
            "connections_max": max((e.connections for e in examined), default=0),
            "users_max": max((e.users for e in examined), default=0),
            "subscriptions_max": max((e.subscriptions for e in examined), default=0),
            "failed_closed": sum(1 for at in self.failed_closed if start <= at < end),
        }


class TimedEngine:
    """The watcher engine with a timed `connect()`. Every other attribute is the real one."""

    def __init__(self, engine: Any, samples: WatchSamples) -> None:
        self._engine = engine
        self._samples = samples
        self.waited_ms = 0.0  # the pool wait of the running examination

    def __getattr__(self, name: str) -> Any:
        return getattr(self._engine, name)

    @contextlib.asynccontextmanager
    async def connect(self) -> AsyncIterator[Any]:
        started = time.monotonic()
        got = False
        try:
            async with self._engine.connect() as connection:
                got = True
                ended = time.monotonic()
                ms = (ended - started) * 1000
                self._samples.pool_waits.append((ended, ms))
                self.waited_ms += ms
                yield connection
        finally:
            if not got:  # the bound cancelled the wait before a connection came
                ended = time.monotonic()
                self._samples.unfinished_pool_waits.append((ended, (ended - started) * 1000))


@contextlib.contextmanager
def connection_pool_timed(registry: LiveRegistry) -> Iterator[WatchSamples]:
    """Packet 055: time each checkout of the live connection pool. Each connection that opens
    inside the block gets the timed engine. Only `pool_waits` and `unfinished_pool_waits` fill."""
    samples = WatchSamples()
    real = registry.connection_engine
    registry.connection_engine = TimedEngine(real, samples)  # type: ignore[assignment]
    try:
        yield samples
    finally:
        registry.connection_engine = real


def pool_report(samples: WatchSamples, start: float, end: float) -> dict[str, Any]:
    """The checkout waits of the live connection pool in one phase window (packet 055)."""
    return {
        "pool_wait": Summary.of(
            [ms for at, ms in samples.pool_waits if start <= at < end]
        ).as_dict(),
        "unfinished_pool_wait": Summary.of(
            [ms for at, ms in samples.unfinished_pool_waits if start <= at < end]
        ).as_dict(),
    }


LAG_INTERVAL_SECONDS = 0.05


async def sample_loop_lag(samples: WatchSamples, stop: asyncio.Event) -> None:
    """How late the event loop of the server wakes a 50 ms sleep. The clients of the tool share
    this loop, except in the separate-process case."""
    while not stop.is_set():
        started = time.monotonic()
        await asyncio.sleep(LAG_INTERVAL_SECONDS)
        ended = time.monotonic()
        samples.loop_lag.append((ended, max(0.0, (ended - started - LAG_INTERVAL_SECONDS) * 1000)))


@contextlib.contextmanager
def installed(watcher: AccessWatcher) -> Iterator[WatchSamples]:
    """Time the watcher for the duration of the block, then restore it."""
    samples = WatchSamples()
    real_engine = watcher.engine
    timed = TimedEngine(real_engine, samples)
    original_read = AccessWatcher._read_revision
    original_examine = AccessWatcher._examine
    original_fail = AccessWatcher._fail_closed
    original_snapshot = getattr(access, "actors_snapshot")  # noqa: B009 - not re-exported

    @contextlib.asynccontextmanager
    async def snapshot(engine: Any, user_ids: Any) -> AsyncIterator[Any]:
        started = time.monotonic()
        try:
            async with original_snapshot(engine, user_ids) as pair:
                yield pair
        finally:
            ended = time.monotonic()
            samples.user_snapshots.append((ended, (ended - started) * 1000))

    async def read(self: AccessWatcher) -> int:
        started = time.monotonic()
        try:
            return await original_read(self)
        finally:
            samples.reads.append((time.monotonic(), (time.monotonic() - started) * 1000))

    async def examine(self: AccessWatcher, entries: list[Entry], revision: int) -> Examination:
        started, timed.waited_ms = time.monotonic(), 0.0
        connections = len({id(connection) for connection, _ in entries})
        users = len({connection.user_id for connection, _ in entries})
        completed = False
        try:
            result = await original_examine(self, entries, revision)
            completed = True
            return result
        finally:
            ended = time.monotonic()
            samples.examinations.append(
                Examined(
                    ended,
                    (ended - started) * 1000,
                    timed.waited_ms,
                    connections,
                    users,
                    len(entries),
                    completed,
                )
            )

    def fail_closed(self: AccessWatcher) -> None:
        samples.failed_closed.append(time.monotonic())
        original_fail(self)

    watcher.engine = timed  # type: ignore[assignment]
    setattr(AccessWatcher, "_read_revision", read)  # noqa: B010
    setattr(AccessWatcher, "_examine", examine)  # noqa: B010
    setattr(AccessWatcher, "_fail_closed", fail_closed)  # noqa: B010
    setattr(access, "actors_snapshot", snapshot)  # noqa: B010
    try:
        yield samples
    finally:
        watcher.engine = real_engine
        setattr(AccessWatcher, "_read_revision", original_read)  # noqa: B010
        setattr(AccessWatcher, "_examine", original_examine)  # noqa: B010
        setattr(AccessWatcher, "_fail_closed", original_fail)  # noqa: B010
        setattr(access, "actors_snapshot", original_snapshot)  # noqa: B010
