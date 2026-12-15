"""The task change counter and the last actor -- packet 030 AC2 and AC3.

DEC-45.9 (C): every change of the task raises `change_revision` under the task row lock, and
`TaskDetail` adds it and `updated_by`. Spec 025, section e (P): the write table. A reorder, a
create and a write that changes nothing do not raise it. D-05 and CON-01 (C): `If-Match` stays on
`detail_revision`, so an assignee change does not make a save stale.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, run
from asgi_client import Result
from detail_support import (
    DATA,
    DETAIL_KEYS,
    PLATFORM,
    PRIVATE,
    USER_REF_KEYS,
    assign,
    new_task,
    patch_task,
    read_task,
    unassign,
)
from identity_support import Browser
from link_support import link
from task_support import create_project, create_task, move, reorder, task_row


async def _detail(browser: Browser, task_id: str) -> dict[str, Any]:
    result = await read_task(browser, task_id)
    assert result.status == 200, result.body
    found: dict[str, Any] = result.json()
    return found


def _actor(world: World, name: str) -> dict[str, str]:
    """The `updated_by` reference of a fixture user. `make_user()` capitalises the name."""
    return {"id": str(world.users[name]), "name": name.capitalize()}


def _counter(result: Result) -> tuple[int, dict[str, str]]:
    body = result.json()
    return body["change_revision"], body["updated_by"]


# AC3: a new task starts at 1, and its creator is the last actor
async def test_create_starts_at_one(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    body = await _detail(owner, created["id"])
    assert set(body) == DETAIL_KEYS
    assert set(body["updated_by"]) == USER_REF_KEYS
    assert (body["change_revision"], body["updated_by"]) == (1, _actor(world, "owner"))


# AC2, AC3: each write of the write table raises the counter by exactly 1 and names its actor.
# The answer of each detail write carries the new values too.
async def test_each_write_raises_by_one(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    admin = await world.browser(app, "admin")
    created = await new_task(owner)
    task_id = created["id"]
    # Edit of the title: detail_revision and change_revision rise
    edited = await patch_task(contributor, task_id, {"title": "Renamed"}, if_match=1)
    assert edited.status == 200, edited.body
    assert _counter(edited) == (2, _actor(world, "contributor"))
    # Assignee added: change_revision only
    added = await assign(owner, task_id, world.users["contributor"])
    assert added.status in (200, 201), added.body
    assert _counter(added) == (3, _actor(world, "owner"))
    assert added.json()["detail_revision"] == 2
    # Assignee removed
    removed = await unassign(contributor, task_id, world.users["contributor"])
    assert removed.status == 200, removed.body
    assert _counter(removed) == (4, _actor(world, "contributor"))
    # Move: the answer is a card, so read the detail
    card = (await _detail(admin, task_id)) | {"id": task_id}
    assert (await move(admin, card, "in_progress")).status == 200
    body = await _detail(owner, task_id)
    assert (body["change_revision"], body["updated_by"]) == (5, _actor(world, "admin"))
    assert (body["detail_revision"], body["workflow_revision"]) == (2, 2)
    # Team change (an access change, packet 036)
    team = await patch_task(owner, task_id, {"team_id": str(DATA)}, if_match=2)
    assert team.status == 200, team.body
    assert _counter(team) == (6, _actor(world, "owner"))
    # Project-link change (packet 043): the owner of both projects moves the task
    linked = await link(owner, task_id, PRIVATE, if_match=3)
    assert linked.status == 200, linked.body
    assert _counter(linked) == (7, _actor(world, "owner"))
    row = await task_row(world.engine, task_id)
    assert (row["change_revision"], row["updated_by"]) == (7, str(world.users["owner"]))


# AC2: a write that changes nothing leaves the counter and the last actor
async def test_no_change_keeps_the_counter(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner, title="Same")
    task_id = created["id"]
    assert (await assign(owner, task_id, world.users["owner"])).status in (200, 201)
    # The same title, an existing assignee, an absent assignee and a move to the current state
    same = await patch_task(contributor, task_id, {"title": "Same"}, if_match=1)
    assert same.status == 200, same.body
    assert (await assign(contributor, task_id, world.users["owner"])).status in (200, 201)
    assert (await unassign(contributor, task_id, world.users["contributor"])).status == 200
    card = (await _detail(contributor, task_id)) | {"id": task_id}
    assert (await move(contributor, card, "todo")).status == 200
    body = await _detail(owner, task_id)
    assert (body["change_revision"], body["updated_by"]) == (2, _actor(world, "owner"))


# AC2: a reorder with a respace of equal keys, and a drop that respaces its neighbours, raise the
# counter of no neighbour. The dropped task is moved, so only its counter rises.
async def test_reorder_and_respace_keep_the_counter(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Counter order"))["id"]
    cards = {}
    for name in ("A", "B", "C", "D"):
        result = await create_task(owner, PLATFORM, project, name)
        assert result.status == 201, result.body
        cards[name] = result.json()
    ids = [uuid.UUID(cards[name]["id"]) for name in ("A", "B", "C")]
    await run(
        world.engine, "UPDATE task SET project_board_rank = 'a1' WHERE id = ANY(:ids)", ids=ids
    )
    result = await reorder(owner, cards["D"]["id"], before_id=cards["A"]["id"],
                           after_id=cards["B"]["id"])  # fmt: skip
    assert result.status == 200, result.body
    for name in ("A", "B", "C", "D"):
        assert (await task_row(world.engine, cards[name]["id"]))["change_revision"] == 1
    # A drop of D between the equal-key neighbours B and C of another column
    for name in ("B", "C"):
        card = (await _detail(owner, cards[name]["id"])) | {"id": cards[name]["id"]}
        assert (await move(owner, card, "in_progress")).status == 200
    await run(
        world.engine,
        "UPDATE task SET project_board_rank = 'a5' WHERE id = ANY(:ids)",
        ids=[uuid.UUID(cards["B"]["id"]), uuid.UUID(cards["C"]["id"])],
    )
    card = (await _detail(owner, cards["D"]["id"])) | {"id": cards["D"]["id"]}
    drop = {"board": "project", "before_id": cards["B"]["id"], "after_id": cards["C"]["id"]}
    dropped = await move(owner, card, "in_progress", drop=drop)
    assert dropped.status == 200, dropped.body
    revisions = {
        name: (await task_row(world.engine, cards[name]["id"]))["change_revision"]
        for name in ("A", "B", "C", "D")
    }
    assert revisions == {"A": 1, "B": 2, "C": 2, "D": 2}


# AC2 (D-05, CON-01, spec 025 test guidance): after an assignee change of another user, a save
# with the base detail revision succeeds
async def test_save_after_assignee_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner)
    base = await _detail(contributor, created["id"])
    assert (await assign(owner, created["id"], world.users["owner"])).status in (200, 201)
    saved = await patch_task(
        contributor, created["id"], {"title": "Saved"}, if_match=base["detail_revision"]
    )
    assert saved.status == 200, saved.body
    assert _counter(saved) == (3, _actor(world, "contributor"))


# Round 3 (AC3, D-05, CON-01): the ETag and If-Match stay on detail_revision. After an edit and
# an assignee add, the detail revision is 2 and the counter is 3, so the two differ. The assignee
# answer and a GET send ETag "2". If-Match 3 gets the conflict, and If-Match 2 saves
async def test_etag_and_if_match_stay_on_the_detail_revision(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    task_id = (await new_task(owner))["id"]
    assert (await patch_task(contributor, task_id, {"title": "Renamed"}, if_match=1)).status == 200
    added = await assign(owner, task_id, world.users["contributor"])
    assert added.status in (200, 201), added.body
    assert (added.json()["detail_revision"], added.json()["change_revision"]) == (2, 3)
    assert added.header("etag") == '"2"'
    read = await read_task(contributor, task_id)
    assert read.header("etag") == '"2"'
    assert read.json()["change_revision"] == 3
    stale = await patch_task(contributor, task_id, {"title": "By counter"}, if_match=3)
    assert stale.status == 409, stale.body
    saved = await patch_task(contributor, task_id, {"title": "By detail"}, if_match=2)
    assert saved.status == 200, saved.body
    assert saved.header("etag") == '"3"'
    assert saved.json()["change_revision"] == 4


# AC3 (CON-01): the `current` record of a 409 carries the counter and the actor of the edit that
# won
async def test_conflict_current_names_the_winner(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner)
    assert (await patch_task(owner, created["id"], {"title": "First"}, if_match=1)).status == 200
    stale = await patch_task(contributor, created["id"], {"title": "Second"}, if_match=1)
    assert stale.status == 409
    current = stale.json()["current"]
    assert set(current) == DETAIL_KEYS
    assert (current["change_revision"], current["updated_by"]) == (2, _actor(world, "owner"))


# AC2 adversarial: rejected writes raise nothing. A stale move (409), a denied edit (a viewer, 404)
# and an invalid title (422) leave the counter and the last actor.
async def test_rejected_writes_keep_the_counter(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    task_id = created["id"]
    stale = {"id": task_id, "workflow_revision": 9, "scope_revision": 1}
    assert (await move(owner, stale, "done")).status == 409
    viewer = await world.browser(app, "viewer")
    assert (await patch_task(viewer, task_id, {"title": "No"}, if_match=1)).status == 404
    assert (await patch_task(owner, task_id, {"title": " "}, if_match=1)).status == 422
    row = await task_row(world.engine, task_id)
    assert (row["change_revision"], row["updated_by"]) == (1, str(world.users["owner"]))


# AC2 adversarial: two concurrent assignee adds of different people raise the counter twice. The
# task row lock serialises them, so no increment is lost.
async def test_concurrent_writes_lose_no_increment(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    created = await new_task(owner)
    results = await asyncio.gather(
        assign(owner, created["id"], world.users["owner"]),
        assign(contributor, created["id"], world.users["contributor"]),
    )
    assert all(result.status in (200, 201) for result in results)
    assert (await task_row(world.engine, created["id"]))["change_revision"] == 3


# AC3 adversarial: a name change of the last actor shows in the next read. The detail reads the
# current profile name, not a copy.
async def test_updated_by_reads_the_current_name(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    sql = 'UPDATE "user" SET name = :n WHERE id = :id'
    await run(world.engine, sql, n="", id=world.users["owner"])
    body = await _detail(owner, created["id"])
    assert body["updated_by"] == {"id": str(world.users["owner"]), "name": ""}


# AC3 (DEC-19): OpenAPI lists both new fields as required properties of TaskDetail
async def test_openapi_documents_the_fields(app: FastAPI) -> None:
    schema = app.openapi()["components"]["schemas"]["TaskDetail"]
    assert {"change_revision", "updated_by"} <= set(schema["required"])
    assert schema["properties"]["change_revision"]["type"] == "integer"
    assert schema["properties"]["updated_by"]["$ref"].endswith("/UserRef")
    assert schema["properties"]["updated_by"]["description"]
