"""Test-only probes of the API measurement (packet 033). They change no file in api/src/.

- The outbox lock wait: `publish()` already times `pg_advisory_xact_lock` and calls
  `OUTBOX_LOCK_WAITS.record(seconds)` (DEC-37.10, packet 027). The probe keeps every value, not
  only the count and the maximum of the summary line.
- The `disclosure_revision` lock of each protected write: `protected_write()` calls
  `lock_disclosure_revision()` of its own module. The probe times it. `exclusive=True` is the
  first lock of an access change (ARCHITECTURE.md 4.5), so its time is the access-change wait
  for the lock (DEC-37.15). The hand-off imports the function by name, so the probe does not see
  the hand-off locks.
- Round 2: an attempt that ends with an error (for example a lock timeout) never reaches
  `record()`. The probe keeps each failed attempt with its time until the error.
- Round 3 (finding 7): the failed outbox attempt times only the lock statement. The probe gives
  `publish()` a connection wrapper that times the `pg_advisory_xact_lock` statement alone.
- Round 3 (finding 5): the hand-off bounds (DEC-45.12). The writer of `pm.live.connection`
  imports `hand_off()` by name. The probe wraps it there and keeps one row for each hand-off: its
  session, frames, bytes (UTF-8, as `Queued.size`), time and outcome. So a verdict can use the
  rows of one connection only.
- Packet 055: the source of each `unavailable` close request. The probe wraps
  `LiveConnection.request_close()` and keeps the name of the function that asked for it, for
  example `_read_time_left` (a read of the deadline timer) or `_hand_off_once` (a failed
  hand-off). Only the request that decides the close reason counts.
"""

from __future__ import annotations

import contextlib
import sys
import time
from collections import Counter
from collections.abc import Awaitable, Callable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

from pm.live import connection as live_connection
from pm.live import stats as live_stats
from pm.live.handoff import Result
from pm.live.protocol import CloseReason
from pm.policy import write as policy_write


@dataclass(frozen=True)
class Handoff:
    """One hand-off transaction of one connection."""

    started: float  # monotonic
    seconds: float
    frames: int
    bytes: int
    outcome: str
    session: str


@dataclass
class Samples:
    """(monotonic time at the end, milliseconds) for each event."""

    outbox_lock: list[tuple[float, float]] = field(default_factory=list)
    access_lock: list[tuple[float, float]] = field(default_factory=list)
    share_lock: list[tuple[float, float]] = field(default_factory=list)
    # (monotonic time at the error, milliseconds until the error, the error class)
    failed: list[tuple[float, float, str]] = field(default_factory=list)
    handoffs: list[Handoff] = field(default_factory=list)
    # Packet 055: (monotonic time, the function that asked) for each `unavailable` close request
    unavailable_sources: list[tuple[float, str]] = field(default_factory=list)

    @staticmethod
    def between(series: list[tuple[float, float]], start: float, end: float) -> list[float]:
        return [ms for at, ms in series if start <= at < end]


def timed_failures(samples: Samples, kind: str, call: Callable[..., Awaitable[Any]]) -> Any:
    """Wrap an async call: an attempt that raises is kept in `samples.failed`, then re-raised."""

    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        started = time.monotonic()
        try:
            return await call(*args, **kwargs)
        except BaseException as error:
            ended = time.monotonic()
            samples.failed.append(
                (ended, (ended - started) * 1000, f"{kind}:{type(error).__name__}")
            )
            raise

    return wrapper


class LockTimingConnection:
    """The connection that `publish()` gets from the probe. Only the outbox lock statement is
    timed for a failure. Every other attribute and statement goes to the real connection."""

    def __init__(self, connection: Any, samples: Samples) -> None:
        self._connection = connection
        self._samples = samples

    def __getattr__(self, name: str) -> Any:
        return getattr(self._connection, name)

    async def execute(self, statement: Any, *args: Any, **kwargs: Any) -> Any:
        if LOCK_FUNCTION not in str(statement):
            return await self._connection.execute(statement, *args, **kwargs)
        timed = timed_failures(self._samples, "outbox_lock", self._connection.execute)
        return await timed(statement, *args, **kwargs)


