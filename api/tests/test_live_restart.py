"""AT-132, the RT-07 part -- packet 029 AC3 (spec 025, "Build plan", 029).

Evidence of spec 025: "a test that restarts the hub with open connections. The client reconnects
and its board matches the saved state." This test is the server part. The API process stops with
an open, subscribed connection. The close is not `session_ended` (4001), so the web client
reconnects (web/src/live.ts). A change commits while the process is down. A new API process on
the same database accepts the same session. The new subscription gets no replay of the change
(C, RT-07, DEC-29.1), and the board read gives the saved state. A change after the reconnect
reaches the client again. The web part, the reconnect and the refetch, is
`web/src/BoardLive.test.tsx`. Increment 7 runs AT-132 with a deploy rehearsal.
"""

from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

import fake_issuer
from access_support import World
from admin_support import PLATFORM
from detail_support import new_task
from identity_support import identity_settings
from live_support import close_of, dial, hello
from pm.auth.oidc import OidcClient
from pm.config import RuntimeSettings
from pm.live.protocol import CLOSE_CODES, CloseReason
from pm.main import create_app
from subscription_support import (
    INTRANET,
    board,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from task_support import board as board_read
from task_support import create_task, titles


@pytest.fixture
async def second_app(
    identity_urls: tuple[str, str], issuer: fake_issuer.FakeIssuer
) -> AsyncIterator[FastAPI]:
    """A second API process on the same database: the process after the restart."""
    identity = identity_settings()
    application = create_app(RuntimeSettings(database_url=identity_urls[1]), identity)
    application.state.oidc = OidcClient(identity, transport=issuer.transport())
    yield application
    await application.state.engine.dispose()


async def test_restart_closes_reconnects_and_matches_the_saved_state(
    app: FastAPI, second_app: FastAPI, world: World
) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, PLATFORM, INTRANET, "Before")
    token = await token_of(world, app, "contributor")
    async with contextlib.AsyncExitStack() as stack:
        async with running(app) as url:
            client = await stack.enter_async_context(dial(url, token))
            await hello(client, token)
            await subscribed(client, "b", board(INTRANET))
        code, _reason = await close_of(client)
    # The stop is not a session end, so the client reconnects with backoff
    assert code != CLOSE_CODES[CloseReason.SESSION_ENDED]
    # A change commits while no API process runs
    assert (await create_task(owner, PLATFORM, INTRANET, "While down")).status == 201
    reader = await world.browser(second_app, "contributor")
    async with running(second_app) as url, dial(url, token) as client:
        await hello(client, token)
        await subscribed(client, "b", board(INTRANET))  # the session survives the restart
        assert await frames_for(client, 1.5) == []  # no replay of the change (RT-07)
        saved = await board_read(reader, INTRANET)
        assert titles(saved.json(), "todo") == ["Before", "While down"]
        assert (await create_task(owner, PLATFORM, INTRANET, "After")).status == 201
        assert await next_frame(client) == {
            "type": "column.changed",
            "sub": "b",
            "column": "todo",
            "change": "created",
        }
