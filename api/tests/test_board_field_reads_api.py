"""Custom field filter and sort rules on every board read -- packet 097 AC1 to AC4, AC6 and AC7.

Review round 2: each rule and refusal runs on the four reads, that is the project board, its
column page, the team board and its column page. The edge cases of spec 097 (stored values of
another JSON type or form, people with no name, a `-0` bound) run here too. CF-13, CF-15, KX-01,
KX-03, KX-04, KX-11 (C), ARCHITECTURE.md 5.3 (P), Decision 13. AT-57, AT-61, AT-72, AT-97, AT-99.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import TEST_ISSUER, World, get, run, value
from asgi_client import Result
from board_field_support import cf, is_validation, key_of, put_values, seed_cards, span, todo
from detail_support import PLATFORM, RESEARCH
from field_support import act
from filter_support import assign_rows
from identity_support import Browser
from person_support import suspend
from task_support import INVALID_CURSOR, INVALID_REFERENCE
from team_board_support import add
from value_support import field, option

READS = {
    "project-board": f"/api/v1/projects/{RESEARCH}/board",
    "project-column": f"/api/v1/projects/{RESEARCH}/board/columns/todo",
    "team-board": f"/api/v1/teams/{PLATFORM}/board",
    "team-column": f"/api/v1/teams/{PLATFORM}/board/columns/todo",
}
BOARDS = {"project": READS["project-board"], "team": READS["team-board"]}


def titles(body: dict[str, Any]) -> list[str]:
    """The To Do titles of a board answer or of a column page answer."""
    if "columns" in body:
        return todo(body)
    return [item["title"] for item in body["items"]]


async def read(browser: Browser, name: str, query: str) -> Result:
    return await get(browser, READS[name], query)


async def read_titles(browser: Browser, name: str, query: str) -> list[str]:
    result = await read(browser, name, query)
    assert result.status == 200, (name, query, result.body)
    assert result.json()["field_notice"] is None, (name, query)
    return titles(result.json())


async def ordered(browser: Browser, board: str, query: str) -> list[str]:
    """The whole To Do column in one read and through Load more, one card for each page. Both
    agree, and every column page has no notice."""
    whole = (await get(browser, BOARDS[board], query)).json()
    first = (await get(browser, BOARDS[board], f"{query}&limit=1")).json()
    (column,) = [c for c in first["columns"] if c["status"] == "todo"]
    paged = [item["title"] for item in column["items"]]
    cursor = column["next_cursor"]
    while cursor is not None:
        path = f"{BOARDS[board]}/columns/todo"
        page = await get(browser, path, f"{query}&limit=1&cursor={cursor}")
        assert (page.status, page.json()["field_notice"]) == (200, None), page.body
        paged += [item["title"] for item in page.json()["items"]]
        cursor = page.json()["next_cursor"]
    assert paged == todo(whole), (board, query)
    return paged


EVERY = pytest.mark.parametrize("name", list(READS))
EACH_BOARD = pytest.mark.parametrize("board", list(BOARDS))


# ---- AC1: the filter forms and refusals on every read ----


# AC1 (AT-61, KX-03, CF-13): the filter forms give the same cards on every read.
@EVERY
async def test_at61_filter_rules_on_every_read(app: FastAPI, world: World, name: str) -> None:
    owner, found = await seed_cards(app, world)
    single, multi = key_of(found, "single_select"), key_of(found, "multi_select")
    high, low = option(found["single_select"], "High"), option(found["single_select"], "Low")
    cases = {
        cf(single, high): ["A", "D"],
        cf(single, high, low): ["A", "B", "D"],
        cf(multi, option(found["multi_select"], "Low")): ["A", "B"],
        cf(key_of(found, "person"), str(world.users["owner"])): ["A", "D"],
        cf(key_of(found, "checkbox"), "false"): ["B"],
        span(key_of(found, "date"), "2026-01-10", "2026-01-31"): ["A", "D"],
        span(key_of(found, "number"), None, "10.5"): ["A", "B", "D"],
    }
    for query, expected in cases.items():
        assert await read_titles(owner, name, query) == expected, query


# AC1 (CF-08, AT-81): a suspended person stays a valid value. An ID that names no user matches
# nothing. An upper-case ID matches, on every read.
@EVERY
async def test_person_filter_on_every_read(app: FastAPI, world: World, name: str) -> None:
    owner, found = await seed_cards(app, world)
    person = key_of(found, "person")
    await suspend(await world.browser(app, "admin"), world.users["contributor"])
    assert await read_titles(owner, name, cf(person, str(world.users["contributor"]))) == [
        "B",
        "D",
    ]
    assert await read_titles(owner, name, cf(person, str(uuid.uuid7()))) == []
    upper = str(world.users["owner"]).upper()
    assert await read_titles(owner, name, cf(person, upper)) == ["A", "D"]


def _refusals(found: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Each refused query and the parameter that the 422 names."""
    single, date, number = (key_of(found, k) for k in ("single_select", "date", "number"))
    checkbox, person, text = (key_of(found, k) for k in ("checkbox", "person", "text"))
    eleven = "&".join(cf(f"f_{index:06d}", "true") for index in range(11))
    return {
        cf(text, "x"): f"cf.{text}",
        cf(key_of(found, "long_text"), "x"): f"cf.{key_of(found, 'long_text')}",
        cf(key_of(found, "url"), "x"): f"cf.{key_of(found, 'url')}",
        f"sort=cf.{key_of(found, 'multi_select')}": "sort",
        f"sort=cf.{key_of(found, 'long_text')}&dir=desc": "sort",
        eleven: "cf.",
        span(single, "a"): f"cf.{single}",
        cf(date, "2026-01-01"): f"cf.{date}",
        span(date, "2026-02-01", "2026-01-01"): f"cf.{date}.from",
        span(date, "2026-02-30"): f"cf.{date}.from",
        span(date, "20260101"): f"cf.{date}.from",
        span(number, "1.0000001"): f"cf.{number}.from",
        span(number, "1e16"): f"cf.{number}.from",
        span(number, "NaN"): f"cf.{number}.from",
        f"{span(number, '1')}&{span(number, '2')}": f"cf.{number}.from",
        f"{span(number, '1')}&{cf(number, '1')}": f"cf.{number}",
        cf(checkbox, "yes"): f"cf.{checkbox}",
        cf(person, "not-a-user"): f"cf.{person}",
        f"cf.{single}.between=1": f"cf.{single}.between",
        "cf.F_ABCDEF=1": "cf.F_ABCDEF",
        "sort=cf.f_ABCDEF": "sort",
    }


