"""Board Sort by on standard fields -- packet 017 AC7.

KX-11 (C, DEC-24), ARCHITECTURE.md 5.3 (C, DEC-31.4; the ICU root collation is P). AT-97 (C,
standard-field bullets). The sort is a request parameter only: the server stores nothing.
Packet 049 (DEC-47.6) adds AT-139: Move to while sorted, then the sort is cleared.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from identity_support import Browser
from pm.operator.access_fixture import team_id
from task_support import (
    board,
    board_order,
    column,
    column_page,
    create_project,
    create_task,
    move,
    titles,
)

PLATFORM = team_id("Platform")
# Lowercase letters only, so the ICU root order and the Python order agree. "Apple" and "apple"
# are equal under the case-insensitive sort and break the tie on id.
TITLES = ["banana", "Apple", "cherry", "apple", "date"]
BASE = datetime.datetime(2026, 11, 1, 9, 0, tzinfo=datetime.UTC)
# Hours after BASE. Two ties on each timestamp.
ENTERED = {"banana": 5, "Apple": 1, "cherry": 5, "apple": 3, "date": 1}
UPDATED = {"banana": 2, "Apple": 2, "cherry": 4, "apple": 0, "date": 4}
SORTS = [
    ("manual", "asc"),
    ("task_id", "asc"),
    ("task_id", "desc"),
    ("title", "asc"),
    ("title", "desc"),
    ("state_entered_at", "asc"),
    ("state_entered_at", "desc"),
    ("updated_at", "asc"),
    ("updated_at", "desc"),
]


async def _project(app: FastAPI, world: World) -> tuple[Browser, str]:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Sorting"))["id"]
    for title in TITLES:
        assert (await create_task(owner, PLATFORM, project, title)).status == 201
    for title in TITLES:
        await run(
            world.engine,
            "UPDATE task SET state_entered_at = :entered, updated_at = :updated"
            " WHERE title = :title AND project_id = :project",
            entered=BASE + datetime.timedelta(hours=ENTERED[title]),
            updated=BASE + datetime.timedelta(hours=UPDATED[title]),
            title=title,
            project=uuid.UUID(project),
        )
    return owner, project


async def _expected(world: World, project: str, sort: str, direction: str) -> list[str]:
    """The KX-11 order computed in Python: the key in its direction, ties on id ascending."""
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT json_agg(json_build_object('id', id, 'title', title, 'n', display_number,"
        " 'rank', project_board_rank, 'entered', state_entered_at, 'updated', updated_at))"
        " FROM task WHERE project_id = :p",
        p=uuid.UUID(project),
    )
    keys = {
        "manual": lambda r: r["rank"],
        "task_id": lambda r: r["n"],
        "title": lambda r: r["title"].lower(),
        "state_entered_at": lambda r: datetime.datetime.fromisoformat(r["entered"]),
        "updated_at": lambda r: datetime.datetime.fromisoformat(r["updated"]),
    }
    ordered = sorted(rows, key=lambda r: uuid.UUID(r["id"]))
    ordered.sort(key=keys[sort], reverse=direction == "desc")  # stable: ties keep id order
    return [row["title"] for row in ordered]


def _titles(body: dict[str, Any]) -> list[str]:
    return [card["title"] for card in column(body, "todo")["items"]]


# AC7 (KX-11, AT-97): each standard option, ascending and descending, with ties on id, on the
# board and on the column route
@pytest.mark.parametrize(("sort", "direction"), SORTS)
async def test_sort_options(app: FastAPI, world: World, sort: str, direction: str) -> None:
    owner, project = await _project(app, world)
    expected = await _expected(world, project, sort, direction)
    query = f"sort={sort}&dir={direction}"
    result = await board(owner, project, query)
    assert result.status == 200, result.body
    assert _titles(result.json()) == expected
    page = await column_page(owner, project, "todo", query)
    assert [card["title"] for card in page.json()["items"]] == expected


# AC7 (KX-11): title sorting is case-insensitive: "Apple" and "apple" tie and keep id order in
# both directions
async def test_title_is_case_insensitive(app: FastAPI, world: World) -> None:
    owner, project = await _project(app, world)
    ascending = _titles((await board(owner, project, "sort=title&dir=asc")).json())
    descending = _titles((await board(owner, project, "sort=title&dir=desc")).json())
    assert ascending[:2] == ["Apple", "apple"]  # Apple was created first
    assert descending[-2:] == ["Apple", "apple"]


# AC7 (KX-11, AT-97): manual order is the default. Clearing the sort returns the manual order
# unchanged. The server stores nothing: a new request without a sort shows the manual order.
async def test_default_and_cleared_sort(app: FastAPI, world: World) -> None:
    owner, project = await _project(app, world)
    manual = _titles((await board(owner, project)).json())
    assert manual == TITLES  # creation order: the bottom of To Do each time
    assert _titles((await board(owner, project, "sort=title&dir=desc")).json()) != manual
    assert _titles((await board(owner, project, "sort=manual")).json()) == manual
    other = await world.browser(app, "contributor")
    assert _titles((await board(other, project)).json()) == manual


# AC7 (KX-11): sorting needs only board read access (AC-08 note 15). It changes no row.
async def test_sort_changes_nothing(app: FastAPI, world: World) -> None:
    owner, project = await _project(app, world)
    before = await value(world.engine, "SELECT json_agg(t ORDER BY id) FROM task t")
    for sort, direction in SORTS:
        assert (await board(owner, project, f"sort={sort}&dir={direction}")).status == 200
    assert await value(world.engine, "SELECT json_agg(t ORDER BY id) FROM task t") == before


# AC7 adversarial: an unknown sort or direction, manual order with desc, and a custom-field style
# key give 422 on both routes, without echoing the value
@pytest.mark.parametrize(
    "query",
    ["sort=evil", "sort=rank", "dir=sideways", "sort=manual&dir=desc", "dir=desc", "sort=f_x1"],
)
async def test_adversarial_sort_values(app: FastAPI, world: World, query: str) -> None:
    owner, project = await _project(app, world)
    for result in (
        await board(owner, project, query),
        await column_page(owner, project, "todo", query),
    ):
        assert result.status == 422, query
        assert b"evil" not in result.body and b"sideways" not in result.body


# Packet 049 AC6 (KX-10, KX-11, AT-139 bullets 2 to 4): while the board is sorted by title, Move
# to (no position, as the board sends it) puts the card at the bottom of Blocked on both boards.
# The sorted board shows it in title order. With the sort cleared, the manual order shows it last.
async def test_move_to_while_sorted_then_clear(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Sorted move"))["id"]
    for title in ("mike", "yankee", "alpha"):
        assert (await create_task(owner, PLATFORM, project, title)).status == 201
    shown = (await board(owner, project, "sort=title&dir=asc")).json()
    cards = {card["title"]: card for card in column(shown, "todo")["items"]}
    assert list(cards) == ["alpha", "mike", "yankee"]
    for title in ("yankee", "mike", "alpha"):  # the manual Blocked order is not the title order
        assert (await move(owner, cards[title], "blocked")).status == 200
    assert titles((await board(owner, project, "sort=title&dir=asc")).json(), "blocked") == [
        "alpha",
        "mike",
        "yankee",
    ]
    assert titles((await board(owner, project)).json(), "blocked") == ["yankee", "mike", "alpha"]
    assert (await board_order(world.engine, "team", PLATFORM, "blocked"))[-1] == "alpha"