LOCK_FUNCTION = "pg_advisory_xact_lock"


def handoff_row(args: Sequence[Any], kwargs: dict[str, Any]) -> tuple[str, int, int]:
    """(session, frames, bytes) of one `hand_off(engine, session_id, limits, frames, ...)` call."""
    frames = args[3] if len(args) > 3 else kwargs.get("frames", ())
    session = args[1] if len(args) > 1 else kwargs.get("session_id", "")
    return str(session), len(frames), sum(len(text.encode("utf-8")) for text in frames)


@contextlib.contextmanager
def installed() -> Iterator[Samples]:
    """Install every probe for the duration of the block, then restore the originals."""
    samples = Samples()
    waits = live_stats.OUTBOX_LOCK_WAITS
    original_record = waits.record
    original_lock = policy_write.lock_disclosure_revision
    original_publish = getattr(policy_write, "publish")  # noqa: B009 - not re-exported
    original_hand_off = getattr(live_connection, "hand_off")  # noqa: B009
    original_close = live_connection.LiveConnection.request_close

    def record(seconds: float) -> None:
        samples.outbox_lock.append((time.monotonic(), seconds * 1000))
        original_record(seconds)

    async def lock(connection: Any, *, exclusive: bool) -> None:
        # lock_disclosure_revision() runs the one lock statement, so this times that statement
        started = time.monotonic()
        kind = "access_lock" if exclusive else "share_lock"
        await timed_failures(samples, kind, original_lock)(connection, exclusive=exclusive)
        ended = time.monotonic()
        target = samples.access_lock if exclusive else samples.share_lock
        target.append((ended, (ended - started) * 1000))

    async def publish(connection: Any, events: Any) -> None:
        await original_publish(LockTimingConnection(connection, samples), events)

    async def hand_off(*args: Any, **kwargs: Any) -> Result:
        started = time.monotonic()
        session, frames, size = handoff_row(args, kwargs)
        outcome = "cancelled"  # a close request cancels a running hand-off (connection.py)
        try:
            result: Result = await original_hand_off(*args, **kwargs)
            outcome = str(result.outcome)
            return result
        finally:
            seconds = time.monotonic() - started
            samples.handoffs.append(Handoff(started, seconds, frames, size, outcome, session))

    def request_close(self: live_connection.LiveConnection, reason: CloseReason) -> None:
        if reason is CloseReason.UNAVAILABLE and not self.closing:
            source = sys._getframe(1).f_code.co_name  # the caller: the check that failed
            samples.unavailable_sources.append((time.monotonic(), source))
        original_close(self, reason)

    waits.record = record  # type: ignore[method-assign]
    policy_write.lock_disclosure_revision = lock
    setattr(live_connection.LiveConnection, "request_close", request_close)  # noqa: B010
    setattr(policy_write, "publish", publish)  # noqa: B010
    setattr(live_connection, "hand_off", hand_off)  # noqa: B010
    try:
        yield samples
    finally:
        waits.record = original_record  # type: ignore[method-assign]
        policy_write.lock_disclosure_revision = original_lock
        setattr(policy_write, "publish", original_publish)  # noqa: B010
        setattr(live_connection, "hand_off", original_hand_off)  # noqa: B010
        setattr(live_connection.LiveConnection, "request_close", original_close)  # noqa: B010


class KeptCounter(Counter[str]):
    """The closure counter of the live stats. The 60-second summary line clears it, so the
    probe keeps the cleared counts in `cleared`, and `all()` gives every closure since start."""

    def __init__(self) -> None:
        super().__init__()
        self.cleared: Counter[str] = Counter()

    def clear(self) -> None:
        self.cleared.update(self)
        super().clear()

    def all(self) -> Counter[str]:
        return self.cleared + Counter(self)


def keep_closures(stats: live_stats.LiveStats) -> KeptCounter:
    kept = KeptCounter()
    stats.closures = kept
    return kept
