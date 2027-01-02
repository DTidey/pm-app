"""Two changes in one access examination give one frame -- packet 170 round 2 (spec edge cases).

The field rule runs after the project page rule, and it skips a view that another rule already
refetches (`_field_refetches()`). So a project page that both rules select gets one
`view.refetch`. A mark set and cleared in one examination also gives one frame.

The out queue merges an identical pending refetch (`_merge()` in `pm.live.outqueue`), so a
duplicate never reaches the client. The tests therefore also count the calls of
`LiveConnection.refetch()`: the examination must ask for one refetch of the page.

The tests hold the access watcher: while held, `AccessWatcher.tick()` confirms without an
examination, so the fail-closed deadline does not pass. Both changes commit, then the test
releases the watcher. The next tick examines both changes in one snapshot. The tests wait on an
event and on frames, never on a fixed sleep.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import send
from field_support import act, edit_field, new_field, read_field
from identity_support import Browser
from live_support import live_client, registry_of, until
from outbox_support import highest_pos
from owner_support import put_owner
from pm.live.access import AccessWatcher
from pm.live.connection import LiveConnection
from pm.live.topics import Subscription
from subscription_support import INTRANET, frames_for, next_frame, running, subscribed, token_of

SETTLE_SECONDS = 1.5  # after the first frame: a second frame of the same examination comes now


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def page(project: uuid.UUID) -> str:
    return f"project:{project}"


def refetches(frames: list[dict[str, Any]]) -> list[str]:
    """The `sub` of each `view.refetch` frame, in order, with repeats."""
    return [frame["sub"] for frame in frames if frame["type"] == "view.refetch"]


class _HeldWatcher:
    """`AccessWatcher.tick()` confirms without a read or an examination until `release()`.
    `asked` records the `sub` of each `LiveConnection.refetch()` call."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.opened = asyncio.Event()
        self.asked: list[str] = []
        real_tick = AccessWatcher.tick
        real_refetch = LiveConnection.refetch

        def counted_refetch(connection: LiveConnection, subscription: Subscription) -> None:
            self.asked.append(subscription.sub)
            real_refetch(connection, subscription)

        monkeypatch.setattr(LiveConnection, "refetch", counted_refetch)

        async def held_tick(watcher: AccessWatcher, woke: bool) -> bool:
            if not self.opened.is_set():
                return True
            return await real_tick(watcher, woke)

        monkeypatch.setattr(AccessWatcher, "tick", held_tick)

    def release(self) -> None:
        self.opened.set()


async def _project_field(admin: Browser) -> dict[str, Any]:
    created: dict[str, Any] = await new_field(admin, "Budget", "text", record_type="project")
    return created


async def _mark(admin: Browser, definition: dict[str, Any], on: bool) -> dict[str, Any]:
    result = await edit_field(
        admin, definition["id"], {"contributors_only": on}, definition["revision"]
    )
    assert result.status == 200, result.body
    edited: dict[str, Any] = result.json()
    return edited


async def _frames_after_release(client: Any, held: _HeldWatcher) -> list[dict[str, Any]]:
    """Release the watcher. Return the frames up to the first refetch and the frames after it."""
    held.release()
    received = [await next_frame(client)]
    while received[-1]["type"] != "view.refetch":
        received.append(await next_frame(client))
    return received + await frames_for(client, SETTLE_SECONDS)


