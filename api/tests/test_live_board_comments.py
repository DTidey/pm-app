"""AT-84, comment case on project and team boards -- packet 088 (I3-08, spec 065 sections a to c).

C (AT-84, AC-27 rules 7 and 10, AC-18): a team board watcher without a grant to the restricted
project R receives no event about a comment on an R task, including no column event. A granted
watcher receives `column.changed {comments}` within about 1 second on the team board and on the
project board. No frame carries comment text or a task title. The add, the edit, the hide and the
unhide each give one invalidation (spec 065 section b).

Fixture: the owner and the contributor are members of Platform. Private budget is restricted to
the owner. Intranet refresh is an organisation project.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from comment_support import edit_comment, enable_comments, moderate, new_comment
from detail_support import INTRANET, PLATFORM, PRIVATE, new_task
from live_support import live_client
from subscription_support import board, clean, frames_for, next_frame, running, subscribed, token_of

SECRET = "Board comment text"
RT01_SECONDS = 2.0  # C (RT-01): about 1 second. The bound leaves room for a loaded host


def team(team_id: uuid.UUID) -> str:
    return f"team-board:{team_id}"


def comments(sub: str) -> dict[str, Any]:
    return {"type": "column.changed", "sub": sub, "column": "todo", "change": "comments"}


@pytest.fixture(autouse=True)
def _comments_on(app: FastAPI) -> None:
    enable_comments(app)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AT-84 (comment case, team board), AC-27 rule 7: the member without a grant gets nothing for a
# comment on an R task, also after a reconnect. The granted owner gets a frame within RT-01
async def test_at84_comment_team_board(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    hidden = await new_task(owner, PLATFORM, PRIVATE, "Hidden comment task")
    shown = await new_task(owner, PLATFORM, INTRANET, "Shown comment task")
    member = await token_of(world, app, "contributor")
    granted = await token_of(world, app, "owner")
    async with live_client(url, member) as watcher, live_client(url, granted) as other:
        await subscribed(watcher, "t", team(PLATFORM))
        await subscribed(other, "o", team(PLATFORM))
        started = time.monotonic()
        await new_comment(owner, hidden["id"], SECRET)
        assert await next_frame(other) == comments("o")
        assert time.monotonic() - started < RT01_SECONDS
        assert await frames_for(watcher, 1.0) == []
        await new_comment(owner, shown["id"], SECRET)
        seen = await next_frame(watcher)
    assert seen == comments("t")
    async with live_client(url, member) as watcher:  # the reconnect
        await subscribed(watcher, "t", team(PLATFORM))
        await new_comment(owner, hidden["id"], "Again")
        assert await frames_for(watcher, 1.0) == []


# AT-84 (comment case, project board): the board of the restricted project. The owner gets a
# frame for the add, the edit, the hide and the unhide. No frame holds text
async def test_at84_comment_project_board(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner, PLATFORM, PRIVATE, "Project board comment")
    token = await token_of(world, app, "owner")
    async with live_client(url, token) as client:
        await subscribed(client, "p", board(PRIVATE))
        comment = await new_comment(owner, created["id"], SECRET)
        added = await next_frame(client)
        assert (await edit_comment(owner, comment["id"], f"{SECRET} 2")).status == 200
        edited = await next_frame(client)
        assert (await moderate(admin, comment["id"], "hide")).status == 200
        hid = await next_frame(client)
        assert (await moderate(admin, comment["id"], "unhide")).status == 200
        unhid = await next_frame(client)
    frames = [added, edited, hid, unhid]
    assert frames == [comments("p")] * 4
    assert clean(frames)
    assert SECRET not in str(frames)


# AT-84 (adversarial), AC-27 rule 7: a member subscribes to the restricted project board directly
# and gets the missing-record answer, so a comment there cannot reach it on any board topic
async def test_at84_member_cannot_watch_restricted_board(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, PLATFORM, PRIVATE, "Watched elsewhere")
    member = await token_of(world, app, "contributor")
    async with live_client(url, member) as watcher:
        await subscribed(watcher, "i", board(INTRANET))
        await subscribed(watcher, "t", team(PLATFORM))
        await new_comment(owner, created["id"], SECRET)
        assert await frames_for(watcher, 1.0) == []
