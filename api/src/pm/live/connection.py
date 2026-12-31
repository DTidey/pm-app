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
from collections.abc import Awaitable, Callable, Coroutine, Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.websockets import WebSocket, WebSocketDisconnect

from pm.auth.sessions import SessionLimits, session_time_left
from pm.live.checks import Check, topic_check
from pm.live.cleanup import Cleanup
from pm.live.handoff import SEND_DEADLINE_SECONDS, Outcome, Result, batch, hand_off
from pm.live.outqueue import Binding, OutQueue, Queued
from pm.live.protocol import CLOSE_CODES, HEARTBEAT, CloseFor, CloseReason, MessageGate, frame
from pm.live.screen import BatchScreen, screen_queue
from pm.live.stats import LiveStats
from pm.live.subscribe import handle_message
from pm.live.topics import Subscription, TopicIndex, TopicKind

logger = logging.getLogger(__name__)

HEARTBEAT_SECONDS = 25.0  # P (ARCHITECTURE.md 6.1)
SCREEN_SECONDS = 1.0  # round 2, finding 4: the bound of the screen of an over-limit queue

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
        topics: TopicIndex | None = None,
        time_left: tuple[float, float, float] | None = None,
        expiry: tuple[float, float] | None = None,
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
        # Packet 028: the open subscriptions by `sub`, and the index of the process
        self.topics = topics if topics is not None else TopicIndex()
        self.subscriptions: dict[str, Subscription] = {}
        self._queue = OutQueue()
        self._deadlines: list[asyncio.TimerHandle] = []  # round 4: the closure deadlines
        self._wakeup = asyncio.Event()
        self._close_requested = asyncio.Event()
        self._close_reason: CloseReason | None = None
        self._finishing = False
        # Packet 055: (loop time before the query, seconds left, loop time after the query) from
        # the handshake admission read. None: the deadline timer reads the session itself first.
        self._admitted = time_left
        # Packet 059: the window of the absolute expiry in loop time, from the admission read.
        # The connection closes at its end without a read, because the absolute deadline never
        # moves later. None: no expiry timer
        self._expiry = expiry

    @property
    def closing(self) -> bool:
        return self._close_reason is not None

    def enqueue(
        self,
        text: str,
        check: Check | None = None,
        subscription: Subscription | None = None,
        binding: Binding | None = None,
        deadline: float | None = None,
        revision: int | None = None,
    ) -> bool:
        """Queue one frame for the writer. Return True when queued.

        An event frame names its check and its subscription (packet 028): the hand-off checks it
        before the send. A control frame of a subscription names the subscription and its
        binding (round 2, finding 3). Only ready items count toward a slow-client closure
        (rule R2, refer to `pm.live.outqueue`). Packet 081: a team board frame that the hub
        screened gives the `revision` of its screen and queues as screened."""
        if self._close_reason is not None:
            return False
        if binding is None:
            binding = Binding.EVENT if check is not None else Binding.ANSWER
        checks = [check] if check is not None else []
        item = Queued(text, len(text.encode("utf-8")), binding, subscription, checks)
        item.deadline = deadline
        if revision is not None:
            item.screened, item.revision = True, revision
        if not self._queue.push(item):
            self.request_close(CloseReason.SLOW_CLIENT)
            return False
        if deadline is not None:  # round 4 (finding 6): fail closed when it does not leave
            loop = asyncio.get_running_loop()
            self._deadlines.append(loop.call_at(deadline, self._deadline_due, item))
        self._wakeup.set()
        return True

    def _deadline_due(self, item: Queued) -> None:
        """Round 4 (finding 6, AC-27 rule 18): a closure that is still queued at its deadline
        closes the connection. A close request also cancels a hand-off that waits on a lock."""
        if item in self._queue and self._close_reason is None:
            logger.warning("Live closure of connection %s missed its deadline", self.id)
            self.request_close(CloseReason.UNAVAILABLE)

    def subscribed(self, subscription: Subscription | None) -> bool:
        """True while the subscription is the open one of its `sub`."""
        return subscription is None or self.subscriptions.get(subscription.sub) is subscription

    def wanted(self, item: Queued) -> bool:
        """The send-time binding of a queued frame (spec 028, generalising check)."""
        subscription = item.subscription
        if item.binding is Binding.ANSWER or subscription is None:
            return True
        reused = self.subscriptions.get(subscription.sub) is not None
        if item.binding is Binding.CLOSURE:
            return not reused
        if item.binding is Binding.EVENT and subscription.closing:
            return not reused  # round 2, finding 7: a closed subscription drains its frames
        return self.subscribed(subscription)

    def open_subscription(self, subscription: Subscription) -> None:
        """Register a checked subscription, then confirm it. Its frames follow `subscribed`."""
        if self._close_reason is not None:
            return
        self.subscriptions[subscription.sub] = subscription
        self.enqueue(frame("subscribed", sub=subscription.sub))
        self.topics.add(self, subscription)

    def drop_subscription(self, subscription: Subscription) -> bool:
        """Remove an open subscription. Its queued frames are dropped at the hand-off."""
        if self.subscriptions.get(subscription.sub) is not subscription:
            return False
        del self.subscriptions[subscription.sub]
        self.topics.remove(self, subscription)
        return True

    def close_subscription(self, subscription: Subscription, deadline: float | None = None) -> None:
        """AC-27 rule 18: close a subscription that the user can no longer read. Its frames that
        are already queued still pass in order, each with its check before send, and
        `subscription.closed` follows them (round 2, finding 7). No new frame joins them.
        Round 4 (finding 6): `subscription.closed` must leave by `deadline`, else the connection
        closes with `unavailable`."""
        if self.drop_subscription(subscription):
            subscription.closing = True
            closed = frame("subscription.closed", sub=subscription.sub, reason=CloseFor.ACCESS)
            self.enqueue(
                closed, subscription=subscription, binding=Binding.CLOSURE, deadline=deadline
            )

    def refetch(self, subscription: Subscription) -> None:
        """AC-29 rule 2: `view.refetch`, bound to its subscription (round 2). Round 3 (finding 1,
        rule R2): it also gets the check of its topic. Both apply at send time, so no check runs
        here."""
        text = frame("view.refetch", sub=subscription.sub)
        check = topic_check(subscription.topic)
        self.enqueue(text, check, subscription=subscription, binding=Binding.SUBSCRIPTION)

    def _forget_subscriptions(self) -> None:
        for subscription in list(self.subscriptions.values()):
            self.drop_subscription(subscription)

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
        if self._expiry is not None:
            loop = asyncio.get_running_loop()
            self._deadlines.append(loop.call_at(self._expiry[1], self._expired))
        tasks = [asyncio.create_task(self._watch_deadline(), name=f"live-deadline-{self.id}")]
        try:
            refusal = await self._await_hello(hello)
            if refusal is not None:
                self.request_close(refusal)
            elif self._close_reason is None:
                tasks.append(asyncio.create_task(self._read(), name=f"live-reader-{self.id}"))
            return await self._write()
        finally:
            # Round 2, finding 11: also after a cancel or a defect, no subscription stays
            self._forget_subscriptions()
            for handle in self._deadlines:
                handle.cancel()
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
            if self._queue and self._queue.over_limit():
                await self._screen_once()
                continue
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
        items = list(self._queue)
        count = batch([item.frame for item in items], [item.size for item in items])
        screen = BatchScreen(self.user_id, items[:count], self.wanted)
        self._queue.in_flight = count  # no coalescing into frames that this hand-off took
        sent = 0

        async def send(text: str) -> None:
            nonlocal sent
            await self._websocket.send_text(text)
            sent += 1

        running = asyncio.create_task(
            hand_off(
                self._engine,
                self.session_id,
                self._limits,
                [item.frame for item in items[:count]],
                send,
                lambda: self._close_reason is not None,
                ready=self._ready,
                screen=screen,
            )
        )
        try:
            result = await self._unless_closed(running)
        finally:
            self._queue.in_flight = 0
        self._stats.handoffs += 1
        self._stats.frames_sent += sent
        self._stats.frames_dropped += screen.dropped_count  # packet 028: the check before send
        # The frames are handled in queue order: each one went out or was dropped
        self._queue.pop_front(sent + screen.dropped_count)
        self._denied(screen.denied)
        self._supersede(screen.superseded)
        reason = OUTCOME_REASONS.get(result.outcome) if result is not None else None
        if reason is not None:
            self.request_close(reason)

    def _count_dropped(self, count: int) -> None:
        self._stats.frames_dropped += count

    def _denied(self, items: list[Queued]) -> None:
        """Packet 077 round 5 (AC-29, AT-87): the one rule of a lost frame. A task subscription
        never stays open after the check before send dropped one of its frames. The frame can
        carry a discussion change, for example a hide, and the page then keeps a stale body. So
        the subscription closes with `subscription.closed {access}`. The client holds and purges
        its discussion, reloads the task and subscribes again (the round 4 client rule). Any
        dropped task frame closes it: a frame names only a change type, never its content."""
        for item in items:
            subscription = item.subscription
            if subscription is None or subscription.topic.kind is not TopicKind.TASK:
                continue
            if self.subscribed(subscription):
                self.close_subscription(subscription)

    def _supersede(self, subscriptions: list[Subscription]) -> None:
        """Packet 164 (AC-29 rule 2, AT-107): a screen denied a frame of each team board
        subscription. The frame can be the departure of a card that the client shows, so the
        board gets one standalone `view.refetch {sub}`. It replaces every queued frame and fold of
        the subscription. A closed or closing subscription gets nothing: `subscription.closed`
        purges it. The refetch carries no data: the board read applies current access."""
        for subscription in subscriptions:
            if self._close_reason is None and self.subscribed(subscription):
                self._count_dropped(self._queue.supersede(subscription))
                self._wakeup.set()

    async def _screen_once(self) -> None:
        """Round 2, finding 4: the queue is over its limit. Drop the pending items that fail
        their check first. Close as a slow client only when the ready items are still over the
        limit (rule R2). The screen has a bound and fails closed. Round 3 (finding 7, rule R3):
        a close request ends the wait at once, and the screen goes to the cleanup."""
        screening = asyncio.create_task(
            screen_queue(
                self._engine,
                self.user_id,
                self._queue,
                self.wanted,
                self._count_dropped,
                self._denied,
                self._decide_slow_client,
                self._supersede,
            )
        )
        closing = asyncio.create_task(self._close_requested.wait())
        try:
            await asyncio.wait(
                {screening, closing}, timeout=SCREEN_SECONDS, return_when=asyncio.FIRST_COMPLETED
            )
        finally:
            closing.cancel()
            if not screening.done():
                self._cleanup.adopt(screening)
        if self._close_reason is not None:
            return
        if not screening.done() or screening.cancelled() or screening.exception() is not None:
            self.request_close(CloseReason.UNAVAILABLE)

    def _decide_slow_client(self) -> None:
        """The decision of the screen: close as a slow client when the ready items are still
        over the limit (rule R2). Packet 081: under the row lock when a team board frame is
        queued. A screen that ended after its bound decides nothing."""
        if self._close_reason is None and self._queue.ready_over_limit():
            self.request_close(CloseReason.SLOW_CLIENT)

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
        self._forget_subscriptions()
        reason = self._close_reason or CloseReason.DISCONNECTED
        self._stats.frames_dropped += self._queue.clear()
        if reason is CloseReason.SLOW_CLIENT:
            abort_transport(self._websocket)
        else:
            reason = await send_close(self._websocket, reason)
        self._stats.closures[reason.value] += 1
        return reason

    async def _read(self) -> None:
        """Every client message after `hello`, one at a time, until the connection closes.

        Packet 028: each message passes `MessageGate`, then the subscribe handler. A refusal of
        either closes the connection. A defect closes it with `unavailable` and is logged."""
        try:
            await self._read_messages()
        except Exception as error:
            logger.error("Live reader of connection %s stopped", self.id, exc_info=error)
            self.request_close(CloseReason.UNAVAILABLE)

    async def _read_messages(self) -> None:
        loop = asyncio.get_running_loop()
        while self._close_reason is None:
            message = await self._websocket.receive()
            if message["type"] == "websocket.disconnect":
                self.request_close(CloseReason.DISCONNECTED)
                return
            refusal = self.gate.refusal(message, loop.time())
            if refusal is None:
                refusal = await handle_message(self, self._engine, message["text"])
            if refusal is not None:
                self.request_close(refusal)
                return

    def _expired(self) -> None:
        """Packet 059 (AC-27 rule 21): the absolute expiry of the admission read has come."""
        self.request_close(CloseReason.SESSION_ENDED)

    async def _time_left(self) -> tuple[float, float | None, float]:
        """(loop time before the query, seconds left or None, loop time after the query).

        Round 3: the first clock is taken after the pool checkout, so a checkout wait does not
        make the timer early, and before the query, which measures the time left, so the timer
        is never late. Packet 059: the second clock ends the window of the real deadline."""
        async with self._engine.connect() as connection:
            loop = asyncio.get_running_loop()
            started = loop.time()
            left = await session_time_left(connection, self.session_id, self._limits)
            return started, left, loop.time()

    async def _watch_deadline(self) -> None:
        """Close at the earlier deadline. Re-read the session with database time first, because
        another tab can extend the idle clock (SES-01 item 7). A valid session re-arms.

        Packet 055: the first deadline comes from the handshake admission read, so the timer
        makes no read when the connection opens. It reads at each deadline.
        Packet 059: the real deadline lies between the two clocks of a read plus the seconds
        left. When the window of the absolute expiry starts inside or before that window, the
        absolute expiry is the earlier deadline, or it comes at most two query times later. The
        timer then reads nothing: `_expired()` closes at the end of the expiry window."""
        loop = asyncio.get_running_loop()
        known, self._admitted = self._admitted, None
        while True:
            if known is None:
                known = await self._read_time_left()
                if known is None:
                    return
            (started, left, finished), known = known, None
            if self._expiry is not None and self._expiry[0] <= finished + left:
                return
            await asyncio.sleep(max(0.0, started + left - loop.time()))

    async def _read_time_left(self) -> tuple[float, float, float] | None:
        """(loop time before the query, seconds left, loop time after the query), or None after a
        close request: `unavailable` when the read fails or passes its 1-second bound,
        `session_ended` when the session is no longer valid."""
        reading = asyncio.create_task(self._time_left())
        try:
            # Round 4, finding 2: a bound that does not wait for the query cancel
            await asyncio.wait({reading}, timeout=TIMER_READ_SECONDS)
        finally:
            if not reading.done():
                self._cleanup.adopt(reading)
        if reading.cancelled() or not reading.done() or reading.exception() is not None:
            self.request_close(CloseReason.UNAVAILABLE)
            return None
        started, left, finished = reading.result()
        if left is None:
            self.request_close(CloseReason.SESSION_ENDED)
            return None
        return started, left, finished
