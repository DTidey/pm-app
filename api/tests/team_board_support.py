"""Helpers for the team board tests -- packet 075-team-board-read-api."""

from __future__ import annotations

import uuid
from typing import Any

from access_support import World, get
from asgi_client import Result
from identity_support import Browser
from task_support import BOARD_CARD_KEYS, insert_task

TEAM_BOARD_KEYS = {"team", "columns", "done_window", "field_notice"}  # 097: field_notice
TEAM_BOARD_KEYS = TEAM_BOARD_KEYS | {"card_fields"}  # packet 102
TEAM_CARD_KEYS = BOARD_CARD_KEYS | {"project"}  # packet 102: with `card_values`
PROJECT_REF_KEYS = {"id", "display_id", "name"}


async def team_board(browser: Browser, team: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/teams/{team}/board", query)


async def team_column(
    browser: Browser, team: uuid.UUID | str, status: str, query: str = ""
) -> Result:
    return await get(browser, f"/api/v1/teams/{team}/board/columns/{status}", query)


async def team_people(browser: Browser, team: uuid.UUID | str, query: str = "") -> Result:
    return await get(browser, f"/api/v1/teams/{team}/board/people", query)


async def team_projects(browser: Browser, team: uuid.UUID | str) -> Result:
    return await get(browser, f"/api/v1/teams/{team}/board/projects")


async def team_boards(browser: Browser) -> Result:
    return await get(browser, "/api/v1/team-boards")


async def add(
    world: World,
    team: uuid.UUID,
    project: uuid.UUID | None,
    title: str,
    *,
    state: str = "todo",
    rank: str = "a0",
) -> uuid.UUID:
    """A task row on the owner role. `rank` sets both board ranks."""
    return await insert_task(
        world.engine,
        team,
        project,
        title=title,
        state=state,
        rank=rank,
        created_by=world.users["admin"],
    )


def cards(body: dict[str, Any], status: str = "todo") -> list[dict[str, Any]]:
    found = [c for c in body["columns"] if c["status"] == status]
    (only,) = found
    items: list[dict[str, Any]] = only["items"]
    return items


def card_titles(body: dict[str, Any], status: str = "todo") -> list[str]:
    return [card["title"] for card in cards(body, status)]


def every_title(body: dict[str, Any]) -> set[str]:
    return {card["title"] for column in body["columns"] for card in column["items"]}


def totals(body: dict[str, Any]) -> dict[str, int]:
    return {column["status"]: column["total"] for column in body["columns"]}


def project_names(body: dict[str, Any]) -> list[str]:
    return [item["name"] for item in body["items"]]
