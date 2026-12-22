"""The bulk preview and the bulk write -- packet 087 AC1 to AC5 (I3-09, spec 065 section e).

BK-01 (C): at most 100 explicit task IDs, the action, the count and the resulting team or
assignees before confirmation. BK-02 (C): every selected task is checked in one transaction. One
stale, denied or invalid item changes nothing. One activity entry for each changed task.
DEC-52.5, DEC-52.6, DEC-52.7 (C). AC-25 rule 20 (C): a bulk change counts as a single change.

Fixture: the owner and the contributor are members of Platform. Data has the viewer. Legacy is
retired. Intranet is an organisation project. Research is restricted to Platform. Private budget
is restricted to the owner. The admin reads every task.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from admin_support import revision, send
from bulk_support import (
    BULK,
    bulk,
    outstanding,
    preview,
    rejected,
    replace_body,
    revisions_of,
    stale,
    team_body,
)
from detail_support import (
    DATA,
    INTRANET,
    LEGACY,
    OLD_PILOT,
    PLATFORM,
    PRIVATE,
    activity,
    assign,
    events,
    new_task,
    notifications,
    patch_task,
)
from inbox_support import inbox
from outbox_support import highest_pos, outbox_after, types_after
from task_support import FORBIDDEN, INVALID_REFERENCE, insert_task, move, post, task_row


async def _tasks(owner: Any, count: int, project: uuid.UUID | None = INTRANET) -> list[str]:
    return [(await new_task(owner, PLATFORM, project, f"Bulk {n}"))["id"] for n in range(count)]


async def _snapshot(world: World, task_ids: list[str]) -> list[dict[str, Any]]:
    return [await task_row(world.engine, task_id) for task_id in task_ids]


# ---- AC1: the preview (BK-01) ----


# AC1 (BK-01): the action, the count, the resulting team and the change revision of each task,
# in request order, from one snapshot. Nothing changes: no row, no revision, no outbox row
async def test_preview_team_change_changes_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    ids = await _tasks(owner, 2)
    before, start = await _snapshot(world, ids), await revision(world.engine)
    pos = await highest_pos(world.engine)
    result = await preview(owner, team_body(reversed(ids), DATA))
    assert result.status == 200, result.body
    body = result.json()
    assert (body["action"], body["count"], body["changed_count"]) == ("change_team", 2, 2)
    assert [item["task_id"] for item in body["items"]] == list(reversed(ids))
    assert {item["team"]["name"] for item in body["items"]} == {"Data"}
    assert [item["change_revision"] for item in body["items"]] == [1, 1]
    assert all(item["changed"] and item["assignees"] == [] for item in body["items"])
    assert await _snapshot(world, ids) == before
    assert await revision(world.engine) == start
    assert await highest_pos(world.engine) == pos


# AC1 (DEC-52.6): the replacement preview shows the resulting assignees. A task without X is
# left as it is
async def test_preview_replacement_shows_assignees(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    one, two = await _tasks(owner, 2)
    assert (await assign(owner, one, world.users["contributor"])).status == 201
    body = replace_body([one, two], world.users["contributor"], world.users["stranger"])
    result = await preview(owner, body)
    assert result.status == 200, result.body
    items = result.json()["items"]
    assert [item["changed"] for item in items] == [True, False]
    assert items[0]["assignees"] == [{"id": str(world.users["stranger"]), "name": "Stranger"}]
    assert items[0]["change_revision"] == 2  # the assignee add raised it (DEC-45.9)
    recipients = [note["recipient_id"] for note in await notifications(world.engine, one)]
    assert recipients == [str(world.users["contributor"])]  # the add only, not the preview


# ---- AC2: the team change (BK-02, AC-25 rule 20) ----


# AC2 (AT-106 bulk team change, BK-02, AC-25 rule 20): three tasks in one transaction. One
# increment. Each task gets the revisions of the single team write and one activity entry. The
# outbox holds the events of each task, then one access.changed with a scope record for each
async def test_team_change_of_three_tasks(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    ids = await _tasks(owner, 3)
    start, pos = await revision(world.engine), await highest_pos(world.engine)
    result = await bulk(owner, team_body(ids, DATA))
    assert result.status == 200, result.body
    assert result.json()["changed_count"] == 3
    assert [item["change_revision"] for item in result.json()["items"]] == [2, 2, 2]
    assert await revision(world.engine) == start + 1
    for row in await _snapshot(world, ids):
        assert row["team_id"] == str(DATA)
        revisions = (row["detail_revision"], row["scope_revision"], row["change_revision"])
        assert revisions == (2, 2, 2)
    for task_id in ids:
        actions = [event["action"] for event in await events(world.engine, task_id)]
        assert actions == ["task.created", "task.team_changed"]
    rows = await outbox_after(world.engine, pos)
    per_task = ["task.left_board", "column.changed", "task.changed"]
    assert [row["event_type"] for row in rows] == per_task * 3 + ["access.changed"]
    change = rows[-1]["payload"]
    assert change == {
        "kind": "task.team_changed",
        "tasks": [
            {
                "task_id": task_id,
                "project_id": str(INTRANET),
                "from_team_id": str(PLATFORM),
                "to_team_id": str(DATA),
            }
            for task_id in sorted(ids, key=uuid.UUID)
        ],
    }


# AC2 (KX-04, DEC-42.4): each card goes to the bottom of its current column on the new board,
# after the cards that were there
async def test_team_change_cards_at_bottom(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    resident = (await new_task(admin, DATA, INTRANET, "Resident"))["id"]
    ids = await _tasks(owner, 2)
    assert (await bulk(owner, team_body(ids, DATA))).status == 200
    ranks = [row["team_board_rank"] for row in await _snapshot(world, [resident, *ids])]
    assert ranks == sorted(ranks) and len(set(ranks)) == 3


# AC2 (spec 065 round 6): a PATCH with the If-Match from before the batch gets 409
async def test_patch_after_batch_conflicts(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    (one,) = await _tasks(owner, 1)
    assert (await bulk(owner, team_body([one], DATA))).status == 200
    result = await patch_task(owner, one, {"title": "Late"}, if_match=1)
    assert (result.status, result.json()["type"]) == (409, "revision_conflict")


# AC2: a task already in the team is left as it is: no activity, no revision change. A batch
# that changes no task does not increment the disclosure revision
async def test_team_change_of_unchanged_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    (one,) = await _tasks(owner, 1)
    start, before = await revision(world.engine), await task_row(world.engine, one)
    result = await bulk(owner, team_body([one], PLATFORM))
    assert result.status == 200, result.body
    assert (result.json()["changed_count"], result.json()["items"][0]["changed"]) == (0, False)
    assert await task_row(world.engine, one) == before
    assert await revision(world.engine) == start


# ---- AC3: limits and refusals (BK-01, BK-02) ----


def _ids(count: int) -> list[str]:
    return [str(uuid.uuid7()) for _ in range(count)]


# AC3 (BK-01): more than 100 IDs, duplicates, no ID, a filter instead of IDs, an unknown action,
# the same person twice, and revisions that do not match the IDs give 422. Nothing changes
@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("preview", team_body(_ids(101), DATA)),
        ("preview", team_body([*_ids(1)] * 2, DATA)),
        ("preview", team_body([], DATA)),
        ("preview", {**team_body(_ids(1), DATA), "filter": {"team": str(PLATFORM)}}),
        ("preview", {**team_body(_ids(1), DATA), "action": "archive"}),
        ("preview", replace_body(_ids(1), PLATFORM, PLATFORM)),
        ("bulk", {**team_body(_ids(2), DATA), "change_revisions": [1]}),
        ("bulk", team_body(_ids(1), DATA)),
        ("bulk", {**team_body(_ids(101), DATA), "change_revisions": [1] * 101}),
    ],
    ids=[
        "101-ids",
        "duplicate",
        "empty",
        "filter",
        "unknown-action",
        "same-person",
        "revisions-short",
        "no-revisions",
        "101-writes",
    ],
)
async def test_bk01_body_refused(
    app: FastAPI, world: World, path: str, body: dict[str, Any]
) -> None:
    owner = await world.browser(app, "owner")
    pos = await highest_pos(world.engine)
    target = BULK if path == "bulk" else f"{BULK}/preview"
    result = await post(owner, target, body)
    assert result.status == 422, result.body
    assert "detail" in result.json()
    assert await highest_pos(world.engine) == pos


# AC3 (BK-01): exactly 100 IDs are allowed
async def test_bk01_hundred_ids(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    ids = [
        await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["admin"])
        for _ in range(100)
    ]
    result = await bulk(owner, team_body(ids, DATA))
    assert (result.status, result.json()["changed_count"]) == (200, 100)


# AC3 (spec 065 test guidance, I3-09 adversarial): 100 IDs where the last one is hidden from the
# actor. Nothing changes, and the class is `not_found`, the same as for a missing ID. The body
# names no task and no project
async def test_bk02_last_of_hundred_hidden(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    admin = world.users["admin"]
    ids = [await insert_task(world.engine, PLATFORM, INTRANET, created_by=admin) for _ in range(99)]
    hidden = await insert_task(world.engine, PLATFORM, PRIVATE, created_by=admin)
    pos, start = await highest_pos(world.engine), await revision(world.engine)
    hidden_answer = await preview(contributor, team_body([*ids, hidden], DATA))
    missing_answer = await preview(contributor, team_body([*ids, uuid.uuid7()], DATA))
    write = await bulk(contributor, team_body([*ids, hidden], DATA), [1] * 100)
    for result in (hidden_answer, missing_answer, write):
        assert (result.status, result.json()) == (422, rejected((99, "not_found")))
    assert str(hidden) not in write.body.decode() and str(PRIVATE) not in write.body.decode()
    every = [str(task_id) for task_id in [*ids, hidden]]
    assert {row["team_id"] for row in await _snapshot(world, every)} == {str(PLATFORM)}
    assert (await highest_pos(world.engine), await revision(world.engine)) == (pos, start)


# AC3 (DEC-52.7, BK-02): a task that changed after the preview (a move) stops the batch with
# `409 bulk_stale` and its position. The other task does not change either
async def test_bk02_stale_after_preview(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    one = (await new_task(owner, PLATFORM, INTRANET, "Stays"))["id"]
    card = await new_task(owner, PLATFORM, INTRANET, "Moves")
    two = card["id"]
    body = team_body([one, two], DATA)
    revisions = await revisions_of(owner, body)
    moved = await move(owner, card, "in_progress")
    assert moved.status == 200, moved.body
    result = await bulk(owner, body, revisions)
    assert (result.status, result.json()) == (409, stale(1))
    assert {row["team_id"] for row in await _snapshot(world, [one, two])} == {str(PLATFORM)}
    assert [event["action"] for event in await events(world.engine, one)] == ["task.created"]


async def _archived(world: World, owner: Any) -> str:
    created = (await new_task(owner, PLATFORM, INTRANET, "Archived"))["id"]
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=created)
    return str(created)


# AC3 (AC-08, AC-17, LIF-03 by AC-19): `denied` for an archived task, a task of an archived
# Completed project and an operational task whose new team the actor is not a member of (AC-17).
# The positions of every failed item, and only those
async def test_bk02_denied_items(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    fine = (await new_task(owner, PLATFORM, INTRANET, "Fine"))["id"]
    archived = await _archived(world, owner)
    closed = await insert_task(world.engine, PLATFORM, OLD_PILOT, created_by=world.users["admin"])
    operational = (await new_task(owner, PLATFORM, None, "Operational"))["id"]
    body = team_body([fine, archived, closed, operational], DATA)
    expected = rejected((1, "denied"), (2, "denied"), (3, "denied"))
    for result in (await preview(owner, body), await bulk(owner, body, [1, 1, 1, 1])):
        assert (result.status, result.json()) == (422, expected)
    assert (await task_row(world.engine, fine))["team_id"] == str(PLATFORM)


# AC3 (DEC-43, AC-17): a retired, a missing and an invisible destination team give the one
# `422 invalid_reference` of the single team write
@pytest.mark.parametrize("team", [LEGACY, uuid.UUID(int=7)], ids=["retired", "missing"])
async def test_destination_team_refused(app: FastAPI, world: World, team: uuid.UUID) -> None:
    owner = await world.browser(app, "owner")
    (one,) = await _tasks(owner, 1)
    for result in (
        await preview(owner, team_body([one], team)),
        await bulk(owner, team_body([one], team), [1]),
    ):
        assert (result.status, result.json()) == (422, INVALID_REFERENCE)


# AC3 (AC-02): a Portfolio viewer gets 403 before any task check, also for a missing task
async def test_viewer_forbidden(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    body = team_body(_ids(1), PLATFORM)
    for result in (await preview(viewer, body), await bulk(viewer, body, [1])):
        assert (result.status, result.json()) == (403, FORBIDDEN)


# ---- AC4: the assignee replacement (DEC-52.6, NT-01) ----


# AC4 (DEC-52.6, BK-02, NT-01, NT-02): X is replaced with Y on each task that has X. One
# `task.assignee_replaced` entry for each changed task, the notification of Y anchored on it, and
# the inbox shows it as an assignment. The task without X does not change
async def test_replacement_notifies_new_assignee(app: FastAPI, world: World) -> None:
    owner, stranger = await world.browser(app, "owner"), await world.browser(app, "stranger")
    x, y = world.users["contributor"], world.users["stranger"]
    one, two, three = await _tasks(owner, 3)
    for task_id in (one, two):
        assert (await assign(owner, task_id, x)).status == 201
    untouched = await task_row(world.engine, three)
    pos = await highest_pos(world.engine)
    result = await bulk(owner, replace_body([one, two, three], x, y))
    assert result.status == 200, result.body
    assert [item["changed"] for item in result.json()["items"]] == [True, True, False]
    assert await task_row(world.engine, three) == untouched
    for task_id in (one, two):
        last = (await events(world.engine, task_id))[-1]
        assert last["action"] == "task.assignee_replaced"
        assert last["details"] == {"removed_user_id": str(x), "added_user_id": str(y)}
        notes = await notifications(world.engine, task_id)
        (note,) = [note for note in notes if note["recipient_id"] == str(y)]
        assert note["activity_id"] == last["id"]
    page = (await inbox(stranger)).json()
    assert [item["kind"] for item in page["items"]] == ["assignment", "assignment"]
    per_task = ["column.changed", "task.changed", "notifications.changed"]
    assert await types_after(world.engine, pos) == per_task * 2
    shown = (await activity(owner, one)).json()["items"][0]
    assert (shown["action"], shown["removed_assignee"]["name"]) == (
        "task.assignee_replaced",
        "Contributor",
    )
    assert shown["added_assignee"] == {"id": str(y), "name": "Stranger"}


# AC4 (spec 065 section e): Y already an assignee: only `task.assignee_removed` for X, and Y gets
# no notification. No Y: the same. Y is the actor: the replacement entry, no notification (NT-01)
@pytest.mark.parametrize("case", ["y-assigned", "remove-only", "y-is-actor"])
async def test_replacement_variants(app: FastAPI, world: World, case: str) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["contributor"], world.users["stranger"]
    (one,) = await _tasks(owner, 1)
    assert (await assign(owner, one, x)).status == 201
    if case == "y-assigned":
        assert (await assign(owner, one, y)).status == 201
    add = {"y-assigned": y, "remove-only": None, "y-is-actor": world.users["owner"]}[case]
    before = len(await notifications(world.engine, one))
    assert (await bulk(owner, replace_body([one], x, add))).status == 200
    action = (await events(world.engine, one))[-1]["action"]
    expected = "task.assignee_replaced" if case == "y-is-actor" else "task.assignee_removed"
    assert action == expected
    assert len(await notifications(world.engine, one)) == before


# AC4 (TK-03.P, AC-17): Y cannot read the Private budget task, so that item is `invalid`. The
# readable task in the same batch does not change
async def test_replacement_ineligible_person(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    x, y = world.users["admin"], world.users["contributor"]
    readable = (await new_task(owner, PLATFORM, INTRANET, "Readable"))["id"]
    private = (await new_task(owner, PLATFORM, PRIVATE, "Private"))["id"]
    for task_id in (readable, private):
        assert (await assign(owner, task_id, x)).status == 201
    body = replace_body([readable, private], x, y)
    for result in (await preview(owner, body), await bulk(owner, body, [2, 2])):
        assert (result.status, result.json()) == (422, rejected((1, "invalid")))
    notes = await notifications(world.engine, readable)
    assert [note["recipient_id"] for note in notes] == [str(x)]  # the add only


# AC4 adversarial: a Y that does not exist is `invalid`, never a silent removal of X
async def test_replacement_missing_person(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    (one,) = await _tasks(owner, 1)
    assert (await assign(owner, one, world.users["contributor"])).status == 201
    body = replace_body([one], world.users["contributor"], uuid.uuid7())
    for result in (await preview(owner, body), await bulk(owner, body, [2])):
        assert (result.status, result.json()) == (422, rejected((0, "invalid")))
    assert (await events(world.engine, one))[-1]["action"] == "task.assignee_added"


# ---- AC5: the outstanding tasks and the retirement checklist (DEC-41.1) ----


async def _data_tasks(world: World) -> dict[str, uuid.UUID]:
    admin = world.users["admin"]
    found = {}
    for name, state in (("todo", "todo"), ("doing", "in_progress"), ("done", "done")):
        found[name] = await insert_task(world.engine, DATA, None, state=state, created_by=admin)
    found["archived"] = await insert_task(world.engine, DATA, None, created_by=admin)
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=found["archived"])
    return found


# AC5 (00-overview "Outstanding task"): the tasks of the team that are not Done and not archived,
# in ID order, with the total and a cursor
async def test_outstanding_tasks_paged(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await _data_tasks(world)
    first = await outstanding(admin, DATA, "limit=1")
    assert first.status == 200, first.body
    body = first.json()
    assert (body["total"], [item["id"] for item in body["items"]]) == (2, [str(found["todo"])])
    assert body["items"][0]["project"] is None and body["items"][0]["change_revision"] == 1
    second = (await outstanding(admin, DATA, f"limit=1&cursor={body['next_cursor']}")).json()
    assert ([item["id"] for item in second["items"]], second["next_cursor"]) == (
        [str(found["doing"])],
        None,
    )


# AC5 (AC-16): only administrators. A missing team gets 404, a bad cursor 400
@pytest.mark.parametrize(
    ("who", "team", "query", "status"),
    [
        ("owner", DATA, "", 403),
        ("viewer", DATA, "", 403),
        ("admin", uuid.UUID(int=9), "", 404),
        ("admin", DATA, "cursor=abc", 400),
    ],
)
async def test_outstanding_tasks_refused(
    app: FastAPI, world: World, who: str, team: uuid.UUID, query: str, status: int
) -> None:
    browser = await world.browser(app, who)
    assert (await outstanding(browser, team, query)).status == status


# AC5 (DEC-41.1, BK-02): the retirement checklist. Retirement is refused while the team has
# outstanding tasks. The bulk team change moves them, and then the retirement passes. The Done
# task stays with the retired team
async def test_retirement_checklist(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    found = await _data_tasks(world)
    refused = await send(admin, "POST", f"/api/v1/teams/{DATA}/retire")
    assert (refused.status, refused.json()["type"]) == (409, "team_has_outstanding_work")
    ids = [item["id"] for item in (await outstanding(admin, DATA)).json()["items"]]
    assert (await bulk(admin, team_body(ids, PLATFORM))).status == 200
    assert (await outstanding(admin, DATA)).json()["total"] == 0
    assert (await send(admin, "POST", f"/api/v1/teams/{DATA}/retire")).status == 200
    assert (await task_row(world.engine, found["done"]))["team_id"] == str(DATA)
    count = "SELECT count(*) FROM task WHERE team_id = :t AND workflow_state <> 'done'"
    assert await value(world.engine, count + " AND NOT archived", t=DATA) == 0
