"""Live clients of the API measurement (packet 033): normal, slow and burst connections.

A normal client acts like the web client (round 2, finding 5):
- Only `subscribed` counts as ready. An `error` answer makes the open fail (`errors`).
- After each `subscribed`, the view loads again, as after a reconnect (RT-07):
  web/src/useLiveBoard.ts lines 5-6 and 80, web/src/useLiveTask.ts lines 4-5.
- An event frame opens a 300 ms window (C, DEC-31.4). The window starts at the first frame and does
  not restart. When it ends, each named column gets one reload, or the task reloads once:
  web/src/useLiveBoard.ts lines 2-5 and 48-75, web/src/useLiveTask.ts lines 2-4.
- Every reload is a background request with no user marker.
- Packet 055: a reload that raises an exception counts as failed (`exception`). A reload that has
  not ended 10 seconds after its socket closed counts as failed too (`unfinished`). Round 2
  (Codex finding 2): the 10 seconds start when the socket closes, not at the cleanup of the tool,
  so a reload that ends late also counts.
  Round 4 (Codex F2): a reload that ends with `CancelledError` counts as failed (`cancelled`).
- Packet 059: a reload counts once. A reload function returns True when it recorded a failed
  request itself, for example a late HTTP 500, so that reload does not count as `unfinished` too.
  At the cleanup, a load task counts each reload that it still owes, not one for the task.
A slow client is a raw socket that subscribes to a board and then never reads (as in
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
from urllib.parse import urlsplit

from websockets.asyncio.client import ClientConnection, connect
from websockets.client import ClientProtocol
from websockets.exceptions import ConnectionClosed, InvalidHandshake
from websockets.http11 import Response
from websockets.protocol import State
from websockets.typing import Origin, Subprotocol
from websockets.uri import parse_uri

from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from pm.live.protocol import SUBPROTOCOL

DEBOUNCE_SECONDS = 0.3  # C (DEC-31.4): the refetch debounce of each view
OPEN_SECONDS = 30.0
RELOAD_END_SECONDS = 10.0  # packet 055: a reload that runs longer after the close has failed
EVENT_TYPES = {"column.changed", "task.changed", "task.left_board", "view.refetch"}

# (token, topic, column): a column reload, or the whole view when the column is None
# Packet 059: True when a request of the reload failed. The function records that failure itself
Refetch = Callable[[str, str, str | None], Awaitable[bool]]


@dataclass
class Window:
    """The frames of one subscription during its 300 ms window."""

    columns: set[str] = field(default_factory=set)
    whole: bool = False


def reload_paths(topic: str, column: str | None) -> list[str]:
    """The GET paths of the web client's reload: a board reloads one column, or the whole board
    after `subscribed`. A task reloads the task and its activity. Packet 053: one rule for the
    in-process clients and the clients of the child process."""
    kind, _, ident = topic.partition(":")
    if kind == "project-board":
        if column is not None:
            return [f"/api/v1/projects/{ident}/board/columns/{column}"]
        return [f"/api/v1/projects/{ident}/board"]
    if kind == "task":
        return [f"/api/v1/tasks/{ident}", f"/api/v1/tasks/{ident}/activity"]
    if kind == "user":  # packet 032: the unread count (the inbox is not open)
        return ["/api/v1/me/notifications/unread-count"]
    return []


def cancelling() -> bool:
    """Packet 059: the current task has a cancel request. An error raised during that cancel,
    for example an OSError of a socket close, is the cancel, not a new reload failure."""
    task = asyncio.current_task()
    return task is not None and task.cancelling() > 0


def window_reloads(window: Window) -> list[str | None]:
    """The reloads at the end of a window: one for each named column, else the whole view."""
    if window.whole or not window.columns:
        return [None]
    reloads: list[str | None] = [*sorted(window.columns)]
    return reloads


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
        self.errors: int = 0
        self.loads: list[asyncio.Task[None]] = []
        # Packet 055: (monotonic time, `exception` or `unfinished`) of each failed reload
        self.failed_loads: list[tuple[float, str]] = []
        self.closed_at: float | None = None  # round 2: when the socket closed (monotonic)
        # Packet 059: the reloads that a load task still owes. A task not listed owes one
        self.owed: dict[asyncio.Task[None], int] = {}

    async def open(self, refetch: Refetch) -> float | None:
        """Connect, send `hello` and every subscription. Return the seconds until the last
        `subscribed`, or None when the handshake failed or a subscription got `error`."""
        started = time.monotonic()
        try:
            self.client = await connect(
                self.url,
                origin=Origin(self.origin),
                subprotocols=[Subprotocol(SUBPROTOCOL)],
                additional_headers={"Cookie": f"{SESSION_COOKIE}={self.token}"},
                open_timeout=OPEN_SECONDS,
            )
        except InvalidHandshake, OSError, TimeoutError:
            # Packet 055: every refused or broken handshake, also an `InvalidMessage`, is a failed
            # client and does not stop the tool
            self.refused += 1
            return None
        subs = {f"s{index}": topic for index, topic in enumerate(self.topics)}
        try:
            hello = {"type": "hello", "csrf_token": csrf_token(self.token)}
            await self.client.send(json.dumps(hello))
            for sub, topic in subs.items():
                message = {"type": "subscribe", "sub": sub, "topic": topic}
                await self.client.send(json.dumps(message))
        except ConnectionClosed:  # round 2 (Codex finding 2): a failed open, not a stopped tool
            self.refused += 1
            return None
        if not await self._confirmed(set(subs)):
            return None
        self.subscribed_in = time.monotonic() - started
        # RT-07: after each `subscribed`, the view loads again in the background
        self.loads = [asyncio.create_task(self._load(refetch, t, None)) for t in subs.values()]
        self.reader = asyncio.create_task(self._read(subs, refetch))
        return self.subscribed_in

    def is_open(self) -> bool:
        """Round 3 (Codex finding 1): the handshake succeeded and the server has not closed the
        connection. It also holds for a viewer, which waits for no `subscribed`."""
        return self.client is not None and self.client.state is State.OPEN

    async def _confirmed(self, pending: set[str]) -> bool:
        assert self.client is not None  # nosec B101 - test-only tool
        try:
            async with asyncio.timeout(OPEN_SECONDS):
                while pending:
                    message = json.loads(await self.client.recv())
                    if message.get("type") == "error":
                        self.errors += 1
                        return False
                    if message.get("type") == "subscribed":
                        pending.discard(message.get("sub"))
        except TimeoutError, ConnectionClosed:
            return False
        return True

    async def _read(self, subs: dict[str, str], refetch: Refetch) -> None:
        assert self.client is not None  # nosec B101 - test-only tool
        windows: dict[str, Window] = {}
        try:
            async for raw in self.client:
                message = json.loads(raw)
                if message.get("type") not in EVENT_TYPES:
                    continue
                self.frames.arrivals.append(time.monotonic())
                sub = str(message.get("sub"))
                if sub not in subs:
                    continue
                if sub not in windows:  # the first frame opens the window, a later one does not
                    windows[sub] = Window()
                    task = self._flush(refetch, windows, sub, subs[sub])
                    self.loads.append(asyncio.create_task(task))
                if message.get("type") == "column.changed" and message.get("column"):
                    windows[sub].columns.add(str(message["column"]))
                else:
                    windows[sub].whole = True
        except ConnectionClosed:
            pass
        finally:
            self.socket_closed()
            self.frames.closed.append(
                (self.token[:4], self.client.close_code, self.client.close_reason)
            )

    async def _flush(
        self, refetch: Refetch, windows: dict[str, Window], sub: str, topic: str
    ) -> None:
        await asyncio.sleep(DEBOUNCE_SECONDS)
        window = windows.pop(sub)
        reloads = window_reloads(window)
        task = asyncio.current_task()
        if task is not None:  # packet 059: each owed reload counts at the cleanup
            self.owed[task] = len(reloads)
        for column in reloads:  # one queue: the reloads run one after another
            await self._load(refetch, topic, column)

    def socket_closed(self) -> None:
        """Round 2: the reload grace starts at the first close of the socket."""
        if self.closed_at is None:
            self.closed_at = time.monotonic()

    def _late(self) -> bool:
        grace_end = None if self.closed_at is None else self.closed_at + RELOAD_END_SECONDS
        return grace_end is not None and time.monotonic() > grace_end

    async def _load(self, refetch: Refetch, topic: str, column: str | None) -> None:
        try:
            failed = await refetch(self.token, topic, column)
        except Exception:  # packet 055: a failed reload, not a lost one
            if cancelling():  # packet 059: the cleanup counted it already
                raise asyncio.CancelledError from None
            self.failed_loads.append((time.monotonic(), "exception"))
            failed = True
        self._paid()
        # Round 2: it ended after the grace that started at the close. Packet 059: a reload that
        # already counted as failed does not count again
        if not failed and self._late():
            self.failed_loads.append((time.monotonic(), "unfinished"))

    def _paid(self) -> None:
        """Packet 059: one reload of the current load task has ended."""
        task = asyncio.current_task()
        if task is not None and task in self.owed:
            self.owed[task] -= 1

    async def close(self) -> None:
        if self.client is not None:
            with contextlib.suppress(ConnectionClosed, OSError):
                await self.client.close()
            self.socket_closed()
        if self.reader is not None:
            # Round 3: a reader that does not end in time does not stop the tool. The drain
            # check of the case (`phases.settled`) then decides.
            with contextlib.suppress(asyncio.CancelledError, TimeoutError):
                await asyncio.wait_for(self.reader, OPEN_SECONDS)
        await self._end_loads()

    async def _end_loads(self) -> None:
        """Packet 055: each reload has 10 seconds from the close of the socket to end. One that
        does not end has failed. Round 2: the cleanup waits only for the rest of that grace."""
        if not self.loads:
            return
        start = self.closed_at if self.closed_at is not None else time.monotonic()
        left = max(0.0, start + RELOAD_END_SECONDS - time.monotonic())
        if left > 0:
            await asyncio.wait(self.loads, timeout=left)
        for load in self.loads:
            if load.done() and load.cancelled():  # round 4 (Codex F2): it ended in CancelledError
                self._count_owed(load, "cancelled")
        for load in [load for load in self.loads if not load.done()]:
            self._count_owed(load, "unfinished")
            load.cancel()

    def _count_owed(self, load: asyncio.Task[None], kind: str) -> None:
        """Packet 059 (Codex finding 2 of `dee3e4b`): each reload that the task still owes."""
        now = time.monotonic()
        self.failed_loads.extend((now, kind) for _ in range(self.owed.get(load, 1)))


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
