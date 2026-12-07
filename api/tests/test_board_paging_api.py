"""Load more and the column paging guarantees -- packet 017 AC8, AC9 and AC11.

KX-04 (C) and its paging guarantees (C, DEC-04), KX-05 (C), ARCHITECTURE.md 5.3 "Pagination"
(C, DEC-31.4): per-column keyset paging with an encrypted and authenticated cursor that binds
the board, the column, the sort, the direction and the actor. AT-97 (paging bullet).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from identity_support import Browser
from pm.common.sealing import CursorSealer
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    COLUMN_CHANGED,
    COLUMN_PAGE_KEYS,
    FORBIDDEN,
    INVALID_CURSOR,
    NOT_FOUND,
    board,
    column,
    column_page,
    create_project,
    create_task,
    move,
    reorder,
)

PLATFORM = team_id("Platform")
SORTS = [
    "sort=manual",
    "sort=task_id&dir=asc",
    "sort=task_id&dir=desc",
    "sort=title&dir=asc",
    "sort=title&dir=desc",
    "sort=state_entered_at&dir=asc",
    "sort=state_entered_at&dir=desc",
    "sort=updated_at&dir=asc",
    "sort=updated_at&dir=desc",
]


async def _project(app: FastAPI, world: World, count: int = 7) -> tuple[Browser, str, list[Any]]:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Paging"))["id"]
    cards = []
    for index in range(count):
        # Repeated titles give ties under the title sort.
        result = await create_task(owner, PLATFORM, project, f"Card {index % 3}")
        assert result.status == 201
        cards.append(result.json())
    return owner, project, cards


async def _page_through(
    browser: Browser, project: str, status: str, query: str, limit: int
) -> tuple[list[str], int]:
    """Every page of a column with Load more. Returns the card IDs and the number of pages."""
    first = await board(browser, project, f"{query}&limit={limit}")
    assert first.status == 200, first.body
    page = column(first.json(), status)
    ids = [card["id"] for card in page["items"]]
    pages = 1
    while page["next_cursor"] is not None:
        result = await column_page(
            browser, project, status, f"{query}&limit={limit}&cursor={page['next_cursor']}"
        )
        assert result.status == 200, result.body
        page = result.json()
        assert set(page) == COLUMN_PAGE_KEYS
        ids += [card["id"] for card in page["items"]]
        pages += 1
    return ids, pages


# AC8 (KX-04, AT-97): with unchanged data, paging returns each card exactly once, in the order of
# a single read, under every sort. The last page has no cursor.
@pytest.mark.parametrize("query", SORTS)
async def test_each_card_once(app: FastAPI, world: World, query: str) -> None:
    owner, project, cards = await _project(app, world)
    whole = column((await board(owner, project, f"{query}&limit=200")).json(), "todo")
    assert whole["next_cursor"] is None
    expected = [card["id"] for card in whole["items"]]
    ids, pages = await _page_through(owner, project, "todo", query, 3)
    assert ids == expected
    assert len(set(ids)) == len(cards) == whole["total"]
    assert pages == 3


# AC8 (KX-04): limit=1 pages one card at a time
async def test_limit_one(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world, 4)
    ids, pages = await _page_through(owner, project, "todo", "sort=manual", 1)
    assert ids == [card["id"] for card in cards]
    assert pages == 4


# AC8 (KX-05): the Done column pages within its window. done=recent keeps the cutoff of the first
# page, and done=all pages through every Done task.
async def test_done_scopes(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world, 6)
    for card in cards:
        assert (await move(owner, card, "done")).status == 200
    old = [uuid.UUID(card["id"]) for card in cards[:2]]
    await run(world.engine, "UPDATE task SET state_entered_at = now() - interval '40 days'"
              " WHERE id = ANY(:ids)", ids=old)  # fmt: skip
    recent, _ = await _page_through(owner, project, "done", "done=recent", 2)
    assert recent == [card["id"] for card in cards[2:]]
    everything, _ = await _page_through(owner, project, "done", "done=all", 2)
    assert everything == [card["id"] for card in cards]
    page = await column_page(owner, project, "done", "done=recent&limit=2")
    assert page.json()["done_window"]["recent_total"] == 4
    assert page.json()["done_window"]["all_total"] == 6
    assert (await column_page(owner, project, "todo")).json()["done_window"] is None


# AC9 (KX-04): a first page without a cursor reloads the loaded range of one column, with a cursor
# that continues after it
async def test_first_page_reloads_loaded_range(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world, 7)
    first = await column_page(owner, project, "todo", "limit=5")
    assert [card["id"] for card in first.json()["items"]] == [c["id"] for c in cards[:5]]
    assert first.json()["total"] == 7
    cursor = first.json()["next_cursor"]
    rest = await column_page(owner, project, "todo", f"limit=5&cursor={cursor}")
    assert [card["id"] for card in rest.json()["items"]] == [c["id"] for c in cards[5:]]
    assert rest.json()["next_cursor"] is None


async def _cursor(browser: Browser, project: str, query: str = "sort=manual") -> str:
    body = (await board(browser, project, f"{query}&limit=2")).json()
    cursor: str = column(body, "todo")["next_cursor"]
    assert cursor
    return cursor


# AC9 (ARCHITECTURE.md 5.3): a cursor sent with another column, sort, direction, Done scope or
# project gives 400 invalid_cursor, and the client reloads the column
@pytest.mark.parametrize(
    ("status", "query"),
    [
        ("blocked", "sort=manual"),
        ("todo", "sort=title&dir=asc"),
        ("todo", "sort=manual&done=all"),
    ],
)
async def test_cursor_bound_to_context(app: FastAPI, world: World, status: str, query: str) -> None:
    owner, project, _cards = await _project(app, world)
    cursor = await _cursor(owner, project)
    result = await column_page(owner, project, status, f"{query}&cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC9: the direction is part of the binding
async def test_cursor_bound_to_direction(app: FastAPI, world: World) -> None:
    owner, project, _cards = await _project(app, world)
    cursor = await _cursor(owner, project, "sort=title&dir=asc")
    result = await column_page(owner, project, "todo", f"sort=title&dir=desc&cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC9 adversarial: a cursor of another project, also one that the same user can read, gives 400
async def test_cursor_bound_to_project(app: FastAPI, world: World) -> None:
    owner, project, _cards = await _project(app, world)
    cursor = await _cursor(owner, project)
    other = (await create_project(owner, "Other"))["id"]
    result = await column_page(owner, other, "todo", f"cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC9 adversarial: the cursor binds the actor. Another user who can read the same board gets 400.
async def test_cursor_bound_to_actor(app: FastAPI, world: World) -> None:
    owner, project, _cards = await _project(app, world)
    cursor = await _cursor(owner, project)
    contributor = await world.browser(app, "contributor")
    result = await column_page(contributor, project, "todo", f"cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC9 adversarial: changed, cut, empty, too long and foreign cursors give 400, never 500
async def test_adversarial_broken_cursors(app: FastAPI, world: World) -> None:
    owner, project, _cards = await _project(app, world)
    cursor = await _cursor(owner, project)
    flipped = cursor[:-5] + ("A" if cursor[-5] != "A" else "B") + cursor[-4:]
    foreign = CursorSealer.random().seal({"v": 1, "b": "project", "p": project})
    for broken in [flipped, cursor[:40], "", "x" * 2000, "!!!!", "%00", foreign]:
        result = await column_page(owner, project, "todo", f"cursor={broken}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), broken[:20]


# AC9: a new process key (a restart) makes old cursors invalid. The client reloads the column.
async def test_restart_invalidates_cursors(app: FastAPI, world: World) -> None:
    owner, project, _cards = await _project(app, world)
    cursor = await _cursor(owner, project)
    app.state.cursor_sealer = CursorSealer.random()
    result = await column_page(owner, project, "todo", f"cursor={cursor}")
    assert result.status == 400


# AC9 (KX-04 paging guarantees): when the loaded range or the total of the column changes between
# page requests, the server says so with 409 column_changed
@pytest.mark.parametrize("change", ["new-task", "reorder-in-range", "move-out", "archive"])
async def test_column_changed(app: FastAPI, world: World, change: str) -> None:
    owner, project, cards = await _project(app, world, 5)
    cursor = await _cursor(owner, project)  # cards 0 and 1 are loaded
    if change == "new-task":
        assert (await create_task(owner, PLATFORM, project, "Late")).status == 201
    elif change == "reorder-in-range":
        assert (await reorder(owner, cards[1]["id"], to="top")).status == 200
    elif change == "move-out":
        assert (await move(owner, cards[4], "blocked")).status == 200
    else:
        await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
                  id=uuid.UUID(cards[0]["id"]))  # fmt: skip
    result = await column_page(owner, project, "todo", f"cursor={cursor}")
    assert (result.status, result.json()) == (409, COLUMN_CHANGED)


# AC9 (KX-04): a reorder after the loaded range keeps the loaded range and the total. The next page
# is still correct: each card once, in the new order.
async def test_change_after_loaded_range(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world, 5)
    cursor = await _cursor(owner, project)
    assert (await reorder(owner, cards[4]["id"], after_id=cards[2]["id"])).status == 200
    result = await column_page(owner, project, "todo", f"limit=5&cursor={cursor}")
    assert result.status == 200
    ids = [card["id"] for card in result.json()["items"]]
    assert ids == [cards[4]["id"], cards[2]["id"], cards[3]["id"]]


# AC11 (AC-02, POL-01): a viewer gets 403 on the column page of a visible project. An invisible
# and a missing project give the same 404.
async def test_column_page_access(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    visible = await column_page(viewer, project_id("Intranet refresh"), "todo")
    assert (visible.status, visible.json()) == (403, FORBIDDEN)
    contributor = await world.browser(app, "contributor")
    hidden = await column_page(contributor, project_id("Private budget"), "todo")
    missing = await column_page(contributor, uuid.uuid7(), "todo")
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    assert hidden.body == missing.body
    assert hidden.headers == missing.headers


# AC11 adversarial: a bad status or limit gives 422
@pytest.mark.parametrize(("status", "query"), [("archived", ""), ("todo", "limit=0"),
                                               ("todo", "limit=201")])  # fmt: skip
async def test_adversarial_column_parameters(
    app: FastAPI, world: World, status: str, query: str
) -> None:
    owner, project, _cards = await _project(app, world, 1)
    assert (await column_page(owner, project, status, query)).status == 422
