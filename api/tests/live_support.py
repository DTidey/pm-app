"""Helpers for the live endpoint tests -- packet 027-live-websocket.

The tests run the application in a real Uvicorn server, in the test event loop, with the
`websockets` sans-I/O protocol that Uvicorn selects (DEC-45.2). A real `websockets` client
connects to it. The `app` fixture has no lifespan, so a test that needs the hub, the purges or the
reconciliation enters `app.router.lifespan_context(app)` itself.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Sequence
from typing import Any

import pytest
import uvicorn
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed
from websockets.typing import Subprotocol

import fake_issuer
from access_support import run, value
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token, session_token_hash
from pm.live import connection as connection_module
from pm.live import handoff as handoff_module
from pm.live.connection import LiveConnection
from pm.live.handoff import Result, hand_off
from pm.live.protocol import SUBPROTOCOL
from pm.live.registry import LiveRegistry

ORIGIN = fake_issuer.ORIGIN
WAIT_SECONDS = 10.0
DEPLOYED_WS_MAX_SIZE = 16384  # deploy/app/entrypoint.sh
# Packet 052: a hand-off that a test holds stays open longer than every wait of the test.
HELD_HAND_OFF_SECONDS = 30


def keep_held_hand_off_open(monkeypatch: pytest.MonkeyPatch) -> None:
    """Raise the send deadline and the idle-in-transaction backstop of the hand-off (1 and 2
    seconds) to HELD_HAND_OFF_SECONDS, so a test pause does not end the hold and its locks."""
    monkeypatch.setattr(handoff_module, "SEND_DEADLINE_SECONDS", float(HELD_HAND_OFF_SECONDS))
    backstop = f"SET LOCAL idle_in_transaction_session_timeout = '{HELD_HAND_OFF_SECONDS}s'"
    monkeypatch.setattr(handoff_module, "SET_BACKSTOP", backstop)


@contextlib.asynccontextmanager
async def serve(
    app: FastAPI, log_level: str = "warning", ws_max_size: int = DEPLOYED_WS_MAX_SIZE
) -> AsyncIterator[str]:
    """Run `app` in Uvicorn on a free local port. Yield the `ws://` URL of the live endpoint.

    Uvicorn applies its default logging configuration and the message limit of the deployed
    command (`--ws-max-size 16384`, round 3 finding 7)."""
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=0,
        lifespan="off",
        log_level=log_level,
        access_log=False,
        ws_max_size=ws_max_size,
    )
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        await until(lambda: server.started or task.done())
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"ws://127.0.0.1:{port}/api/v1/live"
    finally:
        server.should_exit = True
        await asyncio.wait_for(task, WAIT_SECONDS)


@contextlib.contextmanager
def records_of(*names: str) -> Iterator[list[logging.LogRecord]]:
    """Every record that reaches a handler of the named loggers, after their filters. Uvicorn's
    loggers do not propagate to the root logger, so pytest's caplog does not see them."""
    records: list[logging.LogRecord] = []

    class Keep(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record)

    handler = Keep(level=logging.DEBUG)
    loggers = [logging.getLogger(name) for name in names]
    for logger in loggers:
        logger.addHandler(handler)
    try:
        yield records
    finally:
        for logger in loggers:
            logger.removeHandler(handler)


async def until(condition: Callable[[], bool], timeout: float = WAIT_SECONDS) -> None:
    async with asyncio.timeout(timeout):
        while not condition():
            await asyncio.sleep(0.02)


def dial(
    url: str,
    token: str | None,
    *,
    origin: str | None = ORIGIN,
    subprotocols: Sequence[str] | None = (SUBPROTOCOL,),
    headers: dict[str, str] | None = None,
    **kwargs: Any,
) -> connect:
    """A client handshake. The session cookie travels in the `Cookie` header, as in a browser."""
    extra = dict(headers or {})
    if token is not None:
        extra["Cookie"] = f"{SESSION_COOKIE}={token}"
    return connect(
        url,
        origin=origin,  # type: ignore[arg-type]
        subprotocols=[Subprotocol(value) for value in subprotocols] if subprotocols else None,
        additional_headers=extra,
        open_timeout=WAIT_SECONDS,
        **kwargs,
    )


