"""Helpers for the task detail, edit, assignee and activity tests -- packet 019-task-detail."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import get, run, value
from asgi_client import Result
from identity_support import Browser
from pm.operator.access_fixture import project_id, team_id
from task_support import create_task, write_headers

PLATFORM, DATA, LEGACY = team_id("Platform"), team_id("Data"), team_id("Legacy")
INTRANET, RESEARCH = project_id("Intranet refresh"), project_id("Research pipeline")
FINANCE, BOARD_PACK = project_id("Finance review"), project_id("Board pack")
OLD_PILOT, PRIVATE = project_id("Old pilot"), project_id("Private budget")

USER_REF_KEYS = {"id", "name"}
DETAIL_KEYS = {
    "id",
    "display_id",
    "title",
    "description",
    "status",
    "archived",
    "project",
    "team",
    "assignees",
    "detail_revision",
    "workflow_revision",
    "scope_revision",
    "change_revision",  # packet 030 (DEC-45.9)
    "updated_by",  # packet 030 (DEC-45.9)
    "custom_fields",  # packet 086 (CF-06, KX-07)
    "archive_labels",  # packet 157 (D-06)
}
ENTRY_KEYS = {"id", "occurred_at", "action", "actor"}
ENTRY_FIELDS = {
    "task.created": {"state", "team", "project"},
    "task.workflow_changed": {"from_state", "to_state"},
    "task.edited": {"fields"},
    "task.team_changed": {"from_team", "to_team"},
    "task.project_changed": {"from_project", "to_project"},  # packet 043
    "task.assignee_added": {"assignee"},
    "task.assignee_removed": {"assignee"},
    "task.custom_values_changed": {"changes"},  # packet 086
    "task.custom_values_removed": {"project"},  # packet 086 (CF-17)
    "task.archived": set(),  # packet 157 (ACT-01)
    "task.restored": set(),
}
IF_MATCH_REQUIRED = {
    "type": "if_match_required",
    "title": "Send If-Match with the detail revision.",
    "status": 428,
}


async def new_task(
    browser: Browser,
    team: uuid.UUID = PLATFORM,
    project: uuid.UUID | None = INTRANET,
    title: str = "Detail",
) -> dict[str, Any]:
    result = await create_task(browser, team, project, title)
    assert result.status == 201, result.body
    created: dict[str, Any] = result.json()
    return created


async def read_task(browser: Browser, task_id: uuid.UUID | str) -> Result:
    return await get(browser, f"/api/v1/tasks/{task_id}")


async def patch_task(
    browser: Browser,
    task_id: uuid.UUID | str,
    body: dict[str, Any],
    if_match: str | int | None = 1,
) -> Result:
    """PATCH with `If-Match: "<n>"` for an int, the raw value for a string, none for None."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    encoded = json.dumps(body).encode()
    return await browser.send("PATCH", f"/api/v1/tasks/{task_id}", headers=headers, body=encoded)


async def assign(browser: Browser, task_id: uuid.UUID | str, user_id: uuid.UUID | str) -> Result:
    body = json.dumps({"user_id": str(user_id)}).encode()
    path = f"/api/v1/tasks/{task_id}/assignees"
    return await browser.send("POST", path, headers=write_headers(browser), body=body)


async def unassign(browser: Browser, task_id: uuid.UUID | str, user_id: uuid.UUID | str) -> Result:
    path = f"/api/v1/tasks/{task_id}/assignees/{user_id}"
    return await browser.send("DELETE", path, headers=write_headers(browser), body=b"")


async def activity(browser: Browser, task_id: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/tasks/{task_id}/activity", query)


async def candidates(browser: Browser, task_id: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/tasks/{task_id}/assignee-candidates", query)


async def count(engine: AsyncEngine, sql: str, **params: Any) -> int:
    return int(await value(engine, sql, **params))


async def notifications(engine: AsyncEngine, task_id: uuid.UUID | str) -> list[dict[str, Any]]:
    rows = await value(
        engine,
        "SELECT coalesce(json_agg(row_to_json(n) ORDER BY n.created_at, n.id), '[]')"
        " FROM notification n WHERE task_id = :id",
        id=uuid.UUID(str(task_id)),
    )
    found: list[dict[str, Any]] = rows
    return found


async def events(engine: AsyncEngine, task_id: uuid.UUID | str) -> list[dict[str, Any]]:
    """The activity rows of a task, oldest first, read on the owner role."""
    rows = await value(
        engine,
        "SELECT coalesce(json_agg(row_to_json(a) ORDER BY a.occurred_at, a.id), '[]')"
        " FROM activity a WHERE task_id = :id",
        id=uuid.UUID(str(task_id)),
    )
    found: list[dict[str, Any]] = rows
    return found


async def assigned_names(engine: AsyncEngine, task_id: uuid.UUID | str) -> list[str]:
    """Packet 049: the stored assignees of a task by name, read on the owner role."""
    names: list[str] = await value(
        engine,
        "SELECT coalesce(json_agg(u.name ORDER BY u.name), '[]') FROM task_assignment a"
        ' JOIN "user" u ON u.id = a.user_id WHERE a.task_id = :id',
        id=uuid.UUID(str(task_id)),
    )
    return names


async def team_names(engine: AsyncEngine, user_id: uuid.UUID) -> list[str]:
    """Packet 049: the teams of a user by name, read on the owner role."""
    names: list[str] = await value(
        engine,
        "SELECT coalesce(json_agg(t.name ORDER BY t.name), '[]') FROM team_membership m"
        " JOIN team t ON t.id = m.team_id WHERE m.user_id = :id",
        id=user_id,
    )
    return names


async def add_member(engine: AsyncEngine, team: uuid.UUID, user_id: uuid.UUID) -> None:
    await run(
        engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=team,
        u=user_id,
    )
