"""The actor of a read snapshot -- packet 039 AC1.

`actor_snapshot()` reads the actor as the first statement of the read-only REPEATABLE READ
transaction. PostgreSQL fixes the snapshot at that statement, so the actor and every later read of
the transaction see one state (POL-03).
"""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from access_support import World, run
from detail_support import PLATFORM
from pm.auth.dependencies import UnauthenticatedError
from pm.policy.snapshot import actor_snapshot

MEMBERSHIP = "SELECT count(*) FROM team_membership WHERE team_id = :team AND user_id = :user"
LEAVE = "DELETE FROM team_membership WHERE team_id = :team AND user_id = :user"


# AC1: a change that commits after the actor read is in neither the actor nor a later read
async def test_actor_is_first_statement(app: FastAPI, world: World) -> None:
    user = world.users["contributor"]
    async with actor_snapshot(app.state.engine, user) as (connection, actor):
        assert actor.user_id == user
        assert PLATFORM in actor.team_ids
        await run(world.engine, LEAVE, team=PLATFORM, user=user)
        found = await connection.scalar(text(MEMBERSHIP), {"team": PLATFORM, "user": user})
        assert found == 1
    async with actor_snapshot(app.state.engine, user) as (connection, actor):
        assert PLATFORM not in actor.team_ids
        found = await connection.scalar(text(MEMBERSHIP), {"team": PLATFORM, "user": user})
        assert found == 0


# AC1: a suspended or unknown user gets the 401 that clears the cookie, before any yield
@pytest.mark.parametrize("who", ["suspended", "missing"])
async def test_missing_or_suspended_user_is_unauthenticated(
    app: FastAPI, world: World, who: str
) -> None:
    user = world.users["suspended"] if who == "suspended" else uuid.uuid7()
    with pytest.raises(UnauthenticatedError) as caught:
        async with actor_snapshot(app.state.engine, user):
            pytest.fail("the snapshot must not open for this user")
    assert caught.value.clear_cookie is True


# Adversarial: the snapshot stays read only, so a read route can never write through it
async def test_snapshot_is_read_only(app: FastAPI, world: World) -> None:
    async with actor_snapshot(app.state.engine, world.users["admin"]) as (connection, _actor):
        with pytest.raises(DBAPIError) as caught:
            await connection.execute(text("UPDATE disclosure_revision SET value = value + 1"))
    assert getattr(caught.value.orig, "sqlstate", None) == "25006"  # read_only_sql_transaction
