"""The actor of a read snapshot (POL-01, POL-03, packet 039).

The request actor comes from the FastAPI dependency, on its own connection. An access change can
commit before the route opens its snapshot. So every read route reads the actor again as the
first statement of the snapshot: PostgreSQL fixes a REPEATABLE READ snapshot at that statement,
and the access and the data of one response then come from one state.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.dependencies import UnauthenticatedError
from pm.db.engine import read_snapshot
from pm.policy.actor import Actor, load_actor


@asynccontextmanager
async def actor_snapshot(
    engine: AsyncEngine, user_id: uuid.UUID
) -> AsyncIterator[tuple[AsyncConnection, Actor]]:
    """`read_snapshot()` with the actor read as its first statement.

    A user that is missing or suspended in the snapshot gets the 401 of a suspended user (SES-01
    item 2). The caller binds the yielded actor to `actor`, so the request actor is out of scope.
    The caller decodes its cursor inside the block, so a suspended user gets 401, never 400.
    """
    async with read_snapshot(engine) as connection:
        actor = await load_actor(connection, user_id)
        if actor is None or not actor.enabled:
            raise UnauthenticatedError(clear_cookie=True)
        yield connection, actor
