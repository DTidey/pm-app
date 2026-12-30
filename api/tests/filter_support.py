"""Helpers for the board filter and My tasks tests -- packet 024-my-tasks-filters."""

from __future__ import annotations

import uuid
from typing import Any
from urllib.parse import quote

from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, get, run
from asgi_client import Result
from identity_support import Browser
from task_support import board, column, create_task

PEOPLE_KEYS = {"items", "total", "next_cursor"}
MY_TASK_KEYS = {"id", "display_id", "title", "status", "team", "project"}
MY_TASK_KEYS = MY_TASK_KEYS | {"archive_labels"}  # packet 157 (D-06)
MY_PAGE_KEYS = {"items", "total", "next_cursor"}
OPTION_KEYS = {"teams", "projects"}


async def new_card(
    browser: Browser, team: uuid.UUID, project: uuid.UUID | str | None, title: str
) -> dict[str, Any]:
    result = await create_task(browser, team, project, title)
    assert result.status == 201, result.body
    created: dict[str, Any] = result.json()
    return created


async def assign_rows(world: World, task_id: uuid.UUID | str, *names: str) -> None:
    """Stored assignments written on the owner role, also for people who are not eligible (an
    old assignment of a person who lost access, ON-02)."""
    for name in names:
        await run(
            world.engine,
            "INSERT INTO task_assignment (task_id, user_id, created_by) VALUES (:t, :u, :u)",
            t=uuid.UUID(str(task_id)),
            u=world.users[name],
        )


async def set_state(engine: AsyncEngine, task_id: uuid.UUID | str, state: str) -> None:
    await run(
        engine,
        "UPDATE task SET workflow_state = :s WHERE id = :id",
        s=state,
        id=uuid.UUID(str(task_id)),
    )


def q(text: str) -> str:
    return f"q={quote(text, safe='')}"


async def filtered(browser: Browser, project: uuid.UUID | str, query: str) -> Result:
    return await board(browser, project, query)


def all_titles(body: dict[str, Any]) -> list[str]:
    """The titles of every column, in column order."""
    return [card["title"] for state in body["columns"] for card in state["items"]]


def totals(body: dict[str, Any]) -> dict[str, int]:
    return {state["status"]: state["total"] for state in body["columns"]}


def todo_titles(body: dict[str, Any]) -> list[str]:
    return [card["title"] for card in column(body, "todo")["items"]]


async def people(browser: Browser, project: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/projects/{project}/board/people", query)


async def my_tasks(browser: Browser, query: str = "") -> Result:
    return await get(browser, "/api/v1/my-tasks", query)


async def my_options(browser: Browser) -> Result:
    return await get(browser, "/api/v1/my-tasks/filter-options")


def my_titles(body: dict[str, Any]) -> list[str]:
    return [item["title"] for item in body["items"]]
