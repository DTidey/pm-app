"""The pure rules of the packet 033 measurements. Standard library only.

The e2e runner (e2e/run_measure.py) imports this module too, so it imports nothing of `pm`.

Live update delivery row (C, DEC-37.3, N-011), 04-non-functional-and-operations section 5:
- the interval runs from the saved acknowledgement in A to the paint in B
- a paint before the acknowledgement counts as 0 ms
- a change that never appears counts as a miss of more than one second
- the pass value is the 95th percentile of the whole sample, at most one second.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

MISS = math.inf  # a change that never appears: more than every measured value
LIVE_THRESHOLD_MS = 1000.0  # C: "at most one second"
WRITE_THRESHOLD_MS = 1000.0  # C (DEC-11): saved acknowledgement within one second
LOCK_WAIT_REVIEW_MS = 50.0  # P (DEC-37.10): a review trigger, not a pass criterion
NOT_MEASURED, REACHED, NOT_REACHED = "not measured", "reached", "not reached"


def percentile(values: Sequence[float], fraction: float) -> float:
    """The nearest-rank percentile: the smallest value with at least `fraction` of the sample at
    or below it. A miss (inf) sorts above every number. Raise on an empty sample."""
    if not values:
        raise ValueError("an empty sample has no percentile")
    if not 0 < fraction <= 1:
        raise ValueError("the fraction must be in (0, 1]")
    ordered = sorted(values)
    rank = math.ceil(fraction * len(ordered))
    return ordered[rank - 1]


def live_interval(acknowledged_ms: float, painted_ms: float | None) -> float:
    """The live interval of one change (AT-130.4, AT-130.5, AT-130.9, AT-130.10).

    It uses only the acknowledgement in A and the paint in B. No request start, commit or frame
    time enters it, so a delayed save cannot start the interval earlier. A paint before the
    acknowledgement is 0 ms. No paint is a miss."""
    if painted_ms is None:
        return MISS
    return max(0.0, painted_ms - acknowledged_ms)


def sample_complete(saved: Iterable[str], measured: Iterable[str]) -> list[str]:
    """AT-130.8: the IDs of saved changes that have no sample entry. Empty when complete."""
    present = set(measured)
    return sorted(change for change in saved if change not in present)


@dataclass(frozen=True)
class Summary:
    """The sample size, p50, p95, maximum and misses of one series, in milliseconds."""

    count: int
    p50: float
    p95: float
    maximum: float
    misses: int

    @classmethod
    def of(cls, values: Sequence[float]) -> Summary:
        if not values:
            return cls(0, math.nan, math.nan, math.nan, 0)
        misses = sum(1 for value in values if math.isinf(value))
        return cls(
            len(values), percentile(values, 0.5), percentile(values, 0.95), max(values), misses
        )

    def passes(self, threshold_ms: float) -> bool:
        """True when the p95 is at most the threshold. An empty sample never passes."""
        return self.count > 0 and self.p95 <= threshold_ms

    def review_trigger(self, limit_ms: float = LOCK_WAIT_REVIEW_MS) -> str:
        """DEC-37.10: compare the raw p95, not a rounded value. An empty phase is not measured."""
        if self.count == 0:
            return NOT_MEASURED
        return REACHED if self.p95 > limit_ms else NOT_REACHED

    def as_dict(self) -> dict[str, float | int | None]:
        """Rounded for display only. No verdict reads these values."""

        def number(value: float) -> float | None:
            return None if math.isinf(value) or math.isnan(value) else round(value, 1)

        return {
            "count": self.count,
            "p50_ms": number(self.p50),
            "p95_ms": number(self.p95),
            "max_ms": number(self.maximum),
            "misses": self.misses,
        }

    def text(self) -> str:
        def shown(value: float) -> str:
            return "miss" if math.isinf(value) else "-" if math.isnan(value) else f"{value:.1f}"

        return (
            f"n={self.count} p50={shown(self.p50)} p95={shown(self.p95)}"
            f" max={shown(self.maximum)} misses={self.misses}"
        )
