"""Helpers for the search tests -- packet 037-basic-search.

The rows get explicit display numbers in the 900000 range, far above the sequences, so the
FND-01 order can be checked against fixed IDs. The names and titles hold the word "zephyr",
which no fixture row holds.
"""

from __future__ import annotations

import uuid
from typing import Any

from access_support import World, get, run
from asgi_client import Result
from detail_support import DATA, FINANCE, INTRANET, LEGACY, OLD_PILOT, PLATFORM, PRIVATE
from filter_support import q
from identity_support import Browser

PAGE_KEYS = {"items", "total", "next_cursor"}
PROJECT_KEYS = {"type", "id", "display_id", "name"}
TASK_KEYS = {"type", "id", "display_id", "title", "status", "team", "project"}
TASK_KEYS = TASK_KEYS | {"archive_labels"}  # packet 157 (D-06)
PROJECT_KEYS = PROJECT_KEYS | {"archived"}  # packet 167 (D-06)
EMPTY = {"items": [], "total": 0, "next_cursor": None}


async def add_project(
    world: World,
    number: int,
    name: str,
    *,
    visibility: str = "organisation",
    archived: bool = False,
) -> uuid.UUID:
    project_id = uuid.uuid7()
    await run(
        world.engine,
        "INSERT INTO project (id, display_number, name, owner_id, visibility, archived,"
        " created_by, updated_by) VALUES (:id, :n, :name, :o, :v, :a, :o, :o)",
        id=project_id,
        n=number,
        name=name,
        o=world.users["owner"],
        v=visibility,
        a=archived,
    )
    return project_id


async def add_task(
    world: World,
    number: int,
    title: str,
    team: uuid.UUID = PLATFORM,
    project: uuid.UUID | None = INTRANET,
    *,
    archived: bool = False,
) -> uuid.UUID:
    task_id = uuid.uuid7()
    await run(
        world.engine,
        "INSERT INTO task (id, display_number, title, team_id, project_id, archived,"
        " project_board_rank, team_board_rank, created_by, updated_by)"
        " VALUES (:id, :n, :title, :team, :project, :a, :prank, 'a0', :by, :by)",
        id=task_id,
        n=number,
        title=title,
        team=team,
        project=project,
        a=archived,
        prank="a0" if project is not None else None,
        by=world.users["owner"],
    )
    return task_id


async def seed_search(world: World) -> dict[str, uuid.UUID]:
    """Visible to the Contributor: the first block. Hidden from the Contributor: the second
    block. Archived, so hidden from everyone: the third block."""
    rows = {
        "P-900104": await add_project(world, 900104, "Alpha zephyr"),
        "P-9001040": await add_project(world, 9001040, "Prefix zephyr"),
        "P-900106": await add_project(world, 900106, "Hall 900104"),
        "T-900104": await add_task(world, 900104, "Task zephyr exact"),
        "T-900105": await add_task(world, 900105, "Room 900104"),
        "T-9001042": await add_task(world, 9001042, "Prefix task zephyr"),
        "T-9001043": await add_task(world, 9001043, "Also 900104 zephyr", PLATFORM, None),
    }
    rows |= {
        "T-9001044": await add_task(world, 9001044, "Private zephyr", PLATFORM, PRIVATE),
        "T-9001045": await add_task(world, 9001045, "Data ops zephyr", DATA, None),
        "T-9001046": await add_task(world, 9001046, "Legacy ops zephyr", LEGACY, None),
        "T-9001047": await add_task(world, 9001047, "Finance zephyr", DATA, FINANCE),
        "P-9001047": await add_project(
            world, 9001047, "Restricted zephyr", visibility="restricted"
        ),
    }
    rows |= {
        "P-9001048": await add_project(world, 9001048, "Archived zephyr", archived=True),
        "T-9001049": await add_task(world, 9001049, "Archived task zephyr", archived=True),
        "T-90010410": await add_task(world, 90010410, "Old pilot zephyr", PLATFORM, OLD_PILOT),
    }
    return rows


async def search(browser: Browser, term: str, extra: str = "") -> Result:
    query = q(term) if not extra else f"{q(term)}&{extra}"
    return await get(browser, "/api/v1/search", query)


def ids(body: dict[str, Any]) -> list[str]:
    return [item["display_id"] for item in body["items"]]


async def found(browser: Browser, term: str) -> list[str]:
    result = await search(browser, term, "limit=200")
    assert result.status == 200, result.body
    body: dict[str, Any] = result.json()
    assert body["total"] == len(body["items"])
    return ids(body)


async def hits(browser: Browser, term: str) -> list[tuple[str, str]]:
    """Packet 049: like `found()`, but each hit keeps its task ID: (id, display_id)."""
    result = await search(browser, term, "limit=200")
    assert result.status == 200, result.body
    body: dict[str, Any] = result.json()
    assert body["total"] == len(body["items"])
    return [(item["id"], item["display_id"]) for item in body["items"]]
