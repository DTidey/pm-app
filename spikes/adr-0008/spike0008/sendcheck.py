"""Point 11 (packet 014): the check before send of ARCHITECTURE.md 6.3 (C, DEC-29.3).

Each connection has one writer task. Immediately before it hands a frame to the socket stand-in,
the writer opens a short read transaction, takes the `disclosure_revision` row FOR SHARE (step 1
of the lock order, ARCHITECTURE.md 4.5), checks the recipient against committed access state,
hands the frame over while it still holds the row, and then ends the transaction. An access
change takes the same row with UPDATE first, so a revocation either commits before the check
(and the check sees it) or waits until the hand-off. A failed check or a check that cannot run
drops the frame.

The `observed` mode is the superseded v0.5 design (ARCHITECTURE.md 6.3 note): it reuses an
entitlement result while the revision that the hub observed is unchanged, and takes no row lock.
It exists only so that the race loop can show the difference.

`CheckedHub` extends the packet 010 `Hub` and leaves its behaviour unchanged: it adds the
writers, the fan-out to their queues and a re-check with the real entitlement on `access.changed`.
The socket stand-in is a list: "hand-off" is the append.
"""

from __future__ import annotations

import asyncio
import itertools
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from spike0008.entitlement import can_read_board
from spike0008.hub import Hub

LOCK_ROW = text("SELECT value FROM disclosure_revision FOR SHARE")
READ_ROW = text("SELECT value FROM disclosure_revision")

CHECKED = "checked"
OBSERVED = "observed"

Entitlement = Callable[[AsyncConnection, uuid.UUID, uuid.UUID], Awaitable[bool]]

STOP_GRACE_SECONDS = 5.0  # the bound for a cancelled background task to finish


async def stop_tasks(tasks: list[asyncio.Task[Any]], grace: float = STOP_GRACE_SECONDS) -> None:
    """Cancel every task that still runs and wait for all of them, at most `grace` seconds.
    Raise when a task does not stop in time, so a leaked task is never silent."""
    pending = [task for task in tasks if not task.done()]
    for task in pending:
        task.cancel()
    if pending:
        _done, still = await asyncio.wait(pending, timeout=grace)
        if still:
            names = ", ".join(task.get_name() for task in still)
            raise RuntimeError(f"background tasks did not stop within {grace} s: {names}")
    for task in tasks:  # mark every exception as retrieved: the caller reports the first error
        if task.done() and not task.cancelled():
            task.exception()


@dataclass
class Subscription:
    user_id: uuid.UUID
    project_id: uuid.UUID
    closed_at: float | None = None  # time.monotonic()

    @property
    def topic(self) -> str:
        return f"project-board:{self.project_id}"


@dataclass
class Frame:
    """One event for one connection, with the evidence of the writer's decision."""

    subscription: Subscription
    event_id: str
    enqueued_at: float
    check_started: float | None = None  # time.monotonic() when the send decision started
    handed_at: float | None = None  # time.monotonic() of the hand-off to the socket stand-in
    revision: int | None = None  # the disclosure revision that the check read
    # delivered, denied, error, closed, or delivered_then_commit_failed: handed over, but the
    # COMMIT that proves the row lock was held through the hand-off failed (it cannot be recalled)
    outcome: str = "queued"
    reason: str | None = None
    decided: asyncio.Event = field(default_factory=asyncio.Event)

    @property
    def project_id(self) -> uuid.UUID:
        return self.subscription.project_id


@dataclass
class Connection:
    """One browser connection: its subscriptions, its queue and the socket stand-in."""

    user_id: uuid.UUID
    subscriptions: list[Subscription]
    queue: asyncio.Queue[Frame] = field(default_factory=asyncio.Queue)
    socket: list[Frame] = field(default_factory=list)  # frames handed over, in order
    frames: list[Frame] = field(default_factory=list)  # every frame and its outcome
    transactions: list[tuple[float, int]] = field(default_factory=list)  # (seconds, frames)
    closed_reason: str | None = None  # set when the writer closes every subscription


@dataclass
class Pause:
    reached: asyncio.Event = field(default_factory=asyncio.Event)
    release: asyncio.Event = field(default_factory=asyncio.Event)
    db: AsyncConnection | None = None


class Hooks:
    """Controlled pause points of one writer, in order: `before_lock` (frames taken from the
    queue, no transaction yet), `locked` (row held), `before_handoff` (checked, before the
    confirmation) and `after_confirm` (confirmed, immediately before the hand-off)."""

    def __init__(self) -> None:
        self._armed: dict[str, Pause] = {}
        self.paused: list[str] = []  # every point where the writer really paused

    def arm(self, point: str) -> Pause:
        pause = Pause()
        self._armed[point] = pause
        return pause

    async def pause(self, point: str, db: AsyncConnection | None) -> None:
        pause = self._armed.pop(point, None)
        if pause is not None:
            self.paused.append(point)
            pause.db = db
            pause.reached.set()
            await pause.release.wait()


