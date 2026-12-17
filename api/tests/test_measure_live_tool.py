"""The live workload tool of packet 033, round 2 (AC12, AC13). No database, no Docker.

Finding 5: the reload rule of the web client. Finding 6: the verdict of each hand-off bound.
Finding 7: an attempt that fails is kept, and an unmeasured phase fails the run.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import re
import time
import uuid
from collections.abc import AsyncIterator
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from starlette.websockets import WebSocket
from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Request, Response

import measure.__main__ as measure_main
from measure import backoff, burst_child, clients, phases, probes, watch_probe
from measure.__main__ import burst_case, burst_phases, problems, spread_problems, with_topics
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
from measure.workload import Account
from pm.auth.sessions import SessionLimits
from pm.live import access
from pm.live.connection import LiveConnection
from pm.live.handoff import BATCH_BYTES
from pm.live.protocol import CloseReason, MessageGate
from pm.live.registry import LiveRegistry
from pm.live.stats import LiveStats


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
    # Adversarial: almost every client has its own delay (whole milliseconds, as in the browser),
    # unlike the old 1-second first retry
    assert len(set(delays)) >= 95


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
    assert result == {
        "times": [],
        "open_at_end": [],
        "reloads": 0,
        "reload_failures": 0,
        "reload_failures_by_kind": {},
        "errors": 0,
    }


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


# ---- packet 053 round 2: the access check timings and Codex round 1 findings 1 to 3 ----


# AC15: the probe report gives the pool wait, the query time and the time for each connection
def test_watch_probe_report() -> None:
    samples = watch_probe.WatchSamples()
    samples.pool_waits += [(1.0, 2.0), (2.0, 300.0), (9.0, 50.0)]
    samples.examinations += [
        watch_probe.Examined(2.0, 400.0, 300.0, 100, 20, 200, True),
        watch_probe.Examined(3.0, 2000.0, 1500.0, 100, 20, 200, False),
    ]
    samples.failed_closed.append(4.0)
    report = samples.report(0.0, 5.0)
    assert report["pool_wait"]["count"] == 2 and report["pool_wait"]["max_ms"] == 300.0
    assert report["examination_queries"]["max_ms"] == 100.0  # 400 ms less 300 ms pool wait
    assert report["per_connection"]["max_ms"] == 4.0
    assert report["unfinished_examinations"] == 1
    assert report["unfinished_examination_pool_wait"]["max_ms"] == 1500.0
    assert report["connections_max"] == 100 and report["failed_closed"] == 1
    # Adversarial: a sample outside the window does not count
    assert samples.report(5.0, 10.0)["pool_wait"]["count"] == 1


# Packet 056 AC7: the probe times the one snapshot of each examination, and restores it after
async def test_watch_probe_times_the_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    @contextlib.asynccontextmanager
    async def fake(engine: object, user_ids: object) -> AsyncIterator[tuple[str, dict[str, str]]]:
        yield "connection", {"user": "actor"}

    monkeypatch.setattr(access, "actors_snapshot", fake)
    module = cast(Any, access)  # the name is not re-exported
    watcher = cast(Any, SimpleNamespace(engine=object()))
    with watch_probe.installed(watcher) as samples:
        async with module.actors_snapshot(watcher.engine, ["user"]) as pair:
            assert pair == ("connection", {"user": "actor"})
    assert len(samples.user_snapshots) == 1
    assert module.actors_snapshot is fake


def _case_context() -> phases.Context:
    """A burst case context with the closures of an earlier case already counted."""
    ctx = SimpleNamespace(
        open_errors=0, closures=probes.KeptCounter(), live=[], samples=probes.Samples()
    )
    ctx.closures.update({"unavailable": 7})  # an earlier case: not counted in this one
    return cast(phases.Context, ctx)


def _patch_case(
    monkeypatch: pytest.MonkeyPatch, ctx: phases.Context, errors: int, closures: dict[str, int]
) -> None:
    async def open_all(
        ctx_: object, tokens: list[str], topics: object, delays: object = None
    ) -> list[float]:
        ctx.open_errors += errors
        return [0.5 for _ in tokens]

    async def close_all(ctx_: object) -> None:
        ctx.closures.update(closures)

    async def nothing(*args: object) -> object:
        return {"results": [], "all_expected": True} if args and args[-1] == ["limit"] else True

    monkeypatch.setattr(phases, "open_all", open_all)
    monkeypatch.setattr(phases, "close_all", close_all)
    monkeypatch.setattr(phases, "settled", nothing)
    monkeypatch.setattr(phases, "hold", nothing)
    monkeypatch.setattr(phases, "limit_checks", nothing)


_OPTIONS = cast(argparse.Namespace, SimpleNamespace(burst=0.0, burst_seed=53))
_TOKENS, _TOPICS = ["a", "b"], [["project-board:p"], ["project-board:q"]]


# AC16 (Codex finding 1): the subscription errors of a stress case stay in its own record
async def test_stress_errors_do_not_count(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _case_context()
    _patch_case(monkeypatch, ctx, errors=2, closures={})
    made = {"limit": ["limit"]}
    stress = await burst_case(ctx, "burst_all_at_once", _TOKENS, _TOPICS, made, _OPTIONS)
    assert stress["subscribe_errors"] == 2 and ctx.open_errors == 0
    spread = await burst_case(ctx, "burst", _TOKENS, _TOPICS, made, _OPTIONS)
    assert spread["subscribe_errors"] == 2 and ctx.open_errors == 2


# AC16 (Codex finding 3): a case counts the closures of its own connections only, after its close
async def test_case_counts_only_its_closures(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _case_context()
    _patch_case(monkeypatch, ctx, errors=0, closures={"disconnected": 2})
    made = {"limit": ["limit"]}
    notes = await burst_case(ctx, "burst_all_at_once", _TOKENS, _TOPICS, made, _OPTIONS)
    assert notes["closures"] == {"disconnected": 2}  # not the 7 unavailable of an earlier case


class _ClosingSocket:
    """A connection that the server closes at the first send, as during `hello`."""

    close_code, close_reason = 1011, "gone"

    async def send(self, message: str) -> None:
        raise ConnectionClosed(None, None)


# AC16 (Codex finding 2): a close during hello is a failed open, and the tool goes on
async def test_close_during_hello_is_a_failed_open(monkeypatch: pytest.MonkeyPatch) -> None:
    async def connect(*args: object, **kwargs: object) -> _ClosingSocket:
        return _ClosingSocket()

    monkeypatch.setattr(clients, "connect", connect)
    client = clients.LiveClient("ws://x/api/v1/live", "o", "token", ["user:u"], clients.Frames())
    assert await client.open(lambda *args: asyncio.sleep(0, False)) is None
    assert client.refused == 1


# ---- packet 053 round 3: Codex findings 1 and 2 ----


class _FakeClient:
    def __init__(self, open_at_end: bool) -> None:
        self.open_at_end = open_at_end

    def is_open(self) -> bool:
        return self.open_at_end


# Codex round 3, finding 1: a real handshake refused with 503 is a failed open, also for a viewer
async def test_refused_handshake_is_not_open() -> None:
    def refuse(connection: ServerConnection, request: Request) -> Response:
        return connection.respond(HTTPStatus.SERVICE_UNAVAILABLE, "busy\n")

    async def handler(connection: ServerConnection) -> None:
        await connection.wait_closed()

    async with serve(handler, "127.0.0.1", 0, process_request=refuse) as server:
        port = server.sockets[0].getsockname()[1]
        viewer = clients.LiveClient(
            f"ws://127.0.0.1:{port}/api/v1/live", "o", "token", [], clients.Frames()
        )
        assert await viewer.open(lambda *args: asyncio.sleep(0, False)) is None
    assert viewer.refused == 1 and not viewer.is_open()


# Codex round 3, finding 1: one viewer refused in the spread case fails the case. Its count is
# "2 of 3 reconnected", apart from "2 of 2 subscribed"
async def test_refused_viewer_fails_the_spread_case(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _case_context()
    _patch_case(monkeypatch, ctx, errors=0, closures={"disconnected": 2})
    topics = [["project-board:p"], ["project-board:q"], []]  # the third client is a viewer

    async def open_all(
        ctx_: object, tokens: list[str], topics_: object, delays: object = None
    ) -> list[float | None]:
        ctx.live.extend([_FakeClient(True), _FakeClient(True), _FakeClient(False)])  # type: ignore[list-item]
        return [0.5, 0.6, None]

    monkeypatch.setattr(phases, "open_all", open_all)
    notes = await burst_case(ctx, "burst", ["a", "b", "v"], topics, {"limit": []}, _OPTIONS)
    assert (notes["reconnected"], notes["burst_connections"]) == (2, 3)
    assert (notes["subscribed"], notes["connections_with_topic"]) == (2, 2)
    assert spread_problems({"phase": "burst", **notes}) == ["burst: 2 of 3 reconnected"]


def _accounts() -> list[Account]:
    return [Account("fix02-user-0001", True, "a"), Account("fix02-user-0060", False, "v")]


def _patch_phases(
    monkeypatch: pytest.MonkeyPatch, first_drain: bool, drained: dict[str, bool]
) -> list[str]:
    """Each case reports `drained[name]` as its drain result. Return the cases that ran."""
    ran: list[str] = []
    drains = iter([first_drain])

    async def close_all(ctx_: object) -> None:
        return None

    async def settled(ctx_: object) -> bool:
        return next(drains)

    async def case(ctx_: object, name: str, *args: object) -> dict[str, object]:
        ran.append(name)
        return {"settled": drained[name]}

    monkeypatch.setattr(phases, "close_all", close_all)
    monkeypatch.setattr(phases, "settled", settled)
    monkeypatch.setattr(measure_main, "burst_case", case)
    return ran


_TOPICS_2 = [["project-board:p"], []]


# Codex round 3, finding 2: a spread case that does not drain is Inconclusive, never Pass, and no
# stress case runs after it
async def test_spread_drain_timeout_is_inconclusive(monkeypatch: pytest.MonkeyPatch) -> None:
    ran = _patch_phases(monkeypatch, True, {"burst": False})
    ctx = _case_context()
    windows, _, inconclusive = await burst_phases(
        ctx, _accounts(), _TOPICS_2, {"burst": [], "limit": []}, _OPTIONS
    )
    assert ran == ["burst"] and len(windows) == 1
    assert inconclusive is not None and inconclusive.startswith("spread case")
    result = {"phases": [], "subscribe_errors": 0, "burst_inconclusive": inconclusive}
    assert problems(result)[0].startswith("burst: Inconclusive: spread case")


# Codex round 3, finding 2: when the connections before the spread case do not drain, no case
# runs, and the burst is Inconclusive
async def test_drain_timeout_before_spread_is_inconclusive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ran = _patch_phases(monkeypatch, False, {})
    windows, _, inconclusive = await burst_phases(
        _case_context(), _accounts(), _TOPICS_2, {"burst": [], "limit": []}, _OPTIONS
    )
    assert ran == [] and windows == []
    assert inconclusive is not None and inconclusive.startswith("before the spread case")


# Codex round 3, finding 2: a stress case that does not drain is recorded in its own report and
# stops the burst before the next case. It does not fail the run
async def test_stress_drain_timeout_stops_the_next_case(monkeypatch: pytest.MonkeyPatch) -> None:
    drained = {"burst": True, "burst_all_at_once": False, "burst_all_at_once_process": True}
    ran = _patch_phases(monkeypatch, True, drained)
    windows, _, inconclusive = await burst_phases(
        _case_context(), _accounts(), _TOPICS_2, {"burst": [], "limit": []}, _OPTIONS
    )
    assert ran == ["burst", "burst_all_at_once"] and inconclusive is None
    assert "did not run" in windows[1].notes["stopped"]


# ---- packet 055: Codex round 3 findings 2 to 5 and round 1 finding 5 of packet 053 ----


def _client(topics: list[str] | None = None) -> clients.LiveClient:
    return clients.LiveClient("ws://x/api/v1/live", "o", "token", topics or [], clients.Frames())


# AC8: a reload that raises is a failed reload, and `close_all()` gives it to the case record
async def test_reload_exception_is_counted() -> None:
    async def broken(token: str, topic: str, column: str | None) -> bool:
        raise RuntimeError("reload broke")

    client = _client(["project-board:p"])
    client.loads.append(asyncio.create_task(client._load(broken, "project-board:p", None)))
    ctx = cast(phases.Context, SimpleNamespace(live=[client], reload_failures=[]))
    await phases.close_all(ctx)
    assert [kind for _, kind in ctx.reload_failures] == ["exception"]
    # Adversarial: an OSError (a reset reload) is no longer silent either
    reset = _client()

    async def refused(token: str, topic: str, column: str | None) -> bool:
        raise ConnectionResetError

    await reset._load(refused, "user:u", None)
    assert [kind for _, kind in reset.failed_loads] == ["exception"]


# AC8: a reload that has not ended 10 seconds after the close is a failed reload. A reload that
# ends in time is not
async def test_unfinished_reload_is_counted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.2)
    client = _client()

    async def never() -> None:
        await asyncio.Event().wait()

    hung = asyncio.create_task(never())
    quick = asyncio.create_task(asyncio.sleep(0.05))
    client.loads += [hung, quick]
    await client.close()
    assert [kind for _, kind in client.failed_loads] == ["unfinished"]
    assert hung.cancelled() or hung.cancelling()
    assert quick.done() and not quick.cancelled()


# Round 2 (Codex finding 2): the 10-second grace starts when the socket closes. A reload still
# running at the cleanup, after the grace, fails at once: the cleanup gives it no new grace
async def test_reload_grace_starts_at_socket_close(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.2)
    client = _client()

    async def never() -> None:
        await asyncio.Event().wait()

    client.loads.append(asyncio.create_task(never()))
    client.socket_closed()  # the server closed the socket
    await asyncio.sleep(0.3)  # the grace ends before the cleanup of the tool
    started = time.monotonic()
    await client.close()
    assert time.monotonic() - started < 0.15  # no second grace from the cleanup
    assert [kind for _, kind in client.failed_loads] == ["unfinished"]


# Round 2 (Codex finding 2): a reload that ends after the grace counts as a failure, also when it
# ends before the cleanup. A reload that ends inside the grace does not count
async def test_late_reload_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.1)

    def slow(seconds: float) -> clients.Refetch:
        async def refetch(token: str, topic: str, column: str | None) -> bool:
            await asyncio.sleep(seconds)
            return False

        return refetch

    late, in_time = _client(), _client()
    late.socket_closed()
    in_time.socket_closed()
    await asyncio.gather(
        late._load(slow(0.3), "user:u", None), in_time._load(slow(0.01), "user:u", None)
    )
    assert [kind for _, kind in late.failed_loads] == ["unfinished"]
    assert in_time.failed_loads == []


# Round 4 (Codex F2): a reload that ends with CancelledError, inside the grace, counts as a
# failed reload. A reload that the cleanup cancels after the grace counts once, as `unfinished`
async def test_cancelled_reload_is_counted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.2)

    async def cancelled(token: str, topic: str, column: str | None) -> bool:
        raise asyncio.CancelledError  # for example a reload that a library cancelled

    async def never() -> None:
        await asyncio.Event().wait()

    client = _client()
    client.loads += [
        asyncio.create_task(client._load(cancelled, "user:u", None)),
        asyncio.create_task(never()),
    ]
    await client.close()
    assert sorted(kind for _, kind in client.failed_loads) == ["cancelled", "unfinished"]


class _ChildClient:
    """A child client whose one reload raised."""

    errors = 0

    def __init__(self, *args: object) -> None:
        self.failed_loads = [(0.0, "exception")]

    async def open(self, refetch: object) -> float:
        return 0.1

    def is_open(self) -> bool:
        return True

    async def close(self) -> None:
        return None


# AC8: the child process counts a reload that raised as well as a reload with a wrong status
async def test_child_counts_reload_exceptions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "LiveClient", _ChildClient)  # the module of the child too
    job = {
        "url": "ws://127.0.0.1:9/api/v1/live",
        "origin": "o",
        "clients": [{"token": "t", "topics": ["user:u"]}],
        "delays": None,
        "hold_seconds": 0.0,
    }
    result = await burst_child.run(job)
    assert result["reload_failures"] == 1
    assert result["reload_failures_by_kind"] == {"exception": 1}


# AC9: a server that closes the TCP connection without an HTTP answer gives `InvalidMessage`. The
# client counts as refused, and the tool goes on
async def test_invalid_message_is_a_refused_client() -> None:
    async def hang_up(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readuntil(b"\r\n\r\n")
        writer.close()

    server = await asyncio.start_server(hang_up, "127.0.0.1", 0)
    async with server:
        port = server.sockets[0].getsockname()[1]
        client = clients.LiveClient(
            f"ws://127.0.0.1:{port}/api/v1/live", "o", "token", [], clients.Frames()
        )
        assert await client.open(lambda *args: asyncio.sleep(0, False)) is None
    assert client.refused == 1 and not client.is_open()


# AC10: a handshake that the server is still accepting keeps the drain open
async def test_drain_waits_for_handshakes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(phases, "SETTLE_SECONDS", 0.1)
    registry = LiveRegistry(cast(AsyncEngine, None), SessionLimits(60, 60), LiveStats())
    ctx = cast(phases.Context, SimpleNamespace(app=SimpleNamespace(state=_State(registry))))
    with registry.waiting() as place:
        assert place and len(registry) == 0
        assert await phases.settled(ctx) is False
    assert await phases.settled(ctx) is True


class _State:
    def __init__(self, registry: LiveRegistry) -> None:
        self.live_registry = registry


# AC11: the probe names the check that asked for each `unavailable` close. Here the real deadline
# timer fails closed on an unreachable database. Only the request that decides the reason counts
async def test_close_sources_are_recorded() -> None:
    unreachable = create_async_engine(
        "postgresql+psycopg://nobody@127.0.0.1:9/none", connect_args={"connect_timeout": 1}
    )
    try:
        with probes.installed() as samples:
            connection = LiveConnection(
                cast(WebSocket, SimpleNamespace()),
                unreachable,
                SessionLimits(60, 60),
                uuid.uuid4(),
                uuid.uuid4(),
                LiveStats(),
                MessageGate(),
            )
            await connection._watch_deadline()
            connection.request_close(CloseReason.UNAVAILABLE)  # a later request: not counted
            other = LiveConnection(
                cast(WebSocket, SimpleNamespace()),
                unreachable,
                SessionLimits(60, 60),
                uuid.uuid4(),
                uuid.uuid4(),
                LiveStats(),
                MessageGate(),
            )
            other.request_close(CloseReason.SLOW_CLIENT)  # another reason: not counted
    finally:
        await unreachable.dispose()
    assert connection.closing
    # Round 2: the timer read moved to `_read_time_left()`, which asks for the close
    assert measure_main.close_sources(samples, 0.0) == {"_read_time_left": 1}
    # After the block the real method is back
    assert LiveConnection.request_close.__qualname__ == "LiveConnection.request_close"


# AC11 (round 1 finding 5 of packet 053): each burst case names its reload path
async def test_burst_case_names_its_reload_path(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = _case_context()
    _patch_case(monkeypatch, ctx, errors=0, closures={})

    async def child(*args: object) -> dict[str, object]:
        return {"times": [0.5, 0.5], "open_at_end": [True, True], "errors": 0}

    monkeypatch.setattr(phases, "child_burst", child)
    made = {"limit": ["limit"]}
    paths = {}
    for name in ("burst", "burst_all_at_once", "burst_all_at_once_process"):
        notes = await burst_case(ctx, name, _TOKENS, _TOPICS, made, _OPTIONS)
        paths[name] = notes["reload_path"]
        assert notes["unavailable_sources"] == {}
    assert paths["burst"] == paths["burst_all_at_once"] == measure_main.IN_PROCESS_RELOAD
    assert paths["burst_all_at_once_process"] == measure_main.CHILD_RELOAD


# ---- packet 059: the follow-ups of the burst tool (packet 055) ----


def _scripted_gets(monkeypatch: pytest.MonkeyPatch, answers: list[int | None]) -> None:
    """Each GET of the child reloads gives the next answer: a status, or None for an OSError."""
    queue = list(answers)

    async def get(self: burst_child.HttpReloads, path: str, token: str) -> int:
        answer = queue.pop(0)
        if answer is None:
            raise ConnectionResetError
        return answer

    monkeypatch.setattr(burst_child.HttpReloads, "get", get)


class _ReloadingChildClient(_ChildClient):
    """A child client that runs one task reload (two GETs) when it opens."""

    def __init__(self, *args: object) -> None:
        self.failed_loads = []

    async def open(self, refetch: Any) -> float:
        await refetch("t", "task:x", None)
        return 0.1


# AC8 (Codex finding 3 of `49940e6`, F3 of `bbac238`): the child labels a refused or reset reload
# `oserror` and an HTTP failure with its status. The label `status` is gone
async def test_child_labels_oserror_apart_from_status(monkeypatch: pytest.MonkeyPatch) -> None:
    _scripted_gets(monkeypatch, [None, 500, 200, 503])
    reloads = burst_child.HttpReloads("ws://127.0.0.1:9/api/v1/live")
    assert await reloads.refetch("t", "task:x", None)  # an OSError, then a 500
    assert not await reloads.refetch("t", "project-board:p", None)  # one GET, 200
    assert reloads.count == 3
    assert reloads.failures == {"oserror": 1, "500": 1}
    monkeypatch.setattr(clients, "LiveClient", _ReloadingChildClient)
    job = {
        "url": "ws://127.0.0.1:9/api/v1/live",
        "origin": "o",
        "clients": [{"token": "t", "topics": ["task:x"]}],
        "delays": None,
        "hold_seconds": 0.0,
    }
    _scripted_gets(monkeypatch, [None, 503])
    result = await burst_child.run(job)
    assert result["reload_failures_by_kind"] == {"oserror": 1, "503": 1}
    assert result["reload_failures"] == 2


# AC9 (Codex finding 2 of `dee3e4b`): a late HTTP 500 reload counts once, under its status, in
# both processes. A late reload that answered 200 still counts as `unfinished`
async def test_late_failed_reload_counts_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.05)

    async def slow_answer(*args: Any, **kwargs: Any) -> Any:
        await asyncio.sleep(0.15)  # past the grace
        return SimpleNamespace(status=500)

    asgi = getattr(phases, "asgi_client")  # noqa: B009 - not re-exported
    monkeypatch.setattr(asgi, "request", slow_answer)
    ctx = SimpleNamespace(app=None, reload_failures=[], reloads=0)
    in_process = _client()
    in_process.socket_closed()
    await in_process._load(partial_refetch(ctx), "project-board:p", None)
    assert [status for _, status in ctx.reload_failures] == [500]
    assert in_process.failed_loads == []
    # The child process: the same rule through HttpReloads
    child = _client()
    reloads = burst_child.HttpReloads("ws://127.0.0.1:9/api/v1/live")

    async def slow_get(self: Any, path: str, token: str) -> int:
        await asyncio.sleep(0.15)
        return 500

    monkeypatch.setattr(burst_child.HttpReloads, "get", slow_get)
    child.socket_closed()
    await child._load(reloads.refetch, "project-board:p", None)
    assert reloads.failures == {"500": 1}
    assert child.failed_loads == []
    # Adversarial: a late reload that answered 200 is still `unfinished`
    _scripted_gets(monkeypatch, [200])
    await child._load(reloads.refetch, "project-board:p", None)
    assert [kind for _, kind in child.failed_loads] == ["unfinished"]


def partial_refetch(ctx: Any) -> clients.Refetch:
    async def refetch(token: str, topic: str, column: str | None) -> bool:
        return await phases.Context.refetch(ctx, token, topic, column)

    return refetch


# AC9 (Codex finding 2 of `dee3e4b`): a load task with three column reloads that never end owes
# three reloads. The cleanup counts each of them, not one for the task. A task that ends in
# CancelledError after its first reload counts its two owed reloads as `cancelled`
async def test_owed_column_reloads_count_each(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.1)
    monkeypatch.setattr(clients, "DEBOUNCE_SECONDS", 0.0)

    async def never(token: str, topic: str, column: str | None) -> bool:
        await asyncio.Event().wait()
        return False

    hung = _client()
    windows = {"s0": Window(columns={"a", "b", "c"})}
    hung.loads.append(asyncio.create_task(hung._flush(never, windows, "s0", "project-board:p")))
    await asyncio.sleep(0.02)  # the window ended, the first reload waits
    await hung.close()
    assert [kind for _, kind in hung.failed_loads] == ["unfinished"] * 3

    async def first_then_cancelled(token: str, topic: str, column: str | None) -> bool:
        if column != "a":
            raise asyncio.CancelledError
        return False

    cut = _client()
    windows = {"s0": Window(columns={"a", "b", "c"})}
    task = asyncio.create_task(cut._flush(first_then_cancelled, windows, "s0", "project-board:p"))
    cut.loads.append(task)
    await cut.close()
    assert [kind for _, kind in cut.failed_loads] == ["cancelled"] * 2


# Round 2 (Codex, `clients.py:263`): the cleanup counts a hung reload as `unfinished` and cancels
# it. The cancel reaches the GET while it closes its socket, and that close raises an OSError. The
# reload must not count a second time, as `oserror` in the child or as `exception` in the tool
async def test_cancelled_reload_counts_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clients, "RELOAD_END_SECONDS", 0.05)

    async def hung_get(self: Any, path: str, token: str) -> int:
        try:
            await asyncio.Event().wait()
        finally:
            raise ConnectionResetError  # the socket close fails during the cancel
        return 200  # pragma: no cover

    monkeypatch.setattr(burst_child.HttpReloads, "get", hung_get)
    reloads = burst_child.HttpReloads("ws://127.0.0.1:9/api/v1/live")
    child = _client()
    task = asyncio.create_task(child._load(reloads.refetch, "project-board:p", None))
    child.loads.append(task)
    await asyncio.sleep(0.01)
    await child.close()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    assert [kind for _, kind in child.failed_loads] == ["unfinished"]
    assert reloads.failures == {}
    assert task.cancelled()

    # The tool process: a refetch that turns the cancel into an OSError counts once too
    async def refetch(token: str, topic: str, column: str | None) -> bool:
        try:
            await asyncio.Event().wait()
        finally:
            raise OSError("socket closed during the cancel")
        return False  # pragma: no cover

    tool = _client()
    task = asyncio.create_task(tool._load(refetch, "project-board:p", None))
    tool.loads.append(task)
    await asyncio.sleep(0.01)
    await tool.close()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    assert [kind for _, kind in tool.failed_loads] == ["unfinished"]
    assert task.cancelled()
