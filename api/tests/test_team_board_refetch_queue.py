"""A denied team board frame gives one standalone refetch -- packet 164 (AT-107, AC-29 rule 2).

The packet 158 AC10 race: an archive removes the last cards of a project from a team board, and
the user loses the project before live delivery. The departure then fails the check before send.
Rule 1 of spec 164: when a screen denies any team board frame, alone or inside a fold, the
subscription gets one standalone `view.refetch {sub}`. It replaces every queued frame and fold of
that subscription, and it never folds. A check that fails only in its `off_team` part is no
denial: the task is on the board again.

No database: the screens get check results from a fixed rule (`_Rules`), and a fake hand-off runs
the real `BatchScreen` in queue order.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import uuid
from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import asynccontextmanager
from typing import Any, cast

import pytest

import pm.live.connection as connection_module
import pm.live.screen as screen_module
from access_support import LIMITS
from pm.live.checks import Check, Scope, topic_check
from pm.live.connection import LiveConnection
from pm.live.handoff import Outcome, Result
from pm.live.outqueue import HARD_FRAMES, MAX_CHECKS_PER_FRAME, RESERVE_FRAMES, Binding, Queued
from pm.live.protocol import MessageGate, frame
from pm.live.screen import screen_queue
from pm.live.stats import LiveStats
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind

TEAM = uuid.uuid7()
OTHER_TEAM = uuid.uuid7()
LOST = uuid.uuid7()  # a project that the user no longer reads
KEPT = uuid.uuid7()  # a project that the user still reads
REFETCH = "view.refetch"


class _Socket:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def receive(self) -> dict[str, Any]:
        await asyncio.Event().wait()
        return {}

    async def send_text(self, text: str) -> None:
        self.sent.append(json.loads(text))


@dataclasses.dataclass
class _Rules:
    """The access state: the tasks that the user reads now, the projects whose old scope the user
    reads, and the tasks on the team board now. As in `permitted_for()`, the task part passes when
    the task is readable now or in its old scope."""

    readable: set[uuid.UUID] = dataclasses.field(default_factory=set)
    scopes: set[uuid.UUID | None] = dataclasses.field(default_factory=lambda: {KEPT})
    on_board: set[uuid.UUID] = dataclasses.field(default_factory=set)
    boards: set[uuid.UUID] = dataclasses.field(default_factory=lambda: {TEAM, OTHER_TEAM})
    on_query: Callable[[], None] | None = None  # runs once, during the first query

    def passes(self, check: Check) -> bool:
        if check.team_board is not None and check.team_board not in self.boards:
            return False
        old = check.old_scope
        in_old_scope = old is not None and old.project_id in self.scopes
        if check.task is not None and check.task not in self.readable and not in_old_scope:
            return False
        return not (check.off_team is not None and check.task in self.on_board)

    async def permitted_for(
        self, _connection: Any, _user: uuid.UUID, checks: Sequence[Check]
    ) -> list[bool]:
        if self.on_query is not None:
            hook, self.on_query = self.on_query, None
            hook()
            await asyncio.sleep(0)
        return [self.passes(check) for check in checks]


@pytest.fixture
def rules(monkeypatch: pytest.MonkeyPatch) -> _Rules:
    found = _Rules()
    monkeypatch.setattr(screen_module, "permitted_for", found.permitted_for)

    async def fake_hand_off(*args: Any, screen: Any, **_kwargs: Any) -> Result:
        """The send phase of `hand_off()` without a database: the screen decides each frame."""
        frames, send = args[3], args[4]
        count = len(frames)
        allowed = await screen.permitted(None, count) if screen.checks_needed(count) else None
        sent = 0
        for index, text in enumerate(frames):
            if (allowed is None or allowed[index]) and screen.wanted(index):
                await send(screen.text(index, text))
                screen.sent(index)
                sent += 1
            else:
                screen.dropped(index)
        return Result(Outcome.SENT, sent)

    monkeypatch.setattr(connection_module, "hand_off", fake_hand_off)
    return found


def _connection() -> tuple[LiveConnection, _Socket]:
    socket = _Socket()
    connection = LiveConnection(
        cast(Any, socket),
        cast(Any, None),
        LIMITS,
        uuid.uuid7(),
        uuid.uuid7(),
        LiveStats(),
        MessageGate(),
        topics=TopicIndex(),
    )
    return connection, socket


def _open(connection: LiveConnection, sub: str, team_id: uuid.UUID = TEAM) -> Subscription:
    subscription = Subscription(sub, Topic(TopicKind.TEAM_BOARD, team_id), revision=1)
    connection.open_subscription(subscription)
    return subscription


async def _drain(connection: LiveConnection) -> None:
    """Hand off until the queue is empty. The first hand-off also sends `subscribed`."""
    for _ in range(10):
        if not connection._queue:
            return
        await connection._hand_off_once()
    raise AssertionError("the queue did not drain")


def _departure(sub: str, task: uuid.UUID, project: uuid.UUID, team_id: uuid.UUID = TEAM) -> Any:
    text = frame("task.left_board", sub=sub, task_id=str(task))
    old = Scope(project, team_id)
    return text, Check(team_board=team_id, task=task, old_scope=old, off_team=team_id)


def _change(sub: str, task: uuid.UUID, column: str, team_id: uuid.UUID = TEAM) -> Any:
    text = frame("column.changed", sub=sub, column=column, change="detail")
    return text, Check(team_board=team_id, task=task)


def _screened(subscription: Subscription, text: str, check: Check) -> Queued:
    """A team board frame as the hub queues it: screened, with a screen revision."""
    item = Queued(text, len(text.encode()), Binding.EVENT, subscription, [check])
    item.screened, item.revision = True, 1
    return item


def _queue(connection: LiveConnection, subscription: Subscription, part: Any) -> None:
    text, check = part
    assert connection.enqueue(text, check, subscription=subscription, revision=1)


def _fold(connection: LiveConnection, subscription: Subscription, *parts: Any) -> Queued:
    """A team fold of `parts`, as the queue builds it at the fold ceiling."""
    for text, check in parts:
        assert connection._queue._fold(_screened(subscription, text, check))
    (fold,) = [item for item in connection._queue if item.entries is not None]
    return fold


def _types(sent: list[dict[str, Any]], sub: str) -> list[str]:
    return [item["type"] for item in sent if item.get("sub") == sub]


# AC4, AC11 (AT-107, AC10 of packet 158): a departure that passed its hub screen is denied at the
# check before send. Every frame of the board in the batch drops, also the readable change before
# it and after it, and the board gets one standalone refetch. Another board of the connection
# keeps its frame
async def test_ac10_at107_denied_at_hand_off_drops_every_frame_of_the_board(
    rules: _Rules,
) -> None:
    connection, socket = _connection()
    board, other = _open(connection, "d"), _open(connection, "e", OTHER_TEAM)
    shown, gone, elsewhere = uuid.uuid7(), uuid.uuid7(), uuid.uuid7()
    rules.readable = {shown, elsewhere}
    _queue(connection, board, _change("d", shown, "todo"))
    _queue(connection, board, _departure("d", gone, LOST))
    _queue(connection, other, _change("e", elsewhere, "done", OTHER_TEAM))
    _queue(connection, board, _change("d", shown, "done"))
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed", REFETCH]
    assert _types(socket.sent, "e") == ["subscribed", "column.changed"]
    assert connection._stats.frames_dropped == 3


# AC5 (AT-107): a team fold holds the denied departure and a readable change in another column.
# The fold does not leave as that one change: only the refetch leaves
async def test_ac10_at107_fold_with_one_survivor_refetches_only(rules: _Rules) -> None:
    connection, socket = _connection()
    board = _open(connection, "d")
    shown, gone = uuid.uuid7(), uuid.uuid7()
    rules.readable = {shown}
    fold = _fold(connection, board, _departure("d", gone, LOST), _change("d", shown, "doing"))
    assert fold.entries is not None and len(fold.entries) == 2
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed", REFETCH]


# AC6 (AT-107): a team fold took more changes than it keeps, and every kept change is denied.
# Before packet 164 the fold dropped, and its other changes were lost with it
async def test_ac10_at107_overflow_fold_all_denied_refetches(rules: _Rules) -> None:
    connection, socket = _connection()
    board = _open(connection, "d")
    parts = [_change("d", uuid.uuid7(), "todo") for _ in range(MAX_CHECKS_PER_FRAME + 1)]
    fold = _fold(connection, board, *parts)
    assert fold.overflow
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed", REFETCH]


# AC6 adversarial: the kept changes of an overflowing fold fail only in `off_team`. The user reads
# each task through its old scope in KEPT, so none is denied. The unkept changes can still be
# readable, so the fold gives the refetch all the same
async def test_ac10_at107_overflow_fold_off_team_only_refetches(rules: _Rules) -> None:
    connection, socket = _connection()
    board = _open(connection, "d")
    tasks = [uuid.uuid7() for _ in range(MAX_CHECKS_PER_FRAME + 1)]
    rules.on_board = set(tasks)  # not readable now: only the old scope in KEPT covers them
    fold = _fold(connection, board, *[_departure("d", task, KEPT) for task in tasks])
    assert fold.overflow
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed", REFETCH]


class _Engine:
    """The connection of the locked screen path: the row lock and the committed revision."""

    class _Connection:
        async def execution_options(self, **_options: Any) -> None:
            return None

        @asynccontextmanager
        async def begin(self) -> AsyncIterator[None]:
            yield None

        async def scalar(self, _statement: Any) -> int:
            return 2  # newer than the screen revision of every queued team frame

    @asynccontextmanager
    async def connect(self) -> AsyncIterator[_Engine._Connection]:
        yield _Engine._Connection()


async def _no_lock(_connection: Any, *, exclusive: bool) -> None:
    return None


async def _screen(connection: LiveConnection) -> None:
    await screen_queue(
        cast(Any, _Engine()),
        connection.user_id,
        connection._queue,
        connection.wanted,
        connection._count_dropped,
        connection._denied,
        connection._decide_slow_client,
        connection._supersede,
    )


# AC7 (AT-107): the over-limit screen finds a denied change in a team fold. During its query a
# readable change merges into the fold. Before packet 164 the changed fold kept no result, or
# dropped with the readable change. Now the board is superseded: the standalone refetch reads the
# whole board, so the readable change is not lost
async def test_ac10_at107_merge_during_screen_keeps_change(
    rules: _Rules, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(screen_module, "lock_disclosure_revision", _no_lock)
    connection, socket = _connection()
    board = _open(connection, "d")
    connection._queue.pop_front(1)  # `subscribed`
    hidden, shown = uuid.uuid7(), uuid.uuid7()
    rules.readable = {shown}
    _fold(connection, board, _change("d", hidden, "todo"))
    merged = _screened(board, *_change("d", shown, "done"))

    def merge() -> None:
        assert connection._queue._fold(merged)

    rules.on_query = merge
    await _screen(connection)
    (item,) = list(connection._queue)
    assert item.superseding and item.checks == [topic_check(board.topic)]
    await _drain(connection)
    assert _types(socket.sent, "d") == [REFETCH]


# AC11 (AT-107): after the rule, the queue holds one standalone refetch of the board. A second
# denial replaces it with one new refetch at the end. A later team frame at the fold ceiling goes
# into the refetch: no team fold forms after it
async def test_ac10_at107_one_refetch_never_folded(rules: _Rules) -> None:
    connection, _socket = _connection()
    board = _open(connection, "d")
    connection._queue.pop_front(1)
    connection._supersede([board])
    connection._supersede([board])
    later = _screened(board, *_change("d", uuid.uuid7(), "todo"))
    assert connection._queue._fold(later)
    (item,) = list(connection._queue)
    assert item.superseding and item.entries is None
    assert json.loads(item.frame) == {"type": REFETCH, "sub": "d"}


# AC11 adversarial: a denied frame of another board, and of a closing board, leaves this board
# and its frames alone. A closing board gets no refetch: `subscription.closed` purges it
async def test_ac10_at107_other_subscription_untouched(rules: _Rules) -> None:
    connection, socket = _connection()
    board, other = _open(connection, "d"), _open(connection, "e", OTHER_TEAM)
    shown = uuid.uuid7()
    rules.readable = {shown}
    _queue(connection, board, _change("d", shown, "todo"))
    _queue(connection, other, _departure("e", uuid.uuid7(), LOST, OTHER_TEAM))
    closing = _open(connection, "c")
    _queue(connection, closing, _departure("c", uuid.uuid7(), LOST))
    connection.close_subscription(closing)
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed", "column.changed"]
    assert _types(socket.sent, "e") == ["subscribed", REFETCH]
    assert _types(socket.sent, "c") == ["subscribed", "subscription.closed"]


# AC10 adversarial (unit level): a departure fails only in `off_team`, because the task is on
# the board again after a restore. The user reads it only through its old scope in KEPT. That is
# no denial: the departure drops and no refetch leaves. The same departure from LOST is denied
@pytest.mark.parametrize(("project", "expected"), [(KEPT, []), (LOST, [REFETCH])])
async def test_ac10_at107_off_team_only_no_refetch(
    rules: _Rules, project: uuid.UUID, expected: list[str]
) -> None:
    connection, socket = _connection()
    board = _open(connection, "d")
    task = uuid.uuid7()
    rules.on_board = {task}
    _queue(connection, board, _departure("d", task, project))
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed", *expected]


# Adversarial: the user lost the whole board, so the topic check of the board fails. That is no
# denial: the frame drops and no refetch is queued. The watcher closes the board (AC-27 rule 18)
async def test_ac10_at107_board_loss_gives_no_refetch_loop(rules: _Rules) -> None:
    connection, socket = _connection()
    board = _open(connection, "d")
    await _drain(connection)
    rules.boards = set()
    _queue(connection, board, _change("d", uuid.uuid7(), "todo"))
    dropped = connection._stats.frames_dropped
    await connection._hand_off_once()
    assert list(connection._queue) == []  # no standalone refetch was queued
    assert connection._stats.frames_dropped == dropped + 1
    assert _types(socket.sent, "d") == ["subscribed"]


# AC-27 rule 14 adversarial: a team frame that queued without a hub screen (its subscription
# opened during the screen rounds) can carry a hidden event. Its denial drops it and gives no
# refetch, so a hidden burst changes nothing that the user sees
async def test_ac10_at107_unscreened_frame_gives_no_refetch(rules: _Rules) -> None:
    connection, socket = _connection()
    board = _open(connection, "d")
    text, check = _departure("d", uuid.uuid7(), LOST)
    assert connection.enqueue(text, check, subscription=board)
    await _drain(connection)
    assert _types(socket.sent, "d") == ["subscribed"]


# AC11 (AT-107), the real path: the queue is at the fold ceiling with team frames of another
# board, and board "d" has a pending standalone refetch. A team frame of "d" goes through
# `enqueue()` and the fold step into the refetch, and the watcher refetch of "d" merges into it.
# Exactly one refetch item of "d" stays, and no team fold of "d" forms
async def test_ac10_at107_one_refetch_at_ceiling_through_enqueue(rules: _Rules) -> None:
    connection, _socket = _connection()
    board, other = _open(connection, "d"), _open(connection, "e", OTHER_TEAM)
    connection._queue.pop_front(2)  # the two `subscribed` frames
    for n in range(HARD_FRAMES - RESERVE_FRAMES):
        _queue(connection, other, _change("e", uuid.uuid7(), f"c{n}", OTHER_TEAM))
    connection._supersede([board])
    _queue(connection, board, _change("d", uuid.uuid7(), "todo"))
    connection.refetch(board)
    mine = [item for item in connection._queue if item.subscription is board]
    assert [(json.loads(item.frame), item.superseding, item.entries) for item in mine] == [
        ({"type": REFETCH, "sub": "d"}, True, None)
    ]
    assert not connection.closing
