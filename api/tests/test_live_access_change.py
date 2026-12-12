"""The re-check and closure after an access change -- packet 028 AC6, AC7 and AC11.

C (AC-27 rules 17-20): after an access change, the hub closes each subscription that the user can
no longer read, within the P closure deadline of 5 seconds. A remaining route keeps it open.
C (AC-29 rule 2): `view.refetch` goes only to an affected view. AT-88 (membership removal,
downgrade, suspension and the New team-change case), the spec 025 build-plan test and the
operational-task part of AT-86 (DEC-45 condition 4).
"""

from __future__ import annotations

import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from websockets.asyncio.client import ClientConnection

from access_support import World, run
from admin_support import DATA, PLATFORM, send
from detail_support import patch_task
from inbox_support import add_notification, inbox
from live_support import close_of, live_client
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    clean,
    closed,
    denied,
    frames_for,
    next_frame,
    running,
    subscribe,
    subscribed,
    task_topic,
    token_of,
    user_topic,
)
from task_support import create_task, insert_task

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
REFETCH = "view.refetch"


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _leave_platform(app: FastAPI, world: World) -> float:
    """The admin removes the contributor from Platform. Return the time of the commit."""
    admin = await world.browser(app, "admin")
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
    assert (await send(admin, "DELETE", path)).status == 204
    return time.monotonic()


# AC6 (AT-88, membership removal): the last route goes, the board subscription closes within
# 5 seconds, and no later event of the project reaches the connection
async def test_membership_removal_closes(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await subscribed(client, "i", board(INTRANET))
        committed = await _leave_platform(app, world)
        assert await next_frame(client) == closed("r")
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert (await create_task(owner, PLATFORM, RESEARCH, "Later")).status == 201
        assert (await create_task(owner, PLATFORM, INTRANET, "Shown")).status == 201
        frames = await frames_for(client, 1.5)
    assert frames == [{"type": "column.changed", "sub": "i", "column": "todo", "change": "created"}]


# AC6 (AT-88, D-02, AC-27 rule 20): another valid route keeps the subscription open
async def test_remaining_route_keeps(app: FastAPI, world: World, url: str) -> None:
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :u)",
        id=uuid.uuid7(),
        p=RESEARCH,
        u=world.users["contributor"],
    )
    owner = await world.browser(app, "owner")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))
        await _leave_platform(app, world)
        assert await frames_for(client, 2.0) == []
        assert (await create_task(owner, PLATFORM, RESEARCH, "Still")).status == 201
        assert await next_frame(client) == {
            "type": "column.changed",
            "sub": "r",
            "column": "todo",
            "change": "created",
        }


# AC6 (AT-88, downgrade): a Portfolio viewer reads no board and has no inbox
async def test_downgrade_closes(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        path = f"/api/v1/users/{world.users['contributor']}"
        assert (await send(admin, "PATCH", path, {"role": "portfolio_viewer"})).status == 200
        committed = time.monotonic()
        frames = [await next_frame(client), await next_frame(client)]
        assert time.monotonic() - committed < CLOSURE_SECONDS
        assert await frames_for(client, 1.0) == []
    assert sorted(frames, key=lambda item: item["sub"]) == [closed("i"), closed("u")]


# AC6 (AT-88, suspension, AC-27 rule 22): the connection closes, and no event follows
async def test_suspension_closes_connection(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))
        path = f"/api/v1/users/{world.users['contributor']}/suspend"
        assert (await send(admin, "POST", path)).status == 200
        assert await close_of(client) == (4001, "session_ended")


async def _operational_task(world: World) -> uuid.UUID:
    """A Platform task with no project, and an assignment notification of the contributor."""
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    return task_id


async def _change_team(app: FastAPI, world: World, task_id: uuid.UUID, revision: int = 1) -> float:
    admin = await world.browser(app, "admin")
    body = {"team_id": str(DATA)}
    assert (await patch_task(admin, task_id, body, if_match=revision)).status == 200
    return time.monotonic()


async def _until_frames(
    client: ClientConnection, wanted: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], float]:
    """Every frame until all `wanted` frames arrived, and the time of the last one."""
    frames: list[dict[str, Any]] = []
    while not all(item in frames for item in wanted):
        frames.append(await next_frame(client, CLOSURE_SECONDS + 1.0))
    return frames, time.monotonic()


def _without(frames: list[dict[str, Any]], frame_type: str) -> list[dict[str, Any]]:
    return [item for item in frames if item["type"] != frame_type]


# AC7 (spec 025 build plan 028, AT-88 New team-change case): the old-team user's task page closes,
# the inbox gets view.refetch and its refetch omits the entry, an unrelated user gets nothing
async def test_team_change(app: FastAPI, world: World, url: str) -> None:
    task_id = await _operational_task(world)
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    stranger = await token_of(world, app, "stranger")
    admin = await token_of(world, app, "admin")
    async with (
        live_client(url, contributor.session_token) as client,
        live_client(url, stranger) as unrelated,
        live_client(url, admin) as reader,
    ):
        await subscribed(client, "t", task_topic(task_id))
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        await subscribed(unrelated, "su", user_topic(world.users["stranger"]))
        await subscribed(unrelated, "sb", board(INTRANET))
        await subscribed(reader, "at", task_topic(task_id))
        await subscribed(reader, "au", user_topic(world.users["admin"]))
        assert len((await inbox(contributor)).json()["items"]) == 1
        committed = await _change_team(app, world, task_id)
        frames, arrived = await _until_frames(client, [closed("t"), {"type": REFETCH, "sub": "u"}])
        frames += await frames_for(client, 0.5)
        unrelated_frames = await frames_for(unrelated, 0.5)
        reader_frames = await frames_for(reader, 0.5)
    scope_frame = {"type": "task.changed", "sub": "t", "task_id": str(task_id), "change": "scope"}
    # The old scope can still let the scope frame through (AC-27 rule 12), before the closure
    assert closed("t") in frames and {"type": REFETCH, "sub": "u"} in frames
    assert [item for item in frames if item not in (closed("t"), scope_frame)] == [
        {"type": REFETCH, "sub": "u"}
    ]
    assert arrived - committed < CLOSURE_SECONDS
    assert unrelated_frames == []
    assert reader_frames == [{**scope_frame, "sub": "at"}]  # an administrator keeps the page
    assert (await inbox(contributor)).json()["items"] == []
    assert clean(frames)


