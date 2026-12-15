"""Live clients of the API measurement (packet 033): normal, slow and burst connections.

A normal client acts like the web client: `hello`, then its subscriptions, then a debounced
column or task refetch after each event frame (300 ms, C, DEC-31.4), with no user marker. A slow
client is a raw socket that subscribes to a board and then never reads (as in
api/tests/test_live_backpressure.py), so the server fills its buffers (R-038).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import socket
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

from websockets.asyncio.client import ClientConnection, connect
from websockets.client import ClientProtocol
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.http11 import Response
from websockets.typing import Origin, Subprotocol
from websockets.uri import parse_uri

from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from pm.live.protocol import SUBPROTOCOL

DEBOUNCE_SECONDS = 0.3  # C (DEC-31.4): the refetch debounce of each view
OPEN_SECONDS = 30.0
EVENT_TYPES = {"column.changed", "task.changed", "task.left_board", "view.refetch"}

Refetch = Callable[[str, str, dict[str, Any]], Awaitable[None]]


@dataclass
class Frames:
    """The arrival time (monotonic) of each event frame of every normal client."""

    arrivals: list[float] = field(default_factory=list)
    closed: list[tuple[str, int | None, str | None]] = field(default_factory=list)


class LiveClient:
    """One normal connection with its subscriptions and its reader task."""

    def __init__(
        self, url: str, origin: str, token: str, topics: list[str], frames: Frames
    ) -> None:
        self.url, self.origin, self.token, self.topics = url, origin, token, topics
        self.frames = frames
        self.client: ClientConnection | None = None
        self.reader: asyncio.Task[None] | None = None
        self.subscribed_in: float | None = None
        self.refused: int = 0

    async def open(self, refetch: Refetch) -> float | None:
        """Connect, send `hello` and every subscription. Return the seconds until the last
        `subscribed` (or `error`) answer, or None when the handshake failed."""
        started = time.monotonic()
        try:
            self.client = await connect(
                self.url,
                origin=Origin(self.origin),
                subprotocols=[Subprotocol(SUBPROTOCOL)],
                additional_headers={"Cookie": f"{SESSION_COOKIE}={self.token}"},
                open_timeout=OPEN_SECONDS,
            )
        except InvalidStatus, OSError, TimeoutError:
            self.refused += 1
            return None
        await self.client.send(json.dumps({"type": "hello", "csrf_token": csrf_token(self.token)}))
        pending = set()
        for index, topic in enumerate(self.topics):
            sub = f"s{index}"
            pending.add(sub)
            await self.client.send(json.dumps({"type": "subscribe", "sub": sub, "topic": topic}))
        subs = {f"s{index}": topic for index, topic in enumerate(self.topics)}
        try:
            async with asyncio.timeout(OPEN_SECONDS):
                while pending:
                    message = json.loads(await self.client.recv())
                    if message.get("type") in {"subscribed", "error"}:
                        pending.discard(message.get("sub"))
        except TimeoutError, ConnectionClosed:
            return None
        self.subscribed_in = time.monotonic() - started
        self.reader = asyncio.create_task(self._read(subs, refetch))
        return self.subscribed_in

    async def _read(self, subs: dict[str, str], refetch: Refetch) -> None:
        assert self.client is not None  # nosec B101 - test-only tool
        waiting: dict[str, asyncio.Task[None]] = {}
        try:
            async for raw in self.client:
                message = json.loads(raw)
                if message.get("type") not in EVENT_TYPES:
                    continue
                self.frames.arrivals.append(time.monotonic())
                sub = str(message.get("sub"))
                if sub in subs and (sub not in waiting or waiting[sub].done()):
                    waiting[sub] = asyncio.create_task(
                        self._later(refetch, sub, subs[sub], message)
                    )
        except ConnectionClosed:
            pass
        finally:
            self.frames.closed.append(
                (self.token[:4], self.client.close_code, self.client.close_reason)
            )

    async def _later(self, refetch: Refetch, sub: str, topic: str, message: dict[str, Any]) -> None:
        await asyncio.sleep(DEBOUNCE_SECONDS)
        with contextlib.suppress(OSError):
            await refetch(self.token, topic, message)

    async def close(self) -> None:
        if self.client is not None:
            with contextlib.suppress(ConnectionClosed, OSError):
                await self.client.close()
        if self.reader is not None:
            with contextlib.suppress(asyncio.CancelledError):
                await asyncio.wait_for(self.reader, OPEN_SECONDS)


async def slow_client(url: str, origin: str, token: str, topic: str) -> socket.socket:
    """A raw socket with a small receive buffer. It does the handshake, `hello` and one
    subscription with the sans-I/O protocol of `websockets`, then never reads again."""
    loop = asyncio.get_running_loop()
    parts = urlsplit(url)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    sock.setblocking(False)
    await loop.sock_connect(sock, (parts.hostname, parts.port))
    protocol = ClientProtocol(
        parse_uri(url), origin=Origin(origin), subprotocols=[Subprotocol(SUBPROTOCOL)]
    )
    request = protocol.connect()
    request.headers["Cookie"] = f"{SESSION_COOKIE}={token}"
    protocol.send_request(request)
    await loop.sock_sendall(sock, b"".join(protocol.data_to_send()))
    while not any(isinstance(event, Response) for event in protocol.events_received()):
        protocol.receive_data(await loop.sock_recv(sock, 65536))
    for message in (
        {"type": "hello", "csrf_token": csrf_token(token)},
        {"type": "subscribe", "sub": "slow", "topic": topic},
    ):
        protocol.send_text(json.dumps(message).encode())
    await loop.sock_sendall(sock, b"".join(protocol.data_to_send()))
    return sock


def aborted(sock: socket.socket) -> bool:
    """True when the server closed or reset the socket. Reads what is left without waiting."""
    try:
        while True:
            chunk = sock.recv(1 << 20)
            if not chunk:
                return True
    except BlockingIOError:
        return False
    except OSError:
        return True
