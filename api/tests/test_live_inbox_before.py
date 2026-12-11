"""The inbox state before an access change -- packet 028 round 2 (finding 2).

C (AC-29 rule 2): `view.refetch` goes to an inbox when a notification of the user changes
readability between the state before and the state after the change. Both states must use the
same policy inputs: a retired team's grant counts in the state before the retirement, and two
changes in one examination are undone together.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

from access_support import World, run
from admin_support import DATA, PLATFORM, send
from detail_support import patch_task
from inbox_support import add_notification, inbox
from live_support import live_client
from pm.live.access import AccessWatcher
from pm.operator.access_fixture import project_id
from subscription_support import frames_for, next_frame, running, subscribed, user_topic
from task_support import insert_task

BOARD_PACK = project_id("Board pack")  # restricted, team grant to Data only
CLOSURE_SECONDS = 5.0
REFETCH = {"type": "view.refetch", "sub": "u"}


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# Finding 2 (AC7): the notification is visible only through the Data team's project grant.
# Data retires, so the inbox gets view.refetch and the refetch omits the row
async def test_retirement_through_project_grant(app: FastAPI, world: World, url: str) -> None:
    await run(
        world.engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=DATA,
        u=world.users["contributor"],
    )
    task_id = await insert_task(world.engine, PLATFORM, BOARD_PACK, created_by=world.users["admin"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["admin"],
        project=BOARD_PACK,
    )
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    assert len((await inbox(contributor)).json()["items"]) == 1
    admin = await world.browser(app, "admin")
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/retire")).status == 200
        assert await next_frame(client, CLOSURE_SECONDS) == REFETCH
        assert await frames_for(client, 1.0) == []
    assert (await inbox(contributor)).json()["items"] == []


# Finding 2 (AC7): a task moves from Platform to Data, then the contributor leaves Platform. One
# examination sees both changes. Undone together, the state before shows the row: view.refetch
async def test_two_changes_in_one_examination(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["owner"])
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
        project=None,
    )
    hold = asyncio.Event()
    entered = asyncio.Event()
    armed = {"on": False}
    real = AccessWatcher._read_revision

    async def held(self: AccessWatcher) -> tuple[int, int]:
        if armed["on"]:
            entered.set()
            await hold.wait()
        return await real(self)

    monkeypatch.setattr(AccessWatcher, "_read_revision", held)
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    admin = await world.browser(app, "admin")
    async with live_client(url, contributor.session_token) as client:
        await subscribed(client, "u", user_topic(world.users["contributor"]))
        armed["on"] = True
        await asyncio.wait_for(entered.wait(), 5)
        assert (await patch_task(admin, task_id, {"team_id": str(DATA)})).status == 200
        path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
        assert (await send(admin, "DELETE", path)).status == 204
        await asyncio.sleep(1.5)  # the hub reads both access.changed events
        armed["on"] = False
        hold.set()
        assert await next_frame(client, CLOSURE_SECONDS) == REFETCH
        assert await frames_for(client, 1.0) == []
    assert (await inbox(contributor)).json()["items"] == []
