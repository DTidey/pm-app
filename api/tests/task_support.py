"""Helpers for the demo slice tests -- packet 012-demo-write-api.

Writes go through the API with the CSRF headers of packet 007. `insert_task()` writes a task
row directly on the owner role, for selector tests and states that no endpoint sets yet.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

import fake_issuer
from access_support import get, run, value
from asgi_client import Result
from identity_support import USER_MARKER, Browser
from pm.auth.tokens import csrf_token

# The exact keys of each new schema (AC12). No rank, ever.
CARD_KEYS = {"id", "display_id", "title", "team", "status", "workflow_revision", "scope_revision"}
TASK_KEYS = CARD_KEYS | {"description", "project", "detail_revision"}
BOARD_KEYS = {"project", "columns", "done_window"}
COLUMN_KEYS = {"status", "items", "total"}
DONE_WINDOW_KEYS = {"scope", "cutoff", "recent_total", "all_total"}
STATES = ["todo", "in_progress", "blocked", "done"]
NOT_FOUND = {"type": "not_found", "title": "The record was not found.", "status": 404}
FORBIDDEN = {"type": "forbidden", "title": "The action is not allowed.", "status": 403}
INVALID_REFERENCE = {
    "type": "invalid_reference",
    "title": "A referenced record is not available.",
    "status": 422,
}


def write_headers(browser: Browser) -> dict[str, str]:
    token = browser.session_token
    assert token is not None
    return {
        "origin": fake_issuer.ORIGIN,
        "x-pm-csrf-token": csrf_token(token),
        "content-type": "application/json",
        **USER_MARKER,
    }


async def post(browser: Browser, path: str, body: dict[str, Any]) -> Result:
    return await browser.send(
        "POST", path, headers=write_headers(browser), body=json.dumps(body).encode()
    )


async def create_project(browser: Browser, name: str = "Demo", **fields: Any) -> dict[str, Any]:
    result = await post(browser, "/api/v1/projects", {"name": name, **fields})
    assert result.status == 201, result.body
    created: dict[str, Any] = result.json()
    return created


async def create_task(
    browser: Browser,
    team_id: uuid.UUID,
    project_id: uuid.UUID | str | None = None,
    title: str = "Task",
) -> Result:
    body: dict[str, Any] = {"title": title, "team_id": str(team_id)}
    if project_id is not None:
        body["project_id"] = str(project_id)
    return await post(browser, "/api/v1/tasks", body)


async def move(browser: Browser, card: dict[str, Any], status: str, **overrides: Any) -> Result:
    body = {
        "status": status,
        "expected_workflow_revision": card["workflow_revision"],
        "expected_scope_revision": card["scope_revision"],
        **overrides,
    }
    return await post(browser, f"/api/v1/tasks/{card['id']}/move", body)


async def board(browser: Browser, project_id: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/projects/{project_id}/board", query)


def column(board_body: dict[str, Any], status: str) -> dict[str, Any]:
    found: list[dict[str, Any]] = [c for c in board_body["columns"] if c["status"] == status]
    (only,) = found
    return only


def titles(board_body: dict[str, Any], status: str) -> list[str]:
    return [card["title"] for card in column(board_body, status)["items"]]


async def insert_task(
    engine: AsyncEngine,
    team_id: uuid.UUID,
    project_id: uuid.UUID | None,
    *,
    title: str = "Row",
    state: str = "todo",
    rank: str = "a0",
    created_by: uuid.UUID,
) -> uuid.UUID:
    """A task row written on the owner role, outside the API."""
    task_id = uuid.uuid7()
    await run(
        engine,
        "INSERT INTO task (id, title, team_id, project_id, workflow_state, project_board_rank,"
        " team_board_rank, created_by, updated_by)"
        " VALUES (:id, :title, :team, :project, :state, :prank, :rank, :by, :by)",
        id=task_id,
        title=title,
        team=team_id,
        project=project_id,
        state=state,
        prank=rank if project_id is not None else None,
        rank=rank,
        by=created_by,
    )
    return task_id


async def task_row(engine: AsyncEngine, task_id: uuid.UUID | str) -> dict[str, Any]:
    row: dict[str, Any] = await value(
        engine, "SELECT row_to_json(t) FROM task t WHERE id = :id", id=uuid.UUID(str(task_id))
    )
    return row
