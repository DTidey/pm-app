"""The people search of a person field -- packet 094 AC4 to AC6.

`GET /api/v1/people` (spec 065 section f, ARCHITECTURE.md 5.2). CF-08 and CF-16 (C), AC-26 rules
1, 2, 8 and 9 (C), the page limit of 20 (P). AT-55 (picker part), AT-80 (candidate list), AT-81
(a suspended user leaves the list) and AT-122 (the picker response, API part). The pages use the
dedicated person-field fixture of N-021 (`person_support.seed_people`).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from detail_support import INTRANET, OLD_PILOT, PRIVATE, RESEARCH, new_task
from field_support import act
from person_support import (
    CANDIDATE_KEYS,
    PAGE_KEYS,
    PICKER_PEOPLE,
    people,
    person_name,
    seed_people,
    suspend,
)
from pm.common.pagination import encode_cursor
from pm.modules.fields.people import people_context
from task_support import INVALID_CURSOR, NOT_FOUND
from value_support import field

RECORD_TYPE_NOT_AVAILABLE = {
    "type": "record_type_not_available",
    "title": "Custom fields on this record type are not available yet.",
    "status": 422,
}


def on_task(definition: dict[str, Any], task: dict[str, Any], extra: str = "") -> str:
    return f"field_id={definition['id']}&task_id={task['id']}{extra}"


def names(body: dict[str, Any]) -> list[str]:
    return [item["name"] for item in body["items"]]


async def all_pages(browser: Any, query: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cursor = None
    while True:
        page = await people(browser, query + (f"&cursor={cursor}" if cursor else ""))
        assert page.status == 200, page.body
        body = page.json()
        assert len(body["items"]) <= 20
        items += body["items"]
        cursor = body["next_cursor"]
        if cursor is None:
            return items


# ---- AC5: the result (CF-16, AC-26 rules 1, 2 and 9) ----


# AC5 (AT-122, CF-16, AC-26 rule 9, DEC-28.3): each result holds the user ID, the name and the team
# names only. No email, role, account state, project membership or total. A retired team is left
# out.
async def test_at122_result_holds_id_name_and_teams_only(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    seeded = await seed_people(world.engine)
    task = await new_task(owner)
    result = await people(owner, on_task(reviewers, task, "&q=Picker%20person%2001"))
    assert result.status == 200, result.body
    body = result.json()
    assert set(body) == PAGE_KEYS
    assert body["items"] == [
        {"id": str(seeded[0]), "name": person_name(1), "teams": ["Data", "Platform"]}
    ]
    for item in await all_pages(owner, on_task(reviewers, task)):
        assert set(item) == CANDIDATE_KEYS
    assert "@" not in result.body.decode()


# AC5 (AT-80, AT-55, CF-08, AC-26 rule 1): only enabled users, of every role. A user who is
# suspended later leaves the list (AT-81).
async def test_at80_enabled_users_only(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    task = await new_task(owner)
    listed = names({"items": await all_pages(owner, on_task(reviewers, task))})
    assert "Suspended" not in listed
    assert {"Admin", "Owner", "Contributor", "Viewer", "Stranger", "Outsider"} <= set(listed)
    await suspend(admin, world.users["stranger"])
    after = names({"items": await all_pages(owner, on_task(reviewers, task))})
    assert "Stranger" not in after


# AC5 (CF-16, ARCHITECTURE.md 5.2): 20 for each page in name order, with a cursor until the end.
# Every enabled person appears once.
async def test_pages_of_twenty(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    await seed_people(world.engine)
    task = await new_task(owner)
    first = (await people(owner, on_task(reviewers, task))).json()
    assert len(first["items"]) == 20 and first["next_cursor"] is not None
    items = await all_pages(owner, on_task(reviewers, task))
    enabled = await value(world.engine, 'SELECT count(*) FROM "user" WHERE NOT suspended')
    assert len(items) == enabled == PICKER_PEOPLE + 6
    assert len({item["id"] for item in items}) == len(items)
    assert items[:20] == first["items"]


# AC5 (CF-16): a case-insensitive name search. `%` and `_` are plain characters. A blank text is no
# filter.
async def test_name_search(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    await seed_people(world.engine)
    task = await new_task(owner)
    found = (await people(owner, on_task(reviewers, task, "&q=PICKER%20PERSON%200"))).json()
    assert names(found) == [person_name(index) for index in range(1, 10)]
    assert found["next_cursor"] is None
    for literal in ("%25", "_", "%25ick"):
        result = await people(owner, on_task(reviewers, task, f"&q={literal}"))
        assert result.json()["items"] == [], literal
    blank = (await people(owner, on_task(reviewers, task, "&q=%20%20"))).json()
    assert len(blank["items"]) == 20
    too_long = await people(owner, on_task(reviewers, task, "&q=" + "a" * 201))
    assert too_long.status == 422


# AC5 adversarial: a cursor is bound to the field, the record and the query. A cursor of another
# task, another field or another name text, and a cursor whose anchor is suspended now, get 400.
async def test_cursor_bound_to_field_record_and_query(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    other_field = await field(admin, "person", label="Approvers")
    await seed_people(world.engine)
    task, other_task = await new_task(owner), await new_task(owner, title="Other")
    cursor = (await people(owner, on_task(reviewers, task))).json()["next_cursor"]
    for query in (
        on_task(reviewers, other_task, f"&cursor={cursor}"),
        on_task(other_field, task, f"&cursor={cursor}"),
        on_task(reviewers, task, f"&cursor={cursor}&q=Admin"),
    ):
        result = await people(owner, query)
        assert (result.status, result.json()) == (400, INVALID_CURSOR), query
    anchor = encode_cursor(people_context(uuid.UUID(reviewers["id"]), uuid.UUID(task["id"])), [])
    assert (await people(owner, on_task(reviewers, task, f"&cursor={anchor}"))).status == 400
    stranger = str(world.users["stranger"])
    forged = encode_cursor(
        people_context(uuid.UUID(reviewers["id"]), uuid.UUID(task["id"])), [stranger]
    )
    assert (await people(owner, on_task(reviewers, task, f"&cursor={forged}"))).status == 200
    await suspend(admin, world.users["stranger"])
    result = await people(owner, on_task(reviewers, task, f"&cursor={forged}"))
    assert (result.status, result.json()) == (400, INVALID_CURSOR)


# ---- AC4: the authority (AC-26 rule 8) ----


# AC4 (AC-26 rule 8): an actor who can edit the task, and an actor who can create a task in the
# project, get the people of a field of that record
async def test_ac26_edit_and_create_authority(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    admin = await world.browser(app, "admin")
    organisation = await field(admin, "person", label="Reviewers")
    private_field = await field(owner, "person", project=PRIVATE, label="Approvers")
    task = await new_task(owner, project=PRIVATE)
    for definition in (organisation, private_field):
        assert (await people(owner, on_task(definition, task))).status == 200
        query = f"field_id={definition['id']}&project_id={PRIVATE}&record_type=task"
        assert (await people(owner, query)).status == 200
    intranet_task = await new_task(contributor)
    assert (await people(contributor, on_task(organisation, intranet_task))).status == 200


# AC4 (AT-80, AC-26 rules 2 and 8, AT-72): every other request gets the missing-record answer, with
# no hidden project detail: a viewer, a reader without the task, a text field, a retired field, a
# field of another project, an unknown field, an archived task, a closed project and a project that
# the actor cannot read or cannot add tasks to
async def test_at80_denials_answer_missing_record(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    stranger = await world.browser(app, "stranger")
    viewer = await world.browser(app, "viewer")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    text_field = await field(admin, "text", label="Notes")
    retired = await field(admin, "person", label="Old")
    assert (await act(admin, retired["id"], "retire")).status == 200
    research = await field(owner, "person", project=RESEARCH, label="Research people")
    private_task = await new_task(owner, project=PRIVATE)
    task = await new_task(owner)
    archived = await new_task(owner, title="Archived")
    await run(
        world.engine, "UPDATE task SET archived = true WHERE id = :id", id=uuid.UUID(archived["id"])
    )
    unknown = {"id": str(uuid.uuid7())}
    denied = [
        (viewer, on_task(reviewers, task)),
        (stranger, on_task(reviewers, private_task)),
        (owner, on_task(text_field, task)),
        (owner, on_task(retired, task)),
        (owner, on_task(research, task)),
        (owner, on_task(unknown, task)),
        (owner, on_task(reviewers, archived)),
        (owner, f"field_id={reviewers['id']}&task_id={uuid.uuid7()}"),
        (contributor, f"field_id={reviewers['id']}&project_id={PRIVATE}&record_type=task"),
        (viewer, f"field_id={reviewers['id']}&project_id={INTRANET}&record_type=task"),
        (contributor, f"field_id={reviewers['id']}&project_id={OLD_PILOT}&record_type=task"),
        (owner, f"field_id={research['id']}&project_id={INTRANET}&record_type=task"),
    ]
    for browser, query in denied:
        result = await people(browser, query)
        assert (result.status, result.json()) == (404, NOT_FOUND), query
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :id",
        id=INTRANET,
    )
    for query in (
        on_task(reviewers, task),
        f"field_id={reviewers['id']}&project_id={INTRANET}&record_type=task",
    ):
        result = await people(owner, query)
        assert (result.status, result.json()) == (404, NOT_FOUND), query


# AC4 adversarial: a request that names no record, both records, a project without the record type
# or a task with it gets 422 before any read. Another record type gets `record_type_not_available`.
@pytest.mark.parametrize(
    "extra",
    [
        "",
        f"&task_id={uuid.uuid7()}&project_id={INTRANET}&record_type=task",
        f"&project_id={INTRANET}",
        f"&task_id={uuid.uuid7()}&record_type=task",
    ],
)
async def test_query_names_one_record(app: FastAPI, world: World, extra: str) -> None:
    owner = await world.browser(app, "owner")
    result = await people(owner, f"field_id={uuid.uuid7()}{extra}")
    assert result.status == 422
    assert "detail" in result.json()


async def test_record_type_not_available(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    query = f"field_id={uuid.uuid7()}&project_id={INTRANET}&record_type=project"
    result = await people(owner, query)
    assert (result.status, result.json()) == (422, RECORD_TYPE_NOT_AVAILABLE)


# ---- AC6: the fixture (FIX-01, N-021) ----


# AC6 (N-021, FIX-01): 21 enabled people who are eligible for the picker. The fixture adds them
# next to the existing accounts and changes none of them.
async def test_n021_fixture_has_21_eligible_people(app: FastAPI, world: World) -> None:
    before = await value(world.engine, 'SELECT json_agg(u ORDER BY u.id) FROM "user" u')
    seeded = await seed_people(world.engine)
    assert len(seeded) == len(set(seeded)) == PICKER_PEOPLE
    after = await value(
        world.engine,
        'SELECT json_agg(u ORDER BY u.id) FROM "user" u WHERE NOT (id = ANY(:ids))',
        ids=seeded,
    )
    assert after == before
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    reviewers = await field(admin, "person", label="Reviewers")
    task = await new_task(owner)
    found = await all_pages(owner, on_task(reviewers, task, "&q=Picker%20person"))
    assert [item["id"] for item in found] == [str(person) for person in seeded]
