"""Global search -- packet 037 AC1 to AC7.

FND-01 (C) and its display-ID lookup rules, AC-21 (C), AC-02 (C), D-06 (C). AT-98 (C, the search
parts) and AT-137 (C, the search part).
"""

from __future__ import annotations

import base64
import json
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, value
from detail_support import PLATFORM
from filter_support import new_card
from identity_support import Browser
from pm.modules.search.service import KIND_PROJECT, KIND_TASK, cursor_context
from search_support import (
    EMPTY,
    PAGE_KEYS,
    PROJECT_KEYS,
    TASK_KEYS,
    add_project,
    add_task,
    found,
    ids,
    search,
    seed_search,
)
from task_support import INVALID_CURSOR

UNAUTHENTICATED = {"type": "unauthenticated", "title": "Sign-in required.", "status": 401}
CONTRIBUTOR_ALL = [
    "P-900104",
    "T-900104",
    "P-9001040",
    "T-9001042",
    "T-9001043",
    "P-900106",
    "T-900105",
]


# AC1: every signed-in role searches. No session and a suspended user get 401
@pytest.mark.parametrize("name", ["admin", "owner", "contributor", "viewer", "outsider"])
async def test_roles_and_session(app: FastAPI, world: World, name: str) -> None:
    result = await search(await world.browser(app, name), "zephyr")
    assert result.status == 200, result.body
    assert set(result.json()) == PAGE_KEYS


async def test_no_session_and_suspended(app: FastAPI, world: World) -> None:
    await seed_search(world)
    for browser in (Browser(app), await world.browser(app, "suspended")):
        result = await search(browser, "T-900104")
        assert result.status == 401
        assert result.json() == UNAUTHENTICATED


# AC1: q is required, trimmed, not blank and storable. The 422 body does not echo the term
@pytest.mark.parametrize("query", ["", "q=", "q=%20%20%20", "q=a%00b", "q=x&limit=0"])
async def test_term_validation(app: FastAPI, world: World, query: str) -> None:
    browser = await world.browser(app, "contributor")
    result = await browser.send("GET", "/api/v1/search", query=query)
    assert result.status == 422, (query, result.body)
    assert b"input" not in result.body