# Round 2 (spec edge case, AC-29 rule 2): the owner is downgraded to Portfolio viewer, and a
# project field becomes "Contributors only", in one examination. The project page rule (lost
# manager status) and the field rule (a viewer page that showed the field) both select the
# owner's page. It gets one `view.refetch`.
async def test_downgrade_and_mark_in_one_examination_give_one_frame(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    budget = await _project_field(admin)
    async with live_client(url, await token_of(world, app, "owner")) as client:
        await subscribed(client, "p", page(INTRANET))
        held = _HeldWatcher(monkeypatch)
        await _mark(admin, budget, True)
        path = f"/api/v1/users/{world.users['owner']}"
        assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200
        frames = await _frames_after_release(client, held)
    assert refetches(frames) == ["p"]
    assert held.asked == ["p"]


# Round 2 (spec edge case, AT-103, AC-29 rule 2): an owner transfer and the retirement of a
# project field in one examination. The former owner's page loses the manager values and showed
# the field, so both rules select it. It gets one `view.refetch` after the `detail` frame.
# A mark change alone never selects an owner page: both owners are Contributors.
async def test_transfer_and_retirement_in_one_examination_give_one_frame(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    budget = await _project_field(admin)
    async with live_client(url, await token_of(world, app, "owner")) as client:
        await subscribed(client, "p", page(INTRANET))
        held = _HeldWatcher(monkeypatch)
        assert (await act(admin, budget["id"], "retire")).status == 200
        assert (await put_owner(owner, INTRANET, world.users["contributor"])).status == 204
        frames = await _frames_after_release(client, held)
    assert refetches(frames) == ["p"]
    assert held.asked == ["p"]


# Round 2 (spec edge case, AC-29 rule 2): a mark set and cleared in one examination. The viewer
# page gets one `view.refetch`, and the refetch shows the field again.
async def test_mark_set_and_cleared_in_one_examination_give_one_frame(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    budget = await _project_field(admin)
    async with live_client(url, await token_of(world, app, "viewer")) as client:
        await subscribed(client, "v", page(INTRANET))
        held = _HeldWatcher(monkeypatch)
        budget = await _mark(admin, budget, True)
        await _mark(admin, budget, False)
        frames = await _frames_after_release(client, held)
    assert refetches(frames) == ["v"]
    assert held.asked == ["v"]


async def _field(admin: Browser, record_type: str, marked: bool = False) -> dict[str, Any]:
    """An organisation project field, or an Intranet project custom field on risks/issues."""
    project = INTRANET if record_type == "risk_issue" else None
    created: dict[str, Any] = await new_field(
        admin, "Scope", "text", project, record_type=record_type, contributors_only=marked
    )
    return created


async def _apply(admin: Browser, field_id: str, op: str) -> None:
    """One change with the current revision: `retire`, `restore`, `mark` or `unmark`. A change to
    the current state answers 200 and writes nothing."""
    if op in ("retire", "restore"):
        assert (await act(admin, field_id, op)).status == 200
        return
    current = (await read_field(admin, field_id)).json()
    await _mark(admin, current, op == "mark")


async def _examined(app: FastAPI, world: World) -> None:
    """Wait until the watcher decided the field changes of the viewer page up to the last row."""
    (connection,) = [
        c for c in registry_of(app).connections() if c.user_id == world.users["viewer"]
    ]
    subscription = connection.subscriptions["v"]
    position = await highest_pos(world.engine)
    await until(lambda: subscription.fields_examined_up_to >= position, 10.0)


# Round 3 (AC-25 rules 6 and 8, AC-29 rule 2): an unmarked field on the viewer page is retired and
# then marked "Contributors only" while retired, in one examination. The retirement carries the
# mark at the change (unmarked), so the viewer page gets exactly one `view.refetch`.
@pytest.mark.parametrize("record_type", ["project", "risk_issue"])
async def test_retire_then_mark_in_one_examination_give_one_frame(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch, record_type: str
) -> None:
    admin = await world.browser(app, "admin")
    shown = await _field(admin, record_type)
    async with live_client(url, await token_of(world, app, "viewer")) as client:
        await subscribed(client, "v", page(INTRANET))
        held = _HeldWatcher(monkeypatch)
        await _apply(admin, shown["id"], "retire")
        await _apply(admin, shown["id"], "mark")
        frames = await _frames_after_release(client, held)
    assert refetches(frames) == ["v"]
    assert held.asked == ["v"]


OPS = ["retire", "restore", "mark", "unmark"]
PAIRS = [(first, second) for first in OPS for second in OPS]


def _changes_view(marked: bool, pair: tuple[str, str]) -> bool:
    """Whether a step of `pair` changes what the viewer page shows. The page shows the field
    when it is active and not marked. The field starts active."""
    active, changed = True, False
    for op in pair:
        before = active and not marked
        active = {"retire": False, "restore": True}.get(op, active)
        marked = {"mark": True, "unmark": False}.get(op, marked)
        changed = changed or (active and not marked) != before
    return changed


# Round 3 generalising check (AC-25 rules 6 and 8, AC-29 rule 2): every ordered pair of changes on
# one active field in one examination, for a field that started unmarked (shown on the viewer
# page) or marked (never shown). The examination asks for one refetch exactly when a step changed
# what the page shows. A field that stays hidden gives nothing.
@pytest.mark.parametrize("marked", [False, True], ids=["shown", "hidden"])
@pytest.mark.parametrize("pair", PAIRS, ids=["-".join(pair) for pair in PAIRS])
async def test_every_pair_in_one_examination(
    app: FastAPI,
    world: World,
    url: str,
    monkeypatch: pytest.MonkeyPatch,
    marked: bool,
    pair: tuple[str, str],
) -> None:
    admin = await world.browser(app, "admin")
    item = await _field(admin, "project", marked)
    async with live_client(url, await token_of(world, app, "viewer")) as client:
        await subscribed(client, "v", page(INTRANET))
        held = _HeldWatcher(monkeypatch)
        for op in pair:
            await _apply(admin, item["id"], op)
        held.release()
        await _examined(app, world)
        expected = ["v"] if _changes_view(marked, pair) else []
        assert held.asked == expected
        if expected:
            assert await next_frame(client) == {"type": "view.refetch", "sub": "v"}
