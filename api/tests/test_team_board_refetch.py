"""An archive and an access loss before live delivery -- packet 164 (AT-107, AC10 of packet 158).

The contributor reads Research pipeline only through the Platform team grant and watches the Data
team board. An archive removes the last Research card of that board. The grant removal commits
before the `task.left_board` frame leaves, so the frame fails its check and never arrives. The
board must still get `view.refetch {sub}`, or the client keeps the private card. The owner of
Research pipeline keeps the project: it gets the departure and no refetch.

Two parts of spec 164 each give the refetch:
- rule 2, the watcher: the places of a board hold the projects of its departures after its
  subscribe cutoff. The tests hold the hub, so the hub screen drops the departure and nothing
  queues.
- rule 1, the check before send: a denied team board frame gives one standalone refetch. The
  tests hold the hand-off before its lock until the access loss commits, and turn rule 2 off.

The tests wait on events and positions, never on a fixed sleep.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

import pm.live.hub as hub_module
import pm.live.team_affected as team_affected_module
from access_support import World
from admin_support import DATA, PLATFORM, send
from archive_support import archive, restore
from bulk_support import bulk
from detail_support import INTRANET, RESEARCH
from grant_support import grant_id, put_visibility, remove_grant
from handoff_hold_support import HeldHandOff
from live_support import live_client, registry_of, until
from outbox_support import highest_pos
from pm.live.enums import EventType
from subscription_support import frames_for, running, subscribed, token_of
from task_support import insert_task
from test_live_team_board import left, team

REFETCH = {"type": "view.refetch", "sub": "d"}
WAIT_SECONDS = 10.0


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _join(app: FastAPI, world: World, *names: str) -> None:
    admin = await world.browser(app, "admin")
    for name in names:
        body = {"user_id": str(world.users[name])}
        assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201


async def _card(world: World, project: uuid.UUID) -> uuid.UUID:
    """The one card of `project` on the Data board, in the Done column."""
    by = world.users["admin"]
    return await insert_task(world.engine, DATA, project, state="done", created_by=by)


async def _archive(app: FastAPI, world: World, kind: str, task_id: uuid.UUID) -> None:
    admin = await world.browser(app, "admin")
    if kind == "single":
        assert (await archive(admin, task_id, if_match=1)).status == 200
    else:
        body = {"action": "archive", "task_ids": [str(task_id)]}
        assert (await bulk(admin, body)).status == 200


async def _remove_platform_grant(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    grant = await grant_id(world, RESEARCH, team=PLATFORM)
    assert (await remove_grant(admin, RESEARCH, grant)).status == 204


def _connection(app: FastAPI, user_id: uuid.UUID) -> Any:
    (connection,) = [c for c in registry_of(app).connections() if c.user_id == user_id]
    return connection


async def _examined(app: FastAPI, world: World, name: str) -> None:
    """Wait until the watcher examined the Data board of `name` up to the last outbox row."""
    subscription = _connection(app, world.users[name]).subscriptions["d"]
    position = await highest_pos(world.engine)
    await until(lambda: subscription.examined_up_to >= position, WAIT_SECONDS)


class _HeldHub:
    """The outbox read of the hub waits until `release()`. The watcher still examines after each
    new `disclosure_revision` value of its 1-second read."""

    def __init__(self, app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
        hub = app.state.live_hub
        self.opened = asyncio.Event()
        real_read = hub._read

        async def held_read() -> None:
            await self.opened.wait()
            await real_read()

        monkeypatch.setattr(hub, "_read", held_read)

    def release(self) -> None:
        self.opened.set()


def _rule_2_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """The watcher finds no departed place: only rule 1 can refetch."""

    async def none(_connection: Any, teams: list[uuid.UUID], *_args: Any) -> dict[Any, Any]:
        return {team_id: {} for team_id in teams}

    monkeypatch.setattr(team_affected_module, "_departed_places", none)


# AC1 (AT-107, AC10 of packet 158), rule 2: the hub reads nothing until the archive and the grant
# removal have both committed and the watcher has examined both. The hub screen then drops the
# departure of the contributor, so nothing queues. The watcher counted the departed Research
# place, so the board gets one refetch. The owner keeps Research: the departure and no refetch
@pytest.mark.parametrize("kind", ["single", "bulk"])
async def test_ac10_at107_archive_then_grant_loss_refetches(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    await _join(app, world, "contributor", "owner")
    card = await _card(world, RESEARCH)
    async with (
        live_client(url, await token_of(world, app, "contributor")) as client,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        await subscribed(client, "d", team(DATA))
        await subscribed(keeper, "d", team(DATA))
        hub = _HeldHub(app, monkeypatch)
        await _archive(app, world, kind, card)
        await _examined(app, world, "contributor")
        await _remove_platform_grant(app, world)
        await _examined(app, world, "contributor")
        hub.release()
        frames = await frames_for(client, 3.0)
        kept = await frames_for(keeper, 1.0)
    assert frames == [REFETCH]
    assert kept == [left("d", str(card))]


class _DepartureBatch:
    """One event for each hub batch. The batch of the first `task.left_board` waits before the
    team screen until `release()`, so the hub gives the `access.changed` of the archive first."""

    def __init__(self, app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
        hub = app.state.live_hub
        self.armed = False
        self.arrived, self.opened = asyncio.Event(), asyncio.Event()

        async def hold(events: list[Any]) -> None:
            if self.armed and any(e.event_type == EventType.TASK_LEFT_BOARD for e in events):
                self.armed = False
                self.arrived.set()
                await asyncio.wait_for(self.opened.wait(), WAIT_SECONDS)

        monkeypatch.setattr(hub_module, "BATCH_SIZE", 1)
        monkeypatch.setattr(hub, "_batch_hooks", [hold, *hub._batch_hooks])

    def release(self) -> None:
        self.opened.set()


# AC2 (AT-107), rule 2: a single archive writes `access.changed`, then `task.left_board`. The hub
# gives them in two batches and holds the second. The grant removal commits in that hold, so the
# hub screen of the departure drops it. The departed place does not depend on the hub cursor
async def test_ac10_at107_departure_in_later_hub_batch_refetches(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _join(app, world, "contributor")
    card = await _card(world, RESEARCH)
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "d", team(DATA))
        batch = _DepartureBatch(app, monkeypatch)
        batch.armed = True
        await _archive(app, world, "single", card)
        await asyncio.wait_for(batch.arrived.wait(), WAIT_SECONDS)
        await _remove_platform_grant(app, world)
        await _examined(app, world, "contributor")
        batch.release()
        frames = await frames_for(client, 3.0)
    assert frames == [REFETCH]


# AC3 (AT-107, spec 147 section d, the visibility test): the AC1 race with a change of Intranet
# refresh to restricted. The contributor loses the project and gets the refetch. The owner keeps
# it: the departure and no refetch
async def test_ac10_at107_archive_then_restricted_refetches(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _join(app, world, "contributor", "owner")
    card = await _card(world, INTRANET)
    owner = await world.browser(app, "owner")
    async with (
        live_client(url, await token_of(world, app, "contributor")) as client,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        await subscribed(client, "d", team(DATA))
        await subscribed(keeper, "d", team(DATA))
        hub = _HeldHub(app, monkeypatch)
        await _archive(app, world, "single", card)
        await _examined(app, world, "contributor")
        assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
        await _examined(app, world, "contributor")
        hub.release()
        frames = await frames_for(client, 3.0)
        kept = await frames_for(keeper, 1.0)
    assert frames == [REFETCH]
    assert kept == [left("d", str(card))]


# AC4 (AT-107), rule 1: the departure passes its hub screen and queues. The hand-off waits before
# its lock until the grant removal commits, so the check before send denies the frame. With rule
# 2 turned off, the denied frame alone gives the refetch. The owner's departure leaves
@pytest.mark.parametrize("kind", ["single", "bulk"])
async def test_ac10_at107_denied_at_hand_off_refetches(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    _rule_2_off(monkeypatch)
    await _join(app, world, "contributor", "owner")
    card = await _card(world, RESEARCH)
    gate = HeldHandOff(monkeypatch)
    async with (
        live_client(url, await token_of(world, app, "contributor")) as client,
        live_client(url, await token_of(world, app, "owner")) as keeper,
    ):
        await subscribed(client, "d", team(DATA))
        await subscribed(keeper, "d", team(DATA))
        watched = _connection(app, world.users["contributor"])
        gate.armed = True
        await _archive(app, world, kind, card)
        await until(lambda: any(item.revision is not None for item in watched._queue))
        await _remove_platform_grant(app, world)
        await _examined(app, world, "contributor")
        gate.release()
        frames = await frames_for(client, 3.0)
        kept = await frames_for(keeper, 1.0)
    assert frames == [REFETCH]
    assert kept == [left("d", str(card))]


# AC8 (AT-107, the cutoff): the archive commits and is delivered before the board opens. The
# grant removal after the open finds no Research card and no departure after the cutoff: nothing
async def test_ac10_at107_archive_before_open_no_refetch(
    app: FastAPI, world: World, url: str
) -> None:
    await _join(app, world, "contributor")
    card = await _card(world, RESEARCH)
    await _archive(app, world, "single", card)
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "d", team(DATA))
        await _remove_platform_grant(app, world)
        await _examined(app, world, "contributor")
        frames = await frames_for(client, 2.0)
    assert frames == []


# AC9 (AT-107, "a watcher who keeps them gets nothing"): the stranger watches the Data board but
# never read Research pipeline, so the board never showed its card. The archive and the grant
# removal change nothing that the stranger reads: no frame at all
async def test_ac10_at107_board_without_cards_no_refetch(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _join(app, world, "stranger")
    card = await _card(world, RESEARCH)
    async with live_client(url, await token_of(world, app, "stranger")) as client:
        await subscribed(client, "d", team(DATA))
        hub = _HeldHub(app, monkeypatch)
        await _archive(app, world, "single", card)
        await _examined(app, world, "stranger")
        await _remove_platform_grant(app, world)
        await _examined(app, world, "stranger")
        hub.release()
        frames = await frames_for(client, 3.0)
    assert frames == []


# AC10 (AT-107, AC-29 rule 2): an archive, then a restore, with no access change. The check
# before send drops the departure, because the task is on the board again: only its `off_team`
# part fails. That is no denial, so no refetch leaves. The restore's `column.changed` reloads the
# card
async def test_ac10_at107_archive_then_restore_no_refetch(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _join(app, world, "contributor")
    card = await _card(world, RESEARCH)
    admin = await world.browser(app, "admin")
    gate = HeldHandOff(monkeypatch)
    async with live_client(url, await token_of(world, app, "contributor")) as client:
        await subscribed(client, "d", team(DATA))
        connection = _connection(app, world.users["contributor"])
        gate.armed = True
        await _archive(app, world, "single", card)
        await until(lambda: any(item.revision is not None for item in connection._queue))
        assert (await restore(admin, card, 2)).status == 200
        await _examined(app, world, "contributor")
        gate.release()
        frames = await frames_for(client, 3.0)
    assert [item["type"] for item in frames] == ["column.changed"]
