"""Increment 2 Gap cases of project creation -- packet 078 (DEC-50.7, test-only).

AT-01.3 (C, SC-02, KB-01): a new project has a board with four empty columns. AT-01.7 (C, AC-05,
PR-01): a project that an administrator creates is in the combined project list. AT-98.11 and
AT-98.13 (C, KX-02, DEC-27): projects created through the API have unique display IDs, and the
display numbers increase in creation order.
"""

from __future__ import annotations

import re
from typing import Any

from fastapi import FastAPI

from access_support import World, get, value
from detail_support import PLATFORM
from identity_support import Browser
from task_support import (
    BOARD_KEYS,
    COLUMN_KEYS,
    STATES,
    board,
    create_project,
    create_task,
)

PROJECT_ID = re.compile(r"^P-([1-9][0-9]*)$")


async def _every_project(browser: Browser) -> list[dict[str, Any]]:
    """Every item of the combined project list, over all pages."""
    items: list[dict[str, Any]] = []
    query = "limit=2"
    while True:
        result = await get(browser, "/api/v1/projects", query)
        assert result.status == 200, result.body
        page = result.json()
        items += page["items"]
        if page["next_cursor"] is None:
            return items
        query = f"limit=2&cursor={page['next_cursor']}"


# AT-01.3: the board of a project that was just created through the API has the four columns
# in the fixed order, each empty with a total of 0. Adversarial: a task in another project does
# not appear on the new board.
async def test_at01_3_new_project_has_four_empty_columns(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    other = await create_project(owner, "Busy")
    assert (await create_task(owner, PLATFORM, other["id"], "Elsewhere")).status == 201
    created = await create_project(owner, "Fresh start")
    result = await board(owner, created["id"])
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == BOARD_KEYS
    assert body["project"] == {
        "id": created["id"],
        "display_id": created["display_id"],
        "name": "Fresh start",
        "archived": False,  # packet 167
    }
    assert [each["status"] for each in body["columns"]] == STATES
    for each in body["columns"]:
        assert set(each) == COLUMN_KEYS
        assert (each["items"], each["total"], each["next_cursor"]) == ([], 0, None)


# AT-01.7: an administrator creates a project, then reads the combined project list. The project
# is in it once, with the administrator as owner. It is also in the list of another user.
async def test_at01_7_administrator_project_in_combined_list(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await create_project(admin, "Admin launch")
    listed = [item for item in await _every_project(admin) if item["id"] == created["id"]]
    assert len(listed) == 1
    (item,) = listed
    assert (item["name"], item["display_id"]) == ("Admin launch", created["display_id"])
    assert item["owner"]["id"] == str(world.users["admin"])
    others = await _every_project(await world.browser(app, "contributor"))
    assert created["id"] in [entry["id"] for entry in others]


# AT-98.11 and AT-98.13: several projects created through the API, by different users. Each
# display ID has the form P-n, the IDs are unique, and the numbers increase in creation order.
# The stored display numbers match the answers.
async def test_at98_11_13_project_display_ids_through_api(app: FastAPI, world: World) -> None:
    creators = ["owner", "admin", "contributor", "owner", "stranger"]
    created = []
    for index, name in enumerate(creators):
        browser = await world.browser(app, name)
        created.append(await create_project(browser, f"Numbered {index}"))
    display_ids = [project["display_id"] for project in created]
    assert len(set(display_ids)) == len(display_ids)
    numbers = []
    for display_id in display_ids:
        match = PROJECT_ID.match(display_id)
        assert match is not None, display_id
        numbers.append(int(match.group(1)))
    assert numbers == sorted(numbers)
    assert all(later > earlier for earlier, later in zip(numbers, numbers[1:], strict=False))
    for project, number in zip(created, numbers, strict=True):
        stored = await value(
            world.engine, "SELECT display_number FROM project WHERE id = :id", id=project["id"]
        )
        assert stored == number
    # adversarial: no fixture project shares a number with a new project
    clash = await value(
        world.engine,
        "SELECT count(*) FROM project GROUP BY display_number HAVING count(*) > 1 LIMIT 1",
    )
    assert clash is None
