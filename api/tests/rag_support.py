"""Packet 154 test helpers: the RAG change, the project history read and the stored state."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, value
from asgi_client import Result
from identity_support import Browser
from task_support import write_headers

REASON = "Supplier delay on the identity work."


async def put_rag(
    browser: Browser,
    project: uuid.UUID | str,
    rating: str | None,
    reason: str | None = REASON,
    if_match: str | int | None = 1,
    **extra: Any,
) -> Result:
    """PUT the rating with `If-Match: "<n>"` for an int, the raw value for a string, none for
    None. A None rating or reason leaves the key out of the body."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    body: dict[str, Any] = {**extra}
    if rating is not None:
        body["rating"] = rating
    if reason is not None:
        body["reason"] = reason
    encoded = json.dumps(body).encode()
    path = f"/api/v1/projects/{project}/rag"
    return await browser.send("PUT", path, headers=headers, body=encoded)


async def read_history(browser: Browser, project: uuid.UUID | str, query: str = "") -> Result:
    return await browser.send("GET", f"/api/v1/projects/{project}/history", query=query)


async def read_project(browser: Browser, project: uuid.UUID | str) -> Result:
    return await browser.send("GET", f"/api/v1/projects/{project}")


async def rag_state(world: World, project: uuid.UUID) -> dict[str, Any]:
    """The stored RAG columns and the revision of one project."""
    state: dict[str, Any] = await value(
        world.engine,
        "SELECT json_build_object('rag', rag, 'rag_reason', rag_reason, 'rag_set_at', rag_set_at,"
        " 'rag_set_by', rag_set_by, 'revision', revision) FROM project WHERE id = :id",
        id=project,
    )
    return state


async def rag_entries(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    """The `project.rag_changed` entries of one project, oldest first."""
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('id', id, 'actor_id', actor_id, 'audience',"
        " audience, 'occurred_at', occurred_at, 'details', details) ORDER BY occurred_at, id),"
        " '[]') FROM activity WHERE project_id = :id AND action = 'project.rag_changed'",
        id=project,
    )
    return rows


async def disclosure(world: World) -> int:
    return int(await value(world.engine, "SELECT value FROM disclosure_revision"))


async def access_rows(world: World, pos: int) -> int:
    """The count of `access.changed` outbox rows after `pos`."""
    count = await value(
        world.engine,
        "SELECT count(*) FROM outbox WHERE pos > :pos AND event_type = 'access.changed'",
        pos=pos,
    )
    return int(count)


async def rate(browser: Browser, project: uuid.UUID, *ratings: str) -> int:
    """Set each rating in turn with the current revision. Return the last revision."""
    revision = int((await rag_state_of(browser, project))["revision"])
    for rating in ratings:
        result = await put_rag(browser, project, rating, f"Reason for {rating}", revision)
        assert result.status == 200, result.body
        revision = int(result.json()["revision"])
    return revision


async def rag_state_of(browser: Browser, project: uuid.UUID) -> dict[str, Any]:
    found = await read_project(browser, project)
    assert found.status == 200, found.body
    body: dict[str, Any] = found.json()
    return body
