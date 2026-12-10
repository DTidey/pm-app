"""The purge of ended sessions -- packet 027 AC10.

C (DEC-45.17, AT-133 session part): the API process deletes ended sessions at start-up and every
hour, and keeps valid sessions. Ended means revoked, of a suspended user, or past either deadline
(the `_valid()` conditions of SES-01). The purge runs as the runtime role.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from access_support import LIMITS, World, run, value
from live_support import set_absolute_deadline, set_idle_deadline
from pm.auth.sessions import purge_ended_sessions
from pm.auth.tokens import session_token_hash
from pm.live import purge as purge_module
from pm.live.purge import run_purges
from pm.live.stats import LiveStats


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(identity_urls[1])
    yield engine
    await engine.dispose()


async def _session(app: FastAPI, world: World, name: str = "contributor") -> str:
    token = (await world.browser(app, name)).session_token
    assert token is not None
    return token


async def _exists(world: World, token: str) -> bool:
    count = await value(
        world.engine,
        "SELECT count(*) FROM session WHERE token_hash = :h",
        h=session_token_hash(token),
    )
    return bool(count)


async def _sessions(app: FastAPI, world: World) -> dict[str, str]:
    """One valid session and one session for each way to end."""
    tokens = {name: await _session(app, world) for name in ("valid", "revoked", "idle", "absolute")}
    tokens["near_deadline"] = await _session(app, world)
    tokens["suspended"] = await _session(app, world, "suspended")
    await run(
        world.engine,
        "UPDATE session SET revoked_at = now() WHERE token_hash = :h",
        h=session_token_hash(tokens["revoked"]),
    )
    await set_idle_deadline(world.engine, tokens["idle"], LIMITS.idle_seconds, -1)
    await set_absolute_deadline(world.engine, tokens["absolute"], -1)
    # adversarial: inside the 30-second idle tolerance the session is still valid
    await set_idle_deadline(world.engine, tokens["near_deadline"], LIMITS.idle_seconds, 20)
    return tokens


# AC10: ended sessions go, valid sessions stay, as the runtime role
async def test_purge_ended_sessions(app: FastAPI, world: World, runtime: AsyncEngine) -> None:
    tokens = await _sessions(app, world)
    async with runtime.begin() as connection:
        assert await purge_ended_sessions(connection, LIMITS) == 4
    kept = {name for name, token in tokens.items() if await _exists(world, token)}
    assert kept == {"valid", "near_deadline"}
    async with runtime.begin() as connection:
        assert await purge_ended_sessions(connection, LIMITS) == 0  # nothing more to delete


# AC10: the timer runs the session purge at start and again every interval
async def test_timer_runs_session_purge(
    app: FastAPI,
    world: World,
    runtime: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    tokens = await _sessions(app, world)
    monkeypatch.setattr(purge_module, "PURGE_INTERVAL_SECONDS", 0.05)
    caplog.set_level(logging.INFO, logger="pm.live.purge")
    stats = LiveStats()
    task = asyncio.create_task(run_purges(runtime, LIMITS, stats))
    try:
        async with asyncio.timeout(10):
            while sum("Ended-session purge deleted" in r.message for r in caplog.records) < 2:
                await asyncio.sleep(0.02)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert not await _exists(world, tokens["revoked"])
    assert await _exists(world, tokens["valid"])
    assert "ended_session_purge" in stats.last_runs and "outbox_purge" in stats.last_runs


# AC10 adversarial: a failed session purge does not stop the timer or the outbox purge
async def test_failed_session_purge_keeps_timer(
    runtime: AsyncEngine, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[int] = []

    async def flaky(_connection: AsyncConnection, _limits: object) -> int:
        calls.append(1)
        raise OperationalError("DELETE", {}, Exception("connection lost"))

    monkeypatch.setattr(purge_module, "purge_ended_sessions", flaky)
    monkeypatch.setattr(purge_module, "PURGE_INTERVAL_SECONDS", 0.05)
    caplog.set_level(logging.INFO, logger="pm.live.purge")
    stats = LiveStats()
    task = asyncio.create_task(run_purges(runtime, LIMITS, stats))
    try:
        async with asyncio.timeout(10):
            while len(calls) < 2:
                await asyncio.sleep(0.02)
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    failed = [r.message for r in caplog.records if "Ended-session purge failed" in r.message]
    assert failed and all("connection lost" not in message for message in failed)
    assert any("Outbox purge deleted" in r.message for r in caplog.records)
    assert stats.last_runs["ended_session_purge"][1] is None
