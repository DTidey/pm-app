"""Project board filters -- packet 024 AC1 to AC4 and AC6.

KX-03 (C): title/ID text, one assignment mode (Anyone, Me, Unassigned, selected eligible people)
and responsible team, AND across fields and OR within one field, every option, count and result
in the actor's scope. KX-01 and AT-61 (C): filtered counts before pagination. KX-05 (C): the
Done counts under the other active filters. TK-03, ON-03 (C): stored assignees. AT-11 (C): one
card for several assignees. AT-37 (C part): counts stay correct and hidden records stay hidden.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from detail_support import DATA, INTRANET, LEGACY, PLATFORM, PRIVATE
from filter_support import (
    PEOPLE_KEYS,
    all_titles,
    assign_rows,
    filtered,
    new_card,
    people,
    q,
    set_state,
    todo_titles,
    totals,
)
from identity_support import Browser
from task_support import (
    FORBIDDEN,
    INVALID_CURSOR,
    INVALID_REFERENCE,
    NOT_FOUND,
    column,
    column_page,
    create_project,
)


async def _project(app: FastAPI, world: World) -> tuple[Browser, str, dict[str, dict[str, Any]]]:
    """A fresh organisation project with four tasks:
    Alpha (Platform, contributor), Beta (Platform, owner and contributor),
    Gamma (Data, no assignee), Delta (Data, admin)."""
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Filters"))["id"]
    cards = {}
    for title, team in (("Alpha", PLATFORM), ("Beta", PLATFORM), ("Gamma", DATA), ("Delta", DATA)):
        cards[title] = await new_card(owner, team, project, title)
    await assign_rows(world, cards["Alpha"]["id"], "contributor")
    await assign_rows(world, cards["Beta"]["id"], "owner", "contributor")
    await assign_rows(world, cards["Delta"]["id"], "admin")
    return owner, project, cards


async def _titles(browser: Browser, project: str, query: str) -> list[str]:
    result = await filtered(browser, project, query)
    assert result.status == 200, result.body
    return sorted(all_titles(result.json()))


def _people(world: World, *names: str) -> str:
    return "assignment=people&" + "&".join(f"assignee={world.users[name]}" for name in names)


# AC1 (KX-03, TK-03, ON-03): each assignment mode reads the stored assignees
async def test_assignment_modes(app: FastAPI, world: World) -> None:
    owner, project, _ = await _project(app, world)
    contributor = await world.browser(app, "contributor")
    assert await _titles(owner, project, "") == ["Alpha", "Beta", "Delta", "Gamma"]
    assert await _titles(owner, project, "assignment=anyone") == ["Alpha", "Beta", "Delta", "Gamma"]
    assert await _titles(owner, project, "assignment=me") == ["Beta"]
    assert await _titles(contributor, project, "assignment=me") == ["Alpha", "Beta"]
    assert await _titles(owner, project, "assignment=unassigned") == ["Gamma"]
    assert await _titles(owner, project, _people(world, "admin")) == ["Delta"]
    # OR within one field
    assert await _titles(owner, project, _people(world, "admin", "owner")) == ["Beta", "Delta"]


# AC1 (KX-03): the team field, OR within it and AND with another field
async def test_team_filter_and_combination(app: FastAPI, world: World) -> None:
    owner, project, _ = await _project(app, world)
    assert await _titles(owner, project, f"team={DATA}") == ["Delta", "Gamma"]
    both = f"team={DATA}&team={PLATFORM}"
    assert await _titles(owner, project, both) == ["Alpha", "Beta", "Delta", "Gamma"]
    assert await _titles(owner, project, f"team={DATA}&assignment=unassigned") == ["Gamma"]
    assert await _titles(owner, project, f"team={PLATFORM}&assignment=me&{q('bet')}") == ["Beta"]
    assert await _titles(owner, project, f"team={PLATFORM}&assignment=unassigned") == []


# AC1 (KX-02, AT-11): a task with several selected assignees is one card and counts once
async def test_several_assignees_one_card(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world)
    await assign_rows(world, cards["Alpha"]["id"], "owner", "admin")
    body = (await filtered(owner, project, _people(world, "owner", "contributor", "admin"))).json()
    assert sorted(all_titles(body)) == ["Alpha", "Beta", "Delta"]
    assert totals(body)["todo"] == 3


async def _text_project(app: FastAPI, world: World) -> tuple[Browser, str, list[dict[str, Any]]]:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Text"))["id"]
    titles = ["Save 50%_off", "Save 50 xoff", "Path a/b", "Back\\slash", "Plain", "Report 12"]
    cards = [await new_card(owner, PLATFORM, project, title) for title in titles]
    return owner, project, cards


# AC2 (KX-03): the text match is case-insensitive, and the LIKE wildcards match literally
async def test_text_escaping(app: FastAPI, world: World) -> None:
    owner, project, _ = await _text_project(app, world)
    assert await _titles(owner, project, q("50%_OFF")) == ["Save 50%_off"]
    assert await _titles(owner, project, q("%")) == ["Save 50%_off"]
    assert await _titles(owner, project, q("_")) == ["Save 50%_off"]
    assert await _titles(owner, project, q("a/b")) == ["Path a/b"]
    assert await _titles(owner, project, q("/")) == ["Path a/b"]
    assert await _titles(owner, project, q("k\\s")) == ["Back\\slash"]
    assert await _titles(owner, project, q("plain")) == ["Plain"]
    assert await _titles(owner, project, q("nothing like it")) == []


# AC2 (KX-03, FND-01 display-ID rule): a number matches display ID prefixes and titles, and
# `T-<number>` matches display ID prefixes only
async def test_text_display_id(app: FastAPI, world: World) -> None:
    owner, project, cards = await _text_project(app, world)
    plain = next(card for card in cards if card["title"] == "Plain")
    number = plain["display_id"].removeprefix("T-")
    assert "Plain" in await _titles(owner, project, q(number))
    assert await _titles(owner, project, q(f"t-{number}")) == ["Plain"]
    assert await _titles(owner, project, q(f"T-{number}")) == ["Plain"]
    # "12" matches the title "Report 12", but "T-12" matches no title
    assert "Report 12" in await _titles(owner, project, q("12"))
    report = next(card for card in cards if card["title"] == "Report 12")
    by_id = await _titles(owner, project, q("T-12"))
    assert ("Report 12" in by_id) == report["display_id"].startswith("T-12")
    assert await _titles(owner, project, q("T-")) == []
    assert await _titles(owner, project, q("9" * 19)) == []


# AC2 (KX-03, FND-01 limit): 200 characters pass, 201 and a NUL give 422, spaces are no filter
async def test_text_limits(app: FastAPI, world: World) -> None:
    owner, project, _ = await _text_project(app, world)
    assert (await filtered(owner, project, q("x" * 200))).status == 200
    assert (await filtered(owner, project, q(f"  {'x' * 200}  "))).status == 200
    assert (await filtered(owner, project, q("x" * 201))).status == 422
    assert (await filtered(owner, project, q("a\x00b"))).status == 422
    assert (await column_page(owner, project, "todo", q("x" * 201))).status == 422
    assert len(await _titles(owner, project, q("   "))) == 6


# AC3 (KX-01, KX-05, AT-61): each column total and the Done counts count filtered cards only
async def test_filtered_counts(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world)
    await set_state(world.engine, cards["Gamma"]["id"], "done")
    await set_state(world.engine, cards["Delta"]["id"], "done")
    await run(world.engine, "UPDATE task SET state_entered_at = now() - interval '40 days'"
              " WHERE id = :id", id=uuid.UUID(cards["Delta"]["id"]))  # fmt: skip
    body = (await filtered(owner, project, f"team={DATA}&limit=1")).json()
    assert totals(body) == {"todo": 0, "in_progress": 0, "blocked": 0, "done": 1}
    assert body["done_window"]["recent_total"] == 1
    assert body["done_window"]["all_total"] == 2
    unassigned = (await filtered(owner, project, "assignment=unassigned&done=all")).json()
    assert totals(unassigned)["done"] == 1
    assert unassigned["done_window"]["all_total"] == 1
    assert column(unassigned, "todo")["items"] == []


# AC3 adversarial (AT-37, POL-03): a filter never widens the scope. A Contributor without access
# gets the same 404 for a filtered board, and a viewer the same 403, before any reference check
async def test_filter_does_not_open_a_board(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await new_card(owner, PLATFORM, PRIVATE, "Secret")
    stranger = await world.browser(app, "stranger")
    viewer = await world.browser(app, "viewer")
    missing_team = f"team={uuid.uuid7()}"
    for query in ("", "assignment=unassigned", missing_team, q("Secret")):
        result = await filtered(stranger, PRIVATE, query)
        assert (result.status, result.json()) == (404, NOT_FOUND)
        result = await filtered(viewer, INTRANET, query)
        assert (result.status, result.json()) == (403, FORBIDDEN)


# AC4 (KX-03): a hidden team, a missing team and a person who is not eligible give one answer
async def test_references_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Refs"))["id"]
    refused = [
        f"team={LEGACY}",  # retired: the owner cannot see it
        f"team={uuid.uuid7()}",
        f"team={PLATFORM}&team={uuid.uuid7()}",
        _people(world, "viewer"),  # a Portfolio viewer is not eligible
        _people(world, "suspended"),
        _people(world, "owner", "outsider"),
        f"assignment=people&assignee={uuid.uuid7()}",
    ]
    for query in refused:
        result = await filtered(owner, project, query)
        assert (result.status, result.json()) == (422, INVALID_REFERENCE), query
        result = await column_page(owner, project, "todo", query)
        assert (result.status, result.json()) == (422, INVALID_REFERENCE), query
    admin = await world.browser(app, "admin")
    assert (await filtered(admin, project, f"team={LEGACY}")).status == 200


# AC4 adversarial: a person who cannot read a restricted project is refused there, also when the
# same person is eligible on an organisation project
async def test_person_eligible_per_project(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = _people(world, "contributor")
    assert (await filtered(owner, INTRANET, contributor)).status == 200
    result = await filtered(owner, PRIVATE, contributor)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)


# AC4 (KX-03): the parameter rules of the assignment mode and the value bounds
@pytest.mark.parametrize(
    "query",
    [
        "assignee={user}",
        "assignment=me&assignee={user}",
        "assignment=people",
        "assignment=everyone",
        "team=not-a-uuid",
        "assignment=people&assignee=not-a-uuid",
        "TOO_MANY_TEAMS",
    ],
)
async def test_parameter_rules(app: FastAPI, world: World, query: str) -> None:
    owner = await world.browser(app, "owner")
    if query == "TOO_MANY_TEAMS":
        query = "&".join(f"team={uuid.uuid7()}" for _ in range(51))
    query = query.format(user=world.users["owner"])
    assert (await filtered(owner, INTRANET, query)).status == 422
    assert (await column_page(owner, INTRANET, "todo", query)).status == 422


# AC1 (KX-04): the column page reads the filtered column, also its first page
async def test_column_page_filters(app: FastAPI, world: World) -> None:
    owner, project, _ = await _project(app, world)
    page = await column_page(owner, project, "todo", "assignment=me")
    assert page.status == 200, page.body
    assert [card["title"] for card in page.json()["items"]] == ["Beta"]
    assert page.json()["total"] == 1


# AC6 (KX-03, TK-03.P): the people list holds exactly the eligible people, names only
async def test_people_list(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await people(owner, INTRANET)
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == PEOPLE_KEYS
    assert [person["name"] for person in body["items"]] == [
        "Admin",
        "Contributor",
        "Owner",
        "Stranger",
    ]
    assert all(set(person) == {"id", "name"} for person in body["items"])
    assert body["total"] == 4
    private = (await people(owner, PRIVATE)).json()
    assert [person["name"] for person in private["items"]] == ["Admin", "Owner"]


# AC6: the people list pages with a cursor bound to the project
async def test_people_pages(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first = (await people(owner, INTRANET, "limit=3")).json()
    assert len(first["items"]) == 3
    rest = (await people(owner, INTRANET, f"limit=3&cursor={first['next_cursor']}")).json()
    assert [person["name"] for person in rest["items"]] == ["Stranger"]
    assert rest["next_cursor"] is None
    other = await people(owner, PRIVATE, f"cursor={first['next_cursor']}")
    assert (other.status, other.json()) == (400, INVALID_CURSOR)


# AC6 (AC-02): a viewer gets 403 on a visible project, and an invisible project gives 404
async def test_people_denied(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    result = await people(viewer, INTRANET)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    stranger = await world.browser(app, "stranger")
    for project in (PRIVATE, uuid.uuid7()):
        result = await people(stranger, project)
        assert (result.status, result.json()) == (404, NOT_FOUND)


# AC3 adversarial (ON-02): a suspended stored assignee is not offered and not accepted, but the
# assignment still counts as stored, so the task is not "Unassigned"
async def test_suspended_assignee_stays_stored(app: FastAPI, world: World) -> None:
    owner, project, cards = await _project(app, world)
    await assign_rows(world, cards["Gamma"]["id"], "suspended")
    names = [person["name"] for person in (await people(owner, project)).json()["items"]]
    assert "Suspended" not in names
    assert await _titles(owner, project, "assignment=unassigned") == []
    assert todo_titles((await filtered(owner, project, "")).json())


# Review round 2 (AC2, FND-01): a `T-` term with a number longer than a display ID matches no
# display ID and never falls back to the title, also when a title holds the same text
async def test_long_display_id_term_matches_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Long ID"))["id"]
    term = "T-12345678901234567890"
    await new_card(owner, PLATFORM, project, f"Ticket {term}")
    assert await _titles(owner, project, q(term)) == []
    assert await _titles(owner, project, q(term.lower())) == []
    # A plain long number still matches the title text
    assert await _titles(owner, project, q("12345678901234567890")) == [f"Ticket {term}"]
