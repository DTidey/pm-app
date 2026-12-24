"""Helpers for the demo slice tests -- packet 012-demo-write-api.

Writes go through the API with the CSRF headers of packet 007. `insert_task()` writes a task
row directly on the owner role, for selector tests and states that no endpoint sets yet.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

import fake_issuer
from access_support import get, run, value
from asgi_client import Result
from identity_support import USER_MARKER, Browser
from pm.auth.tokens import csrf_token
from pm.modules.tasks.ranks import lock_columns

# The exact keys of each new schema (AC12). No rank, ever.
CARD_KEYS = {"id", "display_id", "title", "team", "status", "workflow_revision", "scope_revision"}
# Packet 019: every card lists its assignees (KX-02). The created task (TaskView) does not.
TASK_KEYS = CARD_KEYS | {"description", "project", "detail_revision"}
CARD_KEYS = CARD_KEYS | {"assignees"}
# Packet 096 (ON-03, DEC-52.9): every card has the handover flag.
CARD_KEYS = CARD_KEYS | {"needs_active_assignee"}
# Packet 102 (CF-06): a board card carries the values of the fields shown on cards. The write
# answers of a move and a reorder stay `TaskCard`.
BOARD_CARD_KEYS = CARD_KEYS | {"card_values"}
BOARD_KEYS = {"project", "columns", "done_window", "field_notice"}  # 097: field_notice
BOARD_KEYS = BOARD_KEYS | {"card_fields"}  # packet 102
COLUMN_KEYS = {"status", "items", "total", "next_cursor"}  # packet 017: next_cursor
COLUMN_PAGE_KEYS = COLUMN_KEYS | {"done_window", "field_notice"}  # 097: field_notice
COLUMN_PAGE_KEYS = COLUMN_PAGE_KEYS | {"card_fields"}  # packet 102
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


OVERLAP_TIMEOUT_SECONDS = 10


def force_move_overlap(monkeypatch: Any, parties: int = 2) -> list[str]:
    """Make concurrent moves overlap (round 2). Each move waits at a barrier after it read the
    task and locked the project, before the board column locks. So every move reads the same
    revision before any of them locks. The barrier has a timeout, so a test cannot hang.

    Returns the list of arrivals. A move appends to it when it passes the barrier.
    """
    barrier = asyncio.Barrier(parties)
    arrivals: list[str] = []
    original = lock_columns

    async def lock_after_barrier(connection: Any, columns: Any) -> None:
        async with asyncio.timeout(OVERLAP_TIMEOUT_SECONDS):
            await barrier.wait()
        arrivals.append("passed")
        await original(connection, columns)

    monkeypatch.setattr("pm.modules.tasks.service.lock_columns", lock_after_barrier)
    return arrivals


# ---- Packet 017-board-order: reorder, column pages and the board orders ----

REORDER_CONFLICT_KEYS = {"type", "title", "status", "current"}
INVALID_CURSOR = {"type": "invalid_cursor", "title": "The cursor is not valid.", "status": 400}
COLUMN_CHANGED = {
    "type": "column_changed",
    "title": "The column changed. Reload it.",
    "status": 409,
}


async def reorder(
    browser: Browser, task_id: uuid.UUID | str, column: str = "todo", **body: Any
) -> Result:
    """POST the reorder. `body` holds `before_id`, `after_id` or `to`, and can set `board`."""
    payload = {"board": "project", "column": column}
    payload.update({key: str(item) for key, item in body.items()})
    return await post(browser, f"/api/v1/tasks/{task_id}/reorder", payload)


async def column_page(
    browser: Browser, project_id: uuid.UUID | str, status: str, query: str = ""
) -> Result:
    return await get(browser, f"/api/v1/projects/{project_id}/board/columns/{status}", query)


async def board_order(
    engine: AsyncEngine, board: str, scope: uuid.UUID | str, state: str
) -> list[str]:
    """The titles of a whole board column in (rank, id) order, read on the owner role."""
    rank, scope_column = (
        ("project_board_rank", "project_id")
        if board == "project"
        else ("team_board_rank", "team_id")
    )
    titles_in_order: list[str] | None = await value(
        engine,
        f"SELECT json_agg(title ORDER BY {rank}, id) FROM task"  # nosec B608 - constant names
        f" WHERE {scope_column} = :scope AND workflow_state = :state",
        scope=uuid.UUID(str(scope)),
        state=state,
    )
    return titles_in_order or []