async def hello(client: ClientConnection, token: str) -> None:
    await client.send(json.dumps({"type": "hello", "csrf_token": csrf_token(token)}))


@contextlib.asynccontextmanager
async def live_client(url: str, token: str, **kwargs: Any) -> AsyncIterator[ClientConnection]:
    """An open live connection after a valid `hello`."""
    async with dial(url, token, **kwargs) as client:
        await hello(client, token)
        yield client


async def frames_until_close(client: ClientConnection) -> list[tuple[float, Any]]:
    """Every frame until the close, with its arrival time (wall clock)."""
    received: list[tuple[float, Any]] = []
    with contextlib.suppress(ConnectionClosed):
        async with asyncio.timeout(WAIT_SECONDS * 3):
            async for message in client:
                received.append((time.time(), json.loads(message)))
    return received


async def close_of(client: ClientConnection) -> tuple[int | None, str | None]:
    """Wait for the close. Return the close code and reason that the server sent."""
    await frames_until_close(client)
    await asyncio.wait_for(client.wait_closed(), WAIT_SECONDS)
    return client.close_code, client.close_reason


def registry_of(app: FastAPI) -> LiveRegistry:
    registry: LiveRegistry = app.state.live_registry
    return registry


async def only_connection(app: FastAPI) -> LiveConnection:
    """The one open connection of the application, after its `hello`."""
    registry = registry_of(app)
    await until(lambda: len(registry) == 1)
    (connection,) = registry.connections()
    return connection


async def session_id_of(engine: AsyncEngine, token: str) -> uuid.UUID:
    found: uuid.UUID = await value(
        engine, "SELECT id FROM session WHERE token_hash = :h", h=session_token_hash(token)
    )
    return found


async def set_idle_deadline(
    engine: AsyncEngine, token: str, idle_seconds: int, after: float
) -> None:
    """Move `last_user_activity_at` so that the idle deadline (with its 30-second tolerance) is
    `after` seconds from now."""
    await run(
        engine,
        "UPDATE session SET last_user_activity_at = now()"
        " - make_interval(secs => :idle + 30) + make_interval(secs => :after)"
        " WHERE token_hash = :h",
        idle=idle_seconds,
        after=after,
        h=session_token_hash(token),
    )


async def set_absolute_deadline(engine: AsyncEngine, token: str, after: float) -> None:
    await run(
        engine,
        "UPDATE session SET absolute_expires_at = now() + make_interval(secs => :after)"
        " WHERE token_hash = :h",
        after=after,
        h=session_token_hash(token),
    )


async def deadline_epoch(engine: AsyncEngine, token: str, idle_seconds: int) -> float:
    """The earlier deadline of the session as a Unix time, read from the database."""
    found: float = await value(
        engine,
        "SELECT extract(epoch FROM least(last_user_activity_at + make_interval(secs => :idle + 30),"
        " absolute_expires_at))::float8 FROM session WHERE token_hash = :h",
        idle=idle_seconds,
        h=session_token_hash(token),
    )
    return found


HandOff = Callable[..., Awaitable[Result]]


def spy_sends(monkeypatch: Any) -> list[float]:
    """Record the wall time of every frame that a hand-off gives to the socket."""
    times: list[float] = []
    real: HandOff = hand_off

    async def spying(*args: Any, **kwargs: Any) -> Result:
        *head, send, stopping = args

        async def recorded(frame: str) -> None:
            times.append(time.time())
            await send(frame)

        return await real(*head, recorded, stopping, **kwargs)

    monkeypatch.setattr(connection_module, "hand_off", spying)
    return times