# AC1, AC3, AC6 (AT-61, CF-15, Decision 13): every refusal gives the validation answer that names
# the parameter, on every read. An option of another field gets `invalid_reference`.
@EVERY
async def test_refusals_on_every_read(app: FastAPI, world: World, name: str) -> None:
    owner, found = await seed_cards(app, world)
    for query, parameter in _refusals(found).items():
        assert is_validation(await read(owner, name, query), parameter), query
    other = option(found["multi_select"], "High")
    result = await read(owner, name, cf(key_of(found, "single_select"), other))
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)


# ---- AC4, AC7: the notice on every read (ARCHITECTURE.md 5.3, KX-11, AT-57, AT-72) ----


# AC4, AC7 (AT-57): a retired filter field and a retired sort field are ignored with the notice
# on every read. The cards come in the manual order. An unknown key gives the same notice.
@EVERY
async def test_at57_notice_on_every_read(app: FastAPI, world: World, name: str) -> None:
    owner, found = await seed_cards(app, world)
    admin = await world.browser(app, "admin")
    single, date = found["single_select"], found["date"]
    assert (await act(admin, single["id"], "retire")).status == 200
    assert (await act(admin, date["id"], "retire")).status == 200
    cases = {
        cf(single["key"], option(single, "High")): ([single["key"]], False),
        f"sort=cf.{date['key']}&dir=desc": ([date["key"]], True),
        f"{cf(single['key'], option(single, 'Low'))}&sort=cf.{single['key']}": (
            [single["key"]],
            True,
        ),
        f"{cf('f_zzzzzz', 'true')}&sort=cf.{date['key']}": (
            sorted(["f_zzzzzz", date["key"]]),
            True,
        ),
    }
    for query, (keys, reset) in cases.items():
        result = await read(owner, name, query)
        assert result.status == 200, result.body
        notice = result.json()["field_notice"]
        assert (notice["keys"], notice["sort_reset"]) == (keys, reset), query
        assert titles(result.json()) == ["A", "B", "C", "D"], query


