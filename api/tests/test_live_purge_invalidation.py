"""The connected-client test of the purge invalidation -- packet 028 AC10 (DEC-47.15).

DEC-45 build-plan condition 2, as DEC-47.15 revised it: the 90-day notification purge publishes
access-filtered invalidations in its transaction, and packets 028 and 032 test them on a
connected client. This is the server part: a connected recipient subscribed to its `user` topic
receives `notifications.changed`, and the inbox refetch omits the purged row. Packet 032 does the
web part.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World
from detail_support import PRIVATE
from inbox_support import inbox, notify
from live_support import live_client
from pm.modules.notifications.purge import purge_notifications
from subscription_support import frames_for, next_frame, running, subscribed, token_of, user_topic

OLD, YOUNG = "91 days", "89 days"


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _titles(page: dict[str, object]) -> list[str]:
    items = page["items"]
    assert isinstance(items, list)
    return [item["task"]["title"] for item in items]


# AC10: the purge commits, the connected recipient gets notifications.changed on its own topic,
# and the refetch omits the purged row. A user without a purged row, and a user whose purged row
# belongs to a task that the user cannot read, get no frame (AC-27 rules 13 and 14, NT-02)
async def test_purge_reaches_connected_inbox(app: FastAPI, world: World, url: str) -> None:
    await notify(world, "contributor", "Old", age=OLD)
    await notify(world, "contributor", "Young", age=YOUNG)
    await notify(world, "stranger", "Hidden old", project=PRIVATE, age=OLD)
    contributor = await world.browser(app, "contributor")
    assert contributor.session_token is not None
    assert _titles((await inbox(contributor)).json()) == ["Young", "Old"]
    owner = await token_of(world, app, "owner")
    stranger = await token_of(world, app, "stranger")
    runtime: AsyncEngine = app.state.engine  # the runtime role, as the hourly timer runs it
    async with (
        live_client(url, contributor.session_token) as client,
        live_client(url, owner) as other,
        live_client(url, stranger) as hidden,
    ):
        await subscribed(client, "inbox", user_topic(world.users["contributor"]))
        await subscribed(other, "inbox", user_topic(world.users["owner"]))
        await subscribed(hidden, "inbox", user_topic(world.users["stranger"]))
        async with runtime.begin() as connection:
            assert await purge_notifications(connection) == (2, 1)
        assert await next_frame(client) == {"type": "notifications.changed", "sub": "inbox"}
        assert await frames_for(other, 1.0) == []
        assert await frames_for(hidden, 0.2) == []
    assert _titles((await inbox(contributor)).json()) == ["Young"]
