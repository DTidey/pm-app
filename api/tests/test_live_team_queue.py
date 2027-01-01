"""The queue rules of screened team board frames -- packet 081 (spec 065 section a).

"Frame checks through coalescing": a team board frame queues already screened, with the
`disclosure_revision` value of its screen. It is a fold candidate and never collapses to a topic
check. Before a slow-client closure, the writer screens the stale frames again under the row lock
and decides only then. AC-27 rules 5 and 14, AT-84 and AT-100 (hidden bursts).
"""

from __future__ import annotations

import uuid
from typing import Any, cast

import pytest
from fastapi import FastAPI

from access_support import LIMITS, World, value
from admin_support import DATA, PLATFORM, send
from pm.live.checks import Check
from pm.live.connection import LiveConnection
from pm.live.outqueue import (
    HARD_FRAMES,
    MAX_CHECKS_PER_FRAME,
    RESERVE_FRAMES,
    Binding,
    OutQueue,
    Queued,
)
from pm.live.protocol import MessageGate, frame
from pm.live.screen import screen_queue
from pm.live.stats import LiveStats
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind
from subscription_support import INTRANET, RESEARCH
from task_support import insert_task

TEAM = uuid.uuid7()


def _subscription() -> Subscription:
    return Subscription("d", Topic(TopicKind.TEAM_BOARD, TEAM), 1)


def _screened(subscription: Subscription, n: int, task: uuid.UUID, revision: int) -> Queued:
    text = f'{{"type":"column.changed","sub":"d","n":{n}}}'
    check = Check(team_board=subscription.topic.id, task=task)
    item = Queued(text, len(text), Binding.EVENT, subscription, [check])
    item.screened, item.revision = True, revision
    return item


def _pending(subscription: Subscription, n: int) -> Queued:
    text = f'{{"type":"column.changed","sub":"p","n":{n}}}'
    return Queued(text, len(text), Binding.EVENT, subscription, [Check(task=uuid.uuid7())])


# Round 6 rule: screened team board frames are fold candidates. At the ceiling, the next ones
# fold into one team fold that keeps each change (check and frame). The queue stays bounded and
# the push never closes the connection as a slow client
def test_team_frames_fold_at_ceiling() -> None:
    queue = OutQueue()
    team = _subscription()
    ceiling = HARD_FRAMES - RESERVE_FRAMES
    for n in range(ceiling + 3):
        assert queue.push(_screened(team, n, uuid.uuid7(), 1))
    folds = [item for item in queue if item.entries is not None]
    assert len(queue) == ceiling + 1 and len(folds) == 1
    assert len(folds[0].entries or []) == 3 and '"view.refetch"' in folds[0].frame
    assert not queue.ready_over_limit() and queue.within_ceiling()
    assert not queue.over_limit()  # nothing for a writer screen to decide


# Round 6 rule and the bound: a team fold keeps at most MAX_CHECKS_PER_FRAME changes, never a
# topic check, and marks that it took more
def test_team_fold_is_bounded() -> None:
    queue = OutQueue()
    team = _subscription()
    ceiling = HARD_FRAMES - RESERVE_FRAMES
    for n in range(ceiling + MAX_CHECKS_PER_FRAME + 10):
        assert queue.push(_screened(team, n, uuid.uuid7(), 1))
    (fold,) = [item for item in queue if item.entries is not None]
    assert len(fold.entries or []) == MAX_CHECKS_PER_FRAME and fold.overflow
    assert not fold.collapsed and all(check.task is not None for check in fold.checks)
    assert len(queue) == ceiling + 1


# A project board refetch never joins a team fold, and a team fold never joins a refetch of
# checks: the recompute at hand-off needs the folded changes
def test_team_fold_keeps_apart_from_project_refetch() -> None:
    queue = OutQueue()
    team = _subscription()
    other = Subscription("p", Topic(TopicKind.PROJECT_BOARD, uuid.uuid7()), 1)
    ceiling = HARD_FRAMES - RESERVE_FRAMES
    for n in range(ceiling):
        assert queue.push(_pending(other, n))
    assert queue.push(_screened(team, 0, uuid.uuid7(), 1))
    assert queue.push(_pending(other, ceiling))
    refetches = [item for item in queue if '"view.refetch"' in item.frame]
    assert sorted(item.entries is not None for item in refetches) == [False, True]


async def _revision(world: World) -> int:
    found: int = await value(world.engine, "SELECT value FROM disclosure_revision")
    return found


