"""Card field values on board answers -- packet 102 AC1 to AC3.

CF-06, KX-02 (C): a project board shows the organisation task fields with "show on cards" and the
project custom fields in `card_field_keys`. A team board shows organisation fields only (AC-24
rule 7). AC-25 rule 10 and CF-09 (C): a field that the board does not show is absent. CF-08 and
CF-16 (C): an inactive person shows as inactive. One query for each board answer, never one for
each card. AT-55 (inactive person part), AT-56 (display part), AT-107 (no value of an unreadable
card) and AT-122 (person display).

Fixture: the owner and the contributor are members of Platform. Platform has a team grant to
Research pipeline. Private budget is restricted to the owner.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run
from board_field_support import card, put_values
from card_value_support import (
    CARD_FIELD_KEYS,
    CARD_VALUE_KEYS,
    READS,
    bulk_cards,
    by_title,
    flag,
    set_card_keys,
    shown_keys,
    shown_setup,
    statements,
    todo_cards,
    values_of,
)
from detail_support import DATA, INTRANET, PLATFORM, PRIVATE, RESEARCH
from field_support import act
from person_support import suspend
from pm.modules.boards.card_fields import shown_fields
from pm.modules.projects.models import project
from pm.policy.selectors import visible_projects
from team_board_support import add
from value_support import field, option

EVERY = pytest.mark.parametrize("name", list(READS))
PROJECT_READS = ["project-board", "project-column"]


async def read(browser: Any, name: str, query: str = "") -> dict[str, Any]:
    result = await get(browser, READS[name], query)
    assert result.status == 200, (name, result.body)
    body: dict[str, Any] = result.json()
    return body


# AC1 (AT-56, CF-06, AC-24 rule 7): the project board shows the organisation field with "show on
# cards" and the chosen project field. The team board shows the organisation field only. A field
# that the board does not show is absent from the card, never null.
@EVERY
async def test_at56_shown_fields_on_every_read(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    stored = {definition["key"]: label for label, definition in found.items()}
    await card(world, "A", stored)
    body = await read(await world.browser(app, "owner"), name)
    expected = [found["shown"]["key"]]
    if name in PROJECT_READS:
        expected.append(found["chosen"]["key"])
    assert shown_keys(body) == expected
    assert all(set(item) == CARD_FIELD_KEYS for item in body["card_fields"])
    assert body["card_fields"][0]["label"] == "Shown"
    (only,) = todo_cards(body)
    assert all(set(item) == CARD_VALUE_KEYS for item in only["card_values"])
    assert values_of(only) == {key: stored[key] for key in expected}


# AC1 (AT-56): with "show on cards" off, the organisation field leaves every board. Turned on
# again, it comes back.
async def test_at56_show_on_cards_off_and_on(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    await card(world, "A", {found["shown"]["key"]: "s"})
    owner = await world.browser(app, "owner")
    await flag(admin, found["shown"], False)
    for name in READS:
        body = await read(owner, name)
        assert found["shown"]["key"] not in shown_keys(body), name
        assert found["shown"]["key"] not in values_of(by_title(body, "A")), name
    await flag(admin, found["shown"], True)
    assert values_of(by_title(await read(owner, "team-board"), "A")) == {found["shown"]["key"]: "s"}


# AC1 (AC-24 rule 7, CF-06): a project field is never on a team board, also on an operational
# card and on a card of another project. The project board of Intranet shows no Research field.
async def test_project_field_never_on_team_board(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    every = {definition["key"]: "v" for definition in found.values()}
    await card(world, "R", every)
    operational = await add(world, PLATFORM, None, "O", rank="b0")
    await put_values(world, operational, every)
    await card(world, "I", every, project=INTRANET)
    owner = await world.browser(app, "owner")
    team = await read(owner, "team-board")
    for title in ("R", "O", "I"):
        assert list(values_of(by_title(team, title))) == [found["shown"]["key"]], title
    intranet = (await get(owner, f"/api/v1/projects/{INTRANET}/board")).json()
    assert shown_keys(intranet) == [found["shown"]["key"]]
    assert list(values_of(by_title(intranet, "I"))) == [found["shown"]["key"]]


# AC1 (CF-09, AT-57 card part): a retired organisation field and a retired chosen project field
# leave the cards. The stored values stay.
@EVERY
async def test_retired_fields_leave_cards(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    await card(world, "A", {found["shown"]["key"]: "s", found["chosen"]["key"]: "c"})
    for label in ("shown", "chosen"):
        assert (await act(admin, found[label]["id"], "retire")).status == 200
    body = await read(await world.browser(app, "owner"), name)
    assert body["card_fields"] == []
    assert by_title(body, "A")["card_values"] == []


# AC1: an empty value is null, in the order of `card_fields`. A person field holds an empty list
# of people. Values of other types keep their stored form (option IDs, numbers, booleans).
async def test_empty_and_typed_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    single = await flag(admin, await field(admin, "single_select", label="Stage"), True)
    person = await flag(admin, await field(admin, "person", label="Reviewer"), True)
    number = await flag(admin, await field(admin, "number", label="Size"), True)
    high = option(single, "High")
    await card(world, "Full", {single["key"]: high, number["key"]: 2.5})
    await card(world, "Empty", {})
    body = await read(await world.browser(app, "owner"), "project-board")
    assert shown_keys(body) == [single["key"], person["key"], number["key"]]
    assert by_title(body, "Full")["card_values"] == [
        {"key": single["key"], "value": high, "people": None},
        {"key": person["key"], "value": None, "people": []},
        {"key": number["key"], "value": 2.5, "people": None},
    ]
    assert [item["value"] for item in by_title(body, "Empty")["card_values"]] == [None] * 3
    assert body["card_fields"][0]["settings"]["options"][0]["label"] == "High"


# AC1 (AT-55, AT-122, CF-08, CF-16): a stored person shows with the current name. A suspended
# person stays stored and shows as inactive. An ID that names no user stays in the value and
# shows no person.
@EVERY
async def test_at55_inactive_person_on_cards(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    person = await flag(admin, await field(admin, "person", label="Reviewer"), True)
    owner, contributor, ghost = world.users["owner"], world.users["contributor"], uuid.uuid7()
    stored = [str(contributor), str(ghost), str(owner)]
    await card(world, "A", {person["key"]: stored})
    await suspend(admin, contributor)
    (item,) = by_title(await read(await world.browser(app, "owner"), name), "A")["card_values"]
    assert item["value"] == stored
    assert [(p["id"], p["active"]) for p in item["people"]] == [
        (str(contributor), False),
        (str(owner), True),
    ]
    assert set(item["people"][0]) == {"id", "name", "active"}  # no email (AC-26 rule 9)


# AC1 adversarial (AC-25 rules 10 and 17): a key of another project in `card_field_keys` (written
# outside the API) shows nothing. A stored value under a key that the board does not show, and a
# stored value of an unknown key, stay absent.
async def test_foreign_and_unknown_keys_absent(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    foreign = await field(admin, "text", INTRANET, label="Foreign")
    await run(
        world.engine,
        "UPDATE project SET card_field_keys = card_field_keys || CAST(:key AS text) WHERE id = :id",
        key=foreign["key"],
        id=RESEARCH,
    )
    await card(world, "A", {foreign["key"]: "x", "f_zzzzzz": "y", found["other"]["key"]: "o"})
    body = await read(await world.browser(app, "owner"), "project-board")
    assert shown_keys(body) == [found["shown"]["key"], found["chosen"]["key"]]
    assert values_of(by_title(body, "A")) == {
        found["shown"]["key"]: None,
        found["chosen"]["key"]: None,
    }


# AC1 adversarial (AT-107, AC-18, AC-27 rule 7): a card of a restricted project that the reader
# cannot read is absent from the team board, so none of its values reaches the reader. The owner
# reads it with its values.
async def test_at107_unreadable_card_has_no_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    await card(world, "Secret", {found["shown"]["key"]: "hidden value"}, project=PRIVATE)
    contributor = await read(await world.browser(app, "contributor"), "team-board")
    assert "hidden value" not in str(contributor)
    owner = await read(await world.browser(app, "owner"), "team-board")
    assert values_of(by_title(owner, "Secret")) == {found["shown"]["key"]: "hidden value"}


# AC3: no query runs for each card. 2 and 40 cards with person values run the same number of
# statements, on both boards and their column pages.
@EVERY
async def test_statements_do_not_grow_with_cards(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    person = await flag(admin, await field(admin, "person", label="Reviewer"), True)
    owner = await world.browser(app, "owner")
    values = {found["shown"]["key"]: "s", found["chosen"]["key"]: "c"}
    counts = []
    for count in (2, 38):
        people = [str(world.users["owner"]), str(world.users["contributor"])]
        await bulk_cards(world, count, {**values, person["key"]: people})
        for state in ("in_progress", "done"):
            await bulk_cards(world, 1, {person["key"]: [str(uuid.uuid7())]}, state)
        with statements(app) as traced:
            body = await read(owner, name, "limit=50")
        counts.append(len(traced))
        assert len(todo_cards(body)) == {2: 2, 38: 40}[count]
    assert counts[0] == counts[1], counts


# AC3: a shown person field with values adds exactly one statement (the people) to a board
# answer, compared with the same answer when no field is shown.
async def test_card_values_add_bounded_statements(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    person = await field(admin, "person", label="Reviewer")
    await bulk_cards(world, 20, {person["key"]: [str(world.users["owner"])]})
    with statements(app) as plain:
        await read(owner, "project-board")
    await flag(admin, person, True)
    with statements(app) as shown:
        body = await read(owner, "project-board")
    assert len(todo_cards(body)) == 20
    assert len(shown) == len(plain) + 1, (len(plain), len(shown))


# AC2 (CF-06): `card_field_keys` and the "show on cards" flag change what the next read shows.
async def test_card_keys_change_next_read(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    await card(world, "A", {found["chosen"]["key"]: "c", found["other"]["key"]: "o"})
    await set_card_keys(admin, RESEARCH, [found["other"]["key"]])
    body = await read(await world.browser(app, "owner"), "project-board")
    assert shown_keys(body) == [found["shown"]["key"], found["other"]["key"]]
    assert values_of(by_title(body, "A"))[found["other"]["key"]] == "o"


# AC2 adversarial (packet 097 rule): a stored person value of another form, written outside the
# API, never fails the board read. It keeps its stored value and names nobody. A valid ID next
# to such elements still shows its person. An upper-case ID shows the person too.
@EVERY
async def test_wrong_person_form_never_fails(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    person = await flag(admin, await field(admin, "person", label="Reviewer"), True)
    owner = str(world.users["owner"])
    forms: dict[str, Any] = {
        "S": owner,
        "N": 5,
        "O": {"id": owner},
        "M": ["not-a-uuid", 7, None, {"id": owner}, owner.upper()],
    }
    for title, stored in forms.items():
        await card(world, title, {person["key"]: stored})
    body = await read(await world.browser(app, "owner"), name)
    for title, stored in forms.items():
        (item,) = by_title(body, title)["card_values"]
        assert item["value"] == stored, title
        expected = [owner] if title == "M" else []
        assert [found["id"] for found in item["people"]] == expected, title


# AC1 (AT-107, AC-25 rule 10, AC-02): no role reads a board without `field.read`. Both need a
# Contributor or an administrator (`_team_board()`, `project.board.read` and `_field_read()` in
# `pm/policy/actions.py`). So the Portfolio viewer gets the board refusal, with no card field.
async def test_at107_viewer_reads_no_board(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    await card(world, "A", {found["shown"]["key"]: "secret"}, project=INTRANET)
    viewer = await world.browser(app, "viewer")
    project = await get(viewer, f"/api/v1/projects/{INTRANET}/board")
    assert project.status == 403 and "card_fields" not in project.json()
    team = await get(viewer, f"/api/v1/teams/{DATA}/board")
    assert team.status == 404 and "secret" not in team.body.decode()


# AC1 (AT-107, AC-25 rule 10): `shown_fields()` drops every field that the reader cannot read.
# A reader denied `field.read` (a Portfolio viewer) gets no field on a project board and on a team
# board. A Contributor gets the shown organisation field and the chosen project field.
async def test_shown_fields_denied_field_read(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await shown_setup(admin)
    viewer, contributor = await world.actor("viewer"), await world.actor("contributor")
    async with app.state.engine.connect() as connection:
        statement = visible_projects(contributor).where(project.c.id == RESEARCH)
        research = (await connection.execute(statement)).one()
        assert await shown_fields(connection, viewer, research) == []
        assert await shown_fields(connection, viewer, None) == []
        keys = [row.key for row in await shown_fields(connection, contributor, research)]
    assert keys == [found["shown"]["key"], found["chosen"]["key"]]
