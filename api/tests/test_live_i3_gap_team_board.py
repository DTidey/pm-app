"""Increment 3 Gap tests of the live team board -- packet 122 (test-only, part C).

C (AT-62 team board part, RT-01, RT-02, CON-01): the frames and the reads that a watcher B of a
team board gets for an assignee change, a team change and a move during a held drag.
C (AT-84, AC-27 rule 7, AC-18, RT-01, DEC-29): the watcher W has no grant to the restricted
project R (Private budget). The granted watcher G (the owner) reads R. The writer is the
administrator, who reads R too.
C (AT-86.5, AC-27 rule 12): an operational task leaves the old team board.
C (AT-100.5, AC-27 rule 14): the refetches of the team board after a reconnect match in both runs.

Every negative assertion has a positive control in the same test.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import select, update

from access_support import World
from comment_support import comments, enable_comments, new_comment
from detail_support import DATA, PLATFORM, add_member, assign, new_task, patch_task
from identity_support import Browser
from live_support import live_client
from pm.modules.tasks.models import task
from subscription_support import (
    INTRANET,
    PRIVATE,
    clean,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from task_support import create_task, move, task_row
from team_board_support import card_titles, cards, team_board, team_column, totals
from test_live_team_board import RT01_SECONDS, column, left, team, without

SECRET = "Granted comment text"
CHANGES = 50  # AT-100: the second run makes 50 changes to R tasks


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _card(body: dict[str, Any], task_id: str) -> dict[str, Any] | None:
    found = [card for col in body["columns"] for card in col["items"] if card["id"] == task_id]
    return found[0] if found else None


async def _board_of(browser: Browser, team_id: uuid.UUID) -> dict[str, Any]:
    result = await team_board(browser, team_id)
    assert result.status == 200, result.body
    body: dict[str, Any] = result.json()
    return body


# AT-62.24: A changes the assignees of a card. B on the Platform team board gets the column frame
# with identifiers only, and the refetch of B shows the new assignees
async def test_at62_24_assignee_change_reaches_team_board(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    watcher = await world.browser(app, "contributor")
    card = await new_task(owner, PLATFORM, INTRANET, "Assigned live")
    before = _card(await _board_of(watcher, PLATFORM), card["id"])
    assert before is not None and before["assignees"] == []
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        started = time.monotonic()
        assert (await assign(owner, card["id"], world.users["owner"])).status in (200, 201)
        frame = await next_frame(client)
        assert time.monotonic() - started < RT01_SECONDS
    assert frame == column("t", "todo", "detail")
    assert clean([frame])
    after = _card(await _board_of(watcher, PLATFORM), card["id"])
    assert after is not None
    assert [person["id"] for person in after["assignees"]] == [str(world.users["owner"])]


# AT-62.25: A changes the responsible team of a Platform card to Data. B, a member of Data, on the
# Data team board gets the column frame, and the refetch of B shows the card on the Data board
async def test_at62_25_team_change_arrives_on_data_board(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    await add_member(world.engine, DATA, world.users["contributor"])
    watcher = await world.browser(app, "contributor")
    card = await new_task(admin, PLATFORM, INTRANET, "Arrives on Data")
    assert _card(await _board_of(watcher, DATA), card["id"]) is None  # the control: not yet
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "d", team(DATA))
        assert (await patch_task(admin, card["id"], {"team_id": str(DATA)})).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
    assert frames == [column("d", "todo", "scope")]
    arrived = _card(await _board_of(watcher, DATA), card["id"])
    assert arrived is not None and arrived["team"]["id"] == str(DATA)


# AT-62.31, AT-62.32 (LIVE part): B read the card before the drag. A moves it, and B gets the
# frames. The drop of B goes out with the revisions of its read and a team board drop position.
# The server answers with the CON-01 conflict, and the move of A stays
async def test_at62_31_32_drop_after_live_move_conflicts(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    watcher = await world.browser(app, "contributor")
    card = await new_task(owner, PLATFORM, INTRANET, "Dragged by B")
    other = await new_task(owner, PLATFORM, INTRANET, "In progress")
    assert (await move(owner, other, "in_progress")).status == 200
    held = _card(await _board_of(watcher, PLATFORM), card["id"])  # the drag start of B
    assert held is not None
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        assert (await move(owner, card, "blocked")).status == 200
        moved = [await next_frame(client), await next_frame(client)]
        drop = {"board": "team", "before_id": other["id"]}
        result = await move(watcher, held, "in_progress", drop=drop)
    assert moved == [column("t", "todo", "workflow"), column("t", "blocked", "workflow")]
    assert result.status == 409
    assert result.json()["type"] == "revision_conflict"
    row = await task_row(world.engine, card["id"])
    assert (row["workflow_state"], row["workflow_revision"]) == ("blocked", 2)


# AT-62.33 (LIVE part): A moves two other cards of the team board while B holds its drag. The
# workflow revision of the dragged card does not change, so the drop of B saves
async def test_at62_33_drop_after_live_moves_of_other_cards_saves(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    watcher = await world.browser(app, "contributor")
    card = await new_task(owner, PLATFORM, INTRANET, "Dragged by B")
    others = [await new_task(owner, PLATFORM, INTRANET, f"Other {n}") for n in range(2)]
    held = _card(await _board_of(watcher, PLATFORM), card["id"])
    assert held is not None
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        for other in others:
            assert (await move(owner, other, "in_progress")).status == 200
        frames = await frames_for(client, 1.5)
        drop = {"board": "team", "before_id": others[0]["id"]}
        result = await move(watcher, held, "in_progress", drop=drop)
    assert column("t", "in_progress", "workflow") in frames
    assert result.status == 200, result.body
    row = await task_row(world.engine, card["id"])
    assert (row["workflow_state"], row["workflow_revision"]) == ("in_progress", 2)


# AT-84.4: another user moves an R task of team Platform to another column. W gets no event about
# it, including no column event. G gets both column frames, and a readable move reaches W
async def test_at84_4_restricted_move_gives_w_nothing(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    hidden = await new_task(admin, PLATFORM, PRIVATE, "Hidden move")
    shown = await new_task(admin, PLATFORM, INTRANET, "Shown move")
    member = await token_of(world, app, "contributor")
    granted = await token_of(world, app, "owner")
    async with live_client(url, member) as watcher, live_client(url, granted) as other:
        await subscribed(watcher, "w", team(PLATFORM))
        await subscribed(other, "g", team(PLATFORM))
        assert (await move(admin, hidden, "in_progress")).status == 200
        seen = [await next_frame(other), await next_frame(other)]
        hidden_frames = await frames_for(watcher, 1.5)
        assert (await move(admin, shown, "in_progress")).status == 200
        shown_frames = [await next_frame(watcher), await next_frame(watcher)]
    assert seen == [column("g", "todo", "workflow"), column("g", "in_progress", "workflow")]
    assert hidden_frames == []
    assert shown_frames == [column("w", "todo", "workflow"), column("w", "in_progress", "workflow")]


async def _restricted_changes(admin: Browser) -> None:
    """Changes to R tasks of team Platform: two creates, an edit and a move."""
    first = await new_task(admin, PLATFORM, PRIVATE, "Hidden first")
    await new_task(admin, PLATFORM, PRIVATE, "Hidden second")
    assert (await patch_task(admin, first["id"], {"title": "Hidden edited"})).status == 200
    assert (await move(admin, first, "blocked")).status == 200


# AT-84.8: after changes to R tasks of team Platform, W disconnects, reconnects and refetches. The
# column counts of W do not change. The counts of G change, so the changes did reach the board
async def test_at84_8_reconnect_refetch_keeps_w_counts(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    member, granted = await world.browser(app, "contributor"), await world.browser(app, "owner")
    await new_task(admin, PLATFORM, INTRANET, "Shown")
    w_before = totals(await _board_of(member, PLATFORM))
    g_before = totals(await _board_of(granted, PLATFORM))
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "w", team(PLATFORM))
        await _restricted_changes(admin)
        assert await frames_for(client, 1.0) == []
    async with live_client(url, token) as client:  # the reconnect
        await subscribed(client, "w", team(PLATFORM))
        w_after = totals(await _board_of(member, PLATFORM))
    assert w_after == w_before
    g_after = totals(await _board_of(granted, PLATFORM))
    assert (g_after["todo"], g_after["blocked"]) == (g_before["todo"] + 1, g_before["blocked"] + 1)


async def _timed(client: Any, started: float) -> dict[str, Any]:
    frame = await next_frame(client)
    assert time.monotonic() - started < RT01_SECONDS
    return frame


# AT-84.9, AT-84.10, AT-84.11, AT-84.13: another user creates, edits and moves an R task of team
# Platform. G gets an invalidation within the RT-01 bound for each write, and the refetch of G
# after each event shows the change. W gets nothing in the same time
async def test_at84_9_10_11_13_granted_watcher_follows_restricted_task(
    app: FastAPI, world: World, url: str
) -> None:
    admin, granted = await world.browser(app, "admin"), await world.browser(app, "owner")
    member, g_token = await token_of(world, app, "contributor"), await token_of(world, app, "owner")
    async with live_client(url, g_token) as other, live_client(url, member) as watcher:
        await subscribed(other, "g", team(PLATFORM))
        await subscribed(watcher, "w", team(PLATFORM))
        started = time.monotonic()
        created = (await create_task(admin, PLATFORM, PRIVATE, "Hidden live")).json()
        assert await _timed(other, started) == column("g", "todo", "created")  # AT-84.9
        assert "Hidden live" in card_titles(await _board_of(granted, PLATFORM))
        started = time.monotonic()
        assert (await patch_task(admin, created["id"], {"title": "Hidden renamed"})).status == 200
        assert await _timed(other, started) == column("g", "todo", "detail")  # AT-84.10
        assert "Hidden renamed" in card_titles(await _board_of(granted, PLATFORM))
        started = time.monotonic()
        assert (await move(admin, created, "in_progress")).status == 200
        assert await _timed(other, started) == column("g", "todo", "workflow")  # AT-84.11
        assert await next_frame(other) == column("g", "in_progress", "workflow")
        after = await _board_of(granted, PLATFORM)
        hidden_frames = await frames_for(watcher, 0.5)
    assert "Hidden renamed" in card_titles(after, "in_progress")
    assert "Hidden renamed" not in card_titles(after, "todo")
    assert hidden_frames == []


# AT-84.14 (DEC of 2026-12-25: the column invalidation and the refetch are the board outcome, and
# the task page shows the comment): another user comments on an R task. G gets the `comments`
# invalidation, the refetch of the column holds the card, and the discussion of the task page of
# G shows the comment. W gets nothing and cannot read the discussion
async def test_at84_14_comment_invalidation_refetch_and_task_page(
    app: FastAPI, world: World, url: str
) -> None:
    enable_comments(app)
    admin, granted = await world.browser(app, "admin"), await world.browser(app, "owner")
    reader = await world.browser(app, "contributor")
    hidden = await new_task(admin, PLATFORM, PRIVATE, "Hidden discussion")
    member, g_token = await token_of(world, app, "contributor"), await token_of(world, app, "owner")
    async with live_client(url, g_token) as other, live_client(url, member) as watcher:
        await subscribed(other, "g", team(PLATFORM))
        await subscribed(watcher, "w", team(PLATFORM))
        started = time.monotonic()
        await new_comment(admin, hidden["id"], SECRET)
        frame = await _timed(other, started)
        page = await team_column(granted, PLATFORM, "todo")
        hidden_frames = await frames_for(watcher, 1.0)
    assert frame == {"type": "column.changed", "sub": "g", "column": "todo", "change": "comments"}
    assert SECRET not in str(frame)
    assert page.status == 200
    assert hidden["id"] in [card["id"] for card in page.json()["items"]]
    discussion = await comments(granted, hidden["id"])
    assert discussion.status == 200
    assert [item["body"] for item in discussion.json()["items"]] == [SECRET]
    assert hidden_frames == []
    assert (await comments(reader, hidden["id"])).status == 404


# AT-86.5: an operational task of team Platform. An administrator changes the responsible team to
# Data. The Platform Contributor member on the Platform team board gets `task.left_board`. The
# administrator on the Data board gets the arrival, and the refetch of the member omits the task
async def test_at86_5_operational_task_departure(app: FastAPI, world: World, url: str) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    member = await world.browser(app, "contributor")
    card = await new_task(owner, PLATFORM, None, "Operational leaving")
    assert card["id"] in [item["id"] for item in cards(await _board_of(member, PLATFORM))]
    token = await token_of(world, app, "contributor")
    admin_token = await token_of(world, app, "admin")
    async with live_client(url, token) as client, live_client(url, admin_token) as other:
        await subscribed(client, "p", team(PLATFORM))
        await subscribed(other, "d", team(DATA))
        assert (await patch_task(admin, card["id"], {"team_id": str(DATA)})).status == 200
        frames = without(await frames_for(client, 1.5), "view.refetch")
        arrived = without(await frames_for(other, 0.5), "view.refetch")
    assert frames == [left("p", card["id"])]
    assert clean(frames)
    assert arrived == [column("d", "todo", "scope")]
    assert _card(await _board_of(member, PLATFORM), card["id"]) is None


# AT-100.5 ------------------------------------------------------------------------------------


def _stable(body: dict[str, Any]) -> dict[str, Any]:
    """The team board without the done-window cutoff, a clock value that differs between runs."""
    return {**body, "done_window": {**body["done_window"], "cutoff": None}}


async def _hidden_changes(owner: Browser) -> None:
    """50 changes to R tasks of team Platform: 25 creates and 25 edits."""
    edited = await new_task(owner, PLATFORM, PRIVATE, "Hidden")
    for number in range(CHANGES // 2 - 1):
        assert (await create_task(owner, PLATFORM, PRIVATE, f"Hidden {number}")).status == 201
    for number in range(CHANGES // 2):
        result = await patch_task(owner, edited["id"], {"title": f"Edit {number}"}, number + 1)
        assert result.status == 200


async def _run(url: str, watcher: Browser, owner: Browser, task_id: str, hidden: bool) -> Any:
    """One run: watch, the hidden changes (second run only), one visible change, disconnect,
    reconnect and refetch the team board."""
    token = watcher.session_token
    assert token is not None
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        if hidden:
            await _hidden_changes(owner)
        assert (await patch_task(owner, task_id, {"title": "Visible"}, 1)).status == 200
        first = await frames_for(client, 1.5)
    async with live_client(url, token) as client:
        await subscribed(client, "t", team(PLATFORM))
        second = await frames_for(client, 1.0)
    return first, second, _stable(await _board_of(watcher, PLATFORM))


# AT-100.5: both runs start from the same state of the shown task. The refetches of the team board
# after the reconnect return the same data in both runs. The board of the owner differs, so the 50
# hidden changes did reach the team board
async def test_at100_5_team_board_refetches_match(app: FastAPI, world: World, url: str) -> None:
    owner, watcher = await world.browser(app, "owner"), await world.browser(app, "contributor")
    shown = await new_task(owner, PLATFORM, INTRANET, "Shown")
    names = ("title", "detail_revision", "change_revision")
    async with world.engine.connect() as connection:
        row = await connection.execute(select(task).where(task.c.id == uuid.UUID(shown["id"])))
        found = row.mappings().one()
        start = {name: found[name] for name in names}
    owner_before = totals(await _board_of(owner, PLATFORM))
    quiet = await _run(url, watcher, owner, shown["id"], hidden=False)
    async with world.engine.begin() as connection:
        shown_row = update(task).where(task.c.id == uuid.UUID(shown["id"]))
        await connection.execute(shown_row.values(start))
    busy = await _run(url, watcher, owner, shown["id"], hidden=True)
    assert busy == quiet
    assert quiet[0] == [column("t", "todo", "detail")]
    assert quiet[1] == []
    assert "Visible" in card_titles(quiet[2])
    owner_after = totals(await _board_of(owner, PLATFORM))
    assert owner_after["todo"] == owner_before["todo"] + CHANGES // 2