# AC4 (KX-11, AT-72, AT-97): a project field works on the project reads. The team reads ignore
# it with the notice, for a filter and for a sort.
@EVERY
async def test_at72_project_field_on_every_read(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await field(admin, "number", project=RESEARCH, label="Stage")
    await add(world, PLATFORM, RESEARCH, "Later", rank="a1")
    await add(world, PLATFORM, RESEARCH, "Sooner", rank="a2")
    later, sooner = await _ids(world, "Later", "Sooner")
    await put_values(world, later, {stage["key"]: 2})
    await put_values(world, sooner, {stage["key"]: 1})
    query = f"{span(stage['key'], '1')}&sort=cf.{stage['key']}"
    result = await read(owner, name, query)
    assert result.status == 200, result.body
    if name.startswith("project"):
        assert (titles(result.json()), result.json()["field_notice"]) == (["Sooner", "Later"], None)
    else:
        notice = {"keys": [stage["key"]], "sort_reset": True}
        assert (titles(result.json()), result.json()["field_notice"]) == (
            ["Later", "Sooner"],
            notice,
        )


async def _ids(world: World, *wanted: str) -> list[uuid.UUID]:
    return [await value(world.engine, "SELECT id FROM task WHERE title = :t", t=t) for t in wanted]


# ---- AC2, AC7: cursors on both board kinds (KX-04) ----


# AC2, AC7 (KX-04): on each board kind, the cursor binds the field sort and the filter. Another
# field, another direction, a standard sort and another filter give 400. A retirement during
# paging changes the applied sort, so the old cursor gives 400 too.
@EACH_BOARD
async def test_cursor_binds_fields_on_each_board(app: FastAPI, world: World, board: str) -> None:
    owner, found = await seed_cards(app, world)
    number, date = found["number"], found["date"]
    base = f"sort=cf.{number['key']}&{span(date['key'], '2026-01-01')}"
    first = (await get(owner, BOARDS[board], f"{base}&limit=1")).json()
    (column,) = [c for c in first["columns"] if c["status"] == "todo"]
    assert [item["title"] for item in column["items"]] == ["D"]
    path, cursor = f"{BOARDS[board]}/columns/todo", column["next_cursor"]
    others = (
        f"sort=cf.{date['key']}&{span(date['key'], '2026-01-01')}",
        f"sort=cf.{number['key']}&dir=desc&{span(date['key'], '2026-01-01')}",
        f"sort=title&{span(date['key'], '2026-01-01')}",
        f"sort=cf.{number['key']}&{span(date['key'], '2026-01-02')}",
    )
    for other in others:
        result = await get(owner, path, f"{other}&limit=1&cursor={cursor}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), other
    page = await get(owner, path, f"{base}&limit=5&cursor={cursor}")
    assert [item["title"] for item in page.json()["items"]] == ["A", "B"]
    assert (await act(await world.browser(app, "admin"), number["id"], "retire")).status == 200
    stale = await get(owner, path, f"{base}&limit=1&cursor={cursor}")
    assert (stale.status, stale.json()) == (400, INVALID_CURSOR)


# Round 2 (finding 5): a token that does not open gives 400 before the custom field check on
# both column pages, also when a field value is refused at the same time.
@EACH_BOARD
async def test_bad_cursor_before_field_refusal(app: FastAPI, world: World, board: str) -> None:
    owner, found = await seed_cards(app, world)
    path = f"{BOARDS[board]}/columns/todo"
    for bad in (cf(key_of(found, "text"), "x"), cf(key_of(found, "checkbox"), "yes")):
        result = await get(owner, path, f"{bad}&cursor=not-a-cursor")
        assert (result.status, result.json()) == (400, INVALID_CURSOR), bad
    wrong = cf(key_of(found, "single_select"), option(found["multi_select"], "High"))
    result = await get(owner, path, f"{wrong}&cursor=not-a-cursor")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC2 (KX-04), spec 097 edge case: `0`, `-0` and `0.000` are one bound, so a cursor of one form
# pages with the others, on each board kind.
@EACH_BOARD
async def test_zero_bounds_share_a_cursor(app: FastAPI, world: World, board: str) -> None:
    owner, found = await seed_cards(app, world)
    number = key_of(found, "number")
    first = (await get(owner, BOARDS[board], f"{span(number, '-0')}&limit=1")).json()
    (column,) = [c for c in first["columns"] if c["status"] == "todo"]
    assert [item["title"] for item in column["items"]] == ["A"]
    path = f"{BOARDS[board]}/columns/todo"
    for form in ("0", "0.000", "-0.0", "0e5"):
        page = await get(
            owner, path, f"{span(number, form)}&limit=5&cursor={column['next_cursor']}"
        )
        assert [item["title"] for item in page.json()["items"]] == ["B"], form


# ---- Spec 097 edge cases: stored values of another JSON type or form ----


BAD_VALUES: dict[str, Any] = {
    "text": 5,
    "url": ["https://a.example"],
    "number": "12",
    "date": "hello",
    "checkbox": "true",
    "single_select": 3,
    "person": ["not-a-uuid", 7, {"id": "x"}, None],
}


async def _wrong_forms(app: FastAPI, world: World) -> tuple[Browser, dict[str, Any]]:
    """For each sortable type a field and three cards: "good" with a valid value, "bad" with a
    value of another JSON type or form, written in the database, and "none" with no value."""
    admin = await world.browser(app, "admin")
    found = {kind: await field(admin, kind) for kind in BAD_VALUES}
    good: dict[str, Any] = {
        "text": "x",
        "url": "https://b.example",
        "number": 1,
        "date": "2026-01-01",
        "checkbox": True,
        "single_select": option(found["single_select"], "High"),
        "person": [str(world.users["owner"])],
    }
    await put_values(
        world, await add(world, PLATFORM, RESEARCH, "good", rank="a1"),
        {found[k]["key"]: v for k, v in good.items()},
    )  # fmt: skip
    await put_values(
        world, await add(world, PLATFORM, RESEARCH, "bad", rank="a2"),
        {found[k]["key"]: v for k, v in BAD_VALUES.items()},
    )  # fmt: skip
    await add(world, PLATFORM, RESEARCH, "none", rank="a3")
    return await world.browser(app, "owner"), found


# Round 2 (finding 2, spec 097 edge case): a stored value of another JSON type or form is empty
# for every sort, on each board kind, in one read and through Load more. It never gives a 500.
@EACH_BOARD
@pytest.mark.parametrize("kind", list(BAD_VALUES))
async def test_wrong_stored_form_sorts_as_empty(
    app: FastAPI, world: World, board: str, kind: str
) -> None:
    owner, found = await _wrong_forms(app, world)
    for direction in ("asc", "desc"):
        query = f"sort=cf.{found[kind]['key']}&dir={direction}"
        assert await ordered(owner, board, query) == ["good", "bad", "none"], (kind, direction)


# Round 2 (finding 2): a stored value of another JSON type or form matches no filter, on every
# read. A range, a checkbox and a person filter each find only the valid value.
@EVERY
async def test_wrong_stored_form_matches_no_filter(app: FastAPI, world: World, name: str) -> None:
    owner, found = await _wrong_forms(app, world)
    cases = {
        span(found["number"]["key"], "-1000", "1000"): ["good"],
        span(found["date"]["key"], "0001-01-01", "9999-12-31"): ["good"],
        cf(found["checkbox"]["key"], "true", "false"): ["good"],
        cf(found["person"]["key"], str(world.users["owner"])): ["good"],
        cf(found["single_select"]["key"], option(found["single_select"], "High")): ["good"],
    }
    for query, expected in cases.items():
        assert await read_titles(owner, name, query) == expected, query


# Round 2 (spec 097 edge case, DEC-27): a person value whose people all have a blank name is
# empty for the person sort. A named person sorts first in both directions.
@EACH_BOARD
async def test_person_sort_unnamed_people_are_empty(app: FastAPI, world: World, board: str) -> None:
    unnamed = []
    for index in range(2):
        user_id = uuid.uuid7()
        await run(
            world.engine,
            'INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
            " VALUES (:id, :issuer, :subject, '', 'contributor')",
            id=user_id,
            issuer=TEST_ISSUER,
            subject=f"unnamed-{index}",
        )
        unnamed.append(str(user_id))
    reviewer = (await field(await world.browser(app, "admin"), "person"))["key"]
    await put_values(world, await add(world, PLATFORM, RESEARCH, "unnamed", rank="a1"), {
        reviewer: unnamed
    })  # fmt: skip
    await put_values(world, await add(world, PLATFORM, RESEARCH, "named", rank="a2"), {
        reviewer: [unnamed[0], str(world.users["owner"])]
    })  # fmt: skip
    await add(world, PLATFORM, RESEARCH, "none", rank="a3")
    owner = await world.browser(app, "owner")
    for direction in ("asc", "desc"):
        query = f"sort=cf.{reviewer}&dir={direction}"
        assert await ordered(owner, board, query) == ["named", "unnamed", "none"], direction


# Rebase on packet 096 (ON-02, ON-03, KX-03): `assignment=needs_active` and the custom field
# filters and sort combine with AND on every read. A has an eligible assignee, so it leaves the
# needs-active cards. B, C and D have no assignee.
@EVERY
async def test_needs_active_with_custom_fields(app: FastAPI, world: World, name: str) -> None:
    owner, found = await seed_cards(app, world)
    (card_a,) = await _ids(world, "A")
    await assign_rows(world, card_a, "owner")
    high = option(found["single_select"], "High")
    single, number = key_of(found, "single_select"), key_of(found, "number")
    assert await read_titles(owner, name, "assignment=needs_active") == ["B", "C", "D"]
    assert await read_titles(owner, name, f"assignment=needs_active&{cf(single, high)}") == ["D"]
    assert await read_titles(owner, name, f"{cf(single, high)}") == ["A", "D"]
    query = f"assignment=needs_active&sort=cf.{number}&dir=desc"
    assert await read_titles(owner, name, query) == ["B", "D", "C"]
