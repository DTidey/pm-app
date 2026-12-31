"""Packet 158 test helpers: the grant routes, the visibility change and the stored state."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, get, value
from admin_support import send
from asgi_client import Result
from identity_support import Browser
from task_support import write_headers


def grants_path(project: uuid.UUID) -> str:
    return f"/api/v1/projects/{project}/grants"


async def add_grant(
    browser: Browser,
    project: uuid.UUID,
    *,
    user: uuid.UUID | None = None,
    team: uuid.UUID | None = None,
) -> Result:
    body = {key: str(v) for key, v in (("user_id", user), ("team_id", team)) if v is not None}
    return await send(browser, "POST", grants_path(project), body)


async def remove_grant(browser: Browser, project: uuid.UUID, grant: uuid.UUID | str) -> Result:
    return await send(browser, "DELETE", f"{grants_path(project)}/{grant}")


async def list_grants(browser: Browser, project: uuid.UUID) -> Result:
    return await get(browser, grants_path(project))


async def candidates(browser: Browser, project: uuid.UUID, query: str) -> Result:
    return await get(browser, f"/api/v1/projects/{project}/grant-candidates", query)


async def put_visibility(
    browser: Browser, project: uuid.UUID, visibility: str, if_match: int | None = 1
) -> Result:
    headers = write_headers(browser)
    if if_match is not None:
        headers["if-match"] = f'"{if_match}"'
    body = json.dumps({"visibility": visibility}).encode()
    path = f"/api/v1/projects/{project}/visibility"
    return await browser.send("PUT", path, headers=headers, body=body)


async def grant_id(world: World, project: uuid.UUID, *, user: Any = None, team: Any = None) -> Any:
    """The ID of the grant of `project` to `user` or `team`, or None."""
    column, grantee = ("user_id", user) if user is not None else ("team_id", team)
    return await value(
        world.engine,
        f"SELECT id FROM project_access_grant WHERE project_id = :p AND {column} = :g",
        p=project,
        g=grantee,
    )


async def project_entries(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    """The grant and visibility history entries of one project, oldest first."""
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('action', action, 'actor_id', actor_id,"
        " 'audience', audience, 'details', details) ORDER BY occurred_at, id), '[]')"
        " FROM activity WHERE project_id = :p AND action IN ('project.grant_added',"
        " 'project.grant_removed', 'project.visibility_changed')",
        p=project,
    )
    return rows


async def visibility_of(world: World, project: uuid.UUID) -> tuple[str, int]:
    row = await value(
        world.engine,
        "SELECT json_build_array(visibility, revision) FROM project WHERE id = :p",
        p=project,
    )
    return row[0], int(row[1])
