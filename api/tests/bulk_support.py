"""Helpers for the bulk action tests -- packet 087 (I3-09, spec 065 section e)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import Any

from access_support import get
from asgi_client import Result
from identity_support import Browser
from task_support import post

PREVIEW, BULK = "/api/v1/tasks/bulk/preview", "/api/v1/tasks/bulk"


def team_body(task_ids: Iterable[Any], team_id: uuid.UUID) -> dict[str, Any]:
    return {
        "action": "change_team",
        "task_ids": [str(task_id) for task_id in task_ids],
        "team_id": str(team_id),
    }


def replace_body(
    task_ids: Iterable[Any], remove: uuid.UUID, add: uuid.UUID | None = None
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "action": "replace_assignee",
        "task_ids": [str(task_id) for task_id in task_ids],
        "remove_user_id": str(remove),
    }
    if add is not None:
        body["add_user_id"] = str(add)
    return body


async def preview(browser: Browser, body: dict[str, Any]) -> Result:
    return await post(browser, PREVIEW, body)


async def revisions_of(browser: Browser, body: dict[str, Any]) -> list[int]:
    """The `change_revision` of each task, from a preview that must pass."""
    result = await preview(browser, body)
    assert result.status == 200, result.body
    return [item["change_revision"] for item in result.json()["items"]]


async def bulk(
    browser: Browser, body: dict[str, Any], revisions: list[int] | None = None
) -> Result:
    """The bulk write with the revisions of a fresh preview, or with `revisions`."""
    if revisions is None:
        revisions = await revisions_of(browser, body)
    return await post(browser, BULK, {**body, "change_revisions": revisions})


def rejected(*items: tuple[int, str]) -> dict[str, Any]:
    """The `bulk_rejected` body with these (position, reason) items."""
    return {
        "type": "bulk_rejected",
        "title": "An item of the batch cannot change. Nothing changed.",
        "status": 422,
        "items": [{"position": position, "reason": reason} for position, reason in items],
    }


def stale(*positions: int) -> dict[str, Any]:
    return {
        "type": "bulk_stale",
        "title": "A task changed after the preview. Read the preview again.",
        "status": 409,
        "items": [{"position": position, "reason": "stale"} for position in positions],
    }


async def outstanding(browser: Browser, team_id: uuid.UUID, query: str = "") -> Result:
    return await get(browser, f"/api/v1/teams/{team_id}/outstanding-tasks", query)
