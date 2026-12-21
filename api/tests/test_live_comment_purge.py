"""The downgrade purge of hidden comment bodies -- packet 077 AC10.

Spec 065 section f, "Purges after a field or role change": I3-06 extends the access examination
for comments. An administrator who loses the role can no longer read hidden comment bodies. Only
the open task subscriptions of that user whose task has a hidden comment get `view.refetch`
(C, AC-29 rule 2). The cases of spec 065: a downgraded administrator's open task page with a
hidden comment, and a task page with no hidden comment during a downgrade (no control frame).
"""

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from admin_support import send
from comment_support import comments, enable_comments, moderate, new_comment
from detail_support import PLATFORM, RESEARCH, new_task
from live_support import live_client
from subscription_support import (
    closed,
    frames_for,
    next_frame,
    running,
    subscribe,
    subscribed,
    task_topic,
    token_of,
)

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18): the examination runs within this bound
REFETCH = "view.refetch"


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    enable_comments(app)
    async with running(app) as found:
        yield found


async def _role(app: FastAPI, world: World, name: str, role: str) -> None:
    admin = await world.browser(app, "admin")
    path = f"/api/v1/users/{world.users[name]}"
    result = await send(admin, "PATCH", path, {"role": role})
    assert result.status == 200, result.body


async def _tasks(app: FastAPI, world: World) -> tuple[Any, Any]:
    """Two Intranet tasks. The first has a hidden comment, the second a visible one."""
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    hidden = await new_task(owner, title="With hidden")
    shown = await new_task(owner, title="Without hidden")
    comment = await new_comment(owner, hidden["id"], "Moderated words")
    assert (await moderate(admin, comment["id"], "hide")).status == 200
    await new_comment(owner, shown["id"], "Plain words")
    return hidden, shown


# AC10 (AC-29 rule 2): the downgraded administrator keeps both task pages (a Contributor still
# reads the tasks). Only the page whose task has a hidden comment gets `view.refetch`
async def test_at87_downgrade_refetches_hidden_only(app: FastAPI, world: World, url: str) -> None:
    hidden, shown = await _tasks(app, world)
    await _role(app, world, "contributor", "service_administrator")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "h", task_topic(hidden["id"]))
        await subscribed(client, "s", task_topic(shown["id"]))
        await _role(app, world, "contributor", "contributor")
        committed = time.monotonic()
        first = await next_frame(client)
        arrived = time.monotonic()
        rest = await frames_for(client, 1.5)
    assert first == {"type": REFETCH, "sub": "h"}
    assert arrived - committed < CLOSURE_SECONDS
    assert rest == []


# AC10 adversarial: an administrator who stays an administrator, and another user's downgrade,
# send no control frame to a page with a hidden comment
async def test_no_refetch_without_own_downgrade(app: FastAPI, world: World, url: str) -> None:
    hidden, _shown = await _tasks(app, world)
    await _role(app, world, "stranger", "service_administrator")
    admin = await token_of(world, app, "admin")
    contributor = await token_of(world, app, "contributor")
    async with live_client(url, admin) as watching, live_client(url, contributor) as reader:
        await subscribed(watching, "a", task_topic(hidden["id"]))
        await subscribed(reader, "c", task_topic(hidden["id"]))
        await _role(app, world, "stranger", "contributor")
        assert await frames_for(watching, 2.0) == []
        assert await frames_for(reader, 0.5) == []


# Round 4 (AC5, AT-87, AC-27 rule 10): an ordinary reader subscribes to the task through the real
# hub. An administrator hides a comment through the API. The reader gets one `task.changed
# {comments}` frame that names only the task, with no comment text and no comment ID. The
# refetch gives the placeholder without the body
async def test_at87_hide_frame_and_placeholder(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner, title="Watched")
    comment = await new_comment(owner, created["id"], "Moderated words")
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "t", task_topic(created["id"]))
        assert (await moderate(admin, comment["id"], "hide")).status == 200
        received = await next_frame(client)
        rest = await frames_for(client, 1.0)
    assert received == {
        "type": "task.changed",
        "sub": "t",
        "task_id": created["id"],
        "change": "comments",
    }
    assert rest == []
    assert "Moderated words" not in str(received) and comment["id"] not in str(received)
    page = (await comments(contributor, created["id"])).json()
    (item,) = page["items"]
    assert (item["hidden"], item["body"], item["moderation"]) == (True, None, None)


async def _membership(world: World, present: bool) -> None:
    """The contributor's membership of Platform, the granted team of Research. Plain SQL: no
    `access.changed` and no new disclosure revision, so the access watcher never examines."""
    if present:
        sql = "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)"
    else:
        sql = "DELETE FROM team_membership WHERE team_id = :t AND user_id = :u"
    await run(world.engine, sql, t=PLATFORM, u=world.users["contributor"])


# Round 5 (AC-29, AT-87): the exact order. The reader subscribes to a Research task. The reader
# loses access, an administrator hides a comment, and the check before send drops the frame. The
# reader gets `subscription.closed` for the task, with no comment text in any frame. The access
# comes back before any examination. A new subscription and the refetch give the placeholder
async def test_at87_dropped_hide_frame_closes_the_subscription(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner, project=RESEARCH, title="Watched")
    comment = await new_comment(owner, created["id"], "Moderated words")
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "t", task_topic(created["id"]))
        await _membership(world, present=False)
        assert (await moderate(admin, comment["id"], "hide")).status == 200
        received = await next_frame(client)
        await _membership(world, present=True)
        rest = await frames_for(client, 1.0)
        assert received == closed("t")
        assert rest == []
        assert "Moderated words" not in str([received, *rest])
        assert await subscribe(client, "t2", task_topic(created["id"])) == {
            "type": "subscribed",
            "sub": "t2",
        }
    page = (await comments(contributor, created["id"])).json()
    (item,) = page["items"]
    assert (item["hidden"], item["body"]) == (True, None)
