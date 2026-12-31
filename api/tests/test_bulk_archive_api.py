"""The bulk archive of Done tasks -- packet 161 AC1 to AC6 (I4-14, spec 147 section e).

BK-01 (C): at most 100 explicit task IDs, Done tasks only. BK-02 (C): one transaction checks every
selected task, and one failed item changes nothing. AC-28 rule 7 (C): visibility, permission,
lifecycle and revision of every task. AC-25 rule 20 (C): one increment of the disclosure revision
for the batch. ACT-01, DEC-58.3 (C): one `task.archived` entry for each changed task, none for a
task that does not change. AT-141 (bulk archive part) and AT-78 (bulk archive revision checks).
The Increment 4 catalogue child cases are in the test names and comments: AT-141.53 to AT-141.68,
AT-141.71, AT-78.10, AT-78.11 and AT-120.216. The web tests hold AT-141.69 and AT-141.70.

Fixture: the owner and the contributor are members of Platform. Data has the viewer. Intranet is
an organisation project. Private budget is restricted to the owner. Old pilot is an archived
Completed project. The admin reads every task.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.bulk as bulk_module
from access_support import World, run, value
from admin_support import revision
from archive_support import restore, set_archived
from bulk_support import BULK, PREVIEW, bulk, preview, rejected, revisions_of, stale
from detail_support import DATA, INTRANET, OLD_PILOT, PLATFORM, PRIVATE, events, patch_task
from outbox_support import highest_pos, outbox_after
from pm.modules.activity.service import record_task_activity
from pm.modules.tasks.archive import ARCHIVE_TIMEOUTS
from pm.policy.write import Timeouts, run_protected_write
from task_support import FORBIDDEN, insert_task, move, post, task_row
from test_bulk_api import _closed
from test_task_team_access import _hold_after, _ordered


def archive_body(task_ids: list[Any]) -> dict[str, Any]:
    return {"action": "archive", "task_ids": [str(task_id) for task_id in task_ids]}


async def _done(
    world: World,
    count: int,
    project: uuid.UUID | None = INTRANET,
    team: uuid.UUID = PLATFORM,
    state: str = "done",
) -> list[str]:
    """Tasks in the state, written on the owner role. Each has the revisions 1."""
    admin = world.users["admin"]
    return [
        str(await insert_task(world.engine, team, project, state=state, created_by=admin))
        for _ in range(count)
    ]


async def _rows(world: World, ids: list[str]) -> list[dict[str, Any]]:
    return [await task_row(world.engine, task_id) for task_id in ids]


async def _quiet(world: World) -> tuple[int, int]:
    """The disclosure revision and the highest outbox position."""
    return await revision(world.engine), await highest_pos(world.engine)


async def _actions(world: World, task_id: str) -> list[str]:
    return [event["action"] for event in await events(world.engine, task_id)]


# ---- AC1: the preview (BK-01) ----


# AC1 (AT-141.59, AT-141.60, BK-01): the preview of three Done tasks names the action archive and
# the selected count 3. Nothing changes
async def test_at141_59_60_preview_three_done_tasks(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    ids = await _done(world, 3)
    before, quiet = await _rows(world, ids), await _quiet(world)
    result = await preview(contributor, archive_body(ids))
    assert result.status == 200, result.body
    body = result.json()
    assert (body["action"], body["count"], body["changed_count"]) == ("archive", 3, 3)
    assert await _rows(world, ids) == before
    assert await _quiet(world) == quiet


# AC1 (AT-141, BK-01, DEC-58.3): the preview of a mixed batch. Each item in request order with
# `changed`: True for a Done task, False for a Done task that is already archived (no-op item).
# Nothing changes: no row, no revision, no outbox row
async def test_at141_preview_mixed_batch_changes_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    one, two, done_archived = await _done(world, 3)
    await set_archived(world, done_archived)
    ids = [two, done_archived, one]
    before, quiet = await _rows(world, ids), await _quiet(world)
    result = await preview(owner, archive_body(ids))
    assert result.status == 200, result.body
    body = result.json()
    assert (body["action"], body["count"], body["changed_count"]) == ("archive", 3, 2)
    assert [item["task_id"] for item in body["items"]] == ids
    assert [item["changed"] for item in body["items"]] == [True, False, True]
    assert [item["change_revision"] for item in body["items"]] == [1, 1, 1]
    assert {item["team"]["id"] for item in body["items"]} == {str(PLATFORM)}
    assert await _rows(world, ids) == before
    assert await _quiet(world) == quiet


# ---- AC2: the write (BK-02, AC-25 rule 20, ACT-01) ----


# AC2 (AT-141.53, AT-141.64, AT-78.10, BK-02, AC-25 rule 20, ACT-01): a Contributor archives
# three Done tasks in one transaction. Each gets the
# flag and the revisions of the single archive and one `task.archived` entry. One increment for
# the batch. The outbox holds the live events of the single archive for each task, then one
# `access.changed` with a scope record for each task, in ID order
async def test_at141_53_64_at78_10_three_done_tasks(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "contributor")
    ids = await _done(world, 3)
    start, pos = await _quiet(world)
    result = await bulk(owner, archive_body(ids))
    assert result.status == 200, result.body
    body = result.json()
    assert (body["action"], body["count"], body["changed_count"]) == ("archive", 3, 3)
    assert [item["change_revision"] for item in body["items"]] == [2, 2, 2]
    assert await revision(world.engine) == start + 1
    for row in await _rows(world, ids):
        assert (row["archived"], row["workflow_state"]) == (True, "done")
        assert (row["scope_revision"], row["change_revision"]) == (2, 2)
        assert (row["detail_revision"], row["updated_by"]) == (1, str(world.users["contributor"]))
    for task_id in ids:
        entries = await events(world.engine, task_id)
        assert [(e["action"], e["actor_id"]) for e in entries] == [
            ("task.archived", str(world.users["contributor"]))
        ]
    rows = await outbox_after(world.engine, pos)
    per_task = ["task.left_board", "task.changed"]
    assert [row["event_type"] for row in rows] == per_task * 3 + ["access.changed"]
    assert rows[-1]["payload"] == {
        "kind": "task.archived",
        "tasks": [
            {
                "task_id": task_id,
                "project_id": str(INTRANET),
                "from_team_id": str(PLATFORM),
                "to_team_id": str(PLATFORM),
            }
            for task_id in sorted(ids, key=uuid.UUID)
        ],
    }
    assert rows[1]["payload"]["change"] == "archive"


# AC2 (AT-141.65, AT-141.66, DEC-58.3, AC-25 rule 20): two Done tasks and one Done task that is
# already archived. The archived one is a no-op item: no activity entry, no revision change, no
# live event. The two others are archived. The batch still bumps once
async def test_at141_65_66_mixed_batch_no_op_item(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    one, two, done_archived = await _done(world, 3)
    await set_archived(world, done_archived)
    untouched = await task_row(world.engine, done_archived)
    start, pos = await _quiet(world)
    result = await bulk(owner, archive_body([one, done_archived, two]))
    assert result.status == 200, result.body
    assert [item["changed"] for item in result.json()["items"]] == [True, False, True]
    assert result.json()["changed_count"] == 2
    assert await task_row(world.engine, done_archived) == untouched
    assert await _actions(world, done_archived) == []
    for task_id in (one, two):
        assert await _actions(world, task_id) == ["task.archived"]
        assert (await task_row(world.engine, task_id))["archived"] is True
    assert await revision(world.engine) == start + 1
    rows = await outbox_after(world.engine, pos)
    assert {row["payload"].get("task_id") for row in rows[:-1]} == {one, two}
    records = [record["task_id"] for record in rows[-1]["payload"]["tasks"]]
    assert records == sorted([one, two], key=uuid.UUID)


# AC2 (AT-78.11, spec 147 section e, DEC-58.3): a batch of three Done tasks that are already
# archived changes nothing. No activity entry, no increment of the disclosure revision and no
# outbox row
async def test_bulk_archive_already_archived_no_event(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "contributor")
    ids = await _done(world, 3)
    for task_id in ids:
        await set_archived(world, task_id)
    before, quiet = await _rows(world, ids), await _quiet(world)
    result = await bulk(owner, archive_body(ids))
    assert result.status == 200, result.body
    assert (result.json()["count"], result.json()["changed_count"]) == (3, 0)
    assert await _rows(world, ids) == before
    assert await _quiet(world) == quiet
    for task_id in ids:
        assert await _actions(world, task_id) == []


# AC2 (BK-02, "one failed item prevents the whole batch"): the batch fails at the activity entry
# of the second task, after the first UPDATE. Nothing commits: no row, no revision, no activity
# row and no outbox row
async def test_bk02_bulk_archive_partial_failure_changes_nothing(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    ids = await _done(world, 2)
    revisions = await revisions_of(owner, archive_body(ids))
    rows, quiet = await _rows(world, ids), await _quiet(world)
    entries = await value(world.engine, "SELECT count(*) FROM activity")
    original, calls = record_task_activity, []

    async def fail_on_second(*args: Any, **kwargs: Any) -> Any:
        calls.append(kwargs["task_id"])
        if len(calls) == 2:
            raise RuntimeError("after the first task")
        return await original(*args, **kwargs)

    monkeypatch.setattr(bulk_module, "record_task_activity", fail_on_second)
    with pytest.raises(RuntimeError, match="after the first task"):
        await bulk(owner, archive_body(ids), revisions)
    assert await _rows(world, ids) == rows
    assert await _quiet(world) == quiet
    assert await value(world.engine, "SELECT count(*) FROM activity") == entries


# ---- AC3: BK-01 Done only and the limits ----


# AC3 (AT-141.54, AT-141.55, BK-01, BK-02): two Done tasks and one task that is not Done. The
# task that is not Done stops the whole batch with `invalid` and its position. No task is
# archived. The preview gives the same answer
@pytest.mark.parametrize("state", ["todo", "in_progress", "blocked"])
async def test_at141_54_55_not_done_stops_batch(app: FastAPI, world: World, state: str) -> None:
    owner = await world.browser(app, "contributor")
    one, two = await _done(world, 2)
    (other,) = await _done(world, 1, state=state)
    ids = [one, other, two]
    before, quiet = await _rows(world, ids), await _quiet(world)
    expected = rejected((1, "invalid"))
    for result in (
        await preview(owner, archive_body(ids)),
        await bulk(owner, archive_body(ids), [1, 1, 1]),
    ):
        assert (result.status, result.json()) == (422, expected)
    assert await _rows(world, ids) == before
    assert await _quiet(world) == quiet


# AC3 (BK-01) adversarial: an archived task that is not Done is `invalid`, not a no-op item.
# BK-01 names Done tasks only
async def test_bk01_archived_task_not_done_is_invalid(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    (blocked,) = await _done(world, 1, state="blocked")
    await set_archived(world, blocked)
    result = await preview(owner, archive_body([blocked]))
    assert (result.status, result.json()) == (422, rejected((0, "invalid")))


# AC3 (AT-141.58, BK-01): exactly 100 Done tasks are archived in one batch, with one increment
async def test_at141_58_hundred_done_tasks(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "contributor")
    ids = await _done(world, 100)
    start = await revision(world.engine)
    result = await bulk(owner, archive_body(ids))
    assert (result.status, result.json()["changed_count"]) == (200, 100)
    assert await revision(world.engine) == start + 1
    archived = await value(
        world.engine,
        "SELECT count(*) FROM task WHERE archived AND id = ANY(CAST(:ids AS uuid[]))",
        ids=ids,
    )
    assert archived == 100


# AC3 (AT-141.56, AT-141.57, BK-01): 101 IDs of Done tasks are refused with 422, on the preview
# and on the write. No task is archived
async def test_at141_56_57_hundred_and_one_refused(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    ids = await _done(world, 101)
    quiet = await _quiet(world)
    for result in (
        await post(contributor, PREVIEW, archive_body(ids)),
        await post(contributor, BULK, {**archive_body(ids), "change_revisions": [1] * 101}),
    ):
        assert result.status == 422, result.body
    archived = await value(
        world.engine,
        "SELECT count(*) FROM task WHERE archived AND id = ANY(CAST(:ids AS uuid[]))",
        ids=ids,
    )
    assert archived == 0
    assert await _quiet(world) == quiet


def _ids(count: int) -> list[str]:
    return [str(uuid.uuid7()) for _ in range(count)]


# AC3 (BK-01) adversarial: 101 IDs, a duplicate, no ID, a filter, a value of another action, a
# bulk restore (there is none), short revisions and no revisions give 422. Nothing changes
@pytest.mark.parametrize(
    ("path", "body"),
    [
        (PREVIEW, archive_body(_ids(101))),
        (PREVIEW, archive_body(_ids(1) * 2)),
        (PREVIEW, archive_body([])),
        (PREVIEW, {**archive_body(_ids(1)), "filter": {"status": "done"}}),
        (PREVIEW, {**archive_body(_ids(1)), "team_id": str(DATA)}),
        (PREVIEW, {**archive_body(_ids(1)), "action": "restore"}),
        (BULK, {**archive_body(_ids(2)), "change_revisions": [1]}),
        (BULK, archive_body(_ids(1))),
        (BULK, {**archive_body(_ids(101)), "change_revisions": [1] * 101}),
    ],
    ids=[
        "101-ids",
        "duplicate",
        "empty",
        "filter",
        "team-value",
        "restore",
        "revisions-short",
        "no-revisions",
        "101-writes",
    ],
)
async def test_bk01_archive_body_refused(
    app: FastAPI, world: World, path: str, body: dict[str, Any]
) -> None:
    owner = await world.browser(app, "owner")
    quiet = await _quiet(world)
    result = await post(owner, path, body)
    assert result.status == 422, result.body
    assert "detail" in result.json()
    assert await _quiet(world) == quiet


# ---- AC4: visibility and permission (AC-28 rule 7, AC-02, AC-14, AC-17) ----


# AC4 (AT-141.67, AT-141.68, AC-02): a Portfolio viewer gets 403 for three Done task IDs before
# any task check, also for missing IDs. No task is archived and nothing else changes
async def test_at141_67_68_viewer_forbidden(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    done = await _done(world, 3)
    before, quiet = await _rows(world, done), await _quiet(world)
    for ids in (done, _ids(3)):
        for result in (
            await preview(viewer, archive_body(ids)),
            await bulk(viewer, archive_body(ids), [1, 1, 1]),
        ):
            assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await _rows(world, done) == before
    assert await _quiet(world) == quiet


# AC4 (AT-141.62, AT-141.63, DEC-58.1, DEC-59.3): two readable Done tasks and one Done task of a
# restricted project that the Contributor cannot read. The write and the preview give the same
# answer as for a task ID that does not exist. No task is archived
async def test_at141_62_63_restricted_task_as_missing(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    readable = await _done(world, 2)
    (hidden,) = await _done(world, 1, project=PRIVATE)
    (missing,) = _ids(1)
    answers = []
    for third in (hidden, missing):
        ids = [*readable, third]
        answers.append(await bulk(contributor, archive_body(ids), [1, 1, 1]))
        answers.append(await preview(contributor, archive_body(ids)))
    hidden_write, hidden_preview, missing_write, missing_preview = answers
    assert (hidden_write.status, hidden_write.json()) == (
        missing_write.status,
        missing_write.json(),
    )
    assert (hidden_preview.status, hidden_preview.json()) == (
        missing_preview.status,
        missing_preview.json(),
    )
    assert hidden_write.json() == rejected((2, "not_found"))
    assert [row["archived"] for row in await _rows(world, [*readable, hidden])] == [False] * 3


# AC4 (AC-28 rule 7, AC-27 rule 4 principle): a Done task that the actor cannot read gets
# `not_found`, the same answer as a missing ID. A restricted project task and an operational task
# of a team that the actor is not a member of (AC-17). The body names no task
@pytest.mark.parametrize("case", ["restricted", "operational", "missing"])
async def test_ac28_hidden_task_not_found(app: FastAPI, world: World, case: str) -> None:
    contributor = await world.browser(app, "contributor")
    (fine,) = await _done(world, 1)
    if case == "restricted":
        (hidden,) = await _done(world, 1, project=PRIVATE)
    elif case == "operational":
        (hidden,) = await _done(world, 1, project=None, team=DATA)
    else:
        (hidden,) = _ids(1)
    ids = [fine, hidden]
    quiet = await _quiet(world)
    for result in (
        await preview(contributor, archive_body(ids)),
        await bulk(contributor, archive_body(ids), [1, 1]),
    ):
        assert (result.status, result.json()) == (422, rejected((1, "not_found")))
        assert hidden not in result.body.decode()
    assert (await task_row(world.engine, fine))["archived"] is False
    assert await _quiet(world) == quiet


# AC4 (AT-141.71, AC-14, AC-17): the rule of the single archive. A Contributor of no team
# archives Done tasks of an organisation project. A member of the responsible team archives three
# Done operational tasks (AT-141.71). The administrator archives operational tasks of any team
@pytest.mark.parametrize(
    ("who", "project", "team"),
    [("stranger", INTRANET, PLATFORM), ("contributor", None, PLATFORM), ("admin", None, DATA)],
    ids=["organisation-project", "member-operational", "admin-operational"],
)
async def test_at141_71_who_can_bulk_archive(
    app: FastAPI, world: World, who: str, project: uuid.UUID | None, team: uuid.UUID
) -> None:
    browser = await world.browser(app, who)
    ids = await _done(world, 3, project=project, team=team)
    result = await bulk(browser, archive_body(ids))
    assert (result.status, result.json()["changed_count"]) == (200, 3)
    for task_id in ids:
        last = (await events(world.engine, task_id))[-1]
        assert (last["action"], last["actor_id"]) == ("task.archived", str(world.users[who]))


# AC4 (AT-120.216, LIF-03): a Contributor archives a Done task of a Completed project with the
# bulk archive. Archive is allowed in every lifecycle state, as for the single archive
async def test_at120_216_done_task_of_completed_project(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    closed = await _closed(world, PRIVATE)  # the owner reads Private budget
    await run(world.engine, "UPDATE task SET workflow_state = 'done' WHERE id = :id", id=closed)
    result = await bulk(owner, archive_body([closed]))
    assert (result.status, result.json()["changed_count"]) == (200, 1)
    assert (await task_row(world.engine, closed))["archived"] is True


# AC4 (LIF-03, spec 147 section e) adversarial: a Done task of an archived Completed project
# (own flag clear) changes too
async def test_lif03_done_task_of_archived_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    (done,) = await _done(world, 1, project=OLD_PILOT)
    result = await bulk(admin, archive_body([done]))
    assert (result.status, result.json()["changed_count"]) == (200, 1)
    assert (await task_row(world.engine, done))["archived"] is True


# ---- AC5: revision checks (AT-78 bulk archive, DEC-52.7, CON-01) ----


# AC5 (AT-141.61, AT-78, DEC-52.7, CON-01): three Done tasks, one changed after the preview (a
# title edit). The batch stops with `409 bulk_stale` and its position. No task is archived
async def test_at141_61_stale_after_preview(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    ids = await _done(world, 3)
    revisions = await revisions_of(owner, archive_body(ids))
    edited = await patch_task(owner, ids[1], {"title": "Edited"}, if_match=1)
    assert edited.status == 200, edited.body
    start = await revision(world.engine)
    result = await bulk(owner, archive_body(ids), revisions)
    assert (result.status, result.json()) == (409, stale(1))
    assert [row["archived"] for row in await _rows(world, ids)] == [False, False, False]
    assert await revision(world.engine) == start
    assert await _actions(world, ids[0]) == []


# AC5 (AT-78, CON-01): the bulk archive raises the scope revision. A single restore with the
# `If-Match` from before the batch gets `409 revision_conflict`. The current one restores
async def test_at78_restore_after_bulk_archive_needs_new_revision(
    app: FastAPI, world: World
) -> None:
    owner = await world.browser(app, "owner")
    (done,) = await _done(world, 1)
    assert (await bulk(owner, archive_body([done]))).status == 200
    old = await restore(owner, done, if_match=1)
    assert (old.status, old.json()["type"]) == (409, "revision_conflict")
    assert (await restore(owner, done, if_match=2)).status == 200


# AC5 (AT-78, AC-28, DEC-29.4) adversarial: the bulk archive holds its locks while a move of a
# selected task waits. The move then finds the scope revision changed (409) and changes nothing
async def test_at78_bulk_archive_first_move_conflicts(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    (done,) = await _done(world, 1)
    card = {"id": done, "workflow_revision": 1, "scope_revision": 1}
    revisions = await revisions_of(owner, archive_body([done]))
    hold = _hold_after(monkeypatch, bulk_module, "_apply_archive")
    results = await _ordered(
        world, hold, bulk(owner, archive_body([done]), revisions), move(owner, card, "in_progress")
    )
    assert [result.status for result in results] == [200, 409]
    row = await task_row(world.engine, done)
    assert (row["archived"], row["workflow_state"]) == (True, "done")


# AC5 (BK-01, AC-28 rule 7) adversarial: a move out of Done commits while the bulk archive waits
# for the disclosure lock. The batch re-reads the locked row: the task is not Done, so the batch
# is `invalid` and nothing is archived
async def test_bk01_move_first_bulk_archive_invalid(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    import pm.modules.tasks.service as task_service

    owner = await world.browser(app, "owner")
    (done,) = await _done(world, 1)
    card = {"id": done, "workflow_revision": 1, "scope_revision": 1}
    revisions = await revisions_of(owner, archive_body([done]))
    hold = _hold_after(monkeypatch, task_service, "_apply_move")
    results = await _ordered(
        world, hold, move(owner, card, "in_progress"), bulk(owner, archive_body([done]), revisions)
    )
    assert [result.status for result in results] == [200, 422]
    assert results[1].json() == rejected((0, "invalid"))
    assert (await task_row(world.engine, done))["archived"] is False


# ---- AC6: the access-change mode and its timeouts (DEC-62.15, spec 147 Decision 15) ----


# AC6 (AC-25 rule 20, spec 147 Decision 15): a bulk archive runs in the access-change mode with
# `Timeouts(lock="2s", statement="10s")`, not the 30 seconds of `BULK_TIMEOUTS`
async def test_bulk_archive_access_change_timeouts(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = await world.browser(app, "owner")
    (done,) = await _done(world, 1)
    seen: list[tuple[bool, Timeouts | None]] = []
    original = run_protected_write

    async def record(*args: Any, **kwargs: Any) -> Any:
        seen.append((kwargs["access_change"], kwargs["timeouts"]))
        return await original(*args, **kwargs)

    monkeypatch.setattr(bulk_module, "run_protected_write", record)
    assert (await bulk(owner, archive_body([done]))).status == 200
    assert seen == [(True, ARCHIVE_TIMEOUTS)]
    assert ARCHIVE_TIMEOUTS == Timeouts(lock="2s", statement="10s")
