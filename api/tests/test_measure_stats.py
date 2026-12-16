"""The pure measurement rules of packet 033 (AC3-AC6, AC8, AC11). No database, no Docker.

Live update delivery row (C, DEC-37.3, N-011) and the AT-130 catalogue cases.
"""

from __future__ import annotations

import math

import pytest

from measure.stats import (
    LIVE_THRESHOLD_MS,
    MISS,
    NOT_MEASURED,
    NOT_REACHED,
    REACHED,
    Summary,
    live_interval,
    percentile,
    sample_complete,
)


# AC3 (AT-130.9): the interval runs from the acknowledgement in A to the paint in B
def test_interval_runs_from_acknowledgement_to_paint() -> None:
    assert live_interval(acknowledged_ms=1000.0, painted_ms=1340.5) == pytest.approx(340.5)


# AC5 (AT-130.5): a paint before the acknowledgement counts as 0 ms
@pytest.mark.parametrize("painted", [999.9, 500.0, 0.0])
def test_paint_before_acknowledgement_is_zero(painted: float) -> None:
    assert live_interval(acknowledged_ms=1000.0, painted_ms=painted) == 0.0


# AC4 (AT-130.4): a change that never appears is a miss over one second
def test_missing_paint_is_a_miss() -> None:
    interval = live_interval(acknowledged_ms=1000.0, painted_ms=None)
    assert interval == MISS and interval > LIVE_THRESHOLD_MS


# AC6 (AT-130.10): a delayed save starts the interval later, at its acknowledgement. The rule
# takes no request start, so a save that waited 750 ms before the server cannot lengthen or
# shorten the interval of the same paint delay
def test_delayed_save_does_not_shorten_the_interval() -> None:
    normal = live_interval(acknowledged_ms=1000.0, painted_ms=1300.0)
    delayed = live_interval(acknowledged_ms=1750.0, painted_ms=2050.0)
    assert delayed == normal == 300.0


# AC11 (AT-130.1): nearest-rank p95 over the whole sample, misses sort above every value
def test_percentile_nearest_rank() -> None:
    values = [float(n) for n in range(1, 101)]
    assert percentile(values, 0.95) == 95.0
    assert percentile(values, 0.5) == 50.0
    assert percentile([7.0], 0.95) == 7.0


def test_misses_push_the_p95_over_the_threshold() -> None:
    # 94 fast changes and 6 misses: the p95 is a miss, so the sample fails.
    sample = [100.0] * 94 + [MISS] * 6
    summary = Summary.of(sample)
    assert summary.misses == 6 and math.isinf(summary.p95)
    assert not summary.passes(LIVE_THRESHOLD_MS)
    assert summary.as_dict()["p95_ms"] is None


def test_five_percent_over_still_passes_at_the_boundary() -> None:
    # Exactly 5% over one second: the 95th value is still fast.
    sample = [200.0] * 95 + [5000.0] * 5
    assert Summary.of(sample).passes(LIVE_THRESHOLD_MS)
    assert not Summary.of([200.0] * 94 + [5000.0] * 6).passes(LIVE_THRESHOLD_MS)


# Adversarial: an empty sample never passes, and a bad fraction is refused
def test_empty_sample_never_passes() -> None:
    assert not Summary.of([]).passes(LIVE_THRESHOLD_MS)
    with pytest.raises(ValueError):
        percentile([], 0.95)


@pytest.mark.parametrize("fraction", [0.0, -0.1, 1.5])
def test_bad_fraction_refused(fraction: float) -> None:
    with pytest.raises(ValueError):
        percentile([1.0], fraction)


# AC8 (AT-130.8): every saved change is in the sample
def test_sample_complete() -> None:
    assert sample_complete(["a", "b"], ["b", "a"]) == []
    assert sample_complete(["a", "b", "c"], ["a"]) == ["b", "c"]


# Adversarial: a sample entry without a saved change does not hide a missing one
def test_extra_sample_entries_do_not_hide_a_gap() -> None:
    assert sample_complete(["a", "b"], ["a", "x", "y"]) == ["b"]


# Round 2, finding 7 (AC12): the review trigger reads the raw p95, never a rounded value
def test_review_trigger_uses_the_raw_p95() -> None:
    assert Summary.of([50.04] * 20).review_trigger() == REACHED
    assert Summary.of([50.04] * 20).as_dict()["p95_ms"] == 50.0  # display only
    assert Summary.of([50.0] * 20).review_trigger() == NOT_REACHED


# Round 2, finding 7 adversarial: an empty phase is not measured, never "below 50 ms"
def test_empty_phase_is_not_measured() -> None:
    assert Summary.of([]).review_trigger() == NOT_MEASURED
