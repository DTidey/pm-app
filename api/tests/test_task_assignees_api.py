"""Task assignees: add, remove, candidates and card assignees -- packet 019 AC7 to AC10, AC13 and
AC14.

TK-03 and TK-03.P (C): zero or more equal assignees, each new one an enabled Contributor or
administrator with task access, the AC-17 team rule for operational tasks. NT-01 and NT-02 (C):
one notification record for each newly added assignee, not for the actor. ACT-01 (C). KX-02 (C):
cards list every assignee. AT-05 and AT-11 (C).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.assignment as assignment_module
from access_support import World, get, run
from detail_support import (
    DETAIL_KEYS,
    INTRANET,
    RESEARCH,
    USER_REF_KEYS,
    assign,
    candidates,
    count,
    events,
    new_task,
    notifications,
    unassign,
)
from pm.common.pagination import encode_cursor
from pm.modules.notifications.service import record_assignment_notification
from pm.modules.tasks.assignees import candidates_context
from task_support import CARD_KEYS, INVALID_CURSOR, INVALID_REFERENCE, board, column, task_row


def _names(body: dict[str, Any]) -> list[str]:
    return [person["name"] for person in body["assignees"]]


# AC7 (NT-01, NT-02): a new assignee gets 201, one event and one notification record that names
# the event. The detail revision stays (D-05). "Last updated" changes.
async def test_add_assignee(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    result = await assign(owner, created["id"], world.users["contributor"])
    assert result.status == 201, result.body
    assert set(result.json()) == DETAIL_KEYS
    assert result.json()["assignees"] == [
        {"id": str(world.users["contributor"]), "name": "Contributor"}
    ]
    row = await task_row(world.engine, created["id"])
    assert (row["detail_revision"], row["scope_revision"], row["workflow_revision"]) == (1, 1, 1)
    added = (await events(world.engine, created["id"]))[-1]
    assert added["action"] == "task.assignee_added"
    assert added["details"] == {"user_id": str(world.users["contributor"])}
    (note,) = await notifications(world.engine, created["id"])
    assert note["recipient_id"] == str(world.users["contributor"])
    assert note["activity_id"] == added["id"]
    assert note["read_at"] is None
    assert set(note) == {"id", "recipient_id", "task_id", "activity_id", "created_at", "read_at"}


# AC7 (NT-01 "omit the actor"): a self-assignment writes the event but no notification
async def test_self_assignment(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    assert (await assign(owner, created["id"], world.users["owner"])).status == 201
    assert (await events(world.engine, created["id"]))[-1]["action"] == "task.assignee_added"
    assert await notifications(world.engine, created["id"]) == []


# AC7 (NT-01 "only newly added people"): a second add changes nothing. A re-add after a removal
# is a new assignment with a new notification.
async def test_repeat_add_and_readd(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    contributor = world.users["contributor"]
    assert (await assign(owner, created["id"], contributor)).status == 201
    again = await assign(owner, created["id"], contributor)
    assert again.status == 200
    assert _names(again.json()) == ["Contributor"]
    assert len(await notifications(world.engine, created["id"])) == 1
    assert len(await events(world.engine, created["id"])) == 2
    assert (await unassign(owner, created["id"], contributor)).status == 200
    assert (await assign(owner, created["id"], contributor)).status == 201
    assert len(await notifications(world.engine, created["id"])) == 2


# AC8 (TK-03.P, AC-04): missing, suspended and viewer users, and a Contributor who cannot read
# the restricted project, are not eligible (422). Nothing is written.
@pytest.mark.parametrize("person", ["missing", "suspended", "viewer", "outsider", "stranger"])
async def test_ineligible(app: FastAPI, world: World, person: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=RESEARCH)
    target = uuid.uuid7() if person == "missing" else world.users[person]
    result = await assign(owner, created["id"], target)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    assert await count(world.engine, "SELECT count(*) FROM task_assignment") == 0
    assert len(await events(world.engine, created["id"])) == 1


# AC8 (TK-03.P): a project task needs no membership of the responsible team
async def test_project_task_needs_no_membership(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    assert (await assign(owner, created["id"], world.users["stranger"])).status == 201


# AC8 (AC-17): an operational assignee is an enabled member of the team. An administrator who is
# not a member and a Contributor of another team are not eligible.
@pytest.mark.parametrize(
    ("person", "status"), [("contributor", 201), ("admin", 422), ("stranger", 422)]
)
async def test_operational_eligibility(
    app: FastAPI, world: World, person: str, status: int
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=None)
    assert (await assign(owner, created["id"], world.users[person])).status == status


# AC9: a removal writes one event and no notification. A non-assignee changes nothing. A stored
# assignee who became ineligible can still be removed.
async def test_remove(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    contributor = world.users["contributor"]
    await assign(owner, created["id"], contributor)
    await run(world.engine, 'UPDATE "user" SET suspended = true WHERE id = :id', id=contributor)
    detail = await get(owner, f"/api/v1/tasks/{created['id']}")
    assert _names(detail.json()) == ["Contributor"]  # stored assignments stay (section 5.1)
    removed = await unassign(owner, created["id"], contributor)
    assert removed.status == 200
    assert removed.json()["assignees"] == []
    actions = [event["action"] for event in await events(world.engine, created["id"])]
    assert actions[-1] == "task.assignee_removed"
    assert len(await notifications(world.engine, created["id"])) == 1  # the add only
    nothing = await unassign(owner, created["id"], world.users["stranger"])
    assert nothing.status == 200
    assert len(await events(world.engine, created["id"])) == len(actions)


# AC10: the candidates of an organisation project task: every enabled Contributor and
# administrator, in name order, with names only
async def test_candidates_project_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    result = await candidates(owner, created["id"])
    assert result.status == 200
    body = result.json()
    assert set(body) == {"items", "total", "next_cursor"}
    assert all(set(item) == USER_REF_KEYS for item in body["items"])
    assert [item["name"] for item in body["items"]] == ["Admin", "Contributor", "Owner", "Stranger"]
    assert (body["total"], body["next_cursor"]) == (4, None)
    assert b"@" not in result.body


# AC10 (AC-03, AC-17): a restricted project lists only its readers. An operational task lists
# only the enabled members of the team.
async def test_candidates_restricted_and_operational(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    research = await new_task(owner, project=RESEARCH)
    names = [i["name"] for i in (await candidates(owner, research["id"])).json()["items"]]
    assert names == ["Admin", "Contributor", "Owner"]
    operational = await new_task(owner, project=None)
    names = [i["name"] for i in (await candidates(owner, operational["id"])).json()["items"]]
    assert names == ["Contributor", "Owner"]  # the suspended member is left out


# AC10: the cursor pages through every candidate once. A bad cursor or one of another task: 400
async def test_candidate_pages(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    other = await new_task(owner, project=INTRANET)
    seen: list[str] = []
    query = "limit=1"
    while True:
        page = (await candidates(owner, created["id"], query)).json()
        seen += [item["name"] for item in page["items"]]
        if page["next_cursor"] is None:
            break
        cursor = page["next_cursor"]
        query = f"limit=1&cursor={cursor}"
    assert seen == ["Admin", "Contributor", "Owner", "Stranger"]
    for bad in ("x", f"{cursor}x"):
        result = await candidates(owner, created["id"], f"cursor={bad}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR)
    foreign = await candidates(owner, other["id"], f"cursor={cursor}")
    assert foreign.status == 400


# AC13 (KX-02, AT-05, AT-11): a task with three assignees is one card with every assignee in name
# order, and the project counts count it once. A card without an assignee has an empty list.
async def test_cards_show_assignees(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET, title="Shared")
    await new_task(owner, project=INTRANET, title="Alone")
    for person in ("stranger", "contributor", "admin"):
        await assign(owner, created["id"], world.users[person])
    todo = column((await board(owner, INTRANET)).json(), "todo")
    assert [card["title"] for card in todo["items"]] == ["Shared", "Alone"]
    shared, alone = todo["items"]
    assert set(shared) == CARD_KEYS
    assert [person["name"] for person in shared["assignees"]] == [
        "Admin",
        "Contributor",
        "Stranger",
    ]
    assert alone["assignees"] == []
    projects = (await get(owner, f"/api/v1/projects/{INTRANET}")).json()
    assert projects["task_counts"]["todo"] == 2


# AC14 (NT-02 atomicity): a failure after the assignment, the event and the notification keeps
# none of them
async def test_add_is_atomic(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_after(*args: Any, **kwargs: Any) -> None:
        await record_assignment_notification(*args, **kwargs)
        raise RuntimeError("after the writes")

    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    # Packet 045: the add writes its notification through the shared `assignment.py`.
    monkeypatch.setattr(assignment_module, "record_assignment_notification", fail_after)
    with pytest.raises(RuntimeError):
        await assign(owner, created["id"], world.users["contributor"])
    assert await count(world.engine, "SELECT count(*) FROM task_assignment") == 0
    assert await notifications(world.engine, created["id"]) == []
    assert len(await events(world.engine, created["id"])) == 1


# AC9 adversarial: a removal path that names another task's assignee changes nothing on either
async def test_remove_only_on_named_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first, second = await new_task(owner), await new_task(owner)
    await assign(owner, first["id"], world.users["contributor"])
    result = await unassign(owner, second["id"], world.users["contributor"])
    assert result.status == 200
    assert await count(world.engine, "SELECT count(*) FROM task_assignment") == 1


# Review round 1 (AC10 adversarial): a cursor that names a user outside the eligible set gives
# 400, also when that user exists. Cases: a suspended member, a viewer and a Contributor who
# cannot read the restricted project.
@pytest.mark.parametrize("person", ["suspended", "viewer", "stranger"])
async def test_candidate_cursor_of_ineligible_user(app: FastAPI, world: World, person: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=RESEARCH)
    task_id = uuid.UUID(created["id"])
    cursor = encode_cursor(candidates_context(task_id), [str(world.users[person])])
    result = await candidates(owner, created["id"], f"cursor={cursor}")
    assert (result.status, result.json()) == (400, INVALID_CURSOR)
    eligible = encode_cursor(candidates_context(task_id), [str(world.users["admin"])])
    assert (await candidates(owner, created["id"], f"cursor={eligible}")).status == 200
