"""Task create with assignees -- packet 045 AC1 to AC4 (KX-06).

KX-06 (C): "optional multiple assignees" in the create form. TK-03.P (C): each new assignee is an
enabled Contributor or administrator with task access, and operational assignment uses the AC-17
team rule. NT-01 (C): one notification for each newly added assignee, not for the actor. ACT-01
(C): the activity is written atomically with the task. AT-05, AT-13 and AT-16 (C).
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.assignment as assignment_module
from access_support import World, get, run
from detail_support import INTRANET, LEGACY, PLATFORM, PRIVATE, RESEARCH, count, notifications
from detail_support import events as activity_rows
from identity_support import Browser
from outbox_support import highest_pos, outbox_after
from pm.modules.notifications.service import record_assignment_notification
from task_support import FORBIDDEN, INVALID_REFERENCE, board, column, post


async def _create(
    browser: Browser,
    people: list[Any],
    project: uuid.UUID | None = INTRANET,
    team: uuid.UUID = PLATFORM,
    title: str = "Assigned",
) -> Any:
    body: dict[str, Any] = {"title": title, "team_id": str(team), "assignee_ids": people}
    if project is not None:
        body["project_id"] = str(project)
    return await post(browser, "/api/v1/tasks", body)


def _ids(world: World, *names: str) -> list[str]:
    return [str(world.users[name]) for name in names]


async def _assignee_names(browser: Browser, task_id: str) -> list[str]:
    detail = await get(browser, f"/api/v1/tasks/{task_id}")
    assert detail.status == 200, detail.body
    return [person["name"] for person in detail.json()["assignees"]]


COUNTED = ("task", "task_assignment", "activity", "notification")


async def _counts(world: World) -> list[int]:
    return [await count(world.engine, f"SELECT count(*) FROM {table}") for table in COUNTED]


async def _nothing_written(world: World, before: list[int], start: int) -> None:
    assert await _counts(world) == before
    assert await outbox_after(world.engine, start) == []


# AC1 (AT-13): an omitted and an empty list give the packet 012 create: one task.created event,
# no assignment, no notification and one column event
@pytest.mark.parametrize("people", [None, []], ids=["omitted", "empty"])
async def test_create_without_assignees_unchanged(
    app: FastAPI, world: World, people: list[str] | None
) -> None:
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    body: dict[str, Any] = {"title": "Plain", "team_id": str(PLATFORM)}
    body["project_id"] = str(INTRANET)
    if people is not None:
        body["assignee_ids"] = people
    result = await post(owner, "/api/v1/tasks", body)
    assert result.status == 201, result.body
    created = result.json()
    assert await _assignee_names(owner, created["id"]) == []
    actions = [row["action"] for row in await activity_rows(world.engine, created["id"])]
    assert actions == ["task.created"]
    assert await notifications(world.engine, created["id"]) == []
    assert [row["event_type"] for row in await outbox_after(world.engine, start)] == [
        "column.changed"
    ]


# AC1: one eligible person. The detail and the board card list the assignee.
async def test_create_with_one_assignee(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await _create(owner, _ids(world, "contributor"))
    assert result.status == 201, result.body
    created = result.json()
    assert created["status"] == "todo"
    assert await _assignee_names(owner, created["id"]) == ["Contributor"]
    found = await board(owner, INTRANET)
    (card,) = column(found.json(), "todo")["items"]
    assert card["assignees"] == [{"id": str(world.users["contributor"]), "name": "Contributor"}]


# AC1 (AT-05): several equal assignees, in name order. A project task needs no membership of the
# responsible team (TK-03.P): the stranger is in no team.
async def test_create_with_several_assignees(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await _create(owner, _ids(world, "stranger", "owner", "contributor"))
    assert result.status == 201, result.body
    task_id = result.json()["id"]
    assert await _assignee_names(owner, task_id) == ["Contributor", "Owner", "Stranger"]
    rows = await count(
        world.engine, "SELECT count(*) FROM task_assignment WHERE task_id = :t", t=task_id
    )
    assert rows == 3
    row = await get(owner, f"/api/v1/tasks/{task_id}")
    revisions = [row.json()[key] for key in ("detail_revision", "workflow_revision")]
    assert revisions == [1, 1]


# AC2 (TK-03.P, AC-04, AT-16): a missing user, a suspended user, two Portfolio viewers (viewer
# and outsider) and the stranger, a Contributor who cannot read Research pipeline, are not
# eligible. The answer is the invalid_reference body of the assignee add. Nothing is written.
@pytest.mark.parametrize("person", ["missing", "suspended", "viewer", "outsider", "stranger"])
async def test_create_ineligible_assignee(app: FastAPI, world: World, person: str) -> None:
    owner = await world.browser(app, "owner")
    target = uuid.uuid7() if person == "missing" else world.users[person]
    before = await _counts(world)
    start = await highest_pos(world.engine)
    result = await _create(owner, [str(world.users["contributor"]), str(target)], RESEARCH)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    await _nothing_written(world, before, start)


# AC2 (AC-17): an operational assignee is an enabled member of the team. An administrator who is
# not a member and a Contributor of no team are not eligible.
@pytest.mark.parametrize(
    ("person", "status"), [("contributor", 201), ("admin", 422), ("stranger", 422)]
)
async def test_create_operational_assignee_rule(
    app: FastAPI, world: World, person: str, status: int
) -> None:
    owner = await world.browser(app, "owner")
    result = await _create(owner, _ids(world, person), project=None)
    assert result.status == status, result.body


# AC2: the create authority comes first, so an unknown person changes no answer. A Portfolio
# viewer gets 403 (AC-02). A non-member gets 403 for an operational task (AC-17). A retired team
# gets the invalid_reference of packet 012.
@pytest.mark.parametrize("case", ["viewer", "non-member", "retired team"])
async def test_create_assignee_check_after_authority(app: FastAPI, world: World, case: str) -> None:
    actor = {"viewer": "viewer", "non-member": "stranger"}.get(case, "owner")
    browser = await world.browser(app, actor)
    project = None if case == "non-member" else INTRANET
    team = LEGACY if case == "retired team" else PLATFORM
    start = await highest_pos(world.engine)
    result = await _create(browser, [str(uuid.uuid7())], project, team)
    expected = INVALID_REFERENCE if case == "retired team" else FORBIDDEN
    assert (result.status, result.json()) == (expected["status"], expected)
    assert await outbox_after(world.engine, start) == []


# AC3 (task fields table, P: no duplicate assignment): a duplicate, more than 100 IDs and a value
# that is not a UUID get the 422 validation body at assignee_ids. Nothing is written.
@pytest.mark.parametrize("case", ["duplicate", "too many", "not a uuid"])
async def test_create_assignee_list_validation(app: FastAPI, world: World, case: str) -> None:
    owner = await world.browser(app, "owner")
    contributor = str(world.users["contributor"])
    people = {
        "duplicate": [contributor, contributor],
        "too many": [str(uuid.uuid7()) for _ in range(101)],
        "not a uuid": ["not-a-uuid"],
    }[case]
    before = await _counts(world)
    start = await highest_pos(world.engine)
    result = await _create(owner, people)
    assert result.status == 422, result.body
    (item,) = result.json()["detail"]
    assert item["loc"][:2] == ["body", "assignee_ids"]
    await _nothing_written(world, before, start)


# AC4 (ACT-01, NT-01): task.created, then one task.assignee_added for each person in ID order.
# One notification for each person other than the actor, which names its activity row.
async def test_create_assignee_activity_and_notifications(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    people = sorted([world.users["stranger"], world.users["contributor"], world.users["owner"]])
    # Review round 2: the request names the people in descending ID order, so a create that
    # kept the request order fails the ascending assertions below.
    result = await _create(owner, [str(person) for person in reversed(people)])
    assert result.status == 201, result.body
    task_id = result.json()["id"]
    rows = await activity_rows(world.engine, task_id)
    assert [row["action"] for row in rows] == ["task.created"] + ["task.assignee_added"] * 3
    assert [row["details"] for row in rows[1:]] == [{"user_id": str(p)} for p in people]
    assert {row["actor_id"] for row in rows} == {str(world.users["owner"])}
    notes = await notifications(world.engine, task_id)
    by_recipient = {note["recipient_id"]: note["activity_id"] for note in notes}
    added = {row["details"]["user_id"]: row["id"] for row in rows[1:]}
    others = {str(p) for p in people} - {str(world.users["owner"])}
    assert by_recipient == {person: added[person] for person in others}
    assert [note["recipient_id"] for note in notes] == sorted(others, key=uuid.UUID)
    assert all(note["read_at"] is None for note in notes)


# AC4 (NT-01 "omit the actor"): a self-assignment writes the activity but no notification and no
# notifications.changed
async def test_create_self_assignment(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    result = await _create(owner, _ids(world, "owner"))
    assert result.status == 201, result.body
    task_id = result.json()["id"]
    actions = [row["action"] for row in await activity_rows(world.engine, task_id)]
    assert actions == ["task.created", "task.assignee_added"]
    assert await notifications(world.engine, task_id) == []
    types = [row["event_type"] for row in await outbox_after(world.engine, start)]
    assert types == ["column.changed"]


# AC4 (spec 025 section c): column.changed {created} on To Do, then notifications.changed for
# each notified person in ID order, with the payload of the assignee add. No task.changed.
async def test_create_with_assignees_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start = await highest_pos(world.engine)
    others = sorted([world.users["stranger"], world.users["contributor"]])
    # Review round 2: descending ID order in the request, ascending order in the outbox
    result = await _create(owner, [str(p) for p in [*reversed(others), world.users["owner"]]])
    assert result.status == 201, result.body
    task_id = result.json()["id"]
    found = [(row["event_type"], row["payload"]) for row in await outbox_after(world.engine, start)]
    column_event = {
        "task_id": task_id,
        "project_id": str(INTRANET),
        "team_id": str(PLATFORM),
        "boards": ["project", "team"],
        "column": "todo",
        "change": "created",
    }
    assert found == [
        ("column.changed", column_event),
        *[("notifications.changed", {"user_id": str(p), "task_id": task_id}) for p in others],
    ]
    assert "Assigned" not in json.dumps([payload for _type, payload in found])


# Adversarial: one eligible and one ineligible person in one list. All or nothing: no task.
async def test_create_mixed_list_is_all_or_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    before = await _counts(world)
    start = await highest_pos(world.engine)
    result = await _create(owner, _ids(world, "contributor", "outsider"))
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    await _nothing_written(world, before, start)


# Adversarial (AC-17): an administrator can create operational work for any team, but an
# administrator who is not a member is no eligible operational assignee, also for themself.
async def test_create_operational_admin_names_self(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    result = await _create(admin, _ids(world, "admin"), project=None)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    allowed = await _create(admin, _ids(world, "owner"), project=None)
    assert allowed.status == 201, allowed.body


# Adversarial (ACT-01 atomicity): a failure after the assignment rows and the first notification
# keeps no task, no assignment, no activity, no notification and no outbox row
async def test_create_failure_after_assignments_keeps_nothing(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail_after(*args: Any, **kwargs: Any) -> None:
        await record_assignment_notification(*args, **kwargs)
        raise RuntimeError("after the writes")

    owner = await world.browser(app, "owner")
    before = await _counts(world)
    start = await highest_pos(world.engine)
    monkeypatch.setattr(assignment_module, "record_assignment_notification", fail_after)
    with pytest.raises(RuntimeError):
        await _create(owner, _ids(world, "contributor"))
    await _nothing_written(world, before, start)


# Adversarial (AC-04, AT-16): an assignment made at creation gives no access. The stranger gets a
# named grant, is assigned at creation, then loses the grant. The stored assignment stays, and
# the stranger cannot read the task.
async def test_create_assignment_gives_no_access(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await _create(owner, _ids(world, "contributor"), PRIVATE)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:i, :p, :u, :u)",
        i=uuid.uuid7(),
        p=PRIVATE,
        u=world.users["stranger"],
    )
    created = await _create(owner, _ids(world, "stranger"), PRIVATE)
    assert created.status == 201, created.body
    await run(
        world.engine,
        "DELETE FROM project_access_grant WHERE user_id = :u",
        u=world.users["stranger"],
    )
    stranger = await world.browser(app, "stranger")
    task_id = created.json()["id"]
    assert (await get(stranger, f"/api/v1/tasks/{task_id}")).status == 404
    assert await _assignee_names(owner, task_id) == ["Stranger"]
