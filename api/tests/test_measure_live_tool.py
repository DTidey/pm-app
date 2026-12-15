"""The live workload tool of packet 033, round 2 (AC12, AC13). No database, no Docker.

Finding 5: the reload rule of the web client. Finding 6: the verdict of each hand-off bound.
Finding 7: an attempt that fails is kept, and an unmeasured phase fails the run.
"""

from __future__ import annotations

import asyncio
from collections import Counter

import pytest

from measure import probes
from measure.__main__ import problems
from measure.clients import Window, window_reloads
from measure.phases import PAD_32K, stall_report
from pm.live.handoff import BATCH_BYTES


# Finding 5: one reload for each named column, as web/src/useLiveBoard.ts does
def test_one_reload_per_changed_column() -> None:
    assert window_reloads(Window(columns={"todo", "in_progress"})) == [
        "in_progress",
        "todo",
    ]


# Finding 5: a task frame or view.refetch reloads the whole view once
def test_whole_view_reload() -> None:
    assert window_reloads(Window(columns={"todo"}, whole=True)) == [None]
    assert window_reloads(Window()) == [None]


# Finding 7 (AC12): a lock attempt that times out is kept with its time and error class
async def test_timed_out_attempt_is_kept() -> None:
    samples = probes.Samples()

    async def times_out() -> None:
        await asyncio.sleep(0.02)
        raise TimeoutError

    with pytest.raises(TimeoutError):
        await probes.timed_failures(samples, "outbox_publish", times_out)()
    ((_, ms, kind),) = samples.failed
    assert kind == "outbox_publish:TimeoutError" and ms >= 15


def _phase(name: str, count: int, **extra: object) -> dict[str, object]:
    return {
        "phase": name,
        "statuses": {"200": 10},
        "outbox_review_trigger": "not measured" if count == 0 else "not reached",
        **extra,
    }


# Finding 7 adversarial: an empty phase fails the run
def test_unmeasured_phase_fails_the_run() -> None:
    result = {"phases": [_phase("steady", 5), _phase("burst", 0)], "subscribe_errors": 0}
    assert problems(result) == ["burst: no outbox lock wait was measured"]


# Finding 5 adversarial: a subscription error fails the run
def test_subscribe_error_fails_the_run() -> None:
    result = {"phases": [_phase("steady", 5)], "subscribe_errors": 2}
    assert problems(result) == ["2 subscriptions got error"]


def _samples(batches: list[tuple[int, int]], stalled: bool) -> probes.Samples:
    samples = probes.Samples()
    samples.batches = [(1.0 + i / 100, n, size) for i, (n, size) in enumerate(batches)]
    if stalled:
        samples.handoffs = [(3.0, 1.07, 8, "stalled")]
    return samples


GOOD = [(50, 1340), (10, 300), (7, 229621), (7, 229625), (6, 196824), (1, 307235)]


# Finding 6 (AC13): each bound applied, with the close reason
def test_stall_report_all_bounds() -> None:
    report = stall_report(_samples(GOOD, True), 0.0, 2.0, 4.5, Counter(slow_client=1))
    assert report["all_bounds_applied"] is True
    assert report["stalled_handoff_seconds"] == [1.07]
    assert report["stall_to_close_seconds"] == 1.5


# Finding 6 adversarial: no stalled hand-off, or no slow_client close, is a fault
@pytest.mark.parametrize(
    ("batches", "stalled", "closures", "flag"),
    [
        (GOOD, False, Counter(slow_client=1), "send_deadline_applied"),
        (GOOD, True, Counter(disconnected=1), "send_deadline_applied"),
        ([(60, 2000), *GOOD[1:]], True, Counter(slow_client=1), "frames_bound_applied"),
        ([*GOOD[:2], (9, BATCH_BYTES + 1)], True, Counter(slow_client=1), "bytes_bound_applied"),
        (GOOD[:-1], True, Counter(slow_client=1), "large_frame_alone"),
    ],
)
def test_stall_report_detects_a_bound_that_did_not_apply(
    batches: list[tuple[int, int]], stalled: bool, closures: Counter[str], flag: str
) -> None:
    report = stall_report(_samples(batches, stalled), 0.0, 2.0, 4.5, closures)
    assert report[flag] is False and report["all_bounds_applied"] is False
    result = {"phases": [_phase("stall", 3, bounds=report)], "subscribe_errors": 0}
    assert problems(result)[0].startswith("stall: a hand-off bound did not apply")
    assert len(PAD_32K) == 32 * 1024


# Round 2 adversarial: a burst that does not reconnect every connection, or a fail-closed close
# of the access check (AC-27 rule 18), fails the run
def test_burst_and_fail_closed_fail_the_run() -> None:
    burst = _phase("burst", 5, reconnected=99, burst_connections=100)
    result = {
        "phases": [burst],
        "subscribe_errors": 0,
        "closures_whole_run": {"unavailable": 100, "disconnected": 3},
    }
    assert problems(result) == [
        "burst: 99 of 100 reconnected",
        "100 connections closed as unavailable (the access check failed)",
    ]