class ObservedRevision:
    """The v0.5 stand-in: the hub's observed revision, read every `interval` seconds."""

    def __init__(self, engine: AsyncEngine, interval: float) -> None:
        self.engine = engine
        self.interval = interval
        self.value: int | None = None
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        await self._read()
        self._task = asyncio.create_task(self._run(), name="v11-observed-revision")

    async def stop(self) -> None:
        if self._task:
            await stop_tasks([self._task])

    async def _read(self) -> None:
        async with self.engine.connect() as db:
            self.value = int((await db.execute(READ_ROW)).scalar_one())

    async def _run(self) -> None:
        while True:
            await asyncio.sleep(self.interval)
            try:
                await self._read()
            except Exception:  # noqa: BLE001 - a failed poll keeps the old observed value
                continue


class Writer:
    """The writer task of one connection."""

    def __init__(
        self,
        connection: Connection,
        engine: AsyncEngine,
        *,
        mode: str = CHECKED,
        batch: int = 1,
        hooks: Hooks | None = None,
        observed: ObservedRevision | None = None,
        entitlement: Entitlement = can_read_board,
    ) -> None:
        if mode == OBSERVED and observed is None:
            raise ValueError("the observed mode needs an ObservedRevision")
        self.connection = connection
        self.engine = engine
        self.mode = mode
        self.batch = batch
        self.hooks = hooks or Hooks()
        self.observed = observed
        self.entitlement = entitlement
        self._cache: dict[uuid.UUID, tuple[int, bool]] = {}  # observed mode only

    async def run(self) -> None:
        queue = self.connection.queue
        while True:
            frames = [await queue.get()]
            while len(frames) < self.batch and not queue.empty():
                frames.append(queue.get_nowait())
            try:
                await self.send(frames)
            finally:
                for frame in frames:
                    if frame.outcome == "queued":  # cancelled mid-check: never handed over
                        frame.outcome, frame.reason = "error", "cancelled"
                    frame.decided.set()
                    queue.task_done()

    async def send(self, frames: list[Frame]) -> None:
        open_frames = []
        for frame in frames:
            if frame.subscription.closed_at is not None:
                frame.outcome = "closed"
            else:
                open_frames.append(frame)
        if not open_frames:
            return
        if self.mode == CHECKED:
            await self._send_checked(open_frames)
        else:
            await self._send_observed(open_frames)

    def _hand_over(self, frame: Frame) -> None:
        frame.handed_at = time.monotonic()
        frame.outcome = "delivered"
        self.connection.socket.append(frame)

    async def _send_checked(self, frames: list[Frame]) -> None:
        await self.hooks.pause("before_lock", None)
        started = time.monotonic()
        for frame in frames:
            frame.check_started = started
        db = await self._connect(frames)
        if db is None:
            return
        try:
            async with db.begin():
                revision = int((await db.execute(LOCK_ROW)).scalar_one())
                await self.hooks.pause("locked", db)
                allowed = {
                    project_id: await self.entitlement(db, self.connection.user_id, project_id)
                    for project_id in {frame.project_id for frame in frames}
                }
                await self.hooks.pause("before_handoff", db)
                # Confirm in the same transaction that the session is alive, so the row lock is
                # still held: a dead backend releases it, and a revocation can then commit. The
                # window left is from this reply to the hand-off below (no await in between).
                confirmed = int((await db.execute(READ_ROW)).scalar_one())
                if confirmed != revision:
                    raise RuntimeError("disclosure revision changed under FOR SHARE")
                await self.hooks.pause("after_confirm", db)
                for frame in frames:
                    frame.revision = revision
                    if allowed[frame.project_id]:
                        self._hand_over(frame)  # the row is still held FOR SHARE here
                    else:
                        frame.outcome = "denied"
            # The transaction ended above: the row lock is released only after the hand-off.
        except Exception as error:  # noqa: BLE001 - every failure of the check drops the frame
            self._fail(frames, error)
            await db.invalidate()  # never reuse a connection in an unknown state
            if any(f.outcome == "delivered_then_commit_failed" for f in frames):
                self._close_all("unconfirmed_handoff")
        finally:
            await db.close()
        self.connection.transactions.append((time.monotonic() - started, len(frames)))

    def _close_all(self, reason: str) -> None:
        """Fail closed: a frame left without proof that the row was held through its hand-off.
        The client reconnects and refetches through REST, which applies current access."""
        now = time.monotonic()
        for sub in self.connection.subscriptions:
            if sub.closed_at is None:
                sub.closed_at = now
        self.connection.closed_reason = reason

    async def _send_observed(self, frames: list[Frame]) -> None:
        """v0.5: reuse the result while the observed revision is unchanged. No row lock."""
        assert self.observed is not None
        started = time.monotonic()
        observed = self.observed.value
        assert observed is not None
        for frame in frames:
            frame.check_started = started
        stale = {
            frame.project_id
            for frame in frames
            if self._cache.get(frame.project_id, (None, False))[0] != observed
        }
        if stale:
            db = await self._connect(frames)
            if db is None:
                return
            try:
                async with db.begin():
                    for project_id in stale:
                        ok = await self.entitlement(db, self.connection.user_id, project_id)
                        self._cache[project_id] = (observed, ok)
            except Exception as error:  # noqa: BLE001
                self._fail(frames, error)
                await db.invalidate()
                return
            finally:
                await db.close()
        for frame in frames:
            frame.revision = observed
            if self._cache[frame.project_id][1]:
                self._hand_over(frame)
            else:
                frame.outcome = "denied"
        self.connection.transactions.append((time.monotonic() - started, len(frames)))

    async def _connect(self, frames: list[Frame]) -> AsyncConnection | None:
        try:
            return await self.engine.connect()
        except Exception as error:  # noqa: BLE001 - no connection: the check cannot run
            self._fail(frames, error)
            return None

    @staticmethod
    def _fail(frames: list[Frame], error: BaseException) -> None:
        reason = f"{type(error).__name__}: {(str(error).splitlines() or [''])[0][:120]}"
        for frame in frames:
            if frame.outcome == "queued":
                frame.outcome = "error"
                frame.reason = reason
            elif frame.outcome == "delivered":  # handed over, then the COMMIT failed
                frame.outcome = "delivered_then_commit_failed"
                frame.reason = reason


