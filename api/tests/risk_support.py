"""Helpers for the risk/issue tests -- packet 159 (spec 147 section b)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, get, value
from asgi_client import Result
from identity_support import Browser
from outbox_support import highest_pos, outbox_after
from task_support import write_headers


def _headers(browser: Browser, if_match: str | int | None) -> dict[str, str]:
    """`If-Match: "<n>"` for an int, the raw value for a string, none for None."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    return headers


async def _send(
    browser: Browser, method: str, path: str, body: dict[str, Any], if_match: Any = None
) -> Result:
    headers = _headers(browser, if_match)
    return await browser.send(method, path, headers=headers, body=json.dumps(body).encode())


async def create(
    browser: Browser, project: uuid.UUID | str, kind: str = "risk", **fields: Any
) -> Result:
    body = {"kind": kind, "title": "Supplier delay", **fields}
    return await _send(browser, "POST", f"/api/v1/projects/{project}/risks-issues", body)


async def create_body(browser: Browser, project: uuid.UUID | str, body: dict[str, Any]) -> Result:
    """POST a raw body, for the validation tests."""
    return await _send(browser, "POST", f"/api/v1/projects/{project}/risks-issues", body)


async def created(
    browser: Browser, project: uuid.UUID | str, kind: str = "risk", **fields: Any
) -> dict[str, Any]:
    """Create and return the risk/issue."""
    result = await create(browser, project, kind, **fields)
    assert result.status == 201, result.body
    found: dict[str, Any] = result.json()
    return found


async def patch(
    browser: Browser, risk: uuid.UUID | str, body: dict[str, Any], if_match: Any = 1
) -> Result:
    return await _send(browser, "PATCH", f"/api/v1/risks-issues/{risk}", body, if_match)


async def withdraw(
    browser: Browser, risk: uuid.UUID | str, reason: Any = "Wrong project", if_match: Any = 1
) -> Result:
    body = {} if reason is None else {"reason": reason}
    return await _send(browser, "POST", f"/api/v1/risks-issues/{risk}/withdraw", body, if_match)


async def restore(browser: Browser, risk: uuid.UUID | str, reason: Any = "Reviewed") -> Result:
    body = {} if reason is None else {"reason": reason}
    return await _send(browser, "POST", f"/api/v1/risks-issues/{risk}/restore", body)


async def read(browser: Browser, risk: uuid.UUID | str) -> Result:
    return await get(browser, f"/api/v1/risks-issues/{risk}")


async def register(browser: Browser, project: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/projects/{project}/risks-issues", query)


async def revisions(browser: Browser, risk: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/risks-issues/{risk}/revisions", query)


async def history(browser: Browser, risk: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/risks-issues/{risk}/history", query)


async def candidates(browser: Browser, project: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/projects/{project}/responsible-candidates", query)


async def risk_row(world: World, risk: uuid.UUID | str) -> dict[str, Any] | None:
    row: dict[str, Any] | None = await value(
        world.engine, "SELECT row_to_json(r) FROM risk_issue r WHERE id = :id", id=risk
    )
    return row


async def risk_rows(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(row_to_json(r) ORDER BY id), '[]') FROM risk_issue r"
        " WHERE project_id = :id",
        id=project,
    )
    return rows


async def revision_rows(world: World, risk: uuid.UUID | str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('kind', kind, 'title', title, 'description',"
        " description, 'action_notes', action_notes, 'reason', reason, 'actor_id', actor_id)"
        " ORDER BY occurred_at, id), '[]') FROM risk_issue_revision WHERE risk_issue_id = :id",
        id=risk,
    )
    return rows


async def history_rows(world: World, risk: uuid.UUID | str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('action', action, 'audience', audience,"
        " 'project_id', project_id, 'details', details) ORDER BY occurred_at, id), '[]')"
        " FROM activity WHERE risk_issue_id = :id",
        id=risk,
    )
    return rows


async def disclosure(world: World) -> int:
    return int(await value(world.engine, "SELECT value FROM disclosure_revision"))


async def before_write(world: World) -> tuple[int, int]:
    """The outbox position and the disclosure revision before a refused write."""
    return await highest_pos(world.engine), await disclosure(world)


async def assert_no_write(world: World, before: tuple[int, int]) -> None:
    """A refused write: no outbox row and the same disclosure revision."""
    pos, revision = before
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision
