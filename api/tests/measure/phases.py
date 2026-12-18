"""The live workload test of packet 033 (R-038, DEC-37.10, DEC-37.15).

One in-process application with its lifespan (the hub, the purges) and a real Uvicorn socket for
the live endpoint. The AT-32 workload runs through all phases, and an administrator changes team
memberships of spare Contributors at a fixed interval (access changes, ARCHITECTURE.md 4.5):

1. steady: the workload and one live connection for each workload account
2. slow: the same, plus slow clients that subscribe to the largest board and never read
3. burst: every live connection closes at once, then all reconnect with extra connections, and
   some clients send an oversized message or too many messages (ARCHITECTURE.md 6.8 limits).
   Packet 053: the verdict case waits the first reconnect delay of the web client. Two stress
   cases reconnect all at once: in this process, and from a separate process.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import socket
import sys
import time
import uuid
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text

import asgi_client
import pm
from live_support import session_id_of, until
from measure import clients, database, probes, watch_probe
from measure.stats import WRITE_THRESHOLD_MS, Summary
from measure.workload import CSRF_HEADER, MARKER, Account, Driver, Response
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from pm.live.connection import LiveConnection
from pm.live.handoff import BATCH_BYTES, BATCH_FRAMES, SEND_DEADLINE_SECONDS
from pm.live.protocol import CLOSE_CODES, CloseReason, frame
from pm.live.registry import LiveRegistry

ACCESS_INTERVAL_SECONDS = 5.0
OVERSIZED = "x" * (17 * 1024)  # more than the 16 KiB incoming limit (P, ARCHITECTURE.md 6.8)
RATE_BURST = 30  # more than 20 messages a second (P)


class AsgiTransport:
    """The workload transport: the application in process, with the session cookie."""

    def __init__(self, app: FastAPI) -> None:
        self.app = app

    async def send(
        self,
        method: str,
        path: str,
        token: str,
        *,
        headers: dict[str, str],
        body: bytes | None = None,
    ) -> Response:
        path, _, query = path.partition("?")
        result = await asgi_client.request(
            self.app,
            method,
            path,
            query=query,
            headers=headers,
            cookies={SESSION_COOKIE: token},
            body=body or b"",
        )
        return Response(result.status, dict(result.headers), result.body)


@dataclass
class Window:
    name: str
    start: float
    end: float = 0.0
    notes: dict[str, Any] = field(default_factory=dict)


@dataclass
class Context:
    app: FastAPI
    url: str
    origin: str
    fixture: database.Fixture
    driver: Driver
    samples: probes.Samples
    frames: clients.Frames = field(default_factory=clients.Frames)
    access_times: list[tuple[float, float, int]] = field(default_factory=list)
    live: list[clients.LiveClient] = field(default_factory=list)
    reloads: int = 0
    # Round 3: (monotonic time, status) of each reload that did not answer 200. Packet 055: the
    # status is `exception` or `unfinished` for a reload that raised or did not end
    reload_failures: list[tuple[float, int | str]] = field(default_factory=list)
    open_errors: int = 0
    closures: probes.KeptCounter = field(default_factory=probes.KeptCounter)
    watch: watch_probe.WatchSamples | None = None  # packet 053: the access check timings
    pool: watch_probe.WatchSamples | None = None  # packet 055: the live connection pool waits

    async def refetch(self, token: str, topic: str, column: str | None) -> bool:
        """The web client's reload: background, so no user marker. A board reloads one column,
        or the whole board after `subscribed`. A task reloads the task and its activity.
        Packet 059: True when a request failed. That failure is already recorded."""
        paths = clients.reload_paths(topic, column)
        headers = {CSRF_HEADER: csrf_token(token)}
        failed = False
        for path in paths:
            answer = await asgi_client.request(
                self.app, "GET", path, headers=headers, cookies={SESSION_COOKIE: token}
            )
            if answer.status != 200:
                self.reload_failures.append((time.monotonic(), answer.status))
                failed = True
        self.reloads += len(paths)
        return failed


async def board_topics(ctx: Context, accounts: list[Account]) -> list[list[str]]:
    """The topics of each workload account: the largest board when the account reads it, else
    the first project in its list, and its own `user` topic. A viewer gets its `user` topic."""
    largest = ctx.fixture.largest_project
    transport = AsgiTransport(ctx.app)
    topics: list[list[str]] = []
    for account in accounts:
        if not account.contributor:
            topics.append([])  # AC-21: a Portfolio viewer has no notification topic
            continue
        mine = [f"user:{ctx.fixture.users[account.subject]}"]
        headers = {CSRF_HEADER: csrf_token(account.token), **MARKER}
        if account.contributor:
            board = await transport.send(
                "GET", f"/api/v1/projects/{largest}/board?limit=1", account.token, headers=headers
            )
            if board.status == 200:
                mine.insert(0, f"project-board:{largest}")
            else:
                listed = await transport.send(
                    "GET", "/api/v1/projects?limit=1", account.token, headers=headers
                )
                items = listed.json()["items"] if listed.status == 200 else []
                mine[:0] = [f"project-board:{item['id']}" for item in items]
        topics.append(mine)
    return topics


async def toggle_membership(
    ctx: Context, admin_token: str, membership: tuple[uuid.UUID, uuid.UUID], remove: bool
) -> tuple[float, int]:
    """One access change through the API: remove or add one membership. Return (ms, status)."""
    team, user = membership
    transport = AsgiTransport(ctx.app)
    headers = {CSRF_HEADER: csrf_token(admin_token), "origin": ctx.origin, **MARKER}
    started = time.monotonic()
    if remove:
        path = f"/api/v1/teams/{team}/memberships/{user}"
        answer = await transport.send("DELETE", path, admin_token, headers=headers)
    else:
        body = json.dumps({"user_id": str(user)}).encode()
        add = {**headers, "content-type": "application/json"}
        path = f"/api/v1/teams/{team}/memberships"
        answer = await transport.send("POST", path, admin_token, headers=add, body=body)
    ended = time.monotonic()
    ctx.access_times.append((ended, (ended - started) * 1000, answer.status))
    return (ended - started) * 1000, answer.status


async def access_changes(
    ctx: Context, admin_token: str, memberships: list[tuple[uuid.UUID, uuid.UUID]]
) -> None:
    """Remove a membership, then add it again at the next tick: one access change each time.
    The last membership stays for the stall phase."""
    index = 0
    while not ctx.driver.stop.is_set():
        try:
            await asyncio.wait_for(ctx.driver.stop.wait(), ACCESS_INTERVAL_SECONDS)
            return
        except TimeoutError:
            pass
        membership = memberships[(index // 2) % (len(memberships) - 1)]
        await toggle_membership(ctx, admin_token, membership, remove=index % 2 == 0)
        index += 1


async def spare_memberships(ctx: Context) -> list[tuple[uuid.UUID, uuid.UUID]]:
    """Memberships of enabled spare Contributors in active teams, in a stable order."""
    spare = [ctx.fixture.users[s] for s in database.spare_subjects()]
    async with ctx.app.state.engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT m.team_id, m.user_id FROM team_membership m JOIN team t ON t.id = m.team_id"
                ' JOIN "user" u ON u.id = m.user_id WHERE m.user_id = ANY(:users)'
                " AND NOT t.retired AND NOT u.suspended ORDER BY m.user_id, m.team_id"
            ),
            {"users": spare},
        )
        return [(row.team_id, row.user_id) for row in rows]


async def open_all(
    ctx: Context,
    tokens: list[str],
    topics: list[list[str]],
    delays: list[float] | None = None,
) -> list[float | None]:
    """Open one live client for each token, at once or after its own delay in seconds (packet
    053). Return each time from the start of the new connection to its last `subscribed`."""
    opened = [
        clients.LiveClient(ctx.url, ctx.origin, token, mine, ctx.frames)
        for token, mine in zip(tokens, topics, strict=True)
    ]
    ctx.live.extend(opened)
    waits = delays if delays is not None else [0.0] * len(opened)

    async def after(client: clients.LiveClient, delay: float) -> float | None:
        if delay > 0:
            await asyncio.sleep(delay)
        return await client.open(ctx.refetch)

    try:
        return list(
            await asyncio.gather(*(after(c, d) for c, d in zip(opened, waits, strict=True)))
        )
    finally:
        ctx.open_errors += sum(client.errors for client in opened)


def child_job(
    ctx: Context, tokens: list[str], topics: list[list[str]], hold_seconds: float
) -> dict[str, Any]:
    """The job of `measure.burst_child`: every client opens at once (packet 053)."""
    return {
        "url": ctx.url,
        "origin": ctx.origin,
        "clients": [{"token": t, "topics": m} for t, m in zip(tokens, topics, strict=True)],
        "delays": None,
        "hold_seconds": hold_seconds,
    }


async def child_burst(
    ctx: Context, tokens: list[str], topics: list[list[str]], hold_seconds: float
) -> dict[str, Any]:
    """Run the burst clients in a separate process. The tokens go on standard input."""
    # The child imports `measure` (api/tests) and `pm` (api/src), as this process does.
    paths = [str(Path(__file__).parents[1]), str(Path(pm.__file__).parents[1])]
    inherited = os.environ.get("PYTHONPATH")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([*paths, *filter(None, [inherited])])}
    limit = hold_seconds + CHILD_GRACE_SECONDS
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-m",
        "measure.burst_child",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        env=env,
    )
    job = json.dumps(child_job(ctx, tokens, topics, hold_seconds)).encode()
    try:
        out, _ = await asyncio.wait_for(process.communicate(job), limit)
    except TimeoutError:  # round 3: a child that hangs stops neither the tool nor the record
        process.kill()  # the child of this tool only
        await process.wait()
        return {"child_failed": f"no result after {limit:.0f} seconds"}
    if process.returncode != 0:
        return {"child_failed": f"exit status {process.returncode}"}
    try:
        result: dict[str, Any] = json.loads(out)
    except ValueError:
        return {"child_failed": "no JSON result"}
    return result


async def close_all(ctx: Context) -> None:
    live, ctx.live = ctx.live, []
    await asyncio.gather(*(client.close() for client in live))
    for client in live:  # packet 055: the reloads that raised or did not end
        ctx.reload_failures.extend(client.failed_loads)


async def hold(seconds: float) -> None:
    await asyncio.sleep(seconds)


SETTLE_SECONDS = 10.0
CHILD_GRACE_SECONDS = 60.0  # the child start, its opens and its closes after the hold


def server_connections(registry: LiveRegistry) -> int:
    """The live connections of the server, with the handshakes that it is still accepting (packet
    055). A handshake holds a place in `LiveRegistry.waiting()` until its connection is added."""
    return len(registry) + registry._waiting


async def settled(ctx: Context) -> bool:
    """Round 2 (Codex finding 3): wait until the server holds no live connection, so the closures
    of one case are counted in that case. False when connections stay after 10 seconds."""
    registry = ctx.app.state.live_registry
    end = time.monotonic() + SETTLE_SECONDS
    while server_connections(registry) and time.monotonic() < end:
        await asyncio.sleep(0.05)
    return not server_connections(registry)


async def slow_phase(ctx: Context, tokens: list[str], seconds: float) -> dict[str, Any]:
    """Slow clients on the largest board during the workload. Report what the server did."""
    topic = f"project-board:{ctx.fixture.largest_project}"
    sockets: list[socket.socket] = []
    for token in tokens:
        with contextlib.suppress(OSError):
            sockets.append(await clients.slow_client(ctx.url, ctx.origin, token, topic))
    before = ctx.closures.all()
    await hold(seconds)
    closed_by_server = sum(1 for sock in sockets if clients.aborted(sock))
    for sock in sockets:
        sock.close()
    closures = ctx.closures.all() - before
    return {
        "slow_clients": len(sockets),
        "closed_by_server": closed_by_server,
        "closures": dict(closures),
        # Round 2, finding 6: a record of what happened, not a pass
        "observed": "the hub closed a slow client"
        if closures.get("slow_client")
        else "no send stalled: the hand-off bounds were not reached",
    }


# Round 3 (finding 6): the close code that each limit must give (ARCHITECTURE.md 6.8). An
# oversized message closes with 1009 (MESSAGE_TOO_BIG, also the Uvicorn limit of the deployed
# command). Too many messages close with 1008 (RATE_LIMIT in CLOSE_CODES).
EXPECTED_CLOSE = {
    "oversized": CLOSE_CODES[CloseReason.MESSAGE_TOO_BIG],
    "rate": CLOSE_CODES[CloseReason.RATE_LIMIT],
}


async def limit_checks(ctx: Context, tokens: list[str]) -> dict[str, Any]:
    """Oversized and too-frequent incoming messages: each connection must close with the
    expected code. Return each result and whether all of them gave that code."""
    results = []
    for index, token in enumerate(tokens):
        kind = "oversized" if index % 2 == 0 else "rate"
        client = clients.LiveClient(ctx.url, ctx.origin, token, [], ctx.frames)
        code: int | None = None
        if await client.open(ctx.refetch) is not None and client.client is not None:
            messages = [OVERSIZED] if kind == "oversized" else [RATE_MESSAGE] * RATE_BURST
            with contextlib.suppress(Exception):
                for message in messages:
                    await client.client.send(message)
                await asyncio.wait_for(client.client.wait_closed(), 5)
            code = client.client.close_code
            await client.close()
        results.append({"kind": kind, "close_code": code, "expected": EXPECTED_CLOSE[kind]})
    return {
        "results": results,
        "all_expected": bool(results) and all(r["close_code"] == r["expected"] for r in results),
    }


RATE_MESSAGE = '{"type":"unsubscribe","sub":"x"}'


def summarise(ctx: Context, window: Window) -> dict[str, Any]:
    s, e = window.start, window.end
    access = [(at, ms, status) for at, ms, status in ctx.access_times if s <= at < e]
    requests = [r for r in ctx.driver.log.requests if s <= r.started < e]
    statuses = Counter(r.status for r in requests)
    outbox = Summary.of(probes.Samples.between(ctx.samples.outbox_lock, s, e))
    writes = Summary.of(ctx.driver.log.write_times(s, e))
    return {
        "phase": window.name,
        "seconds": round(e - s, 1),
        "requests": len(requests),
        "statuses": {str(k): v for k, v in sorted(statuses.items())},
        "refused_by_kind": dict(
            Counter(f"{r.kind} {r.status}" for r in requests if r.status >= 300)
        ),
        "write_response": writes.as_dict(),
        "write_response_pass": writes.passes(WRITE_THRESHOLD_MS),  # the raw p95
        "outbox_lock_wait": outbox.as_dict(),
        # DEC-37.10: the raw p95 against 50 ms. An empty phase is "not measured" (finding 7).
        "outbox_review_trigger": outbox.review_trigger(),
        "failed_attempts": dict(Counter(kind for at, _, kind in ctx.samples.failed if s <= at < e)),
        "failed_attempt_max_ms": max(
            (ms for at, ms, _ in ctx.samples.failed if s <= at < e), default=None
        ),
        "share_lock_wait": Summary.of(
            probes.Samples.between(ctx.samples.share_lock, s, e)
        ).as_dict(),
        "access_change_lock_wait": Summary.of(
            probes.Samples.between(ctx.samples.access_lock, s, e)
        ).as_dict(),
        "access_change_request": Summary.of([ms for _, ms, _ in access]).as_dict(),
        "access_change_statuses": dict(Counter(str(status) for _, _, status in access)),
        "event_frames": sum(1 for at in ctx.frames.arrivals if s <= at < e),
        "access_check": ctx.watch.report(s, e) if ctx.watch is not None else None,
        "connection_pool": (
            watch_probe.pool_report(ctx.pool, s, e) if ctx.pool is not None else None
        ),
        "reload_failures": dict(
            Counter(str(status) for at, status in ctx.reload_failures if s <= at < e)
        ),
        **window.notes,
    }


# ---- round 2, finding 6: the controlled stall (DEC-45.12, DEC-47.12) ----

PAD_32K = "x" * (32 * 1024)
LARGE_PAD = "x" * (300 * 1024)  # one frame over the 256 KiB batch budget
SMALL_FRAMES, PADDED_FRAMES = 60, 20
# The session step and the rollback after the 1-second send deadline take a little more time.
DEADLINE_TOLERANCE_SECONDS = 0.5


async def _connection_of(ctx: Context, session: uuid.UUID) -> LiveConnection:
    registry = ctx.app.state.live_registry
    found: list[LiveConnection] = []

    def present() -> bool:
        found[:] = [c for c in registry.connections() if c.session_id == session]
        return bool(found)

    await until(present, 10)
    return found[0]


async def _drained(connection: LiveConnection) -> None:
    await until(lambda: len(connection._queue) == 0 or connection.closing, 20)


async def stall_phase(
    ctx: Context, token: str, admin_token: str, membership: tuple[uuid.UUID, uuid.UUID]
) -> dict[str, Any]:
    """One stalled client. Queue frames as packet 027 does (api/tests/test_live_backpressure.py),
    first while the socket buffers still take them (the batch budget), then until the socket
    stalls (the send deadline). Return what the hub did for each bound."""
    topic = f"project-board:{ctx.fixture.largest_project}"
    sock = await clients.slow_client(ctx.url, ctx.origin, token, topic)
    try:
        session = await session_id_of(ctx.app.state.engine, token)
        connection = await _connection_of(ctx, session)
        started = time.monotonic()
        for number in range(SMALL_FRAMES):  # no await: the writer sees all of them at once
            connection.enqueue(frame("test.fill", n=number))
        await _drained(connection)
        for number in range(PADDED_FRAMES):
            connection.enqueue(frame("test.fill", n=number, pad=PAD_32K))
        await _drained(connection)
        connection.enqueue(frame("test.fill", n=0, pad=LARGE_PAD))
        await _drained(connection)
        budget_end = time.monotonic()
        access = await _fill_until_closed(ctx, connection, str(session), admin_token, membership)
        registry = ctx.app.state.live_registry
        await until(lambda: connection not in list(registry.connections()), 20)
        closed_at = time.monotonic()
    finally:
        sock.close()
    await toggle_membership(ctx, admin_token, membership, remove=False)  # put it back
    # Round 3 (finding 5): the rows and the close reason of the stalled connection only
    rows = [h for h in ctx.samples.handoffs if h.session == str(session)]
    reason = connection._close_reason
    report = stall_report(rows, started, budget_end, closed_at, str(reason) if reason else None)
    # DEC-37.15: one access change that starts while the hand-off holds its locks on a stall
    report["access_change_in_stall_phase"] = stall_change_report(access, rows)
    return report


@dataclass(frozen=True)
class StallChange:
    """The access change of the stall phase: when it started, its time and status, and whether
    the probe saw the stall before it (False: the fallback after the close)."""

    started: float
    ms: float
    status: int
    after_stall_seen: bool


async def _fill_until_closed(
    ctx: Context,
    connection: LiveConnection,
    session: str,
    admin_token: str,
    membership: tuple[uuid.UUID, uuid.UUID],
) -> StallChange:
    """Queue padded frames until the hub closes the connection. Round 4 (finding 3): the stall
    shows in the hand-off rows of this connection only. When no hand-off of this session ended
    for 0.3 seconds, the send stalls: then one access change starts. When the hub closes first,
    the access change runs after the close, and the report says so."""
    number, seen, since = 0, -1, time.monotonic()
    change: asyncio.Task[tuple[float, int]] | None = None
    change_started = 0.0
    async with asyncio.timeout(60):
        while not connection.closing:
            while len(connection._queue) < 8 and not connection.closing:
                connection.enqueue(frame("test.fill", n=number, pad=PAD_32K))
                number += 1
            ended = sum(1 for h in ctx.samples.handoffs if h.session == session)
            if ended != seen:
                seen, since = ended, time.monotonic()
            elif change is None and time.monotonic() - since >= 0.3:
                change_started = time.monotonic()
                change = asyncio.create_task(
                    toggle_membership(ctx, admin_token, membership, remove=True)
                )
            await asyncio.sleep(0.05)
    if change is None:  # the fallback: the hub closed before the stall was seen
        change_started = time.monotonic()
        ms, status = await toggle_membership(ctx, admin_token, membership, remove=True)
        return StallChange(change_started, ms, status, after_stall_seen=False)
    ms, status = await change
    return StallChange(change_started, ms, status, after_stall_seen=True)


def stall_change_report(change: StallChange, rows: list[probes.Handoff]) -> dict[str, Any]:
    """Round 4 (finding 3): "during the stall" only when the access change started while a
    stalled hand-off of this connection ran. Otherwise the label says what happened."""
    during = any(
        h.outcome == "stalled" and h.started <= change.started <= h.started + h.seconds
        for h in rows
    )
    if during:
        timing = "during the stall"
    elif change.after_stall_seen:
        timing = "after the stall was seen, outside the stalled hand-off"
    else:
        timing = "after the close (fallback)"
    return {"ms": round(change.ms, 1), "status": change.status, "timing": timing}


def stall_report(
    rows: list[probes.Handoff],
    started: float,
    budget_end: float,
    closed_at: float,
    close_reason: str | None,
) -> dict[str, Any]:
    """The verdict of each bound, from the hand-off rows of the stalled connection only. A bound
    that did not apply is a fault. The send deadline applies when a hand-off of this connection
    stalls for at least 1 second (and at most the tolerance more), and the connection closes as
    `slow_client` within the same bound after that hand-off started."""
    batches = [(h.frames, h.bytes) for h in rows if started <= h.started < budget_end]
    multi = [(n, size) for n, size in batches if n > 1]
    stalled = [h for h in rows if budget_end <= h.started < closed_at and h.outcome == "stalled"]
    frames_bound = any(n == BATCH_FRAMES for n, _ in batches) and all(
        n <= BATCH_FRAMES for n, _ in batches
    )
    bytes_bound = all(size <= BATCH_BYTES for _, size in multi) and any(
        n < BATCH_FRAMES and size > BATCH_BYTES - len(PAD_32K) - 64 for n, size in multi
    )
    large_alone = any(n == 1 and size > BATCH_BYTES for n, size in batches)
    limit = SEND_DEADLINE_SECONDS + DEADLINE_TOLERANCE_SECONDS
    first = stalled[0] if stalled else None
    deadline = (
        first is not None
        and SEND_DEADLINE_SECONDS <= first.seconds <= limit
        and closed_at - first.started <= limit
        and close_reason == "slow_client"
    )
    return {
        "batches": [list(item) for item in batches],
        "frames_bound_applied": frames_bound,
        "max_frames_per_transaction": max((n for n, _ in batches), default=0),
        "bytes_bound_applied": bytes_bound,
        "max_bytes_multi_frame_transaction": max((size for _, size in multi), default=0),
        "large_frame_alone": large_alone,
        "send_deadline_applied": deadline,
        "send_deadline_seconds": SEND_DEADLINE_SECONDS,
        "stalled_handoff_seconds": [round(h.seconds, 3) for h in stalled],
        "stall_to_close_seconds": round(closed_at - first.started, 3) if first else None,
        "close_reason": close_reason,
        "all_bounds_applied": frames_bound and bytes_bound and large_alone and deadline,
    }
