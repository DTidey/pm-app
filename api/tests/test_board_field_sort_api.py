"""Board Sort by custom fields -- packet 097 AC6 and AC7.

Spec 065 section f, "Board filter and Sort by". CF-15 and KX-11 (C), DEC-24 and DEC-27 (C).
ARCHITECTURE.md 5.3 (P): empty values last in both directions, ties on `id`, a keyset cursor that
handles the empty group explicitly, and the manual order with a notice for a retired or unknown
field. AT-97 (custom field and team board parts) and AT-99 (sort part). The person sort uses the
21-person fixture of packet 094 (`person_support.seed_people`, N-021).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get
from board_field_support import card, is_validation, notice, project_read, team_read, todo
from detail_support import PLATFORM, RESEARCH
from field_support import act, new_field
from identity_support import Browser
from person_support import person_name, seed_people, suspend
from task_support import INVALID_CURSOR
from value_support import field, option

DIRECTIONS = ["asc", "desc"]


def _expected(cards: dict[str, Any], ids: dict[str, uuid.UUID], direction: str) -> list[str]:
    """CF-15 in Python: keys in the direction, empty values last, ties on `id` ascending."""
    filled = [title for title, key in cards.items() if key is not None]
    empty = [title for title, key in cards.items() if key is None]
    filled.sort(key=lambda title: ids[title])
    filled.sort(key=lambda title: cards[title], reverse=direction == "desc")
    return filled + sorted(empty, key=lambda title: ids[title])


async def _paged(browser: Browser, read: str, query: str) -> list[str]:
    """Every To Do card of the board, one card for each page through Load more (KX-04)."""
    body = (await get(browser, read, f"{query}&limit=1")).json()
    (column,) = [c for c in body["columns"] if c["status"] == "todo"]
    titles = [item["title"] for item in column["items"]]
    cursor = column["next_cursor"]
    while cursor is not None:
        page = await get(browser, f"{read}/columns/todo", f"{query}&limit=1&cursor={cursor}")
        assert page.status == 200, page.body
        titles += [item["title"] for item in page.json()["items"]]
        cursor = page.json()["next_cursor"]
    return titles


async def _check(
    browser: Browser, key: str, cards: dict[str, Any], ids: dict[str, uuid.UUID]
) -> None:
    """The order in one read and across paging, on the project board and the team board."""
    for direction in DIRECTIONS:
        expected = _expected(cards, ids, direction)
        query = f"sort=cf.{key}&dir={direction}"
        for read in (f"/api/v1/projects/{RESEARCH}/board", f"/api/v1/teams/{PLATFORM}/board"):
            body = (await get(browser, read, query)).json()
            assert (todo(body), body["field_notice"]) == (expected, None), (read, direction)
            assert await _paged(browser, read, query) == expected, (read, direction)


async def _sorted_cards(world: World, key: str, values: dict[str, Any]) -> dict[str, uuid.UUID]:
    """One card for each title, in creation order. A None value is no stored value."""
    ids = {}
    for title, stored in values.items():
        ids[title] = await card(world, title, {} if stored is None else {key: stored})
    return ids


# ---- AC6: the sort keys of CF-15 (AT-97, AT-99) ----


# AC6 (AT-97, CF-15): text and URL sort case-insensitively. Empty values come last in both
# directions. Equal keys break on id, also across paging.
@pytest.mark.parametrize("kind", ["text", "url"])
async def test_at97_text_and_url_sorts(app: FastAPI, world: World, kind: str) -> None:
    admin = await world.browser(app, "admin")
    key = (await field(admin, kind))["key"]
    words = {
        "banana": "banana",
        "Apple": "Apple",
        "none": None,
        "cherry": "cherry",
        "apple": "apple",
    }
    if kind == "url":
        words = {t: None if w is None else f"https://{w}.example" for t, w in words.items()}
    ids = await _sorted_cards(world, key, words)
    keys = {t: None if w is None else w.lower() for t, w in words.items()}
    await _check(await world.browser(app, "owner"), key, keys, ids)


# AC6 (AT-97, CF-15): numbers in numeric order (not text order), dates in date order.
async def test_at97_number_and_date_sorts(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    number = (await field(admin, "number"))["key"]
    numbers = {"ten": 10, "nine": 9.5, "neg": -1000, "empty": None, "tie": 9.5, "big": 10**15}
    ids = await _sorted_cards(world, number, numbers)
    await _check(owner, number, numbers, ids)


async def test_at97_date_sort(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    date = (await field(admin, "date"))["key"]
    dates = {"late": "2027-01-01", "early": "0001-01-01", "none": None, "mid": "2026-12-23"}
    ids = await _sorted_cards(world, date, dates)
    await _check(await world.browser(app, "owner"), date, dates, ids)


# AC6 (AT-97, CF-15): checkbox puts unchecked first in ascending order. Empty is not unchecked.
async def test_at97_checkbox_sort(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    flag = (await field(admin, "checkbox"))["key"]
    flags = {"on": True, "empty": None, "off": False, "on2": True}
    ids = await _sorted_cards(world, flag, flags)
    await _check(await world.browser(app, "owner"), flag, flags, ids)


# AC6 (AT-97, AT-99, CF-15): single-select sorts by the option order of the field, not by label.
# A later option reorder changes the sort.
async def test_at99_single_select_option_order(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    options = [{"label": "Zeta", "colour": "red"}, {"label": "Alpha", "colour": "green"}]
    priority = await new_field(admin, "Priority", "single_select", settings={"options": options})
    zeta, alpha = option(priority, "Zeta"), option(priority, "Alpha")
    values = {"A": alpha, "Z": zeta, "none": None, "Z2": zeta}
    ids = await _sorted_cards(world, priority["key"], values)
    keys = {t: None if v is None else [zeta, alpha].index(v) for t, v in values.items()}
    await _check(await world.browser(app, "owner"), priority["key"], keys, ids)


# AC6 (AT-97, DEC-27, AT-122 fixture): a person field sorts by the alphabetically first current
# display name among its people. Twenty people in one value, a suspended person and a tie.
async def test_at97_person_sort_first_name(app: FastAPI, world: World) -> None:
    people = await seed_people(world.engine)  # 21 people: Picker person 01 to 21
    admin = await world.browser(app, "admin")
    reviewer = (await field(admin, "person"))["key"]
    pick = {index: str(people[index - 1]) for index in range(1, 22)}
    values = {
        "two-of-them": [pick[21], pick[5]],
        "three": [pick[3]],
        "empty": None,
        "twenty": [pick[index] for index in range(2, 22)],
        "tie-five": [pick[5]],
        "lowest": [pick[10], pick[2], pick[19]],
    }
    ids = await _sorted_cards(world, reviewer, values)
    await suspend(admin, people[1])  # person 02 is inactive: the name still counts
    keys = {
        title: None if stored is None else min(person_name(people.index(uuid.UUID(p)) + 1).lower()
                                               for p in stored)
        for title, stored in values.items()
    }  # fmt: skip
    assert keys["twenty"] == keys["lowest"] == person_name(2).lower()
    await _check(await world.browser(app, "owner"), reviewer, keys, ids)


# AC6 (AT-97, AT-99, CF-15): long text and multi-select are not sortable. The refusal is the
# validation answer of `sort`, on both boards.
@pytest.mark.parametrize("kind", ["long_text", "multi_select"])
async def test_at99_unsortable_types_refused(app: FastAPI, world: World, kind: str) -> None:
    admin = await world.browser(app, "admin")
    key = (await field(admin, kind))["key"]
    owner = await world.browser(app, "owner")
    assert is_validation(await project_read(owner, f"sort=cf.{key}"), "sort")
    assert is_validation(await team_read(owner, f"sort=cf.{key}&dir=desc"), "sort")


# ---- AC7: the fallback and the cursor (ARCHITECTURE.md 5.3, KX-04, KX-11) ----


# AC7 (KX-11, AT-97): the project board sorts by its own field, also when it is not on cards.
# The team board falls back to the manual order with the notice, as for an unknown key.
async def test_at97_team_board_offers_organisation_fields_only(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = (await field(admin, "number", project=RESEARCH, label="Stage"))["key"]
    await _sorted_cards(world, stage, {"first": 2, "second": 1})
    on_project = (await project_read(owner, f"sort=cf.{stage}")).json()
    assert (todo(on_project), notice(on_project)) == (["second", "first"], None)
    on_team = (await team_read(owner, f"sort=cf.{stage}&dir=desc")).json()
    assert todo(on_team) == ["first", "second"]
    assert notice(on_team) == {"keys": [stage], "sort_reset": True}


# AC7 (AT-57, ARCHITECTURE.md 5.3): a sort by a retired field returns the manual order with the
# notice. The cursor of that answer binds the manual order, so Load more keeps working.
async def test_at57_retired_sort_falls_back(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    points = await field(admin, "number")
    await _sorted_cards(world, points["key"], {"first": 2, "second": 1, "third": 3})
    assert (await act(admin, points["id"], "retire")).status == 200
    query = f"sort=cf.{points['key']}&dir=desc"
    body = (await project_read(owner, query)).json()
    assert (todo(body), notice(body)) == (["first", "second", "third"], {
        "keys": [points["key"]], "sort_reset": True
    })  # fmt: skip
    read = f"/api/v1/projects/{RESEARCH}/board"
    assert await _paged(owner, read, query) == ["first", "second", "third"]


# AC7 (KX-04): a cursor binds the custom field sort. Another field, another direction and a
# standard sort each refuse it with 400.
async def test_cursor_binds_field_sort(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    one, two = (await field(admin, "number"))["key"], (await field(admin, "date"))["key"]
    await _sorted_cards(world, one, {"a": 1, "b": 2})
    body = (await project_read(owner, f"sort=cf.{one}&limit=1")).json()
    (column,) = [c for c in body["columns"] if c["status"] == "todo"]
    path = f"/api/v1/projects/{RESEARCH}/board/columns/todo"
    for other in (f"sort=cf.{two}", f"sort=cf.{one}&dir=desc", "sort=title", ""):
        result = await get(owner, path, f"{other}&limit=1&cursor={column['next_cursor']}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), other
    page = await get(owner, path, f"sort=cf.{one}&limit=1&cursor={column['next_cursor']}")
    assert [item["title"] for item in page.json()["items"]] == ["b"]


# AC7 adversarial: a malformed custom sort is refused. Manual order still has one direction.
@pytest.mark.parametrize("sort", ["cf.", "cf.f_ABCDEF", "cf.f_aaaaaa.from", "f_aaaaaa", "cf"])
async def test_malformed_sort_refused(app: FastAPI, world: World, sort: str) -> None:
    owner = await world.browser(app, "owner")
    assert is_validation(await project_read(owner, f"sort={sort}"), "sort")
    assert is_validation(await team_read(owner, "sort=manual&dir=desc"), "dir")
