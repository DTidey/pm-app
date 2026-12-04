"""Helpers for the access model tests -- packet 008-access-model.

The world is the access fixture of `pm.operator.access_fixture` (the same data as `dev-seed`)
for the four synthetic users, plus test-only users: a Contributor and a Portfolio viewer with
no relation, and a suspended Contributor who is a member of Platform.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from asgi_client import Result
from identity_support import USER_MARKER, Browser
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.models import Role
from pm.auth.sessions import SessionLimits, create_session
from pm.operator.access_fixture import EXPECTED_VISIBLE, seed_access_fixture, team_id
from pm.policy.actor import Actor, load_actor

TEST_ISSUER = "https://issuer.test.invalid"
LIMITS = SessionLimits(1800, 28800)

FIXTURE_ROLES = {
    "admin": Role.SERVICE_ADMINISTRATOR,
    "owner": Role.CONTRIBUTOR,
    "contributor": Role.CONTRIBUTOR,
    "viewer": Role.PORTFOLIO_VIEWER,
}
# Test-only users: (role, suspended).
EXTRA_USERS = {
    "stranger": (Role.CONTRIBUTOR, False),
    "outsider": (Role.PORTFOLIO_VIEWER, False),
    "suspended": (Role.CONTRIBUTOR, True),
}
assert set(EXPECTED_VISIBLE) == set(FIXTURE_ROLES)


async def make_user(
    engine: AsyncEngine, name: str, role: Role = Role.PORTFOLIO_VIEWER, *, suspended: bool = False
) -> uuid.UUID:
    user_id = uuid.uuid7()
    async with engine.begin() as connection:
        await connection.execute(
            text(
                'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role, suspended)'
                " VALUES (:id, :issuer, :subject, :name, :role, :suspended)"
            ),
            {
                "id": user_id,
                "issuer": TEST_ISSUER,
                "subject": name,
                "name": name.capitalize(),
                "role": role.value,
                "suspended": suspended,
            },
        )
    return user_id


async def run(engine: AsyncEngine, sql: str, **params: Any) -> None:
    async with engine.begin() as connection:
        await connection.execute(text(sql), params)


async def value(engine: AsyncEngine, sql: str, **params: Any) -> Any:
    async with engine.connect() as connection:
        return (await connection.execute(text(sql), params)).scalar()


@dataclass
class World:
    """The fixture in the test database. `engine` is the owner (migration) role."""

    engine: AsyncEngine
    users: dict[str, uuid.UUID] = field(default_factory=dict)

    async def actor(self, name: str) -> Actor:
        async with self.engine.connect() as connection:
            actor = await load_actor(connection, self.users[name])
        assert actor is not None
        return actor

    async def browser(self, app: FastAPI, name: str) -> Browser:
        """A browser with a valid session of the user, made without the sign-in flow."""
        async with self.engine.begin() as connection:
            token = await create_session(connection, self.users[name], LIMITS)
        return Browser(app, cookies={SESSION_COOKIE: token})


async def build_world(engine: AsyncEngine) -> World:
    world = World(engine)
    for name, role in FIXTURE_ROLES.items():
        world.users[name] = await make_user(engine, name, role)
    async with engine.begin() as connection:
        await seed_access_fixture(connection, world.users, world.users["admin"])
    for name, (role, suspended) in EXTRA_USERS.items():
        world.users[name] = await make_user(engine, name, role, suspended=suspended)
    await run(
        engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=team_id("Platform"),
        u=world.users["suspended"],
    )
    return world


async def get(browser: Browser, path: str, query: str = "") -> Result:
    return await browser.send("GET", path, query=query, headers=USER_MARKER)


def names(page: dict[str, Any]) -> list[str]:
    return [item["name"] for item in page["items"]]
