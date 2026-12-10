"""Live counters and the summary log line (DEC-45.13, spec 025 section h, packet 027).

There is no metrics endpoint yet. Every 60 seconds the API logs one line with the open
connections, the hand-offs, frames, closures, the hub state, the outbox lag, the outbox lock wait
and the last run of each periodic task. The line holds counts and reasons only (OPS-04).
"""

from __future__ import annotations

import time
from collections import Counter
from dataclasses import dataclass, field


@dataclass
class LockWaits:
    """The outbox advisory lock waits since the last summary (DEC-37.10: measured in publish())."""

    count: int = 0
    longest: float = 0.0

    def record(self, seconds: float) -> None:
        self.count += 1
        self.longest = max(self.longest, seconds)

    def take(self) -> tuple[int, float]:
        taken = (self.count, self.longest)
        self.count, self.longest = 0, 0.0
        return taken


# One API process (DEC-28.6): publish() runs in route code without the application object.
OUTBOX_LOCK_WAITS = LockWaits()


@dataclass
class LiveStats:
    """Counters since the last summary line, and the last run of each periodic task."""

    handoffs: int = 0
    frames_sent: int = 0
    frames_dropped: int = 0
    closures: Counter[str] = field(default_factory=Counter)
    last_runs: dict[str, tuple[float, int | None]] = field(default_factory=dict)

    def record_run(self, task: str, count: int | None) -> None:
        """A periodic task ran. `count` is the number of rows or connections that it handled,
        None when it failed."""
        self.last_runs[task] = (time.monotonic(), count)

    def summary(self, connections: int, listening: bool, lag: float | None) -> str:
        """The summary line. It resets the counters, not the last runs."""
        waits, longest = OUTBOX_LOCK_WAITS.take()
        closures = ",".join(f"{reason}={n}" for reason, n in sorted(self.closures.items()))
        now = time.monotonic()
        runs = ",".join(
            f"{task}={'failed' if count is None else count}@{now - at:.0f}s"
            for task, (at, count) in sorted(self.last_runs.items())
        )
        line = (
            f"Live summary: connections={connections} handoffs={self.handoffs}"
            f" frames_sent={self.frames_sent} frames_dropped={self.frames_dropped}"
            f" closures=[{closures}] hub_listening={listening}"
            f" outbox_lag_s={'unknown' if lag is None else f'{lag:.1f}'}"
            f" outbox_lock_waits={waits} outbox_lock_wait_max_ms={longest * 1000:.1f}"
            f" last_runs=[{runs}]"
        )
        self.handoffs = self.frames_sent = self.frames_dropped = 0
        self.closures.clear()
        return line
