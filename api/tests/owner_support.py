"""Packet 165 test helpers: the owner transfer, its candidates and the stored project state."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, get, value
from asgi_client import Result
from identity_support import Browser
from task_support import write_headers

OWNER_UNCHANGED = {
    "type": "owner_unchanged",
    "title": "The user is the owner of the project.",
    "status": 422,
}


async def put_owner_body(
    browser: Browser, project: uuid.UUID, body: dict[str, Any], if_match: int | None = 1
) -> Result:
    headers = write_headers(browser)
    if if_match is not None:
        headers["if-match"] = f'"{if_match}"'
    path = f"/api/v1/projects/{project}/owner"
    return await browser.send("PUT", path, headers=headers, body=json.dumps(body).encode())


async def put_owner(
    browser: Browser, project: uuid.UUID, user: uuid.UUID | str, if_match: int | None = 1
) -> Result:
    return await put_owner_body(browser, project, {"user_id": str(user)}, if_match)


async def owner_candidates(browser: Browser, project: uuid.UUID, query: str = "") -> Result:
    return await get(browser, f"/api/v1/projects/{project}/owner-candidates", query)


async def project_state(world: World, project: uuid.UUID) -> dict[str, Any]:
    """The owner, the revision and the grant rows of one project, and the history entries."""
    found: dict[str, Any] = await value(
        world.engine,
        "SELECT json_build_object('owner_id', p.owner_id, 'revision', p.revision,"
        " 'grants', (SELECT coalesce(json_agg(g.user_id ORDER BY g.id), '[]')"
        " FROM project_access_grant g WHERE g.project_id = p.id),"
        " 'entries', (SELECT count(*) FROM activity a WHERE a.project_id = p.id))"
        " FROM project p WHERE p.id = :p",
        p=project,
    )
    return found


async def owner_entries(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    """The `project.owner_changed` history entries of one project, oldest first."""
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('actor_id', actor_id, 'audience', audience,"
        " 'details', details) ORDER BY occurred_at, id), '[]') FROM activity"
        " WHERE project_id = :p AND action = 'project.owner_changed'",
        p=project,
    )
    return rows
