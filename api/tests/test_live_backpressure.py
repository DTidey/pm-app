"""A client that stops reading -- packet 027 AC5.

Spec 025 section d2 and "Build plan" 027: a real Uvicorn server and a real socket client that
stops reading. The server fills the socket buffers, so a send of the writer stalls inside a
hand-off that holds `disclosure_revision` and the session row FOR SHARE. `logout()` and
`bump_disclosure_revision()` then each commit within 2 seconds. The connection aborts as
`slow_client`, and `pg_locks` shows no lock of the writer. No other connection starts a hand-off.
The test proves the stalled-send bound only. The total writer wait under contention is the packet
033 measurement (C, DEC-37.15).
"""

from __future__ import annotations

import asyncio
import json
import logging
import socket
import time
import uuid
from urllib.parse import urlsplit

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine
from websockets.client import ClientProtocol
from websockets.http11 import Response
from websockets.protocol import State
from websockets.typing import Origin, Subprotocol
from websockets.uri import parse_uri

from access_support import World, value
from conftest import RUNTIME_ROLE
from live_support import ORIGIN, only_connection, serve, until
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from pm.live.connection import LiveConnection
from pm.live.outbox import OutboxEvents, publish
from pm.live.protocol import SUBPROTOCOL, frame
from pm.live.stats import LiveStats
from pm.policy.write import bump_disclosure_revision, lock_disclosure_revision

STALLED = (
    "SELECT pid, xact_start FROM pg_stat_activity WHERE usename = :role"
    " AND datname = current_database() AND state = 'idle in transaction'"
)
WRITER_LOCKS = (
    "SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a ON a.pid = l.pid"
    " WHERE a.usename = :role AND a.datname = current_database()"
    " AND l.relation IN ('session'::regclass, 'disclosure_revision'::regclass)"
)
PAD = "x" * (32 * 1024)


async def _stopped_reader(url: str, token: str) -> socket.socket:
    """A raw client socket with a small receive buffer. It does the handshake and `hello` with the
    sans-I/O protocol of `websockets`, then never reads again."""
    loop = asyncio.get_running_loop()
    parts = urlsplit(url)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    sock.setblocking(False)
    await loop.sock_connect(sock, (parts.hostname, parts.port))
    protocol = ClientProtocol(
        parse_uri(url), origin=Origin(ORIGIN), subprotocols=[Subprotocol(SUBPROTOCOL)]
    )
    request = protocol.connect()
    request.headers["Cookie"] = f"{SESSION_COOKIE}={token}"
    protocol.send_request(request)
    await loop.sock_sendall(sock, b"".join(protocol.data_to_send()))
    while not any(isinstance(e, Response) for e in protocol.events_received()):
        protocol.receive_data(await loop.sock_recv(sock, 65536))
    assert protocol.state is State.OPEN
    protocol.send_text(json.dumps({"type": "hello", "csrf_token": csrf_token(token)}).encode())
    await loop.sock_sendall(sock, b"".join(protocol.data_to_send()))
    return sock


async def _open_writer_transactions(world: World) -> set[tuple[object, ...]]:
    async with world.engine.connect() as connection:
        rows = await connection.execute(text(STALLED), {"role": RUNTIME_ROLE})
        return {tuple(row) for row in rows}


async def _fill_until_stalled(world: World, connection: LiveConnection, stats: LiveStats) -> None:
    """Queue frames fast until the writer stops: frames wait, no hand-off ends for 0.3 seconds,
    and the same writer transaction stays open. The send deadline then has 0.7 seconds left."""
    number, seen, since = 0, -1, time.monotonic()
    open_before: set[tuple[object, ...]] | None = None
    async with asyncio.timeout(30):
        while True:
            while len(connection._queue) < 8 and not connection.closing:
                connection.enqueue(frame("test.fill", n=number, pad=PAD))
                number += 1
            if stats.handoffs != seen:
                seen, since, open_before = stats.handoffs, time.monotonic(), None
            elif time.monotonic() - since >= 0.3:
                open_now = await _open_writer_transactions(world)
                if open_now and open_now == open_before:
                    return
                open_before = open_now
            await asyncio.sleep(0.05)


async def _timed(work: asyncio.Future[object] | object) -> float:
    started = time.monotonic()
    await work  # type: ignore[misc]
    return time.monotonic() - started


async def _bump(engine: AsyncEngine, user_id: uuid.UUID) -> None:
    """An access change: disclosure_revision FOR UPDATE, the increment and its outbox event."""
    async with engine.begin() as connection:
        await lock_disclosure_revision(connection, exclusive=True)
        events = OutboxEvents()
        await bump_disclosure_revision(
            connection, events, {"kind": "user.role_changed", "user_id": str(user_id)}
        )
        await publish(connection, events)


# AC5: the stalled send holds the locks at most for the send deadline. The sign-out and the
# access change commit within 2 seconds, the connection aborts as slow_client, and no lock stays.
async def test_stalled_client(app: FastAPI, world: World, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="pm.live")
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    async with serve(app) as url:
        sock = await _stopped_reader(url, token)
        try:
            connection = await only_connection(app)
            protocol = connection._websocket._receive.__self__  # type: ignore[attr-defined]
            await _fill_until_stalled(world, connection, app.state.live_registry.stats)
            sign_out = asyncio.ensure_future(browser.logout(csrf_token(token)))
            access = asyncio.ensure_future(_bump(app.state.engine, world.users["viewer"]))
            waits = await asyncio.gather(_timed(sign_out), _timed(access))
            assert sign_out.result().status == 204
            assert max(waits) < 2.0, waits
            await until(lambda: len(app.state.live_registry) == 0)
            assert app.state.live_registry.stats.closures["slow_client"] == 1
            # Round 2, finding 5: the transport is gone while the client still reads nothing. A
            # graceful close would keep it open until the buffered data drained.
            await until(lambda: protocol.disconnected, timeout=2.0)
            assert protocol.transport.is_closing()
            assert await value(world.engine, WRITER_LOCKS, role=RUNTIME_ROLE) == 0
            idle = STALLED.replace("pid, xact_start", "count(*)")
            assert await value(world.engine, idle, role=RUNTIME_ROLE) == 0
        finally:
            sock.close()
    closed = [r.message for r in caplog.records if "closed (slow_client)" in r.message]
    assert len(closed) == 1