class CheckedHub(Hub):
    """The packet 010 hub plus one writer per connection and the check before send."""

    def __init__(
        self,
        dsn: str,
        engine: AsyncEngine,
        *,
        mode: str = CHECKED,
        batch: int = 1,
        observed: ObservedRevision | None = None,
    ) -> None:
        super().__init__(dsn)
        self.engine = engine
        self.mode = mode
        self.batch = batch
        self.observed = observed
        self.connections: list[Connection] = []
        self.writers: dict[int, Writer] = {}
        self._writer_tasks: list[asyncio.Task[None]] = []
        self._event_ids = itertools.count(1)
        self.closures: list[tuple[uuid.UUID, uuid.UUID, float]] = []  # (user, project, time)

    def connect(self, user_id: uuid.UUID, project_ids: list[uuid.UUID]) -> Connection:
        """Open a connection with board subscriptions and start its writer task."""
        conn = Connection(user_id, [Subscription(user_id, p) for p in project_ids])
        writer = Writer(conn, self.engine, mode=self.mode, batch=self.batch, observed=self.observed)
        self.connections.append(conn)
        self.writers[id(conn)] = writer
        name = f"v11-writer-{len(self._writer_tasks)}"
        self._writer_tasks.append(asyncio.create_task(writer.run(), name=name))
        return conn

    def writer(self, conn: Connection) -> Writer:
        return self.writers[id(conn)]

    def fan_out(self, topic: str, event_id: str | None = None) -> list[Frame]:
        """Queue one frame on every open subscription of the topic. Never blocks."""
        event_id = event_id or f"e{next(self._event_ids)}"
        now = time.monotonic()
        frames = []
        for conn in self.connections:
            for sub in conn.subscriptions:
                if sub.closed_at is None and sub.topic == topic:
                    frame = Frame(sub, event_id, now)
                    conn.frames.append(frame)
                    conn.queue.put_nowait(frame)
                    frames.append(frame)
        return frames

    async def drain(self) -> None:
        await asyncio.gather(*(conn.queue.join() for conn in self.connections))

    async def stop(self) -> None:
        """Stop the writers and the packet 010 LISTEN task within a bound, then close."""
        await stop_tasks(self._writer_tasks)
        if self._task is not None:
            await stop_tasks([self._task])
        await super().stop()

    async def _deliver(self, message: dict[str, Any], *, via_gap_read: bool) -> None:
        await super()._deliver(message, via_gap_read=via_gap_read)
        topic = message.get("topic")
        if message["type"] != "access.changed" and topic:
            self.fan_out(topic, message["id"])

    async def _recheck(self, users: set[Any]) -> None:
        """Close each subscription that its user can no longer read (AC-27 rules 17-19)."""
        affected = {uuid.UUID(str(user)) for user in users}
        for conn in self.connections:
            if conn.user_id not in affected:
                continue
            try:
                async with self.engine.connect() as db, db.begin():
                    await db.execute(LOCK_ROW)
                    readable = {
                        id(sub): await can_read_board(db, sub.user_id, sub.project_id)
                        for sub in conn.subscriptions
                        if sub.closed_at is None
                    }
            except Exception:  # noqa: BLE001 - the re-check cannot run: fail closed
                readable = {}
            for sub in conn.subscriptions:
                if sub.closed_at is None and not readable.get(id(sub), False):
                    sub.closed_at = time.monotonic()
                    self.closures.append((sub.user_id, sub.project_id, sub.closed_at))
