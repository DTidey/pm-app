"""Helpers for the task archive and restore tests -- packet 157 (I4-12a)."""

from __future__ import annotations

import uuid
from typing import Any

from access_support import World, run
from asgi_client import Result
from identity_support import Browser
from task_support import task_row, write_headers

ALREADY_ARCHIVED = {
    "type": "task_already_archived",
    "title": "The task is already archived.",
    "status": 422,
}
NOT_ARCHIVED = {"type": "task_not_archived", "title": "The task is not archived.", "status": 422}


async def _send(
    browser: Browser, task_id: uuid.UUID | str, verb: str, if_match: str | int | None
) -> Result:
    """POST with `If-Match: "<n>"` for an int, the raw value for a string, none for None."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    return await browser.send("POST", f"/api/v1/tasks/{task_id}/{verb}", headers=headers, body=b"")


async def archive(
    browser: Browser, task_id: uuid.UUID | str, if_match: str | int | None = 1
) -> Result:
    return await _send(browser, task_id, "archive", if_match)


async def restore(
    browser: Browser, task_id: uuid.UUID | str, if_match: str | int | None = 2
) -> Result:
    return await _send(browser, task_id, "restore", if_match)


async def set_archived(world: World, task_id: uuid.UUID | str, archived: bool = True) -> None:
    """The task flag, written on the owner role outside the API."""
    await run(
        world.engine,
        "UPDATE task SET archived = :a WHERE id = :id",
        a=archived,
        id=uuid.UUID(str(task_id)),
    )


async def ranks(world: World, task_id: uuid.UUID | str) -> tuple[str | None, str]:
    row: dict[str, Any] = await task_row(world.engine, task_id)
    return row["project_board_rank"], row["team_board_rank"]