async def test_term_limit(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    await add_task(world, 900200, "z" * 200)
    accepted = await search(browser, "z" * 200)
    assert ids(accepted.json()) == ["T-900200"]
    # The limit applies to the trimmed term (the KX-03 rule).
    assert (await search(browser, f"  {'z' * 200}  ")).status == 200
    refused = await search(browser, "z" * 201)
    assert refused.status == 422
    assert refused.json()["detail"][0]["loc"] == ["query", "q"]
    assert (await search(browser, "x", "limit=201")).status == 422


# AC2, AT-137: T- holds task display IDs only, any case, exact match first, no text match
@pytest.mark.parametrize("term", ["T-900104", "t-900104"])
async def test_task_prefix_scope(app: FastAPI, world: World, term: str) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    # Not P-900104, not "Room 900104" (T-900105), not "Hall 900104".
    assert await found(contributor, term) == ["T-900104", "T-9001042", "T-9001043"]


async def test_task_id_prefix(app: FastAPI, world: World) -> None:
    """AT-98: a prefix returns the matching tasks. T-90010 is no task, so prefixes only."""
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    assert await found(contributor, "T-90010") == [
        "T-900104",
        "T-900105",
        "T-9001042",
        "T-9001043",
    ]


@pytest.mark.parametrize("term", ["P-900104", "p-900104"])
async def test_project_prefix_scope(app: FastAPI, world: World, term: str) -> None:
    await seed_search(world)
    admin = await world.browser(app, "admin")
    # Not T-900104 and not the restricted project's tasks. The archived P-9001048 is absent.
    assert await found(admin, term) == ["P-900104", "P-9001040", "P-9001047"]


# AC2, round 2 (FND-01): `T-` alone lists every readable task display ID, `P-` alone every
# readable project display ID, in display ID order. No title or name text is searched
async def test_empty_suffix_lists_the_type(app: FastAPI, world: World) -> None:
    await seed_search(world)
    await add_task(world, 900500, "T- in a title")
    contributor = await world.browser(app, "contributor")
    viewer = await world.browser(app, "viewer")
    tasks = await found(contributor, "T-")
    assert tasks == ["T-900104", "T-900105", "T-900500", "T-9001042", "T-9001043"]
    assert (await search(viewer, "t-")).json() == EMPTY
    projects = (await search(viewer, "P-", "limit=200")).json()
    assert {item["type"] for item in projects["items"]} == {"project"}
    numbers = [int(item["display_id"][2:]) for item in projects["items"]]
    assert numbers == sorted(numbers)
    assert {"P-900104", "P-9001040", "P-900106"} <= set(ids(projects))
    assert "P-9001047" not in ids(projects)  # restricted, no grant
    assert "P-9001048" not in ids(projects)  # archived
    assert projects["total"] == len(projects["items"])


# AC2, round 2 (FND-01): a `T-` or `P-` term with another suffix matches nothing, also when a
# title or a name holds the term
@pytest.mark.parametrize("term", ["T-12a", "t-12a", "P-12a", "T-900104 zephyr", "T- 900104"])
async def test_invalid_suffix_matches_nothing(app: FastAPI, world: World, term: str) -> None:
    await seed_search(world)
    await add_task(world, 900600, f"Fix {term}")
    await add_project(world, 900601, f"Plan {term}")
    admin = await world.browser(app, "admin")
    result = await search(admin, term)
    assert result.status == 200
    assert result.json() == EMPTY


# AT-98: the exact display ID of a task made through the API returns that task first
async def test_exact_display_id_of_new_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await new_card(owner, PLATFORM, None, "Fresh task")
    result = await search(owner, card["display_id"])
    body = result.json()
    assert body["items"][0]["id"] == card["id"]
    assert body["items"][0] == {
        "type": "task",
        "id": card["id"],
        "display_id": card["display_id"],
        "title": "Fresh task",
        "status": "todo",
        "team": {"id": str(PLATFORM), "name": "Platform"},
        "project": None,
        "archive_labels": [],  # packet 157 (D-06)
    }


# AC3, AT-137: a number alone: exact (projects, then tasks), then prefix, then text, each once
async def test_number_alone_order(app: FastAPI, world: World) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    result = await search(contributor, "900104")
    body = result.json()
    assert set(body) == PAGE_KEYS
    # T-9001043 matches by prefix and by title, and comes once, in the prefix group.
    assert ids(body) == CONTRIBUTOR_ALL
    assert body["total"] == 7
    for item in body["items"]:
        assert set(item) == (PROJECT_KEYS if item["type"] == "project" else TASK_KEYS)
    task = body["items"][1]
    assert task["project"]["name"] == "Intranet refresh"
    assert task["project"]["display_id"].startswith("P-")


# AC4, AT-137: other terms match text only, case-insensitive. RI- is text. No risks/issues
async def test_text_and_ri_terms(app: FastAPI, world: World) -> None:
    await seed_search(world)
    await add_task(world, 900300, "Fix RI-3 report")
    await add_project(world, 900301, "Track ri-3 items")
    contributor = await world.browser(app, "contributor")
    assert await found(contributor, "ZEPHYR") == [
        "P-900104",
        "P-9001040",
        "T-900104",
        "T-9001042",
        "T-9001043",
    ]
    assert await found(contributor, "RI-3") == ["P-900301", "T-900300"]
    assert await found(contributor, "RI-") == ["P-900301", "T-900300"]


async def test_canonical_id_not_a_term(app: FastAPI, world: World) -> None:
    rows = await seed_search(world)
    # Round 4 (PM-19 A): the UUID text in a title does not make the UUID a search term
    await add_task(world, 900500, f"see {rows['T-900104']}")
    admin = await world.browser(app, "admin")
    for key in ("T-900104", "P-900104"):
        assert (await search(admin, str(rows[key]))).json() == EMPTY
        assert (await search(admin, str(rows[key]).upper())).json() == EMPTY


# Adversarial: LIKE wildcards and the escape characters are literal
async def test_like_characters_literal(app: FastAPI, world: World) -> None:
    await add_task(world, 900400, "100% done_now")
    await add_task(world, 900401, "100X doneYnow")
    await add_task(world, 900402, "path a/b")
    await add_task(world, 900403, "path axb")
    await add_task(world, 900404, "dir c\\d")
    await add_task(world, 900405, "dir cd")
    contributor = await world.browser(app, "contributor")
    assert await found(contributor, "100% done_") == ["T-900400"]
    assert await found(contributor, "a/b") == ["T-900402"]
    assert await found(contributor, "c\\d") == ["T-900404"]
    assert await found(contributor, "%") == ["T-900400"]
    assert await found(contributor, "_") == ["T-900400"]


# Adversarial: digits that are no display ID never fail and never match an ID
@pytest.mark.parametrize("term", ["T-0900104", "P-0", "T-99999999999999999999", "9" * 30])
async def test_impossible_numbers(app: FastAPI, world: World, term: str) -> None:
    await seed_search(world)
    admin = await world.browser(app, "admin")
    result = await search(admin, term)
    assert result.status == 200
    assert result.json() == EMPTY


async def test_number_with_leading_zero_matches_text(app: FastAPI, world: World) -> None:
    await add_task(world, 104, "Gate 0104")
    contributor = await world.browser(app, "contributor")
    assert await found(contributor, "0104") == ["T-104"]


# AC5: no repeat and no gap across pages, the same total on every page
async def test_paging_no_repeat_no_gap(app: FastAPI, world: World) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    seen: list[str] = []
    cursor = None
    while True:
        extra = "limit=2" + (f"&cursor={cursor}" if cursor else "")
        result = await search(contributor, "900104", extra)
        assert result.status == 200, result.body
        body = result.json()
        assert body["total"] == 7
        seen += ids(body)
        cursor = body["next_cursor"]
        if cursor is None:
            break
    assert seen == CONTRIBUTOR_ALL


def _cursor(context: str, key: list[Any]) -> str:
    raw = json.dumps({"c": context, "k": key}, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


async def test_cursor_bound_to_term(app: FastAPI, world: World) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    first = (await search(contributor, "900104", "limit=2")).json()
    cursor = first["next_cursor"]
    for term in ("900105", "zephyr", " 900104x"):
        result = await search(contributor, term, f"cursor={cursor}")
        assert result.status == 400
        assert result.json() == INVALID_CURSOR
    # The same term with surrounding spaces is the same trimmed term.
    assert (await search(contributor, " 900104 ", f"cursor={cursor}")).status == 200


@pytest.mark.parametrize(
    "key",
    [[3, 0, 1], [0, 2, 1], [0, 0, 0], [-1, 0, 1], ["0", 0, 1], [0, 0], [0, 0, 2**63], [True, 0, 1]],
)
async def test_forged_cursor_keys(app: FastAPI, world: World, key: list[Any]) -> None:
    from pm.modules.search.service import cursor_context

    contributor = await world.browser(app, "contributor")
    result = await search(contributor, "zephyr", f"cursor={_cursor(cursor_context('zephyr'), key)}")
    assert result.status == 400
    assert result.json() == INVALID_CURSOR


async def test_cursor_of_another_list(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    for cursor in (_cursor("my-tasks:x", [5]), "not-a-cursor", "x" * 2000):
        result = await search(contributor, "zephyr", f"cursor={cursor}")
        assert result.status == 400


# AC6, AC-02: a Portfolio viewer gets projects only
async def test_viewer_projects_only(app: FastAPI, world: World) -> None:
    await seed_search(world)
    viewer = await world.browser(app, "viewer")
    assert await found(viewer, "900104") == ["P-900104", "P-9001040", "P-900106"]
    assert await found(viewer, "zephyr") == ["P-900104", "P-9001040"]
    assert (await search(viewer, "T-900104")).json() == EMPTY


# AC6, AC-21: the Contributor's scope versus the administrator's
async def test_contributor_scope(app: FastAPI, world: World) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    assert await found(contributor, "900104") == CONTRIBUTOR_ALL
    assert await found(admin, "T-900104") == [
        "T-900104",
        "T-9001042",
        "T-9001043",
        "T-9001044",
        "T-9001045",
        "T-9001046",
        "T-9001047",
    ]
    # The owner reads Private budget, but not the Data operational task or Finance review.
    assert await found(owner, "T-900104") == ["T-900104", "T-9001042", "T-9001043", "T-9001044"]


# AC6, AT-137: a missing and an unreadable display ID give the same body
@pytest.mark.parametrize(
    ("name", "hidden", "missing"),
    [
        ("contributor", "T-9001044", "T-9001099"),  # restricted project, no grant
        ("contributor", "T-9001045", "T-9001098"),  # operational task of another team
        ("contributor", "P-9001047", "P-9001097"),  # restricted project
        ("viewer", "T-900104", "T-9001096"),  # a viewer reads no task (AC-02)
    ],
)
async def test_missing_and_hidden_same_body(
    app: FastAPI, world: World, name: str, hidden: str, missing: str
) -> None:
    await seed_search(world)
    browser = await world.browser(app, name)
    hidden_result = await search(browser, hidden)
    missing_result = await search(browser, missing)
    assert hidden_result.status == missing_result.status == 200
    assert hidden_result.body == missing_result.body
    assert hidden_result.json() == EMPTY


# AC6, AC-17, DEC-32.1: a retired team opens no operational task and no team grant
async def test_retired_team(app: FastAPI, world: World) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")  # a member of the retired Legacy team
    assert (await search(contributor, "T-9001046")).json() == EMPTY
    # Finance review has a Legacy team grant: no project and no task through it.
    assert (await search(contributor, "Finance")).json() == EMPTY


# AC7, D-06: an archived project, an archived task and a task of an archived project are absent
async def test_archived_records_absent(app: FastAPI, world: World) -> None:
    await seed_search(world)
    admin = await world.browser(app, "admin")
    for term in ("P-9001048", "T-9001049", "T-90010410", "Archived", "Old pilot"):
        assert (await search(admin, term)).json() == EMPTY
    body = (await search(admin, "zephyr")).body
    # Packet 167: every project result now holds `archived`, so the check names the titles.
    for title in (b"Archived zephyr", b"Archived task zephyr", b"Old pilot zephyr"):
        assert title not in body


# Adversarial: the body holds no sequence value and no count of issued numbers (AR-01)
async def test_no_sequence_disclosure(app: FastAPI, world: World) -> None:
    await seed_search(world)
    contributor = await world.browser(app, "contributor")
    body = (await search(contributor, "T-9")).json()
    assert set(body) == PAGE_KEYS
    assert body["total"] == len(body["items"]) == 4
    assert all(set(item) == TASK_KEYS for item in body["items"])


async def _number_and_title_rows(world: World) -> list[str]:
    """Records whose display number and title both match 900700, and one title-only match."""
    await add_project(world, 900700, "Plan 900700")  # exact number and name
    await add_task(world, 900700, "Fix 900700")  # exact number and title
    await add_task(world, 9007001, "Also 900700")  # prefix number and title
    await add_task(world, 900701, "Room 900700")  # title only
    await add_project(world, 9007002, "Hall 900700", archived=True)  # archived: never
    return ["P-900700", "T-900700", "T-9007001", "T-900701"]


# AC3, round 3: a record that matches by number and by title appears once, in its number group.
# The display-ID branch and the text branch never overlap, so the total counts each record once
async def test_number_and_title_match_once(app: FastAPI, world: World) -> None:
    expected = await _number_and_title_rows(world)
    contributor = await world.browser(app, "contributor")
    body = (await search(contributor, "900700", "limit=200")).json()
    assert ids(body) == expected
    assert body["total"] == 4


# AC5, round 3: pages of one row each have no repeat and no gap for such a term
async def test_number_and_title_paging(app: FastAPI, world: World) -> None:
    expected = await _number_and_title_rows(world)
    contributor = await world.browser(app, "contributor")
    seen: list[str] = []
    cursor = None
    while True:
        extra = "limit=1" + (f"&cursor={cursor}" if cursor else "")
        body = (await search(contributor, "900700", extra)).json()
        assert body["total"] == 4
        seen += ids(body)
        cursor = body["next_cursor"]
        if cursor is None:
            break
    assert seen == expected


def _decoded(cursor: str) -> dict[str, Any]:
    raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
    data: dict[str, Any] = json.loads(raw)
    return data


# Packet 078, AT-137.9 (FND-01, AR-01): a result of more than one page. The content of each
# next-page cursor is the term context and the sort key of the last shown row only: its match
# group, its record kind and its display number, which the page already shows. It holds no
# sequence value, no position in the result, no total and no count of issued numbers.
async def test_at137_9_cursor_holds_no_sequence_position(app: FastAPI, world: World) -> None:
    rows = await seed_search(world)
    contributor = await world.browser(app, "contributor")
    issued = {
        await value(world.engine, "SELECT count(*) FROM task"),
        await value(world.engine, "SELECT count(*) FROM project"),
        await value(world.engine, "SELECT max(display_number) FROM task"),
        await value(world.engine, "SELECT max(display_number) FROM project"),
        await value(world.engine, "SELECT last_value FROM task_display_number_seq"),
        await value(world.engine, "SELECT last_value FROM project_display_number_seq"),
    }
    hidden = {int(key.split("-")[1]) for key in rows} - {
        int(item["display_id"].split("-")[1])
        for item in (await search(contributor, "zephyr", "limit=200")).json()["items"]
    }
    cursors, shown, extra = 0, 0, "limit=2"
    while True:
        body = (await search(contributor, "zephyr", extra)).json()
        shown += len(body["items"])
        if body["next_cursor"] is None:
            break
        cursors += 1
        data = _decoded(body["next_cursor"])
        assert set(data) == {"c", "k"}
        assert data["c"] == cursor_context("zephyr")
        group, kind, number = data["k"]
        last = body["items"][-1]["display_id"]
        assert number == int(last.split("-")[1])
        assert kind == (KIND_TASK if last.startswith("T-") else KIND_PROJECT)
        assert 0 <= group < 10
        # the only number is the shown one: no hidden number, and no count or total in its place
        assert number not in hidden
        assert number not in issued - {int(item["display_id"][2:]) for item in body["items"]}
        assert number not in {shown, body["total"]}
        extra = f"limit=2&cursor={body['next_cursor']}"
    assert cursors >= 2
