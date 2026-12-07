"""Helpers for the administration tests -- packet 018-admin-screens.

Writes go through the API with the CSRF headers of packet 007 (`task_support.write_headers()`).
The checks read the database on the owner role.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import value
from asgi_client import Result
from identity_support import Browser
from pm.operator.access_fixture import team_id
from task_support import write_headers

PLATFORM = team_id("Platform")
DATA = team_id("Data")
LEGACY = team_id("Legacy")  # retired
USER_KEYS = {"id", "name", "email", "role", "suspended"}
TEAM_KEYS = {"id", "name", "description", "retired"}


async def send(
    browser: Browser, method: str, path: str, body: dict[str, Any] | None = None
) -> Result:
    """An unsafe request with the CSRF headers. A body only when given."""
    encoded = b"" if body is None else json.dumps(body).encode()
    return await browser.send(method, path, headers=write_headers(browser), body=encoded)


async def revision(engine: AsyncEngine) -> int:
    return int(await value(engine, "SELECT value FROM disclosure_revision"))


async def audit_rows(engine: AsyncEngine) -> list[dict[str, Any]]:
    """The audit rows of the API writes (operator account `api:...`), oldest first."""
    rows = await value(
        engine,
        "SELECT coalesce(json_agg(a ORDER BY a.id), '[]') FROM admin_audit a"
        " WHERE operator_account LIKE 'api:%'",
    )
    return list(rows)


async def role_of(engine: AsyncEngine, user_id: uuid.UUID) -> str:
    return str(await value(engine, 'SELECT role FROM "user" WHERE id = :id', id=user_id))


async def members(engine: AsyncEngine, team: uuid.UUID) -> set[uuid.UUID]:
    found = await value(
        engine,
        "SELECT coalesce(array_agg(user_id), '{}') FROM team_membership WHERE team_id = :t",
        t=team,
    )
    return set(found)


async def state(engine: AsyncEngine) -> Any:
    """Every row that an administration write can change, to show that nothing changed."""
    return await value(
        engine,
        "SELECT json_build_object("
        "'users', (SELECT json_agg(u ORDER BY u.id) FROM"
        ' (SELECT id, role, suspended, name FROM "user") u),'
        "'teams', (SELECT json_agg(t ORDER BY t.id) FROM team t),"
        "'members', (SELECT json_agg(m ORDER BY m.team_id, m.user_id) FROM team_membership m),"
        "'open_sessions', (SELECT count(*) FROM session WHERE revoked_at IS NULL),"
        "'revision', (SELECT value FROM disclosure_revision),"
        "'audit', (SELECT count(*) FROM admin_audit))",
    )
