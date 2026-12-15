"""Test-only probes of the API measurement (packet 033). They change no file in api/src/.

- The outbox lock wait: `publish()` already times `pg_advisory_xact_lock` and calls
  `OUTBOX_LOCK_WAITS.record(seconds)` (DEC-37.10, packet 027). The probe keeps every value, not
  only the count and the maximum of the summary line.
- The `disclosure_revision` lock of each protected write: `protected_write()` calls
  `lock_disclosure_revision()` of its own module. The probe times it. `exclusive=True` is the
  first lock of an access change (ARCHITECTURE.md 4.5), so its time is the access-change wait
  for the lock (DEC-37.15). The hand-off imports the function by name, so the probe does not see
  the hand-off locks.
"""

from __future__ import annotations

import contextlib
import time
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from pm.live import stats as live_stats
from pm.policy import write as policy_write


@dataclass
class Samples:
    """(monotonic time at the end, milliseconds) for each event."""

    outbox_lock: list[tuple[float, float]] = field(default_factory=list)
    access_lock: list[tuple[float, float]] = field(default_factory=list)
    share_lock: list[tuple[float, float]] = field(default_factory=list)

    @staticmethod
    def between(series: list[tuple[float, float]], start: float, end: float) -> list[float]:
        return [ms for at, ms in series if start <= at < end]


@contextlib.contextmanager
def installed() -> Iterator[Samples]:
    """Install both probes for the duration of the block, then restore the originals."""
    samples = Samples()
    waits = live_stats.OUTBOX_LOCK_WAITS
    original_record = waits.record
    original_lock = policy_write.lock_disclosure_revision

    def record(seconds: float) -> None:
        samples.outbox_lock.append((time.monotonic(), seconds * 1000))
        original_record(seconds)

    async def lock(connection: Any, *, exclusive: bool) -> None:
        started = time.monotonic()
        await original_lock(connection, exclusive=exclusive)
        ended = time.monotonic()
        target = samples.access_lock if exclusive else samples.share_lock
        target.append((ended, (ended - started) * 1000))

    waits.record = record  # type: ignore[method-assign]
    policy_write.lock_disclosure_revision = lock
    try:
        yield samples
    finally:
        waits.record = original_record  # type: ignore[method-assign]
        policy_write.lock_disclosure_revision = original_lock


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
