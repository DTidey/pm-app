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
    DATA,
    DETAIL_KEYS,
    INTRANET,
    PLATFORM,
    RESEARCH,
    USER_REF_KEYS,
    assign,
    assigned_names,
    candidates,
    count,
    events,
    new_task,
    notifications,
    patch_task,
    team_names,
    unassign,
)
from pm.common.pagination import encode_cursor
from pm.modules.notifications.service import record_assignment_notification
from pm.modules.tasks.assignees import candidates_context
from task_support import (
    BOARD_CARD_KEYS,
    INVALID_CURSOR,
    INVALID_REFERENCE,
    board,
    board_order,
    column,
    move,
    reorder,
    task_row,
    titles,
)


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
    assert set(shared) == BOARD_CARD_KEYS  # packet 102: with `card_values`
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


# ---- Packet 049 (DEC-47.6): tests for built behaviour ----


# Packet 049 AC1 (TK-03, AC-08, AT-05): each of two assignees has the same write authority. The
# assignee added first is no lead. The task belongs to team Data, and neither assignee is a member
# of Data. Both add orders run, so each actor acts once as the first assignee and once as the
# second. Each one edits the task and moves the card. While both
# are still assigned, each one adds a third person, Admin. Then each one removes the other
# assignee and adds them again. Each write is checked by its stored effect and its actor.
@pytest.mark.parametrize("first", ["stranger", "contributor"])
@pytest.mark.parametrize("actor", ["stranger", "contributor"])
async def test_assignees_have_equal_authority(
    app: FastAPI, world: World, actor: str, first: str
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, team=DATA, project=INTRANET, title="Shared")
    task_id = created["id"]
    assert (await task_row(world.engine, task_id))["team_id"] == str(DATA)
    second = "contributor" if first == "stranger" else "stranger"
    for person in (first, second):  # both add orders run
        assert "Data" not in await team_names(world.engine, world.users[person])
        assert (await assign(owner, task_id, world.users[person])).status == 201
    assert await assigned_names(world.engine, task_id) == ["Contributor", "Stranger"]
    other = "contributor" if actor == "stranger" else "stranger"
    browser = await world.browser(app, actor)
    edited = await patch_task(browser, task_id, {"title": f"By {actor}"}, if_match=1)
    assert edited.status == 200, edited.body
    assert _names(edited.json()) == ["Contributor", "Stranger"]
    assert all(set(person) == USER_REF_KEYS for person in edited.json()["assignees"])
    assert (await task_row(world.engine, task_id))["title"] == f"By {actor}"
    row = await task_row(world.engine, task_id)
    current = {**created, "workflow_revision": row["workflow_revision"],
               "scope_revision": row["scope_revision"]}  # fmt: skip
    moved = await move(browser, current, "in_progress")
    assert moved.status == 200, moved.body
    assert (await task_row(world.engine, task_id))["workflow_state"] == "in_progress"
    added = await assign(browser, task_id, world.users["admin"])  # both originals still assigned
    assert added.status == 201, added.body
    everyone = ["Admin", "Contributor", "Stranger"]
    assert await assigned_names(world.engine, task_id) == everyone
    removed = await unassign(browser, task_id, world.users[other])
    assert removed.status == 200, removed.body
    assert _names(removed.json()) == ["Admin", actor.capitalize()]
    assert await assigned_names(world.engine, task_id) == ["Admin", actor.capitalize()]
    assert (await assign(browser, task_id, world.users[other])).status == 201
    assert await assigned_names(world.engine, task_id) == everyone
    written = (await events(world.engine, task_id))[3:]  # after the create and two adds
    assert [(event["action"], event["actor_id"]) for event in written] == [
        (action, str(world.users[actor]))
        for action in (
            "task.edited",
            "task.workflow_changed",
            "task.assignee_added",
            "task.assignee_removed",
            "task.assignee_added",
        )
    ]
    admin_added = written[2]
    assert admin_added["details"] == {"user_id": str(world.users["admin"])}


async def _ranks(world: World, task_id: str) -> tuple[str, str]:
    row = await task_row(world.engine, task_id)
    return row["project_board_rank"], row["team_board_rank"]


# Packet 049 AC3 (KX-04, AT-95 bullet 5): an assignee removal keeps the card position on the
# project board and on the team board. A is first reordered on both boards, so its ranks are
# neither its creation ranks nor the bottom. After each removal: the stored assignees, both ranks
# and both column orders. The addition is in `test_cards_show_assignees`.
async def test_assignee_removal_keeps_position(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    names = ("A", "B", "C", "D")
    cards = {name: await new_task(owner, project=INTRANET, title=name) for name in names}
    moved = cards["A"]["id"]
    created_ranks = await _ranks(world, moved)
    placed = await reorder(owner, moved, before_id=cards["C"]["id"], after_id=cards["D"]["id"])
    assert placed.status == 200, placed.body
    placed = await reorder(owner, moved, board="team", before_id=cards["B"]["id"],
                           after_id=cards["C"]["id"])  # fmt: skip
    assert placed.status == 200, placed.body
    project_order, team_order = ["B", "C", "A", "D"], ["B", "A", "C", "D"]
    assert await board_order(world.engine, "project", INTRANET, "todo") == project_order
    assert await board_order(world.engine, "team", PLATFORM, "todo") == team_order
    for person in ("contributor", "stranger"):
        assert (await assign(owner, moved, world.users[person])).status == 201
    assert await assigned_names(world.engine, moved) == ["Contributor", "Stranger"]
    ranks = await _ranks(world, moved)
    assert ranks[0] != created_ranks[0] and ranks[1] != created_ranks[1]
    # Right before the first removal: the assignees, the ranks and both column orders
    assert await board_order(world.engine, "project", INTRANET, "todo") == project_order
    assert await board_order(world.engine, "team", PLATFORM, "todo") == team_order
    for person, left in (("contributor", ["Stranger"]), ("stranger", [])):
        removed = await unassign(owner, moved, world.users[person])
        assert removed.status == 200, removed.body
        assert _names(removed.json()) == left
        assert await assigned_names(world.engine, moved) == left
        assert await _ranks(world, moved) == ranks
        assert titles((await board(owner, INTRANET)).json(), "todo") == project_order
        assert await board_order(world.engine, "project", INTRANET, "todo") == project_order
        assert await board_order(world.engine, "team", PLATFORM, "todo") == team_order
