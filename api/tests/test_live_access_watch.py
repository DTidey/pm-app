"""The access watcher: fail closed and the subscribe race -- packet 028 AC8.

P (ARCHITECTURE.md 6.4, AC-27 rule 18): if the hub cannot confirm current access within the
closure deadline, it closes every connection with `unavailable`. An access change that commits
between a subscribe check and the registration of the subscription is examined again.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy.exc import OperationalError

from access_support import World
from admin_support import PLATFORM, send
from live_support import close_of, live_client
from pm.live import access as access_module
from pm.live import subscribe as subscribe_module
from pm.live.access import AccessWatcher
from pm.live.checks import subscribe_allowed
from subscription_support import (
    INTRANET,
    RESEARCH,
    board,
    closed,
    denied,
    next_frame,
    running,
    subscribe,
    subscribed,
    token_of,
)

CLOSURE_SECONDS = 5.0


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _database_down() -> OperationalError:
    return OperationalError("SELECT", {}, Exception("down"))


# AC8: the revision read fails. After 3 seconds without a confirmation, connections close with
# unavailable, within the P closure deadline of 5 seconds
async def test_read_failure_fails_closed(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))

        async def failing(self: AccessWatcher) -> int:
            raise _database_down()

        monkeypatch.setattr(AccessWatcher, "_read_revision", failing)
        started = time.monotonic()
        assert await close_of(client) == (4002, "unavailable")
    assert time.monotonic() - started < CLOSURE_SECONDS


# AC8: an access change whose examination keeps failing closes the connections too
async def test_examination_failure_fails_closed(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "r", board(RESEARCH))

        async def failing(*args: Any) -> None:
            raise _database_down()

        monkeypatch.setattr(access_module._Decision, "examine", failing)
        path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
        assert (await send(admin, "DELETE", path)).status == 204
        committed = time.monotonic()
        assert await close_of(client) == (4002, "unavailable")
    assert time.monotonic() - committed < CLOSURE_SECONDS


# AC8 adversarial: an access change commits after the subscribe snapshot and before the
# subscription is registered. The watcher has already examined the new revision. Round 4: the
# hub gives the change before the registration, so the subscribe reads its snapshot again and
# denies. Without that, the revision of the subscription makes the watcher close it
async def test_change_during_subscribe(
    app: FastAPI, world: World, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    watcher: AccessWatcher = app.state.live_access
    real = subscribe_allowed
    seen: list[tuple[int | None, int | None, int | None]] = []

    async def racing(engine: Any, user_id: Any, topic: Any) -> tuple[int, int] | None:
        allowed = await real(engine, user_id, topic)
        revision = allowed[0] if allowed is not None else None
        if topic.id == RESEARCH and not seen:
            path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
            assert (await send(admin, "DELETE", path)).status == 204
            await asyncio.sleep(2.0)  # the watcher reads and examines the new revision first
            seen.append((revision, watcher._seen, watcher._examined))
        return allowed

    monkeypatch.setattr(subscribe_module, "subscribe_allowed", racing)
    token = await token_of(world, app, "contributor")
    async with live_client(url, token) as client:
        await subscribed(client, "i", board(INTRANET))  # the watcher now reads every second
        answer = await subscribe(client, "r", board(RESEARCH))
        if answer == {"type": "subscribed", "sub": "r"}:
            assert await next_frame(client, CLOSURE_SECONDS) == closed("r")
        else:
            assert answer == denied("r")
    ((checked, read, examined),) = seen
    assert checked is not None and read == examined == checked + 1
