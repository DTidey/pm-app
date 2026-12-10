"""The live log lines and the summary line -- packet 027 AC11.

C (OPS-04, SES-01 item 10, AT-129 live log part): live log lines hold connection IDs, user IDs and
reasons only, never the cookie, the session token or the CSRF token. C (DEC-45.13): one summary
line every 60 seconds with the fields of spec 025 section h.
"""

from __future__ import annotations

import asyncio
import json
import logging

import pytest
from fastapi import FastAPI
from websockets.exceptions import InvalidStatus

from access_support import World
from detail_support import new_task
from live_support import (
    close_of,
    dial,
    live_client,
    only_connection,
    records_of,
    serve,
    until,
)
from pm.auth.tokens import csrf_token, session_token_hash
from pm.live import runtime as runtime_module
from pm.live.hub import LiveHub
from pm.live.runtime import run_summary
from pm.live.stats import OUTBOX_LOCK_WAITS


async def _session_life(app: FastAPI, world: World, url: str) -> list[str]:
    browser = await world.browser(app, "contributor")
    token = browser.session_token
    assert token is not None
    with pytest.raises(InvalidStatus):
        async with dial(url, token, origin="https://evil.example"):
            pass
    async with dial(url, token) as client:
        await client.send(json.dumps({"type": "hello", "csrf_token": "wrong-" + token}))
        await close_of(client)
    async with live_client(url, token) as client:
        connection = await only_connection(app)
        await browser.logout(csrf_token(token))
        assert await close_of(client) == (4001, "session_ended")
    return [token, csrf_token(token), session_token_hash(token).hex(), str(connection.id)]


# AC11 (AT-129): a refused handshake, a refused hello, an open and a sign-out close. No record
# holds the token, its hash or the CSRF token. The open and close lines name the connection.
async def test_live_log_lines(app: FastAPI, world: World, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    hub: LiveHub = app.state.live_hub
    async with app.router.lifespan_context(app), serve(app) as url:
        await until(lambda: hub.listening)
        token, csrf, digest, connection_id = await _session_life(app, world, url)
        await asyncio.sleep(0.2)
    # The test client logs its own handshake, with the cookie. Only server records count.
    server = [r for r in caplog.records if not r.name.startswith("websockets.client")]
    text = "\n".join(record.getMessage() for record in server)
    for secret in (token, csrf, digest):
        assert secret not in text
    assert "Live handshake refused (origin)" in text
    assert "Live hello refused (protocol)" in text
    assert f"Live connection {connection_id} opened for user" in text
    assert f"Live connection {connection_id} closed (session_ended) for user" in text
    assert "__Host-session" not in text


# AC11 (DEC-45.13): the summary line has every field and counts the last minute. A publishing
# write records an outbox lock wait.
async def test_summary_line(
    app: FastAPI, world: World, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runtime_module, "SUMMARY_SECONDS", 0.2)
    caplog.set_level(logging.INFO, logger="pm.live.runtime")
    registry = app.state.live_registry
    registry.stats.record_run("outbox_purge", 3)
    OUTBOX_LOCK_WAITS.take()  # the process-wide counter also holds the waits of earlier tests
    await new_task(await world.browser(app, "owner"))  # one outbox lock wait
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    async with serve(app) as url, live_client(url, token):
        await only_connection(app)
        task = asyncio.create_task(run_summary(registry, app.state.live_hub))
        try:
            await until(lambda: any("Live summary" in r.message for r in caplog.records))
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    (line, *_rest) = [r.message for r in caplog.records if "Live summary" in r.message]
    for field in (
        "connections=1",
        "handoffs=",
        "frames_sent=",
        "frames_dropped=",
        "closures=[",
        "hub_listening=False",
        "outbox_lag_s=unknown",
        "outbox_lock_waits=1",
        "outbox_lock_wait_max_ms=",
        "outbox_purge=3@",
    ):
        assert field in line, field


# Round 2, finding 3 (AC11, OPS-04): Uvicorn logs each WebSocket handshake through uvicorn.error at
# INFO, with the path. At the deployed log level, an accepted and a refused handshake with a
# marker in the query string leave no record with the marker.
async def test_handshake_records_hold_no_query_string(app: FastAPI, world: World) -> None:
    token = (await world.browser(app, "contributor")).session_token
    assert token is not None
    marker = "q-marker-7f3a"
    # Uvicorn configures its loggers when the server starts, which removes earlier handlers.
    async with serve(app, log_level="info") as url:
        with records_of("uvicorn.error") as records:
            async with live_client(f"{url}?token={marker}", token):
                await only_connection(app)
            with pytest.raises(InvalidStatus):
                async with dial(f"{url}?token={marker}", token, origin="https://evil.example"):
                    pass
    messages = [record.getMessage() for record in records]
    assert any('"WebSocket /api/v1/live" [accepted]' in text for text in messages), messages
    assert any('"WebSocket /api/v1/live" 403' in text for text in messages), messages
    assert not [text for text in messages if marker in text]
