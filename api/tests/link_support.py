"""Helpers for the project-link tests -- packet 043-project-link."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, get, value
from asgi_client import Result
from detail_support import PLATFORM, new_task
from identity_support import Browser
from task_support import NOT_FOUND, create_project, write_headers

# Packet 077 (AT-105): the preview, its revision and the tokens join the options.
OPTION_KEYS = {
    "team",
    "detach",
    "destinations",
    "total",
    "detach_preview_token",
    "detail_revision",
    "description",
    "comments",
    "comment_total",
    "comments_next_cursor",  # round 2: the next page of the preview comments
    "removed_fields",  # packet 086 (CF-17)
}
DESTINATION_KEYS = {"project", "visibility", "owner", "people", "teams", "preview_token"}


async def link(
    browser: Browser,
    task_id: uuid.UUID | str,
    project_id: uuid.UUID | str | None,
    if_match: int | None = 1,
) -> Result:
    """POST the link endpoint with `If-Match: "<n>"`, or with no header for None."""
    headers = write_headers(browser)
    if if_match is not None:
        headers["if-match"] = f'"{if_match}"'
    target = str(project_id) if project_id is not None else None
    body = json.dumps({"project_id": target}).encode()
    path = f"/api/v1/tasks/{task_id}/project-link"
    return await browser.send("POST", path, headers=headers, body=body)


async def options(browser: Browser, task_id: uuid.UUID | str) -> Result:
    return await get(browser, f"/api/v1/tasks/{task_id}/project-link-options")


async def operational_task(
    browser: Browser, team: uuid.UUID = PLATFORM, title: str = "Operational"
) -> dict[str, Any]:
    return await new_task(browser, team=team, project=None, title=title)


async def owned_project(browser: Browser, name: str, **fields: Any) -> uuid.UUID:
    """A new organisation project owned by the user of the browser (Planned by default)."""
    created = await create_project(browser, name, **fields)
    return uuid.UUID(created["id"])


async def revision(world: World) -> int:
    return int(await value(world.engine, "SELECT value FROM disclosure_revision"))


def is_not_found(result: Result) -> bool:
    """The missing-task answer of section 2.1 (DEC-37.8)."""
    return result.status == 404 and result.json() == NOT_FOUND
