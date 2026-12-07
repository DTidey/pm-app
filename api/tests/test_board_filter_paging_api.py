"""Load more with filters -- packet 024 AC5.

KX-04 paging guarantees (C, DEC-04, DEC-40): a page request is bound to the board, the column,
the filters and the sort that the user sees. A changed filtered loaded range or filtered total
gives `column_changed`. A change only to cards outside the filter keeps the filtered range.
AT-37 (C part): pagination with filters keeps complete counts.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI

from access_support import World
from detail_support import DATA, PLATFORM
from filter_support import assign_rows, new_card, q
from identity_support import Browser
from task_support import (
    COLUMN_CHANGED,
    INVALID_CURSOR,
    board,
    column,
    column_page,
    create_project,
    reorder,
)

SORTS = ["sort=manual", "sort=task_id&dir=desc", "sort=title&dir=asc", "sort=updated_at&dir=desc"]


async def _project(app: FastAPI, world: World) -> tuple[Browser, str, list[str]]:
    """Nine To Do cards. Every card with an even index is assigned to the owner and is in Data.
    Repeated titles give ties under the title sort."""
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Filter paging"))["id"]
    ids = []
    for index in range(9):
        team = DATA if index % 2 == 0 else PLATFORM
        card = await new_card(owner, team, project, f"Card {index % 3}")
        if index % 2 == 0:
            await assign_rows(world, card["id"], "owner")
        ids.append(card["id"])
    return owner, project, ids


async def _page_through(browser: Browser, project: str, query: str, limit: int) -> list[str]:
    first = await board(browser, project, f"{query}&limit={limit}")
    assert first.status == 200, first.body
    page = column(first.json(), "todo")
    ids = [card["id"] for card in page["items"]]
    while page["next_cursor"] is not None:
        result = await column_page(
            browser, project, "todo", f"{query}&limit={limit}&cursor={page['next_cursor']}"
        )
        assert result.status == 200, result.body
        page = result.json()
        ids += [card["id"] for card in page["items"]]
    return ids


# AC5 (KX-04): with unchanged data, filtered paging gives each matching card once, in the order of
# a single read, under every sort
@pytest.mark.parametrize("sort", SORTS)
@pytest.mark.parametrize("query", ["assignment=me", f"team={DATA}", f"{q('card 1')}"])
async def test_each_matching_card_once(app: FastAPI, world: World, sort: str, query: str) -> None:
    owner, project, _ = await _project(app, world)
    whole = column((await board(owner, project, f"{sort}&{query}&limit=200")).json(), "todo")
    expected = [card["id"] for card in whole["items"]]
    assert 0 < len(expected) < 9
    assert await _page_through(owner, project, f"{sort}&{query}", 2) == expected
    assert whole["total"] == len(expected)


async def _cursor(browser: Browser, project: str, query: str) -> str:
    body = (await board(browser, project, f"{query}&limit=2")).json()
    cursor: str = column(body, "todo")["next_cursor"]
    assert cursor
    return cursor


# AC5 (KX-04): a cursor used with another filter gives 400 invalid_cursor
@pytest.mark.parametrize(
    ("issued", "used"),
    [
        ("assignment=me", "assignment=anyone"),
        ("assignment=me", ""),
        ("", "assignment=unassigned"),
        (f"team={DATA}", f"team={PLATFORM}"),
        (f"team={DATA}", f"team={DATA}&team={PLATFORM}"),
        (q("card"), q("card 1")),
        (q("card"), ""),
        ("", q("card")),
    ],
)
async def test_cursor_bound_to_filter(app: FastAPI, world: World, issued: str, used: str) -> None:
    owner, project, _ = await _project(app, world)
    cursor = await _cursor(owner, project, issued)
    result = await column_page(owner, project, "todo", f"{used}&cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC5 adversarial: the order of repeated values and the outer spaces of the text do not change
# the filter, so the cursor still opens
async def test_same_filter_other_spelling(app: FastAPI, world: World) -> None:
    owner, project, _ = await _project(app, world)
    cursor = await _cursor(owner, project, f"team={DATA}&team={PLATFORM}&{q('card')}")
    again = f"team={PLATFORM}&team={DATA}&team={DATA}&{q('  card ')}&cursor={cursor}"
    assert (await column_page(owner, project, "todo", again)).status == 200


# AC5 (DEC-40): a card that starts to match inside the filtered loaded range gives 409
async def test_card_enters_filtered_range(app: FastAPI, world: World) -> None:
    owner, project, ids = await _project(app, world)
    cursor = await _cursor(owner, project, "assignment=me")
    await assign_rows(world, ids[1], "owner")  # between the first two matching cards
    result = await column_page(owner, project, "todo", f"assignment=me&cursor={cursor}")
    assert (result.status, result.json()) == (409, COLUMN_CHANGED)


# AC5 (DEC-40): a change of the filtered total after the loaded range gives 409
async def test_filtered_total_changes(app: FastAPI, world: World) -> None:
    owner, project, _ = await _project(app, world)
    cursor = await _cursor(owner, project, "assignment=me")
    card = await new_card(owner, DATA, project, "Late")
    await assign_rows(world, card["id"], "owner")
    result = await column_page(owner, project, "todo", f"assignment=me&cursor={cursor}")
    assert (result.status, result.json()) == (409, COLUMN_CHANGED)


# AC5 (DEC-40): changes only to cards outside the filter keep the filtered range and total, so the
# next page follows without 409 and every matching card still comes once
async def test_change_outside_filter_keeps_paging(app: FastAPI, world: World) -> None:
    owner, project, ids = await _project(app, world)
    first = column((await board(owner, project, "assignment=me&limit=2")).json(), "todo")
    await new_card(owner, PLATFORM, project, "Unrelated")  # unfiltered total changes
    moved = await reorder(owner, ids[3], to="top")  # an unmatched card moves to the top
    assert moved.status == 200, moved.body
    result = await column_page(
        owner, project, "todo", f"assignment=me&limit=10&cursor={first['next_cursor']}"
    )
    assert result.status == 200, result.body
    seen = [card["id"] for card in first["items"]] + [c["id"] for c in result.json()["items"]]
    assert seen == [ids[0], ids[2], ids[4], ids[6], ids[8]]


# AC5 adversarial: a text filter that matches every card, in another letter case, pages exactly
# like no filter
async def test_text_filter_matching_all_cards(app: FastAPI, world: World) -> None:
    owner, project, ids = await _project(app, world)
    expected = await _page_through(owner, project, "", 2)
    assert await _page_through(owner, project, q("CARD"), 2) == expected
    assert sorted(expected) == sorted(ids)
