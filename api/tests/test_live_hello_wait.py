"""The session rules during the `hello` wait -- packet 027 AC3, AC7 and AC8, round 2 finding 2.

An upgraded socket is in the registry from the upgrade, before its `hello`. So the limit of 10
connections per session (P, ARCHITECTURE.md 6.8) counts it, and a sign-out, a deadline or the
reconciliation closes it with `session_ended` (DEC-45.8). No frame leaves before `hello`.
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

from access_support import World
from identity_support import Browser
from live_support import close_of, dial, frames_until_close, serve, set_absolute_deadline, until
from pm.auth.tokens import csrf_token
from pm.live import registry as registry_module
from pm.live.hub import LiveHub


async def _token(app: FastAPI, world: World) -> tuple[str, Browser]:
    browser = await world.browser(app, "contributor")
    assert browser.session_token is not None
    return browser.session_token, browser


# Finding 2 (AC3): eleven sockets of one session that never send hello. The oldest closes with
# connection_limit at once, long before the 5-second hello limit. The other ten stay open.
async def test_session_limit_counts_waiting_sockets(app: FastAPI, world: World) -> None:
    token, _browser = await _token(app, world)
    registry = app.state.live_registry
    limit = registry_module.MAX_SESSION_CONNECTIONS
    async with serve(app) as url, contextlib.AsyncExitStack() as stack:
        clients = []
        for _ in range(limit):
            clients.append(await stack.enter_async_context(dial(url, token)))
        await until(lambda: len(registry) == limit)
        started = time.monotonic()
        clients.append(await stack.enter_async_context(dial(url, token)))
        assert await close_of(clients[0]) == (4003, "connection_limit")
        assert time.monotonic() - started < 2.0
        assert all(client.close_code is None for client in clients[1:])


@pytest.fixture
async def live_url(app: FastAPI) -> AsyncIterator[str]:
    hub: LiveHub = app.state.live_hub
    async with app.router.lifespan_context(app), serve(app) as found:
        await until(lambda: hub.listening)
        yield found


# Finding 2 (AC8): a sign-out during the hello wait closes the socket with session_ended. No frame
# leaves.
async def test_sign_out_during_hello_wait(app: FastAPI, world: World, live_url: str) -> None:
    token, browser = await _token(app, world)
    async with dial(live_url, token) as client:
        await until(lambda: len(app.state.live_registry) == 1)
        started = time.monotonic()
        assert (await browser.logout(csrf_token(token))).status == 204
        assert await frames_until_close(client) == []
        assert await close_of(client) == (4001, "session_ended")
    assert time.monotonic() - started < 2.0


# Finding 2 (AC7): a deadline during the hello wait closes the socket with session_ended, before
# the 5-second hello limit
async def test_deadline_during_hello_wait(app: FastAPI, world: World) -> None:
    token, _browser = await _token(app, world)
    async with serve(app) as url:
        await set_absolute_deadline(world.engine, token, 0.8)
        async with dial(url, token) as client:
            started = time.monotonic()
            assert await frames_until_close(client) == []
            assert await close_of(client) == (4001, "session_ended")
        assert time.monotonic() - started < 3.0
