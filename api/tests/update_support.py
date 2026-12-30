"""Helpers for the progress update tests -- packet 155 (spec 147 section c)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, get, value
from asgi_client import Result
from identity_support import Browser
from task_support import write_headers


async def _post(
    browser: Browser, path: str, body: dict[str, Any], if_match: str | int | None = None
) -> Result:
    """POST JSON. `If-Match: "<n>"` for an int, the raw value for a string, none for None."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    return await browser.send("POST", path, headers=headers, body=json.dumps(body).encode())


async def publish(browser: Browser, project: uuid.UUID | str, body: Any = "Progress") -> Result:
    return await _post(browser, f"/api/v1/projects/{project}/updates", {"body": body})


async def published(browser: Browser, project: uuid.UUID | str, body: str = "Progress") -> str:
    """Publish and return the update ID."""
    result = await publish(browser, project, body)
    assert result.status == 201, result.body
    return str(result.json()["id"])


async def correct(
    browser: Browser,
    update: uuid.UUID | str,
    body: Any = "Corrected",
    reason: Any = "Typo",
    if_match: str | int | None = 1,
) -> Result:
    payload: dict[str, Any] = {"body": body}
    if reason is not None:
        payload["reason"] = reason
    return await _post(browser, f"/api/v1/progress-updates/{update}/correct", payload, if_match)


async def withdraw(
    browser: Browser, update: uuid.UUID | str, reason: Any = "Wrong project", if_match: Any = 1
) -> Result:
    payload = {} if reason is None else {"reason": reason}
    return await _post(browser, f"/api/v1/progress-updates/{update}/withdraw", payload, if_match)


async def restore(browser: Browser, update: uuid.UUID | str, reason: Any = "Reviewed") -> Result:
    payload = {} if reason is None else {"reason": reason}
    return await _post(browser, f"/api/v1/progress-updates/{update}/restore", payload)


async def updates(browser: Browser, project: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/projects/{project}/updates", query)


async def revisions(browser: Browser, update: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/progress-updates/{update}/revisions", query)


async def update_row(world: World, update: uuid.UUID | str) -> dict[str, Any] | None:
    row: dict[str, Any] | None = await value(
        world.engine, "SELECT row_to_json(u) FROM progress_update u WHERE id = :id", id=update
    )
    return row


async def update_rows(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(row_to_json(u) ORDER BY id), '[]') FROM progress_update u"
        " WHERE project_id = :id",
        id=project,
    )
    return rows


async def revision_rows(world: World, update: uuid.UUID | str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('kind', kind, 'body', body, 'reason', reason,"
        " 'actor_id', actor_id) ORDER BY occurred_at, id), '[]') FROM progress_update_revision"
        " WHERE progress_update_id = :id",
        id=update,
    )
    return rows


async def disclosure(world: World) -> int:
    return int(await value(world.engine, "SELECT value FROM disclosure_revision"))
