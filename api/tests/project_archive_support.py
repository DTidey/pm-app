"""Helpers for the project archive and restore tests -- packet 166 (I4-12b)."""

from __future__ import annotations

import uuid
from typing import Any

from access_support import World, run, value
from asgi_client import Result
from identity_support import Browser
from task_support import write_headers

ALREADY_ARCHIVED = {
    "type": "project_already_archived",
    "title": "The project is already archived.",
    "status": 422,
}
NOT_ARCHIVED = {
    "type": "project_not_archived",
    "title": "The project is not archived.",
    "status": 422,
}


async def _send(
    browser: Browser, project: uuid.UUID | str, verb: str, if_match: str | int | None
) -> Result:
    """POST with `If-Match: "<n>"` for an int, the raw value for a string, none for None."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    path = f"/api/v1/projects/{project}/{verb}"
    return await browser.send("POST", path, headers=headers, body=b"")


async def archive_project(
    browser: Browser, project: uuid.UUID | str, if_match: str | int | None = 1
) -> Result:
    return await _send(browser, project, "archive", if_match)


async def restore_project(
    browser: Browser, project: uuid.UUID | str, if_match: str | int | None = 2
) -> Result:
    return await _send(browser, project, "restore", if_match)


async def project_state(world: World, project: uuid.UUID) -> tuple[bool, int]:
    """The stored archive flag and revision of one project."""
    row: dict[str, Any] = await value(
        world.engine,
        "SELECT json_build_object('archived', archived, 'revision', revision)"
        " FROM project WHERE id = :id",
        id=project,
    )
    return bool(row["archived"]), int(row["revision"])


async def set_project_archived(world: World, project: uuid.UUID, archived: bool = True) -> None:
    """The project flag, written on the owner role outside the API."""
    await run(
        world.engine, "UPDATE project SET archived = :a WHERE id = :id", a=archived, id=project
    )


async def archive_entries(world: World, project: uuid.UUID) -> list[str]:
    """The `project.archived` and `project.restored` entries of one project, oldest first."""
    rows: list[str] = await value(
        world.engine,
        "SELECT coalesce(json_agg(action ORDER BY occurred_at, id), '[]') FROM activity"
        " WHERE project_id = :id AND action IN ('project.archived', 'project.restored')",
        id=project,
    )
    return rows


async def task_states(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    """Every task row of one project, in ID order: the columns that an archive must keep."""
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(row_to_json(t) ORDER BY t.id), '[]') FROM task t"
        " WHERE project_id = :id",
        id=project,
    )
    return rows


async def outbox_types(world: World, pos: int) -> list[str]:
    """The event types of the outbox rows after `pos`, in `pos` order."""
    rows: list[str] = await value(
        world.engine,
        "SELECT coalesce(json_agg(event_type ORDER BY pos), '[]') FROM outbox WHERE pos > :pos",
        pos=pos,
    )
    return rows
