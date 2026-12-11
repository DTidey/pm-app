"""The per-session connection limit with real sockets -- packet 027 AC3.

P (ARCHITECTURE.md 6.8): with more open connections of one session than the limit, the oldest
connection of the session closes. The test lowers the limit to 2.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI

from access_support import World
from live_support import close_of, live_client, serve, until
from pm.live import registry as registry_module


# AC3: the third connection of a session closes the first with connection_limit (4003)
async def test_oldest_connection_closes(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry_module, "MAX_SESSION_CONNECTIONS", 2)
    token = (await world.browser(app, "contributor")).session_token
    other = (await world.browser(app, "owner")).session_token
    assert token is not None and other is not None
    registry = app.state.live_registry
    async with serve(app) as url, live_client(url, token) as oldest:
        await until(lambda: len(registry) == 1)
        async with live_client(url, token) as second, live_client(url, other) as foreign:
            await until(lambda: len(registry) == 3)
            async with live_client(url, token) as newest:
                assert await close_of(oldest) == (4003, "connection_limit")
                await until(lambda: len(registry) == 3)
                for kept in (second, foreign, newest):
                    assert kept.close_code is None
