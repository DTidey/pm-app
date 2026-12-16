"""The live check, review round 4 -- packet 028 (findings 1, 2, 4, 5 and 6).

- Finding 1 (AC-27 rule 14, AC-29 rule 2): the inbox decision reads its access changes in the
  decision snapshot, so a change that commits just before the snapshot is part of it.
- Finding 2 (AC4): an event that the hub gives during a subscribe check is not lost.
- Finding 4 (AC5): a hidden event never changes the order of two readable frames.
- Finding 5 (AC11): when the hub is late by more than the 2-second wait, the scope event of a
  team change still reaches the former member before the closure.
- Finding 6 (AC6, AT-102): a closure that cannot leave within its deadline closes the
  connection (fail closed).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, value
from admin_support import DATA, PLATFORM, send
from detail_support import patch_task
from inbox_support import add_notification
from live_support import close_of, live_client, only_connection, until
from lock_wait_support import backend_pid, wait_until_blocked_by
from pm.auth.tokens import session_token_hash
from pm.live import access as access_module
from pm.live import subscribe as subscribe_module
from pm.live.access import Examination
from pm.live.checks import Check, subscribe_allowed
from pm.live.hub import LiveHub
from pm.policy.snapshot import actors_snapshot
from subscription_support import (
    INTRANET,
    PRIVATE,
    board,
    closed,
    frames_for,
    next_frame,
    running,
    subscribed,
    task_topic,
    token_of,
    user_topic,
)
from task_support import create_task, insert_task

CLOSURE_SECONDS = 5.0


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _notified_task(world: World) -> uuid.UUID:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    return task_id


# Finding 1: the contributor joins Data (change A). Before the snapshot of that examination
# opens, the task moves from Platform to Data (change B). Undone together, nothing changed for the
# inbox, so no view.refetch. A copy of the changes from before the snapshot saw only A
async def test_change_between_copy_and_snapshot(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await _notified_task(world)
    admin = await world.browser(app, "admin")
    armed = {"on": False}
    real = actors_snapshot

    @contextlib.asynccontextmanager
    async def hooked(engine: Any, user_ids: Any) -> AsyncIterator[Any]:
        if armed["on"]:
            armed["on"] = False
            assert (await patch_task(admin, task_id, {"team_id": str(DATA)})).status == 200
        async with real(engine, user_ids) as pair:
            yield pair

    monkeypatch.setattr(access_module, "actors_snapshot", hooked)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        await asyncio.sleep(1.5)  # the registration is examined
        armed["on"] = True
        body = {"user_id": str(world.users["contributor"])}
        assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201
        await until(lambda: not armed["on"])
        assert await frames_for(client, 3.0) == []


# Finding 2: a change commits and the hub gives it while the subscribe check runs, before the
# subscription is in the topic index. The change is then in the subscribe snapshot, or its frame
# arrives
async def test_event_during_subscribe_check(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    hub: LiveHub = app.state.live_hub
    calls: list[int] = []
    committed: list[int] = []

    async def racing(engine: Any, user_id: Any, topic: Any) -> Any:
        allowed = await subscribe_allowed(engine, user_id, topic)
        calls.append(1)
        if len(calls) == 1:
            assert (await create_task(owner, PLATFORM, INTRANET, "In the check")).status == 201
            committed.append(await value(world.engine, "SELECT max(pos) FROM outbox"))
            await until(lambda: (hub.cursor or 0) >= committed[0])  # the hub gave it
        return allowed

    monkeypatch.setattr(subscribe_module, "subscribe_allowed", racing)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        connection = await only_connection(app)
        cutoff = connection.subscriptions["b"].cutoff
        frames = await frames_for(client, 1.5)
    event = {"type": "column.changed", "sub": "b", "column": "todo", "change": "created"}
    assert cutoff >= committed[0] or event in frames


def _probe(sub: str, name: str) -> str:
    return json.dumps({"type": "probe", "sub": sub, "name": name}, separators=(",", ":"))


# Finding 4: a hidden duplicate is queued before another readable frame. The readable frames leave
# in the same order with and without it
async def test_hidden_duplicate_queued_first(app: FastAPI, world: World, url: str) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "c", board(INTRANET))
        connection = await only_connection(app)
        first, other = connection.subscriptions["b"], connection.subscriptions["c"]
        connection.enqueue(_probe("c", "y"), Check(board=INTRANET), other)
        connection.enqueue(_probe("b", "k"), Check(board=INTRANET), first)
        plain = await frames_for(client, 1.0)
        connection.enqueue(_probe("b", "k"), Check(board=PRIVATE), first)
        connection.enqueue(_probe("c", "y"), Check(board=INTRANET), other)
        connection.enqueue(_probe("b", "k"), Check(board=INTRANET), first)
        mixed = await frames_for(client, 1.0)
    assert [item["name"] for item in plain] == ["y", "k"]
    assert mixed == plain


# Finding 5: the hub reads 3 seconds late, more than the 2-second wait. The former member still
# gets exactly one task.changed of the team change, then the closure
async def test_scope_event_when_hub_is_late(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    delay = {"seconds": 0.0}
    real = LiveHub._read

    async def late(self: LiveHub) -> None:
        if delay["seconds"]:
            await asyncio.sleep(delay["seconds"])
        await real(self)

    monkeypatch.setattr(LiveHub, "_read", late)
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", task_topic(task_id))
        delay["seconds"] = 3.0
        assert (await patch_task(admin, task_id, {"team_id": str(DATA)})).status == 200
        first = await next_frame(client, CLOSURE_SECONDS)
        second = await next_frame(client, CLOSURE_SECONDS)
        delay["seconds"] = 0.0
        rest = await frames_for(client, 4.0)
    assert first == {"type": "task.changed", "sub": "t", "task_id": str(task_id), "change": "scope"}
    assert second == closed("t")
    assert rest == []


# Finding 6 (AT-102): the hand-off waits on the session row lock for more than 5 seconds while a
# closure is queued. The connection closes with unavailable within the closure deadline. Packet
# 052: the test applies the closure only after a backend waits for the lock of the holder
async def test_closure_deadline_fails_closed(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        connection = await only_connection(app)
        subscription = connection.subscriptions["b"]
        async with world.engine.begin() as holder:
            await holder.execute(
                text("SELECT id FROM session WHERE token_hash = :h FOR UPDATE"),
                {"h": session_token_hash(token)},
            )
            holder_pid = await backend_pid(holder)
            assert (await create_task(owner, PLATFORM, INTRANET, "Held")).status == 201
            await wait_until_blocked_by(world.engine, holder_pid)  # the hand-off waits on the row
            started = time.monotonic()
            app.state.live_access._apply(Examination(0, closures=[(connection, subscription)]))
            assert await close_of(client) == (4002, "unavailable")
            assert time.monotonic() - started < CLOSURE_SECONDS
