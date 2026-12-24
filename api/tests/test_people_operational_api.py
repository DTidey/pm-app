"""The people search of a new operational task -- packet 102 AC6 and AC7.

`GET /api/v1/people?field_id=&record_type=task` with neither `task_id` nor `project_id`: the
person field of a new operational task on a team board (packet 094 follow-up, spec 065 section f).
AC-26 rule 8 (C): the actor can create an operational task (AC-07, AC-17) and the field is an
active organisation person field on tasks. Every other request gets the missing-record answer.
CF-08, CF-16, AC-26 rules 1 and 9 (C): enabled users only, each with the ID, the name and the
team names. The page limit of 20 (P). AT-55 (picker part), AT-80 and AT-122 (picker response).

Fixture: the owner and the contributor are members of Platform. The admin is a member of no team.
The stranger is a Contributor of no team. The viewer is a Portfolio viewer.
"""

from __future__ import annotations

from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from detail_support import LEGACY, RESEARCH, add_member
from field_support import act
from person_support import CANDIDATE_KEYS, PAGE_KEYS, people, person_name, seed_people, suspend
from pm.common.pagination import encode_cursor
from pm.modules.fields.people import OPERATIONAL, people_context
from task_support import INVALID_CURSOR, NOT_FOUND
from value_support import field

RECORD_TYPE_NOT_AVAILABLE = {
    "type": "record_type_not_available",
    "title": "Custom fields on this record type are not available yet.",
    "status": 422,
}


def operational(definition: dict[str, Any], extra: str = "") -> str:
    return f"field_id={definition['id']}&record_type=task{extra}"


async def every_name(browser: Any, query: str) -> list[str]:
    names: list[str] = []
    cursor = None
    while True:
        page = await people(browser, query + (f"&cursor={cursor}" if cursor else ""))
        assert page.status == 200, page.body
        body = page.json()
        assert set(body) == PAGE_KEYS and len(body["items"]) <= 20
        assert all(set(item) == CANDIDATE_KEYS for item in body["items"])
        names += [item["name"] for item in body["items"]]
        cursor = body["next_cursor"]
        if cursor is None:
            return names


# AC6 (AC-26 rule 8, AT-80): a Contributor member of a team and an administrator search the
# people of an organisation person field for a new operational task. The answer holds the ID,
# the name and the team names only (AT-122), with pages of 20 (P).
@pytest.mark.parametrize("who", ["contributor", "owner", "admin"])
async def test_operational_search_allowed(app: FastAPI, world: World, who: str) -> None:
    admin = await world.browser(app, "admin")
    reviewer = await field(admin, "person", label="Reviewer")
    seeded = await seed_people(world.engine)
    browser = await world.browser(app, who)
    names = await every_name(browser, operational(reviewer, "&q=Picker"))
    assert names == [person_name(index) for index in range(1, len(seeded) + 1)]
    first = (await people(browser, operational(reviewer, "&q=Picker person 01"))).json()
    (item,) = first["items"]
    assert item == {"id": str(seeded[0]), "name": person_name(1), "teams": ["Data", "Platform"]}


# AC6 (CF-08, AC-26 rule 1, AT-81): a suspended person leaves the list.
async def test_operational_search_excludes_inactive(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    reviewer = await field(admin, "person", label="Reviewer")
    seeded = await seed_people(world.engine, 3)
    await suspend(admin, seeded[1])
    browser = await world.browser(app, "contributor")
    names = await every_name(browser, operational(reviewer, "&q=Picker"))
    assert names == [person_name(1), person_name(3)]
    everyone = await every_name(browser, operational(reviewer))
    assert "Suspended" not in everyone and "Contributor" in everyone


# AC7 (AC-26 rule 8, AC-17, AC-02): a Contributor of no team, a Contributor whose only team is
# retired and a Portfolio viewer cannot create an operational task. They get the missing-record
# answer, as for an unknown field.
@pytest.mark.parametrize("who", ["stranger", "retired-member", "viewer"])
async def test_operational_search_refused(app: FastAPI, world: World, who: str) -> None:
    admin = await world.browser(app, "admin")
    reviewer = await field(admin, "person", label="Reviewer")
    name = who
    if who == "retired-member":
        await add_member(world.engine, LEGACY, world.users["stranger"])
        name = "stranger"
    result = await people(await world.browser(app, name), operational(reviewer))
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC7 adversarial (CF-07, AC-24 rule 7): an operational task holds no project custom field. A
# project person field, a field of another type, a retired person field and an unknown field
# all get the missing-record answer for a member of Platform.
@pytest.mark.parametrize("case", ["project", "text", "retired", "unknown"])
async def test_operational_search_needs_organisation_person_field(
    app: FastAPI, world: World, case: str
) -> None:
    admin = await world.browser(app, "admin")
    if case == "project":
        definition = await field(admin, "person", RESEARCH, label="Project reviewer")
    elif case == "text":
        definition = await field(admin, "text", label="Notes")
    else:
        definition = await field(admin, "person", label="Reviewer")
    if case == "retired":
        assert (await act(admin, definition["id"], "retire")).status == 200
    if case == "unknown":
        definition = {"id": "019ae4c0-0000-7000-8000-00000000ffff"}
    result = await people(await world.browser(app, "contributor"), operational(definition))
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC7 adversarial (packet 019 cursor rule): the cursor of the operational search does not open
# the search of a project, and a project cursor does not open the operational search.
async def test_operational_cursor_is_bound(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    reviewer = await field(admin, "person", label="Reviewer")
    seeded = await seed_people(world.engine)
    owner = await world.browser(app, "owner")
    page = (await people(owner, operational(reviewer, "&q=Picker"))).json()
    cursor = page["next_cursor"]
    assert cursor is not None
    project_query = f"field_id={reviewer['id']}&project_id={RESEARCH}&record_type=task&q=Picker"
    moved = await people(owner, f"{project_query}&cursor={cursor}")
    assert (moved.status, moved.json()) == (400, INVALID_CURSOR)
    project_cursor = encode_cursor(people_context(reviewer["id"], RESEARCH), [str(seeded[0])])
    back = await people(owner, operational(reviewer, f"&q=Picker&cursor={project_cursor}"))
    assert (back.status, back.json()) == (400, INVALID_CURSOR)
    own = encode_cursor(people_context(reviewer["id"], OPERATIONAL), [str(seeded[0])])
    assert (await people(owner, operational(reviewer, f"&q=Picker&cursor={own}"))).status == 200


# AC7 adversarial: another record type gets `record_type_not_available`. `record_type` with a
# task still gets 422 before any read (packet 094 rule).
async def test_operational_search_record_type(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    other = await people(owner, "field_id=019ae4c0-0000-7000-8000-00000000ffff&record_type=risk")
    assert other.status == 422
    project = await people(
        owner, "field_id=019ae4c0-0000-7000-8000-00000000ffff&record_type=project"
    )
    assert (project.status, project.json()) == (422, RECORD_TYPE_NOT_AVAILABLE)