# Spec 065 section a, the I3-05 tests: a revocation, then one readable frame. The result is the
# same with and without an earlier screened burst of now-hidden events (600, over the queue
# limit). The access watcher does not run here: this is also the run with the watcher paused
# after the revocation commits. The committed screen drops the stale frames, so no slow-client
# closure happens, and the readable frame stays with the committed revision
@pytest.mark.parametrize("burst", [0, 600])
async def test_revocation_then_readable_frame(app: FastAPI, world: World, burst: int) -> None:
    admin = await world.browser(app, "admin")
    contributor = world.users["contributor"]
    body = {"user_id": str(contributor)}
    assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201
    by = world.users["admin"]
    hidden = await insert_task(world.engine, DATA, RESEARCH, title="Hidden", created_by=by)
    shown = await insert_task(world.engine, DATA, INTRANET, title="Shown", created_by=by)
    screened_at = await _revision(world)
    subscription = Subscription("d", Topic(TopicKind.TEAM_BOARD, DATA), screened_at)
    queue = OutQueue()
    for n in range(burst):
        assert queue.push(_screened(subscription, n, hidden, screened_at))
    readable = _screened(subscription, burst, shown, screened_at)
    readable.checks = [Check(team_board=DATA, task=shown)]
    assert queue.push(readable)
    assert len(queue) == burst + 1  # distinct texts: nothing merges, and no fold below the ceiling
    path = f"/api/v1/teams/{PLATFORM}/memberships/{contributor}"
    assert (await send(admin, "DELETE", path)).status == 204  # the revocation commits
    committed = await _revision(world)
    decisions: list[bool] = []
    dropped: list[int] = []
    await screen_queue(
        world.engine,
        contributor,
        queue,
        lambda _item: True,
        dropped.append,
        decide=lambda: decisions.append(queue.ready_over_limit()),
    )
    assert decisions == [False]  # no slow-client closure
    assert [item.frame for item in queue] == [readable.frame]
    assert readable.revision == committed > screened_at
    assert sum(dropped) == burst


# Packet 164 (AT-107, AC-29 rule 2): the I3-05 case above on a real connection, with the
# production callbacks of `LiveConnection._screen_once()`. Without a burst, nothing is denied
# and the readable frame stays. With the burst, the screen denies the hidden frames, so the board
# is superseded: the readable frame is replaced by one standalone `view.refetch {sub}`. No
# slow-client closure happens in either run
@pytest.mark.parametrize("burst", [0, 600])
async def test_revocation_then_readable_frame_supersedes(
    app: FastAPI, world: World, burst: int
) -> None:
    admin = await world.browser(app, "admin")
    contributor = world.users["contributor"]
    body = {"user_id": str(contributor)}
    assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201
    by = world.users["admin"]
    hidden = await insert_task(world.engine, DATA, RESEARCH, title="Hidden", created_by=by)
    shown = await insert_task(world.engine, DATA, INTRANET, title="Shown", created_by=by)
    screened_at = await _revision(world)
    connection = LiveConnection(
        cast(Any, None),
        world.engine,
        LIMITS,
        uuid.uuid7(),
        contributor,
        LiveStats(),
        MessageGate(),
        topics=TopicIndex(),
    )
    subscription = Subscription("d", Topic(TopicKind.TEAM_BOARD, DATA), screened_at)
    connection.open_subscription(subscription)
    connection._queue.pop_front(1)  # `subscribed`
    for n in range(burst):
        item = _screened(subscription, n, hidden, screened_at)
        assert connection.enqueue(item.frame, item.checks[0], subscription, revision=screened_at)
    readable = _screened(subscription, burst, shown, screened_at)
    check = Check(team_board=DATA, task=shown)
    assert connection.enqueue(readable.frame, check, subscription, revision=screened_at)
    path = f"/api/v1/teams/{PLATFORM}/memberships/{contributor}"
    assert (await send(admin, "DELETE", path)).status == 204  # the revocation commits
    await screen_queue(
        world.engine,
        contributor,
        connection._queue,
        connection.wanted,
        connection._count_dropped,
        connection._denied,
        connection._decide_slow_client,
        connection._supersede,
    )
    assert not connection.closing  # no slow-client closure
    items = list(connection._queue)
    if burst:
        assert [(item.frame, item.superseding) for item in items] == [
            (frame("view.refetch", sub="d"), True)
        ]
        assert connection._stats.frames_dropped == burst + 1
    else:
        assert [(item.frame, item.superseding) for item in items] == [(readable.frame, False)]
        assert connection._stats.frames_dropped == 0
