"""The notification poll does not change the idle clock -- packet 032 AC9 (AT-66.4).

RT-05 (C), NT-03 (C), SES-01 items 3 and 4: polls are never user activity. The web client sends
each poll as two requests without `X-PM-Interaction`: the unread count (a `background` route) and
the open inbox page (an `interactive` route, DEC-45.11). Neither may move
`last_user_activity_at`. The control: the same inbox read with the marker, which is a user
action, moves it.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from identity_support import USER_MARKER, Browser
from inbox_support import COUNT, INBOX, notify

# The exact requests of one poll of the web client (`web/src/notificationsApi.ts`): the path and
# the query of each.
POLL = [(COUNT, ""), (INBOX, "state=all&limit=50")]


async def _aged(world: World, name: str, seconds: int) -> datetime:
    """Move the activity of the user's sessions back, past the 30-second write rate limit."""
    await run(
        world.engine,
        "UPDATE session SET last_user_activity_at = now() - make_interval(secs => :s) "
        "WHERE user_id = :u",
        s=seconds,
        u=world.users[name],
    )
    return await _last(world, name)


async def _last(world: World, name: str) -> datetime:
    found: datetime = await value(
        world.engine,
        "SELECT last_user_activity_at FROM session WHERE user_id = :u",
        u=world.users[name],
    )
    return found


async def _poll(browser: Browser) -> None:
    for path, query in POLL:
        result = await browser.send("GET", path, query=query)
        assert result.status == 200, (path, result.body)


# AC9 (AT-66.4): one poll, the count and the open inbox page without the marker, leaves the idle
# clock unchanged
async def test_poll_does_not_change_the_idle_clock(app: FastAPI, world: World) -> None:
    await notify(world, "contributor", "Polled")
    contributor = await world.browser(app, "contributor")
    before = await _aged(world, "contributor", 120)
    await _poll(contributor)
    assert await _last(world, "contributor") == before


# AC9 adversarial: many polls in a row still leave the clock unchanged, so a polling tab cannot
# keep an idle session alive
async def test_repeated_polls_do_not_extend(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    before = await _aged(world, "contributor", 600)
    for _ in range(5):
        await _poll(contributor)
    assert await _last(world, "contributor") == before


# AC9 control: the same inbox read with the marker is a user action (opening the inbox), and it
# moves the clock. The count route stays `background` even with the marker (SES-01 item 4)
@pytest.mark.parametrize(("request_index", "moves"), [(1, True), (0, False)], ids=["page", "count"])
async def test_marker_control(app: FastAPI, world: World, request_index: int, moves: bool) -> None:
    path, query = POLL[request_index]
    contributor = await world.browser(app, "contributor")
    before = await _aged(world, "contributor", 120)
    result = await contributor.send("GET", path, query=query, headers=USER_MARKER)
    assert result.status == 200, result.body
    assert (await _last(world, "contributor") > before) is moves
