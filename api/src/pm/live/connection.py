"""One live connection: the queue, the writer, the reader and the deadline timer (packet 027).

ARCHITECTURE.md 6.3: each connection has one writer task, and the bounded outbound queue sits in
front of it. The writer is the only task that sends, also the heartbeat and the close frame, so
every send has the same limits (spec 025 section d2 item 5). The deadline timer closes the
connection at the earlier session deadline without waiting for the next frame (AC-27 rule 21).
Nothing here calls `refresh_activity()`: live traffic is never user activity (RT-05).
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import uuid
from collections import deque
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.websockets import WebSocket, WebSocketDisconnect

from pm.auth.sessions import SessionLimits, session_time_left
from pm.live.cleanup import Cleanup
from pm.live.handoff import SEND_DEADLINE_SECONDS, Outcome, Result, batch, hand_off
from pm.live.protocol import CLOSE_CODES, HEARTBEAT, CloseReason, MessageGate
from pm.live.stats import LiveStats

logger = logging.getLogger(__name__)

HEARTBEAT_SECONDS = 25.0  # P (ARCHITECTURE.md 6.1)
QUEUE_FRAMES = 500  # P (ARCHITECTURE.md 6.8)
QUEUE_BYTES = 1024 * 1024

# The close reason of each hand-off outcome that ends the connection.
OUTCOME_REASONS: Mapping[Outcome, CloseReason] = {
    Outcome.SESSION_ENDED: CloseReason.SESSION_ENDED,
    Outcome.GUARD: CloseReason.SESSION_ENDED,
    Outcome.STALLED: CloseReason.SLOW_CLIENT,
    Outcome.DISCONNECTED: CloseReason.DISCONNECTED,
    Outcome.FAILED: CloseReason.UNAVAILABLE,
}


def _uvicorn_protocol(websocket: WebSocket) -> Any:
    """The Uvicorn protocol of the connection, or None. The `receive` callable of the Uvicorn
    WebSocket protocols is a bound method of the protocol object."""
    receive: Any = getattr(websocket, "_receive", None)
    return getattr(receive, "__self__", None)


def abort_transport(websocket: WebSocket) -> bool:
    """Close the socket at once, without a closing handshake (spec 025 section d2 item 3).

    ASGI has no abort message, and a graceful close waits until a stalled client reads the
    buffered data. The Uvicorn protocol holds the asyncio transport. Return False when it is not
    reachable: the application then returns, and the server closes the transport itself.
    """
    transport = getattr(_uvicorn_protocol(websocket), "transport", None)
    if isinstance(transport, asyncio.WriteTransport):
        transport.abort()
        return True
    return False


def socket_ready(websocket: WebSocket) -> Callable[[], Awaitable[Any]]:
    """Wait until the socket can take bytes (round 2, finding 1).

    Uvicorn's sans-I/O protocol (websockets 17.4) yields in `send()` only at
    `await self.writable.wait()`, before it writes. When the hand-off waits for that event
    itself, under its deadlines, the `send()` that follows writes without a yield. Without the
    Uvicorn protocol, the hand-off still bounds each send with its deadlines.
    """
    writable = getattr(_uvicorn_protocol(websocket), "writable", None)
    if isinstance(writable, asyncio.Event):
        return writable.wait
    return _no_wait


async def _no_wait() -> None:
    """A socket without a writable signal."""


async def send_close(websocket: WebSocket, reason: CloseReason) -> CloseReason:
    """Send the close frame of `reason` (`connection.closed {reason}`). It has the send deadline
    of a hand-off: a stalled socket is aborted. A reason without a close code sends nothing.

    Return the reason that really applies: `slow_client` after an abort (round 3, finding 5)."""
    if reason not in CLOSE_CODES:
        return reason
    try:
        async with asyncio.timeout(SEND_DEADLINE_SECONDS):
            await websocket.close(CLOSE_CODES[reason], reason.value)
    except TimeoutError:
        abort_transport(websocket)
        return CloseReason.SLOW_CLIENT
    except WebSocketDisconnect, RuntimeError, OSError:
        pass  # the socket is already closed
    return reason


async def transport_closed(websocket: WebSocket) -> None:
    """Wait until the Uvicorn transport of the connection is really closed (round 4, finding 3).

    After the close frame, Uvicorn waits up to 10 seconds for the acknowledgement of the client
    before it closes the transport. The process limit counts the connection until then. Without
    the Uvicorn protocol, return at once."""
    protocol = _uvicorn_protocol(websocket)
    if not isinstance(getattr(protocol, "disconnected", None), bool):
        return
    with contextlib.suppress(TimeoutError):
        async with asyncio.timeout(TRANSPORT_CLOSE_SECONDS):
            while not protocol.disconnected:
                await asyncio.sleep(0.05)


# The `hello` check gets the expected CSRF token as its argument.
Hello = Callable[[str], Coroutine[Any, Any, CloseReason | None]]
TIMER_READ_SECONDS = 1.0  # round 3: a session read of the timer may not wait without a bound
TRANSPORT_CLOSE_SECONDS = 15.0  # Uvicorn waits up to 10 seconds for the close acknowledgement


class LiveConnection:
    """An upgraded connection. The registry holds it from the upgrade, so the session limit and
    the closure rules apply during the `hello` wait too (round 2, finding 2). `run()` returns
    when the connection has closed."""

    def __init__(
        self,
        websocket: WebSocket,
        engine: AsyncEngine,
        limits: SessionLimits,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        stats: LiveStats,
        gate: MessageGate,
        hello_token: str | None = None,
        cleanup: Cleanup | None = None,
    ) -> None:
        self.id = uuid.uuid7()
        # Round 4, finding 2: cancelled database work ends here, after the socket closed
        self._cleanup = cleanup if cleanup is not None else Cleanup()
        # The expected CSRF token, only until the `hello` exchange starts (round 3, finding 6)
        self._hello_token = hello_token
        self.session_id = session_id
        self.user_id = user_id
        self._websocket = websocket
        self._engine = engine
        self._limits = limits
        self._stats = stats
        self.gate = gate
        self._ready = socket_ready(websocket)
        self._queue: deque[tuple[str, int]] = deque()
        self._queued_bytes = 0
        self._wakeup = asyncio.Event()
        self._close_requested = asyncio.Event()
        self._close_reason: CloseReason | None = None
        self._finishing = False

    @property
    def closing(self) -> bool:
        return self._close_reason is not None

    def enqueue(self, frame: str) -> bool:
        """Queue one frame for the writer. A full queue aborts the connection as a slow client.

        The interface for the hub of packet 028 and for the tests. Return True when queued."""
        if self._close_reason is not None:
            return False
        size = len(frame.encode("utf-8"))
        if len(self._queue) >= QUEUE_FRAMES or self._queued_bytes + size > QUEUE_BYTES:
            self.request_close(CloseReason.SLOW_CLIENT)
            return False
        self._queue.append((frame, size))
        self._queued_bytes += size
        self._wakeup.set()
        return True

    def request_close(self, reason: CloseReason) -> None:
        """Ask the writer to close. The first reason wins. A slow client wins over a reason whose
        close frame the writer has not started: a stalled socket cannot take a close frame."""
        if self._finishing:
            return
        if self._close_reason is None or reason is CloseReason.SLOW_CLIENT:
            self._close_reason = reason
        self._wakeup.set()
        self._close_requested.set()

    async def run(self, hello: Hello) -> CloseReason:
        """The deadline timer runs from the upgrade. The writer and the reader start only after a
        valid `hello`. A close request during the `hello` wait ends the wait at once."""
        tasks = [asyncio.create_task(self._watch_deadline(), name=f"live-deadline-{self.id}")]
        try:
            refusal = await self._await_hello(hello)
            if refusal is not None:
                self.request_close(refusal)
            elif self._close_reason is None:
                tasks.append(asyncio.create_task(self._read(), name=f"live-reader-{self.id}"))
            return await self._write()
        finally:
            for task in tasks:  # the timer can wait in a query: do not wait for its cancel
                self._cleanup.adopt(task)

    async def _await_hello(self, hello: Hello) -> CloseReason | None:
        """The `hello` result, or None when a close request came first. The connection drops its
        reference to the expected token here. The check task holds the only other one, and that
        ends with the `hello` exchange."""
        token, self._hello_token = self._hello_token or "", None
        checking = asyncio.create_task(hello(token))
        del token
        closing = asyncio.create_task(self._close_requested.wait())
        try:
            await asyncio.wait({checking, closing}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in (checking, closing):
                if not task.done():
                    task.cancel()
            await asyncio.gather(checking, closing, return_exceptions=True)
        if self._close_reason is not None or checking.cancelled():
            return None
        return checking.result()

    async def _write(self) -> CloseReason:
        loop = asyncio.get_running_loop()
        next_heartbeat = loop.time() + HEARTBEAT_SECONDS
        while self._close_reason is None:
            if self._queue:
                await self._hand_off_once()
                continue
            wait = next_heartbeat - loop.time()
            if wait <= 0:
                self.enqueue(HEARTBEAT)
                next_heartbeat = loop.time() + HEARTBEAT_SECONDS
                continue
            self._wakeup.clear()
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(wait):
                    await self._wakeup.wait()
        return await self._finish()

    async def _hand_off_once(self) -> None:
        """One hand-off. A close request cancels it, also while it waits for a pool connection or
        a row lock (round 3, finding 1). psycopg then cancels the query, and SQLAlchemy discards
        the connection, so the transaction ends and its locks go. The frames that reached the
        socket are counted as they leave."""
        frames = [frame for frame, _size in self._queue]
        count = batch(frames, [size for _frame, size in self._queue])
        sent = 0

        async def send(frame: str) -> None:
            nonlocal sent
            await self._websocket.send_text(frame)
            sent += 1

        running = asyncio.create_task(
            hand_off(
                self._engine,
                self.session_id,
                self._limits,
                frames[:count],
                send,
                lambda: self._close_reason is not None,
                ready=self._ready,
            )
        )
        result = await self._unless_closed(running)
        self._stats.handoffs += 1
        self._stats.frames_sent += sent
        for _ in range(sent):
            _frame, size = self._queue.popleft()
            self._queued_bytes -= size
        reason = OUTCOME_REASONS.get(result.outcome) if result is not None else None
        if reason is not None:
            self.request_close(reason)

    async def _unless_closed(self, running: asyncio.Task[Result]) -> Result | None:
        """The result of `running`, or None when a close request came first and cancelled it.

        Round 4, finding 2: the writer does not wait for the cancel. psycopg can need up to 10
        seconds to end the query, so the cancelled hand-off goes to the supervised cleanup, and the
        writer closes the socket at once. After `cancel()` the hand-off sends no more frames."""
        closing = asyncio.create_task(self._close_requested.wait())
        try:
            await asyncio.wait({running, closing}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            closing.cancel()
            if not running.done():
                self._cleanup.adopt(running)
        if running.cancelled() or not running.done():
            return None
        return running.result()

    async def _finish(self) -> CloseReason:
        """Drop the queued frames, then send the close frame or abort."""
        self._finishing = True
        reason = self._close_reason or CloseReason.DISCONNECTED
        self._stats.frames_dropped += len(self._queue)
        self._queue.clear()
        self._queued_bytes = 0
        if reason is CloseReason.SLOW_CLIENT:
            abort_transport(self._websocket)
        else:
            reason = await send_close(self._websocket, reason)
        self._stats.closures[reason.value] += 1
        return reason

    async def _read(self) -> None:
        """Packet 027 knows no message after `hello`: the next message closes the connection."""
        loop = asyncio.get_running_loop()
        message = await self._websocket.receive()
        if message["type"] == "websocket.disconnect":
            self.request_close(CloseReason.DISCONNECTED)
            return
        self.request_close(self.gate.refusal(message, loop.time()) or CloseReason.PROTOCOL)

    async def _time_left(self) -> float | None:
        async with self._engine.connect() as connection:
            return await session_time_left(connection, self.session_id, self._limits)

    async def _watch_deadline(self) -> None:
        """Close at the earlier deadline. Re-read the session with database time first, because
        another tab can extend the idle clock (SES-01 item 7). A valid session re-arms."""
        loop = asyncio.get_running_loop()
        while True:
            started = loop.time()  # before the read, so the timer never fires late
            reading = asyncio.create_task(self._time_left())
            try:
                # Round 4, finding 2: a bound that does not wait for the query cancel
                await asyncio.wait({reading}, timeout=TIMER_READ_SECONDS)
            finally:
                if not reading.done():
                    self._cleanup.adopt(reading)
            if reading.cancelled() or not reading.done() or reading.exception() is not None:
                self.request_close(CloseReason.UNAVAILABLE)
                return
            left = reading.result()
            if left is None:
                self.request_close(CloseReason.SESSION_ENDED)
                return
            await asyncio.sleep(max(0.0, started + left - loop.time()))
