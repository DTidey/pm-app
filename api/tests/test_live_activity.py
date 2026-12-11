"""Live traffic is never user activity -- packet 027 AC9.

C (RT-05, AC-27 rule 23, SES-01 item 4): the handshake, `hello`, heartbeats and client messages
never change `last_user_activity_at`, also with the user-action marker on the handshake. AT-66
(C, server part), AT-35 (C / P, live background traffic part) and AT-134 (C, a background route
with the marker does not extend the session).
"""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from live_support import close_of, hello, live_client, only_connection, serve
from pm.auth.tokens import session_token_hash
from pm.live import connection as connection_module

ACTIVITY = "SELECT last_user_activity_at FROM session WHERE token_hash = :h"


# AC9 (AT-66, AT-35, AT-134): ten minutes without a user action. A connection with the marker
# on its handshake, its hello, many heartbeats and a client message leave the clock unchanged.
async def test_live_traffic_is_not_activity(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(connection_module, "HEARTBEAT_SECONDS", 0.05)
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    digest = session_token_hash(token)
    await run(
        world.engine,
        "UPDATE session SET last_user_activity_at = now() - interval '10 minutes'"
        " WHERE token_hash = :h",
        h=digest,
    )
    before = await value(world.engine, ACTIVITY, h=digest)
    marker = {"X-PM-Interaction": "user"}
    async with serve(app) as url, live_client(url, token, headers=marker) as client:
        await only_connection(app)
        for _ in range(10):
            assert json.loads(await client.recv()) == {"type": "heartbeat"}
        await asyncio.sleep(0.5)
        await hello(client, token)  # a client message after hello
        assert await close_of(client) == (1008, "protocol")
    assert await value(world.engine, ACTIVITY, h=digest) == before
