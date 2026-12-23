"""Board custom field filters -- packet 097 AC1 to AC5 and AC8.

Spec 065 section f, "Board filter and Sort by". CF-13, KX-01, KX-03, KX-11 (C), DEC-29.5 and
AC-29 rule 10 (C), Decision 13. ARCHITECTURE.md 5.3 (P): a retired or unreadable field is
ignored with a notice. AT-57, AT-61, AT-72, AT-99 and AT-123 (board filter parts).
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get
from board_field_support import (
    card,
    cf,
    is_validation,
    key_of,
    notice,
    project_read,
    project_todo,
    put_values,
    seed_cards,
    span,
    team_read,
    team_todo,
)
from detail_support import INTRANET, PLATFORM, PRIVATE, RESEARCH
from field_support import act, new_field, promote
from identity_support import Browser
from link_support import link
from pm.modules.boards.filters import filter_digest
from pm.modules.boards.schemas import BoardFilter, FieldFilter
from pm.modules.fields.enums import FieldType
from task_support import INVALID_CURSOR
from value_support import field, option


async def _both(owner: Browser, query: str) -> list[str]:
    """The To Do titles of the Research board and of the Platform team board. They agree."""
    on_project = await project_todo(owner, query)
    assert await team_todo(owner, query) == on_project, query
    return on_project


# ---- AC1: the filter forms on both board kinds (CF-13, KX-03, AT-61, AT-99) ----


# AC1 (AT-61, KX-03, CF-13): options combine with OR. Multi-select and person match any selected
# value. Checkbox matches the stored true or false. The same on the project and the team board.
async def test_at61_option_filters_on_both_boards(app: FastAPI, world: World) -> None:
    owner, found = await seed_cards(app, world)
    single, multi = key_of(found, "single_select"), key_of(found, "multi_select")
    person, checkbox = key_of(found, "person"), key_of(found, "checkbox")
    high, low = option(found["single_select"], "High"), option(found["single_select"], "Low")
    assert await _both(owner, cf(single, high)) == ["A", "D"]
    assert await _both(owner, cf(single, high, low)) == ["A", "B", "D"]
    assert await _both(owner, cf(multi, option(found["multi_select"], "Low"))) == ["A", "B"]
    assert await _both(owner, cf(multi, option(found["multi_select"], "High"))) == ["A"]
    assert await _both(owner, cf(person, str(world.users["owner"]))) == ["A", "D"]
    every = cf(person, str(world.users["owner"]), str(world.users["contributor"]))
    assert await _both(owner, every) == ["A", "B", "D"]
    assert await _both(owner, cf(checkbox, "true")) == ["A"]
    assert await _both(owner, cf(checkbox, "false")) == ["B"]
    assert await _both(owner, cf(checkbox, "true", "false")) == ["A", "B"]


# AC1 (AT-61, RCF-01 forms): date and number ranges are inclusive. A range excludes the card
# without a value. One bound is an open range.
async def test_at61_ranges_are_inclusive(app: FastAPI, world: World) -> None:
    owner, found = await seed_cards(app, world)
    date, number = key_of(found, "date"), key_of(found, "number")
    assert await _both(owner, span(date, "2026-01-10", "2026-01-31")) == ["A", "D"]
    assert await _both(owner, span(date, "2026-01-31")) == ["B", "D"]
    assert await _both(owner, span(date, None, "2026-01-09")) == []
    assert await _both(owner, span(number, "-3", "5")) == ["A", "D"]
    assert await _both(owner, span(number, None, "10.5")) == ["A", "B", "D"]
    assert await _both(owner, span(number, "5.000001")) == ["B"]


# AC1 (AT-99, DEC-21): "Due date", "Priority" and "Labels" filter together, AND across fields.
async def test_at99_due_date_priority_and_labels(app: FastAPI, world: World) -> None:
    owner, found = await seed_cards(app, world)
    high = option(found["single_select"], "High")
    labels = option(found["multi_select"], "Low")
    due = span(key_of(found, "date"), "2026-01-01", "2026-01-31")
    single, multi = key_of(found, "single_select"), key_of(found, "multi_select")
    query = f"{due}&{cf(single, high)}&{cf(multi, labels)}"
    assert await _both(owner, query) == ["A"]


# AC1 (AT-61): text, long text and URL are not filterable. The refusal is the validation answer
# of the parameter, on both boards.
@pytest.mark.parametrize("kind", ["text", "long_text", "url"])
async def test_at61_text_types_refused(app: FastAPI, world: World, kind: str) -> None:
    owner, found = await seed_cards(app, world)
    query = cf(key_of(found, kind), "x")
    assert is_validation(await project_read(owner, query), f"cf.{key_of(found, kind)}")
    assert is_validation(await team_read(owner, query), f"cf.{key_of(found, kind)}")


# ---- AC2: counts, digest and cursor (KX-01, KX-04, AT-61) ----


# AC2 (KX-01, AT-61): the filtered column count comes before pagination. Load more reads the
# filtered column. A cursor of another custom field filter gives 400.
async def test_at61_counts_before_pagination(app: FastAPI, world: World) -> None:
    owner, found = await seed_cards(app, world)
    single = key_of(found, "single_select")
    query = cf(single, option(found["single_select"], "High"))
    body = (await project_read(owner, f"{query}&limit=1")).json()
    (todo,) = [c for c in body["columns"] if c["status"] == "todo"]
    assert (todo["total"], [c["title"] for c in todo["items"]]) == (2, ["A"])
    path = f"/api/v1/projects/{RESEARCH}/board/columns/todo"
    page = await get(owner, path, f"{query}&limit=1&cursor={todo['next_cursor']}")
    assert [c["title"] for c in page.json()["items"]] == ["D"]
    other = cf(single, option(found["single_select"], "Low"))
    refused = await get(owner, path, f"{other}&limit=1&cursor={todo['next_cursor']}")
    assert (refused.status, refused.json()) == (400, INVALID_CURSOR)
    plain = await get(owner, path, f"limit=1&cursor={todo['next_cursor']}")
    assert (plain.status, plain.json()) == (400, INVALID_CURSOR)


# AC2 (KX-04): equivalent forms share one digest. Value order, duplicates and the number form do
# not change it, so a cursor stays valid. Team board Load more reads the filtered column too.
async def test_equivalent_filters_share_a_cursor(app: FastAPI, world: World) -> None:
    owner, found = await seed_cards(app, world)
    number = key_of(found, "number")
    body = (await team_read(owner, f"{span(number, '-3', '10.5')}&limit=1")).json()
    (todo,) = [c for c in body["columns"] if c["status"] == "todo"]
    assert todo["total"] == 3
    path = f"/api/v1/teams/{PLATFORM}/board/columns/todo"
    same = f"{span(number, '-3.000', '1.05e1')}&limit=5&cursor={todo['next_cursor']}"
    page = await get(owner, path, same)
    assert [c["title"] for c in page.json()["items"]] == ["B", "D"], page.body


# AC2 (KX-01): a filter without custom fields keeps the digest of packets 024 and 075. A custom
# field filter changes it, and the canonical form does not depend on the request order.
def test_digest_covers_field_filters() -> None:
    plain = BoardFilter()
    assert filter_digest(plain) == filter_digest(BoardFilter(fields=()))
    one = FieldFilter("f_aaaaaa", ("opt_aaaaaa",), None, None, FieldType.SINGLE_SELECT)
    two = FieldFilter("f_aaaaaa", ("opt_bbbbbb",), None, None, FieldType.SINGLE_SELECT)
    assert filter_digest(BoardFilter(fields=(one,))) != filter_digest(plain)
    assert filter_digest(BoardFilter(fields=(one,))) != filter_digest(BoardFilter(fields=(two,)))
    ranged = FieldFilter("f_aaaaaa", (), "1", None, FieldType.NUMBER)
    capped = FieldFilter("f_aaaaaa", (), None, "1", FieldType.NUMBER)
    assert filter_digest(BoardFilter(fields=(ranged,))) != filter_digest(
        BoardFilter(fields=(capped,))
    )


# ---- AC3: Decision 13, at most 10 custom field filters ----


# AC3 (Decision 13): 10 custom field filters pass. An 11th is refused, never dropped. Unknown keys
# count, so the limit discloses nothing about fields.
async def test_decision13_eleventh_filter_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    keys = [f"f_{index:06d}" for index in range(11)]
    ten = "&".join(cf(key, "true") for key in keys[:10])
    result = await project_read(owner, ten)
    assert result.status == 200, result.body
    assert notice(result.json()) == {"keys": keys[:10], "sort_reset": False}
    eleven = f"{ten}&{cf(keys[10], 'true')}"
    assert is_validation(await project_read(owner, eleven), "cf.")
    assert is_validation(await team_read(owner, eleven), "cf.")
    path = f"/api/v1/projects/{RESEARCH}/board/columns/todo"
    assert is_validation(await get(owner, path, eleven), "cf.")


# ---- AC4: field scope and the notice (KX-11, AT-72, AT-57, AT-123) ----


def _masked(body: dict[str, Any], key: str) -> dict[str, Any]:
    """The answer with the request key replaced, to compare two answers for two keys. The Done
    cutoff is the request time, and each sealed cursor has its own nonce."""
    found = dict(body)
    found["done_window"] = {**found["done_window"], "cutoff": None}
    found["columns"] = [{**c, "next_cursor": c["next_cursor"] is None} for c in found["columns"]]
    if found["field_notice"] is not None:
        keys = ["KEY" if k == key else k for k in found["field_notice"]["keys"]]
        found["field_notice"] = {**found["field_notice"], "keys": keys}
    return found


async def _same_as_unknown(read: Any, browser: Browser, key: str, value: str) -> dict[str, Any]:
    """The answer for `key` equals the answer for an unknown key, apart from the echoed key."""
    unknown = "f_zzzzzz"
    known = await read(browser, f"{cf(key, value)}&sort=cf.{key}&dir=desc")
    missing = await read(browser, f"{cf(unknown, value)}&sort=cf.{unknown}&dir=desc")
    assert known.status == missing.status == 200, (known.body, missing.body)
    assert _masked(known.json(), key) == _masked(missing.json(), unknown)
    assert notice(known.json()) == {"keys": [key], "sort_reset": True}
    return dict(known.json())


# AC4 (KX-11, CF-06, AT-72, AT-97): a project board offers that project's fields, also when they
# are not on cards (DEC-27). The team board ignores them like an unknown key, and so does the
# board of another project.
async def test_at72_project_field_scope(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await field(admin, "single_select", project=RESEARCH, label="Stage")
    await card(world, "Staged", {stage["key"]: option(stage, "High")})
    await card(world, "Other", {})
    query = cf(stage["key"], option(stage, "High"))
    result = await project_read(owner, query)
    assert (todo_of(result.json()), notice(result.json())) == (["Staged"], None)
    team = await _same_as_unknown(team_read, owner, stage["key"], option(stage, "High"))
    assert todo_of(team) == ["Staged", "Other"]
    other = await _same_as_unknown(
        lambda b, q: project_read(b, q, INTRANET), owner, stage["key"], option(stage, "High")
    )
    assert todo_of(other) == []


# AC4 (AT-72, AC-24 rule 6): a Contributor who cannot read the restricted project gets the
# answer of an unknown key for its field, with no label, help text or option in the answer.
async def test_at72_restricted_project_field_is_unknown(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    secret = await field(admin, "single_select", project=PRIVATE, label="Secret stage")
    await card(world, "Private", {secret["key"]: option(secret, "High")}, project=PRIVATE)
    await card(world, "Open", {})
    contributor = await world.browser(app, "contributor")
    body = await _same_as_unknown(team_read, contributor, secret["key"], option(secret, "High"))
    assert todo_of(body) == ["Open"]
    for leak in ("Secret stage", "High", "Low"):
        assert leak not in str(body)


# AC4 (AT-57, CF-09): a retired field leaves the board filters. The filter is ignored with the
# notice, and the stored values stay. A restore makes the filter work again.
async def test_at57_retired_field_is_ignored(app: FastAPI, world: World) -> None:
    owner, found = await seed_cards(app, world)
    admin = await world.browser(app, "admin")
    single = found["single_select"]
    query = cf(single["key"], option(single, "High"))
    assert (await act(admin, single["id"], "retire")).status == 200
    result = await project_read(owner, query)
    assert todo_of(result.json()) == ["A", "B", "C", "D"]
    assert notice(result.json()) == {"keys": [single["key"]], "sort_reset": False}
    assert (await act(admin, single["id"], "restore")).status == 200
    restored = await project_read(owner, query)
    assert (todo_of(restored.json()), notice(restored.json())) == (["A", "D"], None)


# AC4 (AT-61, CF-14): a promoted single-select field is an organisation field, so the team board
# filters by it. A promoted text field is still not filterable.
async def test_at61_promoted_field_in_board_filters(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await field(admin, "single_select", project=RESEARCH, label="Stage")
    note = await field(admin, "text", project=RESEARCH, label="Note")
    await card(world, "Staged", {stage["key"]: option(stage, "High"), note["key"]: "x"})
    await card(world, "Other", {})
    query = cf(stage["key"], option(stage, "High"))
    assert notice((await team_read(owner, query)).json()) is not None
    assert (await promote(admin, stage["id"], if_match=stage["revision"])).status == 200
    assert (await promote(admin, note["id"], if_match=note["revision"])).status == 200
    result = await team_read(owner, query)
    assert (todo_of(result.json()), notice(result.json())) == (["Staged"], None)
    assert is_validation(await team_read(owner, cf(note["key"], "x")), f"cf.{note['key']}")


# AC4 (AT-123, CF-17): after a move to Intranet, the moved task holds no Research value, so
# neither board filter finds it by that value. Research's field is unknown on the Intranet board.
async def test_at123_moved_task_leaves_filters(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await field(admin, "single_select", project=RESEARCH, label="Stage")
    task_id = await card(world, "Moved", {stage["key"]: option(stage, "High")})
    query = cf(stage["key"], option(stage, "High"))
    assert await project_todo(owner, query) == ["Moved"]
    assert (await link(owner, task_id, INTRANET, if_match=1)).status == 200, "move"
    assert await project_todo(owner, query) == []
    moved = await project_read(owner, query, INTRANET)
    assert (todo_of(moved.json()), notice(moved.json())["keys"]) == (["Moved"], [stage["key"]])
    assert notice((await team_read(owner, query)).json())["keys"] == [stage["key"]]


def todo_of(body: dict[str, Any]) -> list[str]:
    (column,) = [c for c in body["columns"] if c["status"] == "todo"]
    return [item["title"] for item in column["items"]]


# ---- AC5: My tasks and search (AT-97, AT-61, CF-13, FND-01) ----


# AC5 (AT-97, DEC-24): My tasks and search refuse custom field filters and sorts.
@pytest.mark.parametrize(
    ("path", "query", "name"),
    [
        ("/api/v1/my-tasks", "cf.f_aaaaaa=true", "cf.f_aaaaaa"),
        ("/api/v1/my-tasks", "cf.f_aaaaaa.from=1", "cf.f_aaaaaa.from"),
        ("/api/v1/my-tasks", "sort=cf.f_aaaaaa", "sort"),
        ("/api/v1/search", "q=alpha&cf.f_aaaaaa=true", "cf.f_aaaaaa"),
        ("/api/v1/search", "q=alpha&sort=cf.f_aaaaaa", "sort"),
    ],
)
async def test_at97_my_tasks_and_search_refuse_fields(
    app: FastAPI, world: World, path: str, query: str, name: str
) -> None:
    owner = await world.browser(app, "owner")
    assert is_validation(await get(owner, path, query), name)


# AC5 (AT-61, CF-13, FND-01): search does not search custom field values.
async def test_at61_search_ignores_custom_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    note = await field(admin, "text", label="Note")
    task_id = await card(world, "Plain title", {})
    await put_values(world, task_id, {note["key"]: "Zanzibar7731"})
    owner = await world.browser(app, "owner")
    result = await get(owner, "/api/v1/search", "q=Zanzibar7731")
    assert result.status == 200, result.body
    assert result.json()["items"] == []


# ---- AC8: entry before input (AC-02, AC-18) ----


# AC8 adversarial: a Portfolio viewer gets 403 on a visible project board with custom field
# parameters. The team board answers 404 before it checks any parameter (packet 075 round 2).
async def test_viewer_gets_entry_answer_first(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    good = "cf.f_aaaaaa=true&sort=cf.f_aaaaaa&dir=desc"
    assert (await project_read(viewer, good, INTRANET)).status == 403
    bad = "cf.f_aaaaaa.from=x&cf.F=1&sort=cf.f_aaaaaa"
    assert (await team_read(viewer, bad)).status == 404
    key = (await new_field(await world.browser(app, "admin"), "Flag", "checkbox"))["key"]
    assert (await team_read(viewer, cf(key, "true"))).status == 404
