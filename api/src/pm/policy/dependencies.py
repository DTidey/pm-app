"""The FastAPI dependencies that build the actor once per request (ARCHITECTURE.md 4.5).

Each builds on a packet 007 session dependency, so a route keeps exactly one activity class.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.dependencies import (
    BackgroundSession,
    CurrentSession,
    InteractiveSession,
    UnauthenticatedError,
)
from pm.policy.actor import Actor, load_actor


async def _actor(request: Request, current: CurrentSession) -> Actor:
    engine: AsyncEngine = request.app.state.engine
    async with engine.connect() as connection:
        actor = await load_actor(connection, current.session.user_id)
    if actor is None:  # the session check found the user, so this needs a concurrent change
        raise UnauthenticatedError(clear_cookie=True)
    return actor


async def interactive_actor(request: Request, current: InteractiveSession) -> Actor:
    return await _actor(request, current)


async def background_actor(request: Request, current: BackgroundSession) -> Actor:
    return await _actor(request, current)


InteractiveActor = Annotated[Actor, Depends(interactive_actor)]
BackgroundActor = Annotated[Actor, Depends(background_actor)]
