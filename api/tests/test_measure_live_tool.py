"""The live workload tool of packet 033, round 2 (AC12, AC13). No database, no Docker.

Finding 5: the reload rule of the web client. Finding 6: the verdict of each hand-off bound.
Finding 7: an attempt that fails is kept, and an unmeasured phase fails the run.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from measure import backoff, probes
from measure.__main__ import problems, with_topics
from measure.clients import Window, reload_paths, window_reloads
from measure.phases import (
    EXPECTED_CLOSE,
    PAD_32K,
    Context,
    StallChange,
    child_burst,
    stall_change_report,
    stall_report,
)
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


SESSION, OTHER = "session-of-the-stalled-client", "another-session"


def _rows(batches: list[tuple[int, int]], stalled: float | None) -> list[probes.Handoff]:
    rows = [
        probes.Handoff(1.0 + i / 100, 0.01, n, size, "sent", SESSION)
        for i, (n, size) in enumerate(batches)
    ]
    if stalled is not None:
        rows.append(probes.Handoff(3.0, stalled, 8, 8 * 32800, "stalled", SESSION))
    return rows


GOOD = [(50, 1340), (11, 304), (7, 229621), (7, 229625), (6, 196824), (1, 307235)]


# Finding 6 of round 2, finding 5 of round 3 (AC13, AC18): each bound applied, for the rows and
# the close reason of the stalled connection
def test_stall_report_all_bounds() -> None:
    report = stall_report(_rows(GOOD, 1.07), 0.0, 2.0, 4.1, "slow_client")
    assert report["all_bounds_applied"] is True
    assert report["stalled_handoff_seconds"] == [1.07]
    assert report["stall_to_close_seconds"] == 1.1


# Adversarial: each bound that did not apply is a fault
@pytest.mark.parametrize(
    ("batches", "stalled", "reason", "closed", "flag"),
    [
        (GOOD, None, "slow_client", 4.1, "send_deadline_applied"),
        (GOOD, 1.07, "disconnected", 4.1, "send_deadline_applied"),
        (GOOD, 0.4, "slow_client", 4.1, "send_deadline_applied"),  # before the 1 s deadline
        (GOOD, 2.6, "slow_client", 6.0, "send_deadline_applied"),  # far after it
        (GOOD, 1.07, "slow_client", 9.0, "send_deadline_applied"),  # the close came late
        ([(60, 2000), *GOOD[1:]], 1.07, "slow_client", 4.1, "frames_bound_applied"),
        ([*GOOD[:2], (9, BATCH_BYTES + 1)], 1.07, "slow_client", 4.1, "bytes_bound_applied"),
        (GOOD[:-1], 1.07, "slow_client", 4.1, "large_frame_alone"),
    ],
)
def test_stall_report_detects_a_bound_that_did_not_apply(
    batches: list[tuple[int, int]], stalled: float | None, reason: str, closed: float, flag: str
) -> None:
    report = stall_report(_rows(batches, stalled), 0.0, 2.0, closed, reason)
    assert report[flag] is False and report["all_bounds_applied"] is False
    result = {"phases": [_phase("stall", 3, bounds=report)], "subscribe_errors": 0}
    assert problems(result)[0].startswith("stall: a hand-off bound did not apply")
    assert len(PAD_32K) == 32 * 1024


# Round 3, finding 5 adversarial: a stalled hand-off of another connection does not count
def test_stall_of_another_connection_does_not_count() -> None:
    rows = _rows(GOOD, None) + [probes.Handoff(3.0, 1.07, 8, 262_400, "stalled", OTHER)]
    mine = [row for row in rows if row.session == SESSION]
    assert stall_report(mine, 0.0, 2.0, 4.1, "slow_client")["send_deadline_applied"] is False


# Round 3, finding 4: a connection with no topic is not in the burst timings or the count
def test_burst_counts_only_connections_with_topics() -> None:
    times = [1.1, None, 0.9, 2.0]
    topics = [["project-board:a"], ["project-board:b"], [], []]
    assert with_topics(times, topics) == [1.1, None]


# Round 3, finding 6: a limit close with another code fails the run
def test_limit_close_with_another_code_fails_the_run() -> None:
    limits = {
        "results": [
            {"kind": "oversized", "close_code": 1009, "expected": 1009},
            {"kind": "rate", "close_code": 1000, "expected": 1008},
        ],
        "all_expected": False,
    }
    result = {"phases": [_phase("burst", 5, limit_checks=limits)], "subscribe_errors": 0}
    assert problems(result)[0].startswith("burst: a limit close had another code")
    assert EXPECTED_CLOSE == {"oversized": 1009, "rate": 1008}


class _FakeConnection:
    def __init__(self, fail_on: str) -> None:
        self.fail_on = fail_on
        self.statements: list[str] = []

    async def execute(self, statement: object) -> None:
        self.statements.append(str(statement))
        await asyncio.sleep(0.01)
        if self.fail_on in str(statement):
            raise TimeoutError


# Round 3, finding 7: only the lock statement is timed for a failed attempt
async def test_failed_lock_timing_covers_the_lock_statement_only() -> None:
    samples = probes.Samples()
    locking = probes.LockTimingConnection(_FakeConnection("pg_advisory_xact_lock"), samples)
    await locking.execute("SET CONSTRAINTS ALL IMMEDIATE")
    with pytest.raises(TimeoutError):
        await locking.execute("SELECT pg_advisory_xact_lock(1)")
    ((_, ms, kind),) = samples.failed
    assert kind == "outbox_lock:TimeoutError" and 5 <= ms < 500


# Round 3, finding 7 adversarial: a failed insert after the lock is not a lock-wait sample
async def test_failed_insert_is_not_a_lock_wait() -> None:
    samples = probes.Samples()
    locking = probes.LockTimingConnection(_FakeConnection("INSERT"), samples)
    with pytest.raises(TimeoutError):
        await locking.execute("INSERT INTO outbox VALUES (1)")
    assert samples.failed == []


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


# Round 4, finding 3: the access change is "during the stall" only when it started inside a
# stalled hand-off of the stalled connection
@pytest.mark.parametrize(
    ("started", "seen", "timing"),
    [
        (3.5, True, "during the stall"),
        (4.5, True, "after the stall was seen, outside the stalled hand-off"),
        (5.0, False, "after the close (fallback)"),
    ],
)
def test_stall_change_label(started: float, seen: bool, timing: str) -> None:
    rows = _rows(GOOD, 1.07)  # the stalled hand-off runs from 3.0 to 4.07
    change = StallChange(started, 250.0, 204, after_stall_seen=seen)
    assert stall_change_report(change, rows) == {"ms": 250.0, "status": 204, "timing": timing}


# Round 4, finding 4: an account that did not take part fails the run
def test_absent_account_fails_the_run() -> None:
    result = {
        "phases": [_phase("steady", 5)],
        "subscribe_errors": 0,
        "workload_absent": ["fix02-user-0007"],
    }
    assert problems(result) == ["workload accounts that did not take part: ['fix02-user-0007']"]


# ---- packet 053: the reconnect spread ----

LIVE_TS = Path(__file__).resolve().parents[2] / "web" / "src" / "live.ts"


def _ts_constant(source: str, name: str) -> float:
    match = re.search(rf"export const {name} = ([0-9_]+);", source)
    assert match, name
    return float(match.group(1).replace("_", ""))


# AC6: the burst tool uses the delay rule of the web client
def test_backoff_matches_the_web_client() -> None:
    source = LIVE_TS.read_text("utf-8")
    assert _ts_constant(source, "MIN_RETRY_MS") == backoff.MIN_RETRY_SECONDS * 1000
    assert _ts_constant(source, "MAX_RETRY_MS") == backoff.MAX_RETRY_SECONDS * 1000
    assert (
        _ts_constant(source, "FIRST_RETRY_CEILING_MS") == backoff.FIRST_RETRY_CEILING_SECONDS * 1000
    )
    # The same formula: full jitter from the floor to the doubled ceiling
    assert "FIRST_RETRY_CEILING_MS * 2 ** attempt" in source
    assert "MIN_RETRY_MS + random() * (ceiling - MIN_RETRY_MS)" in source


# AC6: the first window is 1 to 5 seconds, the ceiling doubles up to 30 seconds
def test_retry_delay_window() -> None:
    assert backoff.retry_delay(0, lambda: 0.0) == 1.0
    assert backoff.retry_delay(0, lambda: 0.5) == 3.0
    assert backoff.retry_delay(0, lambda: 1.0) == 5.0
    assert [backoff.retry_delay(n, lambda: 1.0) for n in range(5)] == [5, 10, 20, 30, 30]
    # Adversarial: a huge attempt number stays inside 1 to 30 seconds
    assert 1.0 <= backoff.retry_delay(10_000, lambda: 0.999) <= 30.0


# AC7: the spread case draws its delays from a seed, over the whole first window
def test_spread_delays_are_seeded() -> None:
    delays = backoff.first_delays(100, 53)
    assert delays == backoff.first_delays(100, 53)
    assert delays != backoff.first_delays(100, 54)
    assert all(1.0 <= d < 5.0 for d in delays)
    assert min(delays) < 1.5 and max(delays) > 4.5
    # Adversarial: no two clients share a delay, unlike the old 1-second first retry
    assert len(set(delays)) == 100


# AC7: both processes reload the same paths
def test_reload_paths() -> None:
    assert reload_paths("project-board:p", None) == ["/api/v1/projects/p/board"]
    assert reload_paths("project-board:p", "todo") == ["/api/v1/projects/p/board/columns/todo"]
    assert reload_paths("task:t", None) == ["/api/v1/tasks/t", "/api/v1/tasks/t/activity"]
    assert reload_paths("user:u", None) == ["/api/v1/me/notifications/unread-count"]
    assert reload_paths("team-board:x", None) == []


# AC7: the child process reads its job on standard input and answers in JSON
async def test_child_job_round_trip() -> None:
    ctx = cast(Context, SimpleNamespace(url="ws://127.0.0.1:9/api/v1/live", origin="o"))
    result = await child_burst(ctx, [], [], 0.0)
    assert result == {"times": [], "reloads": 0, "reload_failures": 0, "errors": 0}


def _burst(name: str, stress: bool, **extra: object) -> dict[str, object]:
    return _phase(name, 5, stress=stress, burst_connections=100, **extra)


# AC8: a stress case that fails its reconnects or gets 503 does not fail the run
def test_stress_case_does_not_fail_the_run() -> None:
    stress = _burst("burst_all_at_once", True, reconnected=10)
    stress["statuses"] = {"200": 10, "503": 4}
    result = {
        "phases": [_burst("burst", False, reconnected=100), stress],
        "subscribe_errors": 0,
        "unavailable_before_stress": 0,
        "closures_whole_run": {"unavailable": 90},
    }
    assert problems(result) == []


# AC8: the same faults in the spread case fail the run
def test_spread_case_failure_fails_the_run() -> None:
    result = {
        "phases": [_burst("burst", False, reconnected=97)],
        "subscribe_errors": 0,
        "unavailable_before_stress": 3,
    }
    assert problems(result) == [
        "burst: 97 of 100 reconnected",
        "3 connections closed as unavailable (the access check failed)",
    ]


# AC8 adversarial: unavailable closures that come only in the stress cases do not fail the run,
# but a run without the key (packet 033 results) still counts the whole run
def test_unavailable_in_stress_does_not_fail_the_run() -> None:
    base = {"phases": [_burst("burst", False, reconnected=100)], "subscribe_errors": 0}
    stress_only = {**base, "unavailable_before_stress": 0, "closures_whole_run": {"unavailable": 5}}
    assert problems(stress_only) == []
    old_result = {**base, "closures_whole_run": {"unavailable": 5}}
    assert problems(old_result) == ["5 connections closed as unavailable (the access check failed)"]
