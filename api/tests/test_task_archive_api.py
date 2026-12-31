"""The task archive and restore routes -- packet 157 AC2 to AC5 (I4-12a, spec 147 section e).

AC-14 (C): a Contributor or administrator who can read the task archives and restores it. AC-17
(C): an operational task through membership of its team. AT-27 (tasks): the authority. AT-38: a
Portfolio viewer is denied, also on direct requests. A viewer reads no task (AC-02), so a viewer
and a user who cannot read the task get the 404 of a missing task (AT-27.10, AT-38.36). LIF-03
(C): archive and restore in every lifecycle state, also on an archived project. CON-01, AT-78
(task archive): `If-Match` holds the scope revision, and a stale one changes nothing. ACT-01:
`task.archived` and `task.restored`. D-06: `archive_labels` on the task detail and list rows.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from archive_support import ALREADY_ARCHIVED, NOT_ARCHIVED, archive, restore, set_archived
from detail_support import (
    ENTRY_KEYS,
    IF_MATCH_REQUIRED,
    INTRANET,
    OLD_PILOT,
    PLATFORM,
    RESEARCH,
    activity,
    assign,
    events,
    new_task,
    patch_task,
    read_task,
)
from link_support import revision
from task_support import NOT_FOUND, insert_task, task_row

MISSING = "019ae4c0-0000-7000-8000-00000000ffff"


async def _state(world: World, task_id: str) -> tuple[dict[str, Any], int, int]:
    """The task row, the count of its activity entries and the disclosure revision."""
    return (
        await task_row(world.engine, task_id),
        len(await events(world.engine, task_id)),
        await revision(world),
    )


# AC2 (AC-14, AT-27.7 to AT-27.9, AT-78.6, AT-78.7): the administrator, the owner, a Contributor
# of the team and a Contributor of no team who is not assigned (organisation project) archive and
# then restore. Each write raises the scope revision and the change revision, writes one activity
# entry and bumps the disclosure revision once
@pytest.mark.parametrize("who", ["admin", "owner", "contributor", "stranger"])
async def test_at27_7_9_at78_6_7_who_can_archive_and_restore(
    app: FastAPI, world: World, who: str
) -> None:
    created = await new_task(await world.browser(app, "owner"), project=INTRANET)
    browser = await world.browser(app, who)
    start = await revision(world)
    archived = await archive(browser, created["id"], if_match=1)
    assert archived.status == 200, archived.body
    body = archived.json()
    assert (body["archived"], body["archive_labels"], body["scope_revision"]) == (
        True,
        ["archived"],
        2,
    )
    assert archived.header("etag") == f'"{body["detail_revision"]}"'
    assert body["updated_by"]["id"] == str(world.users[who])
    assert await revision(world) == start + 1
    restored = await restore(browser, created["id"], if_match=2)
    assert restored.status == 200, restored.body
    after = restored.json()
    assert (after["archived"], after["archive_labels"], after["scope_revision"]) == (False, [], 3)
    assert after["change_revision"] == body["change_revision"] + 1
    assert await revision(world) == start + 2
    actions = [(e["action"], e["actor_id"]) for e in await events(world.engine, created["id"])]
    actor = str(world.users[who])
    assert actions[-2:] == [("task.archived", actor), ("task.restored", actor)]


# AC2 (AC-17): an operational task: a member of its team and an administrator archive it. A
# Contributor outside the team gets the 404 of a missing task, and nothing changes
async def test_operational_task_ac17(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, team=PLATFORM, project=None)
    stranger = await world.browser(app, "stranger")
    before = await _state(world, created["id"])
    denied = await archive(stranger, created["id"])
    missing = await archive(stranger, MISSING)
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    assert await _state(world, created["id"]) == before
    member = await world.browser(app, "contributor")
    assert (await archive(member, created["id"], if_match=1)).status == 200
    assert (await restore(admin, created["id"], if_match=2)).status == 200


# AC2 (AT-27.10, AT-27.21, AT-38.36 to AT-38.38, AC-02): a Portfolio viewer gets the answer for
# a missing task: on a task of a project that the viewer reads, on a task that the viewer cannot
# read and on a missing task. The answers are equal, so none names the task. Nothing changes
@pytest.mark.parametrize("name", ["viewer", "outsider"])
@pytest.mark.parametrize("verb", ["archive", "restore"])
async def test_at27_10_at38_36_viewer_gets_missing_task(
    app: FastAPI, world: World, name: str, verb: str
) -> None:
    owner = await world.browser(app, "owner")
    readable = await new_task(owner, project=INTRANET, title="Readable")
    hidden = await new_task(owner, project=RESEARCH, title="Hidden")
    if verb == "restore":
        await set_archived(world, readable["id"])
        await set_archived(world, hidden["id"])
    send = archive if verb == "archive" else restore
    viewer = await world.browser(app, name)
    before = [await _state(world, task["id"]) for task in (readable, hidden)]
    answers = [
        await send(viewer, task_id, 1) for task_id in (readable["id"], hidden["id"], MISSING)
    ]
    assert [(a.status, a.json()) for a in answers] == [(404, NOT_FOUND)] * 3
    assert [await _state(world, task["id"]) for task in (readable, hidden)] == before


# AC2 adversarial (spec 147 test guidance I4-12a, AT-27.13, AT-27.22): a direct archive and
# restore of a task of a restricted project from an ungranted Contributor get 404, the same body
# as a missing task. No activity, no bump and no outbox row names the task
async def test_at27_13_22_ungranted_contributor_not_found(app: FastAPI, world: World) -> None:
    created = await new_task(await world.browser(app, "owner"), project=RESEARCH)
    stranger = await world.browser(app, "stranger")
    before = await _state(world, created["id"])
    pos = int(await value(world.engine, "SELECT coalesce(max(pos), 0) FROM outbox"))
    for send in (archive, restore):
        denied = await send(stranger, created["id"], 1)
        missing = await send(stranger, MISSING, 1)
        assert (denied.status, denied.json()) == (missing.status, missing.json())
        assert denied.status == 404
    assert await _state(world, created["id"]) == before
    named = await value(
        world.engine, "SELECT count(*) FROM outbox WHERE pos > :p AND payload::text LIKE :t",
        p=pos, t=f"%{created['id']}%",
    )  # fmt: skip
    assert named == 0


# AC3 (LIF-03, AC-19): archive and restore in every lifecycle state, also on an archived project
@pytest.mark.parametrize(
    "state", ["planned", "active", "on_hold", "completed", "cancelled", "archived-project"]
)
async def test_every_lifecycle_state(app: FastAPI, world: World, state: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    if state == "archived-project":
        await run(world.engine, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    else:
        await run(world.engine, "UPDATE project SET lifecycle_status = :s WHERE id = :id",
                  s=state, id=INTRANET)  # fmt: skip
    archived = await archive(owner, created["id"], if_match=1)
    assert archived.status == 200, archived.body
    restored = await restore(owner, created["id"], if_match=2)
    assert restored.status == 200, restored.body


# AC4 (CON-01, AT-78 task archive): no `If-Match` gives 428. A stale scope revision gives 409 with
# the current detail. A detail revision in place of the scope revision is stale too. Nothing
# changes and the revision stays
@pytest.mark.parametrize("verb", ["archive", "restore"])
async def test_at78_if_match(app: FastAPI, world: World, verb: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    send, current = (archive, 1) if verb == "archive" else (restore, 2)
    if verb == "restore":
        assert (await archive(owner, created["id"], if_match=1)).status == 200
    # A title edit raises the detail revision to 2, not the scope revision
    if verb == "archive":
        assert (await patch_task(owner, created["id"], {"title": "T2"}, if_match=1)).status == 200
    before = await _state(world, created["id"])
    missing = await send(owner, created["id"], None)
    assert (missing.status, missing.json()) == (428, IF_MATCH_REQUIRED)
    malformed = await send(owner, created["id"], 'W/"1"')
    assert malformed.status == 428
    stale = await send(owner, created["id"], current + 5)
    assert stale.status == 409, stale.body
    assert stale.json()["type"] == "revision_conflict"
    assert stale.json()["current"]["scope_revision"] == current
    if verb == "archive":
        wrong = await send(owner, created["id"], 2)  # the detail revision
        assert wrong.status == 409
    assert await _state(world, created["id"]) == before


# AC4: an archive of an archived task and a restore of an unarchived task change nothing. The
# answer is 422, as `rag_unchanged`, after the authority and revision checks
async def test_unchanged_requests(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    before = await _state(world, created["id"])
    not_archived = await restore(owner, created["id"], if_match=1)
    assert (not_archived.status, not_archived.json()) == (422, NOT_ARCHIVED)
    assert await _state(world, created["id"]) == before
    assert (await archive(owner, created["id"], if_match=1)).status == 200
    before = await _state(world, created["id"])
    twice = await archive(owner, created["id"], if_match=2)
    assert (twice.status, twice.json()) == (422, ALREADY_ARCHIVED)
    assert await _state(world, created["id"]) == before


# AC4 adversarial: a stale revision on an unchanged request is a 409, not a 422, so a client
# with an old copy reloads first
async def test_stale_before_unchanged(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    result = await restore(owner, created["id"], if_match=7)
    assert result.status == 409


# AC4 adversarial: a suspended Contributor's session gets no write, and nothing changes
async def test_suspended_actor(app: FastAPI, world: World) -> None:
    created = await new_task(await world.browser(app, "owner"), project=INTRANET)
    before = await _state(world, created["id"])
    browser = await world.browser(app, "suspended")
    result = await archive(browser, created["id"], if_match=1)
    assert (result.status, result.json()["type"]) == (401, "unauthenticated")
    assert await _state(world, created["id"]) == before


# AC5 (ACT-01): the activity list of the task shows both entries with the base keys only. The
# details are empty
async def test_activity_entries(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    assert (await archive(owner, created["id"], if_match=1)).status == 200
    assert (await restore(owner, created["id"], if_match=2)).status == 200
    page = (await activity(owner, created["id"])).json()
    first, second = page["items"][0], page["items"][1]
    assert (first["action"], second["action"]) == ("task.restored", "task.archived")
    assert set(first) == set(second) == ENTRY_KEYS
    rows = await events(world.engine, created["id"])
    assert [row["details"] for row in rows[-2:]] == [{}, {}]
    assert {row["audience"] for row in rows[-2:]} == {"task_readers"}


# AC6 (D-06, AT-121.56 to AT-121.59): the labels of the task detail: none, the task flag, the
# project flag, and both
@pytest.mark.parametrize(
    ("task_flag", "project_flag", "labels"),
    [
        (False, False, []),
        (True, False, ["archived"]),
        (False, True, ["project_archived"]),
        (True, True, ["archived", "project_archived"]),
    ],
)
async def test_at121_56_59_d06_labels(
    app: FastAPI, world: World, task_flag: bool, project_flag: bool, labels: list[str]
) -> None:
    admin = await world.browser(app, "admin")
    project = OLD_PILOT if project_flag else INTRANET
    task_id = await insert_task(world.engine, PLATFORM, project, created_by=world.users["admin"])
    await set_archived(world, task_id, task_flag)
    found = (await read_task(admin, task_id)).json()
    assert found["archive_labels"] == labels
    assert found["archived"] is task_flag


# AC6 (D-06, AT-121.60, AT-121.68): an operational task has no project label
async def test_at121_60_68_d06_labels_operational(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    task_id = await insert_task(world.engine, PLATFORM, None, created_by=world.users["admin"])
    assert (await read_task(admin, task_id)).json()["archive_labels"] == []
    await set_archived(world, uuid.UUID(str(task_id)))
    assert (await read_task(admin, task_id)).json()["archive_labels"] == ["archived"]


# AC6 (D-06): the My tasks and search rows hold the labels. Both lists leave archived records out
# until I4-13, so an unarchived task holds an empty list
async def test_list_rows_hold_labels(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET, title="Listed archive row")
    assert (await assign(owner, created["id"], world.users["owner"])).status == 201
    mine = (await get(owner, "/api/v1/my-tasks")).json()["items"]
    found = (await get(owner, "/api/v1/search", "q=Listed+archive+row")).json()["items"]
    assert [row["archive_labels"] for row in mine if row["id"] == created["id"]] == [[]]
    assert [row["archive_labels"] for row in found if row["id"] == created["id"]] == [[]]


# AC3 (LIF-02, AT-121.67): an archive and a restore keep the workflow state
async def test_at121_67_state_kept(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    await run(world.engine, "UPDATE task SET workflow_state = 'in_progress' WHERE id = :id",
              id=uuid.UUID(created["id"]))  # fmt: skip
    assert (await archive(owner, created["id"], if_match=1)).json()["status"] == "in_progress"
    assert (await restore(owner, created["id"], if_match=2)).json()["status"] == "in_progress"
