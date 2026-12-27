"""Increment 3 Gap cases of AT-141, the bulk actions -- packet 135 (catalogue section 8).

BK-01 and BK-02 (C), DEC-52.6 (C): the bulk assignee replacement and the bulk team change.
DEC-53.1 (C): LIF-03 refuses the team change of a task of a Completed or Cancelled project.
DEC-56.2 (C): the roles, the AC-17 rule of operational tasks, the TK-03.P eligibility of the new
assignee and one activity event for each changed task. DEC-58.1 (C): a task that the actor
cannot read gets the same answer as a task ID that does not exist. DEC-58.3 (C): a selected task
that does not change gets no activity event.

Fixture: the owner and the contributor are members of Platform. Data has the viewer. `stranger`
is a Contributor with no team. `suspended` is a suspended Contributor and a member of Platform.
Intranet refresh is an organisation project. Research pipeline is restricted and granted to
Platform. Private budget is restricted to the owner. The admin reads every task.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from admin_support import revision
from bulk_support import bulk, preview, rejected, replace_body, team_body
from detail_support import (
    BOARD_PACK,
    DATA,
    INTRANET,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    activity,
    add_member,
    assign,
    events,
    new_task,
    read_task,
)
from outbox_support import highest_pos
from task_support import insert_task, task_row

# Headers that differ between two answers by time only.
VOLATILE_HEADERS = {"date"}


async def _assignees(world: World, task_id: Any) -> set[str]:
    """The stored assignees of the task, by user ID."""
    found = await value(
        world.engine,
        "SELECT coalesce(json_agg(user_id), '[]') FROM task_assignment WHERE task_id = :t",
        t=uuid.UUID(str(task_id)),
    )
    return {str(user_id) for user_id in found}


def _ids(*user_ids: uuid.UUID) -> set[str]:
    return {str(user_id) for user_id in user_ids}


async def _set_status(world: World, project: uuid.UUID, status: str) -> None:
    sql = "UPDATE project SET lifecycle_status = :s WHERE id = :p"
    await run(world.engine, sql, s=status, p=project)


def _answer(result: Any) -> tuple[int, list[tuple[str, str]], bytes]:
    headers = sorted((k, v) for k, v in result.headers if k not in VOLATILE_HEADERS)
    return result.status, headers, result.body


# ---- DEC-52.6: the stored assignees after a replacement ----


# AT-141.1: three Intranet refresh tasks. Two have X as their only assignee. After the bulk
# replacement of X with Y, each task that had X has Y in place of X. The third task, without X,
# keeps no assignee.
async def test_at141_1_replacement_stores_y_in_place_of_x(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["contributor"], world.users["stranger"]
    one, two, three = [(await new_task(owner, PLATFORM, INTRANET, f"R{n}"))["id"] for n in range(3)]
    for task_id in (one, two):
        assert (await assign(owner, task_id, x)).status == 201
    result = await bulk(owner, replace_body([one, two, three], x, y))
    assert result.status == 200, result.body
    assert result.json()["changed_count"] == 2
    for task_id in (one, two):
        assert await _assignees(world, task_id) == _ids(y)
    assert await _assignees(world, three) == set()


# AT-141.2 and AT-141.4: a task with X and a third person W before the batch. A replacement of X
# with Y keeps W (AT-141.2). A replacement that removes X with no Y keeps W too (AT-141.4).
@pytest.mark.parametrize("case", ["at141_2-with-y", "at141_4-no-y"])
async def test_at141_2_4_replacement_keeps_third_assignee(
    app: FastAPI, world: World, case: str
) -> None:
    owner = await world.browser(app, "owner")
    x, y, w = world.users["contributor"], world.users["stranger"], world.users["admin"]
    task_id = (await new_task(owner, PLATFORM, INTRANET, "With W"))["id"]
    for person in (x, w):
        assert (await assign(owner, task_id, person)).status == 201
    add = y if case == "at141_2-with-y" else None
    result = await bulk(owner, replace_body([task_id], x, add))
    assert result.status == 200, result.body
    expected = _ids(w, y) if add is not None else _ids(w)
    assert await _assignees(world, task_id) == expected
    (item,) = result.json()["items"]
    assert {person["id"] for person in item["assignees"]} == expected


# AT-141.32 (setup of AT-141.27): X is the assignee of an Intranet refresh task and of a Private
# budget task. Y cannot read Private budget, so the batch is refused. The Intranet refresh task
# keeps X as its only assignee. The Private budget task keeps X too.
async def test_at141_32_refused_replacement_keeps_x(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["admin"], world.users["contributor"]
    readable = (await new_task(owner, PLATFORM, INTRANET, "Readable"))["id"]
    private = (await new_task(owner, PLATFORM, PRIVATE, "Private"))["id"]
    for task_id in (readable, private):
        assert (await assign(owner, task_id, x)).status == 201
    result = await bulk(owner, replace_body([readable, private], x, y), [2, 2])
    assert (result.status, result.json()) == (422, rejected((1, "invalid")))
    assert await _assignees(world, readable) == _ids(x)
    assert await _assignees(world, private) == _ids(x)


# ---- DEC-53.1: LIF-03 refuses the team change of a Completed or Cancelled project ----


# AT-141.7, AT-141.9 and AT-141.10: a task of a project that is Cancelled (AT-141.7, AT-141.10)
# or Completed (AT-141.9), not archived. The administrator (AT-141.7) or a Contributor who reads
# the task (AT-141.9, AT-141.10) runs a bulk team change. The preview and the write are refused
# with `denied`. The task does not change and gets no activity entry.
@pytest.mark.parametrize(
    ("who", "project", "status"),
    [
        ("admin", BOARD_PACK, "cancelled"),
        ("contributor", RESEARCH, "completed"),
        ("contributor", RESEARCH, "cancelled"),
    ],
    ids=[
        "at141_7-admin-cancelled",
        "at141_9-contributor-completed",
        "at141_10-contributor-cancelled",
    ],
)
async def test_at141_7_9_10_closed_project_team_change_refused(
    app: FastAPI, world: World, who: str, project: uuid.UUID, status: str
) -> None:
    actor = await world.browser(app, who)
    closed = await insert_task(world.engine, PLATFORM, project, created_by=world.users["admin"])
    await _set_status(world, project, status)
    archived = await value(world.engine, "SELECT archived FROM project WHERE id = :p", p=project)
    assert archived is False
    assert (await read_task(actor, closed)).status == 200  # the actor reads the task
    before = await task_row(world.engine, closed)
    body = team_body([closed], DATA)
    for result in (await preview(actor, body), await bulk(actor, body, [1])):
        assert (result.status, result.json()) == (422, rejected((0, "denied")))
    assert await task_row(world.engine, closed) == before
    assert await events(world.engine, closed) == []


# ---- DEC-56.2: one activity event for each changed task ----


# AT-141.38: two Intranet refresh tasks with X. The bulk replacement of X with Y adds exactly one
# activity entry to each task, the replacement entry.
async def test_at141_38_one_activity_event_for_each_replaced_task(
    app: FastAPI, world: World
) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["contributor"], world.users["stranger"]
    ids = [(await new_task(owner, PLATFORM, INTRANET, f"E{n}"))["id"] for n in range(2)]
    for task_id in ids:
        assert (await assign(owner, task_id, x)).status == 201
    before = {task_id: await events(world.engine, task_id) for task_id in ids}
    assert (await bulk(owner, replace_body(ids, x, y))).status == 200
    for task_id in ids:
        after = await events(world.engine, task_id)
        assert after[: len(before[task_id])] == before[task_id]
        (added,) = after[len(before[task_id]) :]
        assert added["action"] == "task.assignee_replaced"
        assert added["details"] == {"removed_user_id": str(x), "added_user_id": str(y)}


# ---- DEC-56.2 (AC-08, AC-17): the roles that can run a bulk team change ----


# AT-141.39 and AT-141.40: a Contributor who reads the tasks and is not an assignee runs a bulk
# team change to Data on three Platform tasks. `stranger` reads Intranet refresh, an organisation
# project, with no team and no assignment (AT-141.39). `contributor` reads Research pipeline
# through the Platform grant (AT-141.40). The responsible team of each task is Data.
@pytest.mark.parametrize(
    ("who", "project"),
    [("stranger", INTRANET), ("contributor", RESEARCH)],
    ids=["at141_39-no-team-no-assignment", "at141_40-grant-reader"],
)
async def test_at141_39_40_reader_changes_team(
    app: FastAPI, world: World, who: str, project: uuid.UUID
) -> None:
    actor = await world.browser(app, who)
    admin = world.users["admin"]
    ids = [await insert_task(world.engine, PLATFORM, project, created_by=admin) for _ in range(3)]
    for task_id in ids:
        assert await _assignees(world, task_id) == set()
    result = await bulk(actor, team_body(ids, DATA))
    assert result.status == 200, result.body
    assert result.json()["changed_count"] == 3
    for task_id in ids:
        assert (await task_row(world.engine, task_id))["team_id"] == str(DATA)
        assert [event["action"] for event in await events(world.engine, task_id)] == [
            "task.team_changed"
        ]


# AT-141.43: an operational Platform task. `contributor` is a member of Platform and of Data, so
# the bulk team change to Data is accepted, and the task moves to Data.
async def test_at141_43_member_of_both_teams_changes_operational_team(
    app: FastAPI, world: World
) -> None:
    contributor = await world.browser(app, "contributor")
    await add_member(world.engine, DATA, world.users["contributor"])
    operational = (await new_task(contributor, PLATFORM, None, "Operational"))["id"]
    result = await bulk(contributor, team_body([operational], DATA))
    assert result.status == 200, result.body
    assert result.json()["changed_count"] == 1
    assert (await task_row(world.engine, operational))["team_id"] == str(DATA)


# AT-141.44 and AT-141.45: an operational Platform task with X as assignee. Y is `stranger`, who
# is not a member of Platform (AT-141.44), or `suspended`, a suspended member of Platform
# (AT-141.45). The owner's bulk replacement of X with Y is refused, the preview and the write. The
# task keeps X, and gets no activity entry of the batch.
@pytest.mark.parametrize(
    "new_assignee", ["stranger", "suspended"], ids=["at141_44-non-member", "at141_45-suspended"]
)
async def test_at141_44_45_operational_replacement_refused(
    app: FastAPI, world: World, new_assignee: str
) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["contributor"], world.users[new_assignee]
    operational = (await new_task(owner, PLATFORM, None, "Operational"))["id"]
    assert (await assign(owner, operational, x)).status == 201
    before, pos = await events(world.engine, operational), await highest_pos(world.engine)
    body = replace_body([operational], x, y)
    for result in (await preview(owner, body), await bulk(owner, body, [2])):
        assert (result.status, result.json()) == (422, rejected((0, "invalid")))
    assert await _assignees(world, operational) == _ids(x)
    assert await events(world.engine, operational) == before
    assert await highest_pos(world.engine) == pos


# ---- DEC-58.1: a hidden task gets the answer of a missing task ID ----


# AT-141.47 (setup of AT-141.24): 99 Intranet refresh tasks and one Private budget task, which
# `contributor` cannot read. A second batch has a task ID that does not exist in place of the
# Private budget task. `contributor` sends the bulk team change write of each batch. The two
# full answers are the same: status, headers (except the date) and body bytes. Nothing changes.
async def test_at141_47_hidden_and_missing_task_same_write_answer(
    app: FastAPI, world: World
) -> None:
    contributor = await world.browser(app, "contributor")
    admin = world.users["admin"]
    ids = [await insert_task(world.engine, PLATFORM, INTRANET, created_by=admin) for _ in range(99)]
    hidden = await insert_task(world.engine, PLATFORM, PRIVATE, created_by=admin)
    pos, start = await highest_pos(world.engine), await revision(world.engine)
    with_hidden = await bulk(contributor, team_body([*ids, hidden], DATA), [1] * 100)
    with_missing = await bulk(contributor, team_body([*ids, uuid.uuid7()], DATA), [1] * 100)
    assert (with_hidden.status, with_hidden.json()) == (422, rejected((99, "not_found")))
    assert _answer(with_hidden) == _answer(with_missing)
    every = [*ids, hidden]
    assert {(await task_row(world.engine, t))["team_id"] for t in every} == {str(PLATFORM)}
    assert (await highest_pos(world.engine), await revision(world.engine)) == (pos, start)


# ---- DEC-58.3: a selected task that does not change gets no activity event ----


# AT-141.49: a Platform task of Intranet refresh. The owner runs a bulk team change to Platform.
# The batch writes no activity entry for the task: the stored entries and the activity read are
# the same as before.
async def test_at141_49_unchanged_team_writes_no_activity(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    task_id = (await new_task(owner, PLATFORM, INTRANET, "Same team"))["id"]
    stored, shown = await events(world.engine, task_id), (await activity(owner, task_id)).json()
    result = await bulk(owner, team_body([task_id], PLATFORM))
    assert result.status == 200, result.body
    assert result.json()["items"][0]["changed"] is False
    assert await events(world.engine, task_id) == stored
    assert (await activity(owner, task_id)).json() == shown


# AT-141.50: three Intranet refresh tasks. Two have X. The third does not. The owner's bulk
# replacement of X with Y writes no activity entry for the third task. Each of the first two gets
# its replacement entry, so the batch ran.
async def test_at141_50_task_without_x_gets_no_activity(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["contributor"], world.users["stranger"]
    one, two, three = [(await new_task(owner, PLATFORM, INTRANET, f"A{n}"))["id"] for n in range(3)]
    for task_id in (one, two):
        assert (await assign(owner, task_id, x)).status == 201
    stored, shown = await events(world.engine, three), (await activity(owner, three)).json()
    result = await bulk(owner, replace_body([one, two, three], x, y))
    assert result.status == 200, result.body
    assert [item["changed"] for item in result.json()["items"]] == [True, True, False]
    assert await events(world.engine, three) == stored
    assert (await activity(owner, three)).json() == shown
    for task_id in (one, two):
        assert (await events(world.engine, task_id))[-1]["action"] == "task.assignee_replaced"