# AC7 adversarial: a team change of a project task keeps the board and task subscriptions, and
# sends no view.refetch: the project gives the same access before and after
async def test_project_task_team_change_keeps(app: FastAPI, world: World, url: str) -> None:
    task_id = await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
    )
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "b", board(INTRANET))
        await subscribed(client, "t", task_topic(task_id))
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        await _change_team(app, world, task_id)
        frames = await frames_for(client, 2.5)
    assert sorted(item["type"] for item in frames) == ["column.changed", "task.changed"]
    assert all(item["change"] == "scope" for item in frames)


# AC11 (AT-86, task-topic part, AC-27 rule 8): operational-task frames reach only team members and
# administrators. A Contributor outside both teams cannot subscribe and gets nothing
async def test_operational_task_recipients(app: FastAPI, world: World, url: str) -> None:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    owner = await world.browser(app, "owner")
    member = await token_of(world, app, "contributor")
    admin = await token_of(world, app, "admin")
    stranger = await token_of(world, app, "stranger")
    async with (
        live_client(url, member) as client,
        live_client(url, admin) as reader,
        live_client(url, stranger) as outsider,
    ):
        await subscribed(client, "t", task_topic(task_id))
        await subscribed(reader, "t", task_topic(task_id))
        assert await subscribe(outsider, "t", task_topic(task_id)) == denied("t")
        await subscribed(outsider, "u", user_topic(world.users["stranger"]))
        assert (await patch_task(owner, task_id, {"title": "Edited"})).status == 200
        expected = {"type": "task.changed", "sub": "t", "task_id": str(task_id), "change": "detail"}
        assert await next_frame(client) == expected
        assert await next_frame(reader) == expected
        assert await frames_for(outsider, 1.0) == []
        # A former member gets the scope frame of the team change at most, then the closure
        await _change_team(app, world, task_id, revision=2)
        frames, _arrived = await _until_frames(client, [closed("t")])
        frames += await frames_for(client, 0.5)
        assert _without(frames, "task.changed") == [closed("t")]
        assert await frames_for(outsider, 0.5) == []


async def _data_task_with_notification(
    world: World, recipient: str, state: str = "todo"
) -> uuid.UUID:
    """A Data task with no project, and an assignment notification of `recipient`."""
    task_id = await insert_task(
        world.engine, DATA, None, state=state, created_by=world.users["admin"]
    )
    await add_notification(
        world.engine,
        recipient=world.users[recipient],
        task_id=task_id,
        actor=world.users["admin"],
        project=None,
    )
    return task_id


# AC7 adversarial (AC-29 rule 2): the user's own membership is added. The inbox gains a readable
# notification, so it gets view.refetch. Another connected user gets nothing
async def test_membership_added_refetches_inbox(app: FastAPI, world: World, url: str) -> None:
    await _data_task_with_notification(world, "stranger")
    admin = await world.browser(app, "admin")
    stranger = await token_of(world, app, "stranger")
    contributor = await token_of(world, app, "contributor")
    async with live_client(url, stranger) as client, live_client(url, contributor) as other:
        await subscribed(client, "u", user_topic(world.users["stranger"]))
        await subscribed(other, "u", user_topic(world.users["contributor"]))
        body = {"user_id": str(world.users["stranger"])}
        assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/memberships", body)).status == 201
        assert await next_frame(client, CLOSURE_SECONDS) == {"type": REFETCH, "sub": "u"}
        assert await frames_for(client, 1.0) == []
        assert await frames_for(other, 0.2) == []


# AC7 adversarial: a team retirement removes the member's access to the team's operational tasks.
# The member's inbox with a notification of such a task gets view.refetch
async def test_team_retired_refetches_inbox(app: FastAPI, world: World, url: str) -> None:
    await run(
        world.engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=DATA,
        u=world.users["contributor"],
    )
    # A Done task: a team with outstanding work cannot retire
    task_id = await _data_task_with_notification(world, "contributor", state="done")
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "t", task_topic(task_id))
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/retire")).status == 200
        frames, _arrived = await _until_frames(client, [closed("t"), {"type": REFETCH, "sub": "u"}])
        frames += await frames_for(client, 0.5)
    assert sorted(item["type"] for item in frames) == ["subscription.closed", REFETCH]


# AC7 adversarial: a change without an affected inbox (a role change that keeps every task
# readable) sends no view.refetch, and a payload with no known keys only re-checks
async def test_no_refetch_without_difference(app: FastAPI, world: World, url: str) -> None:
    task_id = await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
    )
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        path = f"/api/v1/users/{world.users['contributor']}"
        assert (await send(admin, "PATCH", path, {"role": "service_administrator"})).status == 200
        assert await frames_for(client, 2.5) == []
