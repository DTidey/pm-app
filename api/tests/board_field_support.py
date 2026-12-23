"""Helpers for the board custom field filter and sort tests -- packet 097-field-filters-sort-api."""

from __future__ import annotations

import json
import uuid
from typing import Any

from access_support import World, get, run
from asgi_client import Result
from detail_support import PLATFORM, RESEARCH
from identity_support import Browser
from team_board_support import add
from value_support import field, option

# Validation answers of one query parameter (FastAPI's shape, `_validation_failed()` in main.py).
VALIDATION_KEYS = {"detail"}


async def put_values(world: World, task_id: uuid.UUID, values: dict[str, Any]) -> None:
    """Stored values written on the owner role, in the encoding of ARCHITECTURE.md 5.2."""
    await run(
        world.engine,
        "UPDATE task SET custom_values = CAST(:values AS jsonb) WHERE id = :id",
        values=json.dumps(values),
        id=task_id,
    )


async def card(
    world: World, title: str, values: dict[str, Any], *, project: uuid.UUID | None = RESEARCH
) -> uuid.UUID:
    """A To Do card of Platform with these values. The rank follows the creation order."""
    task_id = await add(world, PLATFORM, project, title, rank=f"a{uuid.uuid7().hex}")
    await put_values(world, task_id, values)
    return task_id


def cf(key: str, *values: str) -> str:
    return "&".join(f"cf.{key}={found}" for found in values)


def span(key: str, low: str | None = None, high: str | None = None) -> str:
    parts = []
    if low is not None:
        parts.append(f"cf.{key}.from={low}")
    if high is not None:
        parts.append(f"cf.{key}.to={high}")
    return "&".join(parts)


async def project_read(browser: Browser, query: str, project: uuid.UUID = RESEARCH) -> Result:
    return await get(browser, f"/api/v1/projects/{project}/board", query)


async def team_read(browser: Browser, query: str, team: uuid.UUID = PLATFORM) -> Result:
    return await get(browser, f"/api/v1/teams/{team}/board", query)


def todo(body: dict[str, Any]) -> list[str]:
    (column,) = [c for c in body["columns"] if c["status"] == "todo"]
    return [item["title"] for item in column["items"]]


async def project_todo(browser: Browser, query: str, project: uuid.UUID = RESEARCH) -> list[str]:
    result = await project_read(browser, query, project)
    assert result.status == 200, result.body
    return todo(result.json())


async def team_todo(browser: Browser, query: str) -> list[str]:
    result = await team_read(browser, query)
    assert result.status == 200, result.body
    return todo(result.json())


def is_validation(result: Result, name: str) -> bool:
    """A 422 validation answer that names the query parameter `name`."""
    if result.status != 422 or set(result.json()) != VALIDATION_KEYS:
        return False
    return any(error["loc"] == ["query", name] for error in result.json()["detail"])


def notice(body: dict[str, Any]) -> Any:
    return body["field_notice"]


# ---- The four-card setup of the filter tests (moved here in round 2) ----


TYPES = ["single_select", "multi_select", "person", "checkbox", "date", "number"]


async def all_fields(admin: Browser) -> dict[str, dict[str, Any]]:
    """One organisation task field of each filterable type, and one of each other type."""
    found = {name: await field(admin, name) for name in TYPES}
    for name in ("text", "long_text", "url"):
        found[name] = await field(admin, name)
    return found


async def seed_cards(app: Any, world: World) -> tuple[Browser, dict[str, dict[str, Any]]]:
    """Four Research cards of Platform: A, B and D hold values, C holds none."""
    admin = await world.browser(app, "admin")
    found = await all_fields(admin)
    high = {k: option(found[k], "High") for k in ("single_select", "multi_select")}
    low = {k: option(found[k], "Low") for k in ("single_select", "multi_select")}
    owner, contributor = str(world.users["owner"]), str(world.users["contributor"])
    key = {name: definition["key"] for name, definition in found.items()}
    await card(world, "A", {
        key["single_select"]: high["single_select"],
        key["multi_select"]: [high["multi_select"], low["multi_select"]],
        key["person"]: [owner],
        key["checkbox"]: True,
        key["date"]: "2026-01-10",
        key["number"]: 5,
        key["text"]: "Alpha",
    })  # fmt: skip
    await card(world, "B", {
        key["single_select"]: low["single_select"],
        key["multi_select"]: [low["multi_select"]],
        key["person"]: [contributor],
        key["checkbox"]: False,
        key["date"]: "2026-02-01",
        key["number"]: 10.5,
    })  # fmt: skip
    await card(world, "C", {})
    await card(world, "D", {
        key["single_select"]: high["single_select"],
        key["person"]: [contributor, owner],
        key["date"]: "2026-01-31",
        key["number"]: -3,
    })  # fmt: skip
    return await world.browser(app, "owner"), found


def key_of(found: dict[str, dict[str, Any]], name: str) -> str:
    return str(found[name]["key"])
