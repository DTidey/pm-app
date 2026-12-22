"""Increment 2 Gap tests of AT-100 and AT-102 with a real WebSocket -- packet 080 (test-only).

C / P (AT-102, AC-27 rules 5, 18 and 24): the revocation of the last route to a restricted
project board commits at three points. Every event handed over after the commit is checked
against it, and the server closes the subscription within 5 seconds of the COMMIT (P). The
clock of each timing case starts when the removal transaction commits, not when the HTTP answer
of the removal returns (run record, section 6, round 3).

C (AT-100.2, AC-27 rule 14): the refetches after the reconnect return the same data in both runs,
`detail_revision` included.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import event, select, update
from sqlalchemy.engine import Connection

from access_support import World
from admin_support import PLATFORM, send
from detail_support import new_task, patch_task, read_task
from identity_support import Browser
from live_support import close_of, keep_held_hand_off_open, live_client, only_connection, until
from pm.live import access as access_module
from pm.live import handoff as handoff_module
from pm.live.access import AccessWatcher, Examination
from pm.live.connection import LiveConnection
from pm.live.hub import LiveHub
from pm.modules.tasks.models import task
from pm.policy.write import lock_disclosure_revision
from subscription_support import (
    INTRANET,
    PRIVATE,
    RESEARCH,
    board,
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    task_topic,
    token_of,
)
from task_support import board as read_board
from task_support import create_task

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18): from the commit of the revocation
CHANGES = 50  # AT-100: the second run makes 50 changes to R tasks
EVENT_I = {"type": "column.changed", "sub": "i", "column": "todo", "change": "created"}


class Gate:
    """Holds an armed step until it is opened. `entered` is set when a call waits."""

    def __init__(self) -> None:
        self.armed = False
        self.entered = asyncio.Event()
        self.opened = asyncio.Event()

    async def wait(self) -> None:
        if self.armed:
            self.entered.set()
            await self.opened.wait()

    def open(self) -> None:
        self.armed = False
        self.opened.set()


class CommitClock:
    """The monotonic time at which the transaction that deletes a team membership commits.

    The `commit` event runs just before COMMIT goes to PostgreSQL, so the clock starts no later
    than the commit. A measured closure time is then never shorter than the real one."""

    def __init__(self) -> None:
        self.times: list[float] = []

    def statement(self, conn: Connection, cursor: Any, sql: str, *args: Any) -> None:
        if sql.lstrip().upper().startswith("DELETE FROM TEAM_MEMBERSHIP"):
            conn.info["membership_removal"] = True

    def commit(self, conn: Connection) -> None:
        if conn.info.pop("membership_removal", False):
            self.times.append(time.monotonic())

    def rollback(self, conn: Connection) -> None:
        conn.info.pop("membership_removal", None)

    @property
    def committed(self) -> float:
        assert len(self.times) == 1, self.times
        return self.times[0]


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


@pytest.fixture
def commit_clock(app: FastAPI, url: str) -> Iterator[CommitClock]:
    """Listen on the engine of the API, which runs the removal (after the lifespan started)."""
    clock = CommitClock()
    target = app.state.engine.sync_engine
    hooks: list[tuple[str, Any]] = [
        ("before_cursor_execute", clock.statement),
        ("commit", clock.commit),
        ("rollback", clock.rollback),
    ]
    for name, hook in hooks:
        event.listen(target, name, hook)
    yield clock
    for name, hook in hooks:
        event.remove(target, name, hook)


async def _remove(app: FastAPI, world: World) -> None:
    """The administrator removes the Platform membership: the last route to Research pipeline."""
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
    assert (await send(admin, "DELETE", path)).status == 204


def _hold_writer(monkeypatch: pytest.MonkeyPatch) -> Gate:
    """Hold the writer of a connection before it starts a hand-off. The frames stay queued."""
    gate = Gate()
    real = LiveConnection._hand_off_once

    async def held(self: LiveConnection) -> None:
        await gate.wait()
        await real(self)

    monkeypatch.setattr(LiveConnection, "_hand_off_once", held)
    return gate


async def _still_live(app: FastAPI, world: World, client: Any) -> None:
    """Positive control for an empty read: the same connection still hands over a new event of
    the Intranet board, and a new Research event does not arrive."""
    owner = await world.browser(app, "owner")
    assert (await create_task(owner, PLATFORM, RESEARCH, "After R")).status == 201
    assert (await create_task(owner, PLATFORM, INTRANET, "After I")).status == 201
    assert await frames_for(client, 1.5) == [EVENT_I]


def _event_checks(connection: LiveConnection) -> int:
    return sum(len(item.checks) for item in connection._queue)


async def _queue_screened_events(app: FastAPI, world: World, client: Any, gate: Gate) -> Any:
    """Three R events wait for the held writer. The writer's own over-limit screen then runs its
    access check on each of them under the old authority: each passes and is marked screened."""
    owner = await world.browser(app, "owner")
    connection = await only_connection(app)
    gate.armed = True
    for number in range(3):
        assert (await create_task(owner, PLATFORM, RESEARCH, f"Checked {number}")).status == 201
    await until(lambda: _event_checks(connection) >= 3)
    await asyncio.wait_for(gate.entered.wait(), 10)
    await connection._screen_once()  # the first access check, before the hand-off
    events = [item for item in connection._queue if item.checks]
    assert events and all(item.screened for item in events)
    assert sum(len(item.checks) for item in events) >= 3  # the screen dropped none
    return connection


# AT-102.1, AT-102.8 (point 1): each R event passed its first access check, then the revocation
# commits, then the hand-off runs. No event leaves, and the subscription closes within 5 seconds
# of the commit. The dropped-frame count shows that the events existed, and the Intranet view of
# the same connection still receives a new event
async def test_at102_1_at102_8_revocation_after_first_check(
    app: FastAPI,
    world: World,
    url: str,
    commit_clock: CommitClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gate = _hold_writer(monkeypatch)
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "i", board(INTRANET))
        before = stats.frames_dropped
        await _queue_screened_events(app, world, client, gate)
        await _remove(app, world)
        committed = commit_clock.committed
        gate.open()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert await frames_for(client, 1.0) == []
        await _still_live(app, world, client)
    assert stats.frames_dropped - before >= 1


# AT-102.11: frames queued and screened under the revision before the commit. The closure of the
# subscription is held back, so only the check before send can stop them. None leaves on the
# strength of its earlier revision or its earlier check, though its subscription is still open.
# The dropped-frame count and a later Intranet event of the same connection are the controls
async def test_at102_11_queued_frames_get_no_grace_from_old_revision(
    app: FastAPI,
    world: World,
    url: str,
    commit_clock: CommitClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gate = _hold_writer(monkeypatch)
    deferred: list[Examination] = []
    real_apply = AccessWatcher._apply

    def defer(self: AccessWatcher, result: Examination) -> None:
        if result.closures:
            deferred.append(result)
            return
        real_apply(self, result)

    monkeypatch.setattr(AccessWatcher, "_apply", defer)
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    watcher: AccessWatcher = app.state.live_access
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "i", board(INTRANET))
        before = stats.frames_dropped
        connection = await _queue_screened_events(app, world, client, gate)
        subscription = connection.subscriptions["r"]
        revision_before = subscription.revision
        await _remove(app, world)
        assert commit_clock.times  # the revocation committed
        await until(lambda: bool(deferred))  # the watcher saw it, and its closure waits
        assert connection.subscriptions.get("r") is subscription  # still open, old revision
        assert subscription.revision == revision_before
        gate.open()
        await until(lambda: not any(item.checks for item in connection._queue))
        assert await frames_for(client, 1.0) == []
        assert stats.frames_dropped - before >= 1
        monkeypatch.setattr(AccessWatcher, "_apply", real_apply)
        real_apply(watcher, deferred[0])
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert await frames_for(client, 1.0) == []
        await _still_live(app, world, client)


def _gate_before_locks(monkeypatch: pytest.MonkeyPatch) -> Gate:
    """Hold each hand-off before its `disclosure_revision` lock: the writer waits, frames queue."""
    keep_held_hand_off_open(monkeypatch)
    gate = Gate()
    real = lock_disclosure_revision

    async def gated(connection: Any, *, exclusive: bool) -> None:
        await gate.wait()
        await real(connection, exclusive=exclusive)

    monkeypatch.setattr(handoff_module, "lock_disclosure_revision", gated)
    return gate


# AT-102.9 (point 2): events wait in the queue while the revocation commits. The closure comes
# within 5 seconds of the commit, and no queued event leaves. The dropped-frame count and a later
# Intranet event of the same connection are the controls
async def test_at102_9_queued_events_close_within_5s_of_commit(
    app: FastAPI,
    world: World,
    url: str,
    commit_clock: CommitClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gate = _gate_before_locks(monkeypatch)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    stats = app.state.live_registry.stats
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "i", board(INTRANET))
        before = stats.frames_dropped
        gate.armed = True
        for number in range(3):
            assert (await create_task(owner, PLATFORM, RESEARCH, f"Queued {number}")).status == 201
        connection = await only_connection(app)
        await until(lambda: _event_checks(connection) >= 3)
        await _remove(app, world)
        committed = commit_clock.committed
        gate.open()
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert await frames_for(client, 1.0) == []
        await _still_live(app, world, client)
    assert stats.frames_dropped - before >= 1


# AT-102.4, AT-102.10 (point 3): the fan-out stops. An R event and an Intranet event commit while
# it is stopped, then the revocation commits. The closure comes within 5 seconds of the commit.
# When the fan-out runs again, only the Intranet event arrives: the event of the old authority is
# not handed over
async def test_at102_4_at102_10_event_during_stopped_fan_out(
    app: FastAPI,
    world: World,
    url: str,
    commit_clock: CommitClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stop = Gate()
    real = LiveHub._read

    async def stoppable(self: LiveHub) -> None:
        await stop.wait()
        await real(self)

    monkeypatch.setattr(LiveHub, "_read", stoppable)
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "i", board(INTRANET))
        stop.armed = True
        await asyncio.wait_for(stop.entered.wait(), 5)
        # Both events commit while the fan-out is stopped. The Intranet event is the control: the
        # restarted fan-out hands over the events of the stop, so it must arrive
        assert (await create_task(owner, PLATFORM, RESEARCH, "While stopped")).status == 201
        assert (await create_task(owner, PLATFORM, INTRANET, "Also stopped")).status == 201
        await _remove(app, world)
        committed = commit_clock.committed
        assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        stop.open()
        assert await frames_for(client, 2.0) == [EVENT_I]


# AT-102.7: the access examination stalls after a membership removal. The connection closes
# within 5 seconds of the commit of the removal
async def test_at102_7_stalled_examination_closes_within_5s_of_commit(
    app: FastAPI,
    world: World,
    url: str,
    commit_clock: CommitClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))

        async def stalled(*args: Any) -> None:
            await asyncio.Event().wait()

        monkeypatch.setattr(access_module._Decision, "examine", stalled)
        await _remove(app, world)
        committed = commit_clock.committed
        assert await close_of(client) == (4002, "unavailable")
    assert time.monotonic() - committed < CLOSURE_SECONDS


# AT-100.2 -----------------------------------------------------------------------------------


def _stable(board_body: dict[str, Any]) -> dict[str, Any]:
    """The board without the done-window cutoff, a clock value that differs between runs."""
    return {**board_body, "done_window": {**board_body["done_window"], "cutoff": None}}


async def _hidden_changes(owner: Browser) -> None:
    """50 changes to R tasks: 25 creates and 25 edits."""
    edited = await new_task(owner, PLATFORM, PRIVATE, "Hidden")
    for number in range(CHANGES // 2 - 1):
        assert (await create_task(owner, PLATFORM, PRIVATE, f"Hidden {number}")).status == 201
    for number in range(CHANGES // 2):
        result = await patch_task(owner, edited["id"], {"title": f"Edit {number}"}, number + 1)
        assert result.status == 200


async def _restore(world: World, task_id: str, start: dict[str, Any]) -> None:
    """Put the shown task back in its state before the first run, counters included, so that
    both runs start from the same data. No watcher is connected while this runs."""
    async with world.engine.begin() as connection:
        await connection.execute(
            update(task)
            .where(task.c.id == uuid.UUID(task_id))
            .values({name: start[name] for name in ("title", "detail_revision", "change_revision")})
        )


async def _run(
    url: str, world: World, watcher: Browser, owner: Browser, task_id: str, hidden: bool
) -> tuple[dict[str, Any], dict[str, Any]]:
    """One run: watch, one visible change (and the hidden changes), disconnect, reconnect,
    refetch. Return the full refetched board and task, with every revision."""
    token = watcher.session_token
    assert token is not None
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", task_topic(task_id))
        if hidden:
            await _hidden_changes(owner)
        assert (await patch_task(owner, task_id, {"title": "Visible"}, 1)).status == 200
        await frames_for(client, 1.5)
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", task_topic(task_id))
        await frames_for(client, 1.0)
    shown_board = await read_board(watcher, INTRANET)
    shown_task = await read_task(watcher, task_id)
    assert shown_board.status == shown_task.status == 200
    return _stable(shown_board.json()), shown_task.json()


# AT-100.2: both runs start from the same state of the shown task. The refetches after the
# reconnect return the same board and the same task detail in both runs, `detail_revision` and
# `change_revision` included: the 50 hidden changes move no value that the watcher reads
async def test_at100_2_refetches_match_with_detail_revision(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    watcher = await world.browser(app, "contributor")
    shown = await new_task(owner, PLATFORM, INTRANET, "Shown")
    async with world.engine.connect() as connection:
        row = await connection.execute(select(task).where(task.c.id == uuid.UUID(shown["id"])))
        start = dict(row.mappings().one())
    quiet = await _run(url, world, watcher, owner, shown["id"], hidden=False)
    await _restore(world, shown["id"], start)
    busy = await _run(url, world, watcher, owner, shown["id"], hidden=True)
    assert busy == quiet
    assert quiet[1]["detail_revision"] == start["detail_revision"] + 1
    assert quiet[1]["change_revision"] == start["change_revision"] + 1
