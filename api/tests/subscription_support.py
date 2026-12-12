"""Helpers for the live subscription tests -- packet 028-live-subscriptions.

The tests run the API lifespan (the hub, the reconciliation and the access watcher) and a real
Uvicorn server. A real `websockets` client subscribes and reads frames. Heartbeats are skipped.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import FastAPI
from websockets.asyncio.client import ClientConnection
from websockets.exceptions import ConnectionClosed

from access_support import World
from live_support import WAIT_SECONDS, serve, until
from pm.live.hub import LiveHub
from pm.operator.access_fixture import project_id

INTRANET = project_id("Intranet refresh")  # organisation: every Contributor reads it
RESEARCH = project_id("Research pipeline")  # restricted, team grant to Platform
PRIVATE = project_id("Private budget")  # restricted, the owner only
NOT_FOUND_CODE = "not_found"
# AC-27 rules 6 and 14: no frame carries one of these keys
FORBIDDEN_KEYS = {"pos", "seq", "sequence", "count", "total", "revision", "rank", "resume", "title"}


def board(project: uuid.UUID) -> str:
    return f"project-board:{project}"


def task_topic(task_id: uuid.UUID | str) -> str:
    return f"task:{task_id}"


def user_topic(user_id: uuid.UUID) -> str:
    return f"user:{user_id}"


@contextlib.asynccontextmanager
async def running(app: FastAPI) -> AsyncIterator[str]:
    """The API lifespan and a Uvicorn server. Yield the live URL once the hub listens."""
    hub: LiveHub = app.state.live_hub
    async with app.router.lifespan_context(app), serve(app) as url:
        await until(lambda: hub.listening)
        yield url


async def token_of(world: World, app: FastAPI, name: str) -> str:
    token = (await world.browser(app, name)).session_token
    assert token is not None
    return token


async def next_frame(client: ClientConnection, timeout: float = WAIT_SECONDS) -> dict[str, Any]:
    """The next frame that is not a heartbeat."""
    async with asyncio.timeout(timeout):
        while True:
            message = json.loads(await client.recv())
            if message["type"] != "heartbeat":
                found: dict[str, Any] = message
                return found


async def frames_for(client: ClientConnection, seconds: float) -> list[dict[str, Any]]:
    """Every frame that is not a heartbeat, for `seconds`, or until the close."""
    received: list[dict[str, Any]] = []
    with contextlib.suppress(TimeoutError, ConnectionClosed):
        async with asyncio.timeout(seconds):
            while True:
                message = json.loads(await client.recv())
                if message["type"] != "heartbeat":
                    received.append(message)
    return received


async def subscribe(client: ClientConnection, sub: str, topic: str) -> dict[str, Any]:
    """Send `subscribe` and return the answer: `subscribed` or `error`."""
    await client.send(json.dumps({"type": "subscribe", "sub": sub, "topic": topic}))
    return await next_frame(client)


async def subscribed(client: ClientConnection, sub: str, topic: str) -> None:
    assert await subscribe(client, sub, topic) == {"type": "subscribed", "sub": sub}


async def unsubscribe(client: ClientConnection, sub: str) -> None:
    await client.send(json.dumps({"type": "unsubscribe", "sub": sub}))


def denied(sub: str) -> dict[str, Any]:
    return {"type": "error", "sub": sub, "code": NOT_FOUND_CODE}


def closed(sub: str) -> dict[str, Any]:
    return {"type": "subscription.closed", "sub": sub, "reason": "access"}


def clean(frames: list[dict[str, Any]]) -> bool:
    """True when no frame holds a forbidden key (AC-27 rules 6 and 14)."""
    return all(not FORBIDDEN_KEYS & set(item) for item in frames)
