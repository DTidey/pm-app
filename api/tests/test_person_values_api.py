"""Person field values on tasks -- packet 094 AC1 to AC3 and AC7.

Spec 065 section f, "Person fields and the picker". CF-08, CF-11 and CF-16 (C), AC-26 rules 3, 4
and 6 (C). AT-55 (person part), AT-80, AT-81 and AT-122 (API parts). The 20-person and 21-person
cases use the dedicated person-field fixture of N-021 (`person_support.seed_people`).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, value
from detail_support import PLATFORM, PRIVATE, new_task, notifications, read_task
from field_support import new_field
from filter_support import my_tasks
from person_support import ids, seed_people, suspend
from task_support import NOT_FOUND, post
from value_support import (
    field,
    revisions,
    set_values,
    shown_values,
    stored,
    value_entries,
    value_not_valid,
)


async def single_field(admin: Any, label: str = "Reviewer") -> dict[str, Any]:
    created: dict[str, Any] = await new_field(
        admin, label, "person", settings={"cardinality": "single"}
    )
    return created


def people_of(detail: dict[str, Any], key: str) -> list[dict[str, Any]] | None:
    (item,) = [item for item in detail["custom_fields"] if item["key"] == key]
    found: list[dict[str, Any]] | None = item["people"]
    return found


# ---- AC1: the value form (CF-16, AT-122, AT-55) ----


# AC1 (AT-122, CF-16): a single field takes one person. Two people are refused whole, with the key
# and the label. Nothing changes.
async def test_at122_single_field_takes_one_person(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    single = await single_field(admin)
    task = await new_task(owner)
    two = ids([world.users["owner"], world.users["contributor"]])
    refused = await set_values(owner, task["id"], {single["key"]: two})
    assert (refused.status, refused.json()) == (422, value_not_valid(single["key"], "Reviewer"))
    assert await stored(world.engine, task["id"]) == {}
    one = ids([world.users["contributor"]])
    result = await set_values(owner, task["id"], {single["key"]: one})
    assert result.status == 200, result.body
    assert await stored(world.engine, task["id"]) == {single["key"]: one}


# AC1 (AT-122, CF-16, N-021, FIX-01): a multiple field takes 20 people of the dedicated fixture and
# refuses 21. The refusal truncates nothing: the 20 stored people stay, with the same revisions.
async def test_at122_twenty_people_stored_twenty_one_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    everyone = ids(await seed_people(world.engine))
    assert len(everyone) == 21
    task = await new_task(owner)
    result = await set_values(owner, task["id"], {multiple["key"]: everyone[:20]})
    assert result.status == 200, result.body
    assert await stored(world.engine, task["id"]) == {multiple["key"]: everyone[:20]}
    refused = await set_values(owner, task["id"], {multiple["key"]: everyone}, revision=2)
    assert (refused.status, refused.json()) == (422, value_not_valid(multiple["key"], "Reviewers"))
    assert await stored(world.engine, task["id"]) == {multiple["key"]: everyone[:20]}
    assert await revisions(world.engine, task["id"]) == (2, 2)


# AC1 (AT-122, CF-16 "the same person once"): a duplicate is refused, also when the two forms
# differ only in case. An upper-case ID is stored in the canonical lower-case form.
async def test_at122_duplicate_person_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    task = await new_task(owner)
    person = str(world.users["contributor"])
    for twice in ([person, person], [person, person.upper()]):
        result = await set_values(owner, task["id"], {multiple["key"]: twice})
        assert (result.status, result.json()) == (
            422,
            value_not_valid(multiple["key"], "Reviewers"),
        )
    result = await set_values(owner, task["id"], {multiple["key"]: [person.upper()]})
    assert result.status == 200, result.body
    assert await stored(world.engine, task["id"]) == {multiple["key"]: [person]}


# AC1 adversarial (AT-55, CF-11): every wrong form is refused with the key and the label: an empty
# list, a bare ID, a number, a nested list, an object, an ID without hyphens, braces or a URN.
@pytest.mark.parametrize(
    "sent",
    [
        [],
        "019ae4c0-0000-7000-8000-000000000001",
        [5],
        [["019ae4c0-0000-7000-8000-000000000001"]],
        [{"id": "019ae4c0-0000-7000-8000-000000000001"}],
        ["019ae4c0000070008000000000000001"],
        ["{019ae4c0-0000-7000-8000-000000000001}"],
        ["urn:uuid:019ae4c0-0000-7000-8000-000000000001"],
        ["not-a-user"],
        True,
    ],
)
async def test_at55_person_value_wrong_form_refused(app: FastAPI, world: World, sent: Any) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    task = await new_task(owner)
    result = await set_values(owner, task["id"], {multiple["key"]: sent})
    assert (result.status, result.json()) == (422, value_not_valid(multiple["key"], "Reviewers"))
    assert await stored(world.engine, task["id"]) == {}
    assert await value_entries(owner, task["id"]) == []


# ---- AC2: enabled users only, inactive people stay (CF-08, AC-26 rule 6) ----


# AC2 (AT-55 "Person must accept only enabled users", CF-08): a suspended user and an unknown user
# get the same answer, which names no user. One bad person rejects the whole value.
async def test_at55_new_selection_needs_enabled_user(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    task = await new_task(owner)
    enabled = str(world.users["contributor"])
    for bad in (str(world.users["suspended"]), str(uuid.uuid7())):
        result = await set_values(owner, task["id"], {multiple["key"]: [enabled, bad]})
        assert (result.status, result.json()) == (
            422,
            value_not_valid(multiple["key"], "Reviewers"),
        )
        assert bad not in result.body.decode()
    assert await stored(world.engine, task["id"]) == {}


# AC2 (AT-81, AT-55, AC-26 rule 6, CF-08): a stored person who is suspended later stays stored and
# shows as inactive. A changed value can keep that person. A new selection of that person, on
# another key or another task, is refused.
async def test_at81_suspended_person_stays_inactive(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    single = await single_field(admin)
    task = await new_task(owner)
    contributor, stranger = str(world.users["contributor"]), str(world.users["stranger"])
    assert (await set_values(owner, task["id"], {multiple["key"]: [contributor]})).status == 200
    await suspend(admin, world.users["contributor"])
    detail = (await read_task(owner, task["id"])).json()
    assert people_of(detail, multiple["key"]) == [
        {"id": contributor, "name": "Contributor", "active": False}
    ]
    assert people_of(detail, single["key"]) == []
    kept = await set_values(owner, task["id"], {multiple["key"]: [stranger, contributor]}, 2)
    assert kept.status == 200, kept.body
    assert await stored(world.engine, task["id"]) == {multiple["key"]: [stranger, contributor]}
    assert people_of(kept.json(), multiple["key"]) == [
        {"id": stranger, "name": "Stranger", "active": True},
        {"id": contributor, "name": "Contributor", "active": False},
    ]
    again = await set_values(owner, task["id"], {single["key"]: [contributor]}, 3)
    assert (again.status, again.json()) == (422, value_not_valid(single["key"], "Reviewer"))
    other = await new_task(owner, title="Other")
    refused = await set_values(owner, other["id"], {multiple["key"]: [contributor]})
    assert (refused.status, refused.json()) == (422, value_not_valid(multiple["key"], "Reviewers"))


# AC2 adversarial: the same people in another order is no change. A suspended stored person does not
# block it, and no revision or entry is written.
async def test_reorder_is_no_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    task = await new_task(owner)
    pair = ids([world.users["contributor"], world.users["stranger"]])
    assert (await set_values(owner, task["id"], {multiple["key"]: pair})).status == 200
    await suspend(admin, world.users["contributor"])
    same = await set_values(owner, task["id"], {multiple["key"]: pair[::-1]}, 2)
    assert same.status == 200, same.body
    assert await revisions(world.engine, task["id"]) == (2, 2)
    assert len(await value_entries(owner, task["id"])) == 1


# AC2 (CF-08, DEC-52.11): the task create checks a new selection in the same way
async def test_create_checks_enabled_people(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multiple = await field(admin, "person", label="Reviewers")
    body = {"title": "With people", "team_id": str(PLATFORM)}
    refused = await post(
        owner,
        "/api/v1/tasks",
        {**body, "custom_values": {multiple["key"]: [str(world.users["suspended"])]}},
    )
    assert (refused.status, refused.json()) == (422, value_not_valid(multiple["key"], "Reviewers"))
    person = [str(world.users["stranger"])]
    created = await post(
        owner, "/api/v1/tasks", {**body, "custom_values": {multiple["key"]: person}}
    )
    assert created.status == 201, created.body
    assert await stored(world.engine, created.json()["id"]) == {multiple["key"]: person}


# ---- AC3: no access, no assignment, no notification (AC-26 rules 3 and 4) ----


# AC3 (AT-80, AC-26 rules 3 and 4, CF-08): the owner selects an ungranted Contributor on a
# restricted project task. That person still cannot read the task, gets no notification, no
# assignment and no My tasks row. The activity holds the user ID only.
async def test_at80_selection_grants_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    stranger = await world.browser(app, "stranger")
    multiple = await field(owner, "person", project=PRIVATE, label="Reviewers")
    task = await new_task(owner, project=PRIVATE)
    person = str(world.users["stranger"])
    result = await set_values(owner, task["id"], {multiple["key"]: [person]})
    assert result.status == 200, result.body
    assert (await read_task(stranger, task["id"])).json() == NOT_FOUND
    assert await notifications(world.engine, task["id"]) == []
    assignments = await value(
        world.engine,
        "SELECT count(*) FROM task_assignment WHERE task_id = :id",
        id=uuid.UUID(task["id"]),
    )
    assert assignments == 0
    listed = await my_tasks(stranger)
    assert listed.status == 200, listed.body
    assert task["id"] not in listed.body.decode()
    (entry,) = await value_entries(owner, task["id"])
    assert entry["changes"][0]["after"] == [person]
    assert (await shown_values(owner, task["id"]))[multiple["key"]] == [person]
