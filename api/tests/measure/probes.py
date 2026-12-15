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
  `record()`. The probe also wraps `publish()` and the `disclosure_revision` lock of
  `protected_write()`, and keeps each failed attempt with its time until the error.
- Round 2: the hand-off bounds (DEC-45.12). The writer of `pm.live.connection` imports `batch()`
  and `hand_off()` by name. The probe wraps both there: the frames and bytes of each transaction,
  and the time and outcome of each hand-off.
"""

from __future__ import annotations

import contextlib
import time
from collections import Counter
from collections.abc import Awaitable, Callable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

from pm.live import connection as live_connection
from pm.live import stats as live_stats
from pm.live.handoff import Result
from pm.policy import write as policy_write


@dataclass
class Samples:
    """(monotonic time at the end, milliseconds) for each event."""

    outbox_lock: list[tuple[float, float]] = field(default_factory=list)
    access_lock: list[tuple[float, float]] = field(default_factory=list)
    share_lock: list[tuple[float, float]] = field(default_factory=list)
    # (monotonic time at the error, milliseconds until the error, the error class)
    failed: list[tuple[float, float, str]] = field(default_factory=list)
    # (monotonic time, frames, bytes) of each hand-off batch, and (start, seconds, frames, outcome)
    batches: list[tuple[float, int, int]] = field(default_factory=list)
    handoffs: list[tuple[float, float, int, str]] = field(default_factory=list)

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


@contextlib.contextmanager
def installed() -> Iterator[Samples]:
    """Install every probe for the duration of the block, then restore the originals."""
    samples = Samples()
    waits = live_stats.OUTBOX_LOCK_WAITS
    original_record = waits.record
    original_lock = policy_write.lock_disclosure_revision
    original_publish = getattr(policy_write, "publish")  # noqa: B009 - not re-exported
    original_batch = getattr(live_connection, "batch")  # noqa: B009
    original_hand_off = getattr(live_connection, "hand_off")  # noqa: B009

    def record(seconds: float) -> None:
        samples.outbox_lock.append((time.monotonic(), seconds * 1000))
        original_record(seconds)

    async def lock(connection: Any, *, exclusive: bool) -> None:
        started = time.monotonic()
        kind = "access_lock" if exclusive else "share_lock"
        await timed_failures(samples, kind, original_lock)(connection, exclusive=exclusive)
        ended = time.monotonic()
        target = samples.access_lock if exclusive else samples.share_lock
        target.append((ended, (ended - started) * 1000))

    def batch(frames: Sequence[str], sizes: Sequence[int]) -> int:
        count: int = original_batch(frames, sizes)
        samples.batches.append((time.monotonic(), count, sum(sizes[:count])))
        return count

    async def hand_off(*args: Any, **kwargs: Any) -> Result:
        started = time.monotonic()
        frames = len(args[3]) if len(args) > 3 else len(kwargs.get("frames", ()))
        outcome = "cancelled"  # a close request cancels a running hand-off (connection.py)
        try:
            result: Result = await original_hand_off(*args, **kwargs)
            outcome = str(result.outcome)
            return result
        finally:
            samples.handoffs.append((started, time.monotonic() - started, frames, outcome))

    waits.record = record  # type: ignore[method-assign]
    policy_write.lock_disclosure_revision = lock
    setattr(policy_write, "publish", timed_failures(samples, "outbox_publish", original_publish))  # noqa: B010
    setattr(live_connection, "batch", batch)  # noqa: B010
    setattr(live_connection, "hand_off", hand_off)  # noqa: B010
    try:
        yield samples
    finally:
        waits.record = original_record  # type: ignore[method-assign]
        policy_write.lock_disclosure_revision = original_lock
        setattr(policy_write, "publish", original_publish)  # noqa: B010
        setattr(live_connection, "batch", original_batch)  # noqa: B010
        setattr(live_connection, "hand_off", original_hand_off)  # noqa: B010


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
