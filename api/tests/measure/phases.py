"""The live workload test of packet 033 (R-038, DEC-37.10, DEC-37.15).

One in-process application with its lifespan (the hub, the purges) and a real Uvicorn socket for
the live endpoint. The AT-32 workload runs through all phases, and an administrator changes team
memberships of spare Contributors at a fixed interval (access changes, ARCHITECTURE.md 4.5):

1. steady: the workload and one live connection for each workload account
2. slow: the same, plus slow clients that subscribe to the largest board and never read
3. burst: every live connection closes at once, then all reconnect at once with extra
   connections, and some clients send an oversized message or too many messages (ARCHITECTURE.md
   6.8 limits).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import socket
import time
import uuid
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text

import asgi_client
from measure import clients, database, probes
from measure.stats import Summary
from measure.workload import CSRF_HEADER, MARKER, Account, Driver, Response
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token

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
    closures: probes.KeptCounter = field(default_factory=probes.KeptCounter)

    async def refetch(self, token: str, topic: str, message: dict[str, Any]) -> None:
        """The web client's reload after an event: background, so no user marker."""
        kind, _, ident = topic.partition(":")
        if kind == "project-board" and "column" in message:
            path = f"/api/v1/projects/{ident}/board/columns/{message['column']}"
        elif kind == "task":
            path = f"/api/v1/tasks/{ident}"
        else:
            return
        headers = {CSRF_HEADER: csrf_token(token)}
        await asgi_client.request(
            self.app, "GET", path, headers=headers, cookies={SESSION_COOKIE: token}
        )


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


async def access_changes(
    ctx: Context, admin_token: str, memberships: list[tuple[uuid.UUID, uuid.UUID]]
) -> None:
    """Remove a membership, then add it again at the next tick: one access change each time."""
    transport = AsgiTransport(ctx.app)
    headers = {CSRF_HEADER: csrf_token(admin_token), "origin": ctx.origin, **MARKER}
    index = 0
    while not ctx.driver.stop.is_set():
        try:
            await asyncio.wait_for(ctx.driver.stop.wait(), ACCESS_INTERVAL_SECONDS)
            return
        except TimeoutError:
            pass
        team, user = memberships[(index // 2) % len(memberships)]
        started = time.monotonic()
        if index % 2 == 0:
            answer = await transport.send(
                "DELETE", f"/api/v1/teams/{team}/memberships/{user}", admin_token, headers=headers
            )
        else:
            body = json.dumps({"user_id": str(user)}).encode()
            add = {**headers, "content-type": "application/json"}
            answer = await transport.send(
                "POST", f"/api/v1/teams/{team}/memberships", admin_token, headers=add, body=body
            )
        ctx.access_times.append(
            (time.monotonic(), (time.monotonic() - started) * 1000, answer.status)
        )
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


async def open_all(ctx: Context, tokens: list[str], topics: list[list[str]]) -> list[float | None]:
    """Open one live client for each token at once. Return each time to `subscribed`."""
    opened = [
        clients.LiveClient(ctx.url, ctx.origin, token, mine, ctx.frames)
        for token, mine in zip(tokens, topics, strict=True)
    ]
    ctx.live.extend(opened)
    return list(await asyncio.gather(*(client.open(ctx.refetch) for client in opened)))


async def close_all(ctx: Context) -> None:
    live, ctx.live = ctx.live, []
    await asyncio.gather(*(client.close() for client in live))


async def hold(seconds: float) -> None:
    await asyncio.sleep(seconds)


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
    }


async def limit_checks(ctx: Context, tokens: list[str]) -> dict[str, int]:
    """Oversized and too-frequent incoming messages: each such connection must close."""
    closed = {"oversized": 0, "rate": 0, "tried": len(tokens)}
    for index, token in enumerate(tokens):
        client = clients.LiveClient(ctx.url, ctx.origin, token, [], ctx.frames)
        if await client.open(ctx.refetch) is None or client.client is None:
            continue
        kind = "oversized" if index % 2 == 0 else "rate"
        messages = (
            [OVERSIZED]
            if kind == "oversized"
            else ['{"type":"unsubscribe","sub":"x"}'] * RATE_BURST
        )
        with contextlib.suppress(Exception):
            for message in messages:
                await client.client.send(message)
            await asyncio.wait_for(client.client.wait_closed(), 5)
        if client.client.close_code is not None:
            closed[kind] += 1
        await client.close()
    return closed


def summarise(ctx: Context, window: Window) -> dict[str, Any]:
    s, e = window.start, window.end
    access = [(at, ms, status) for at, ms, status in ctx.access_times if s <= at < e]
    requests = [r for r in ctx.driver.log.requests if s <= r.started < e]
    statuses = Counter(r.status for r in requests)
    return {
        "phase": window.name,
        "seconds": round(e - s, 1),
        "requests": len(requests),
        "statuses": {str(k): v for k, v in sorted(statuses.items())},
        "refused_by_kind": dict(
            Counter(f"{r.kind} {r.status}" for r in requests if r.status >= 300)
        ),
        "write_response": Summary.of(ctx.driver.log.write_times(s, e)).as_dict(),
        "outbox_lock_wait": Summary.of(
            probes.Samples.between(ctx.samples.outbox_lock, s, e)
        ).as_dict(),
        "share_lock_wait": Summary.of(
            probes.Samples.between(ctx.samples.share_lock, s, e)
        ).as_dict(),
        "access_change_lock_wait": Summary.of(
            probes.Samples.between(ctx.samples.access_lock, s, e)
        ).as_dict(),
        "access_change_request": Summary.of([ms for _, ms, _ in access]).as_dict(),
        "access_change_statuses": dict(Counter(str(status) for _, _, status in access)),
        "event_frames": sum(1 for at in ctx.frames.arrivals if s <= at < e),
        **window.notes,
    }
