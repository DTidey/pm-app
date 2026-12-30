"""`GET /api/v1/projects/{project_id}/history` -- packet 154 AC5.

I4-04 of spec 147, section g. C (AC-10 note 6, DEC-27(3), DEC-62.12): only the current owner
with the Contributor role and administrators read the project history. The server checks the
audience at each request. Others get 403 on a readable project and 404 on an unreadable one.
The read returns the `project.*` entries of the audience `project_owner_and_administrators`,
newest first, in pages of 50 (DEC-62.11). AT-103 of the Increment 4 catalogue names the cases.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from detail_support import INTRANET, OLD_PILOT, PLATFORM, PRIVATE, RESEARCH
from rag_support import put_rag, rate, read_history, read_project
from task_support import FORBIDDEN, NOT_FOUND, create_task, write_headers

ENTRY_KEYS = {"id", "occurred_at", "action", "actor"}


async def three_changes(app: FastAPI, world: World, project: uuid.UUID = INTRANET) -> int:
    """AT-103: a project with three RAG changes by its owner (Green, Red, Amber)."""
    return await rate(await world.browser(app, "owner"), project, "green", "red", "amber")


async def add_entries(world: World, project: uuid.UUID, count: int) -> None:
    """`count` RAG entries with distinct times, written directly."""
    await run(
        world.engine,
        "INSERT INTO activity (id, occurred_at, actor_id, action, audience, project_id, details)"
        " SELECT gen_random_uuid(), now() - make_interval(secs => n), :u, 'project.rag_changed',"
        " 'project_owner_and_administrators', :p,"
        " jsonb_build_object('rating', 'green', 'reason', 'Entry ' || n)"
        " FROM generate_series(1, :count) AS n",
        u=world.users["owner"],
        p=project,
        count=count,
    )


# AT-103.11, AT-103.12 (AC-10 note 6, PR-05): the owner and an administrator read the three
# entries, newest first, each with the value, the reason, the actor and the time
@pytest.mark.parametrize("name", ["owner", "admin"])
async def test_at103_11_12_managers_read_history(app: FastAPI, world: World, name: str) -> None:
    await three_changes(app, world)
    result = await read_history(await world.browser(app, name), INTRANET)
    assert result.status == 200, result.body
    page = result.json()
    assert (page["total"], page["next_cursor"]) == (3, None)
    assert [(item["rating"], item["reason"]) for item in page["items"]] == [
        ("amber", "Reason for amber"),
        ("red", "Reason for red"),
        ("green", "Reason for green"),
    ]
    owner = {"id": str(world.users["owner"]), "name": "Owner"}
    for item in page["items"]:
        assert set(item) == ENTRY_KEYS | {"rating", "reason"}
        assert (item["action"], item["actor"]) == ("project.rag_changed", owner)
    times = [item["occurred_at"] for item in page["items"]]
    assert times == sorted(times, reverse=True)


# AT-103.1 to AT-103.4 (AC-10 note 6): a non-owner Contributor and Portfolio viewers who read
# the project get 403 with no entry
@pytest.mark.parametrize(
    ("name", "project"),
    [("contributor", INTRANET), ("stranger", INTRANET), ("outsider", INTRANET)],
)
async def test_at103_1_4_readers_denied(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    await three_changes(app, world, project)
    browser = await world.browser(app, name)
    assert (await read_project(browser, project)).status == 200
    result = await read_history(browser, project)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert "Reason for" not in result.body.decode()


# AC-10 note 6: a viewer with a user grant to a restricted project gets 403 too
async def test_granted_viewer_denied(app: FastAPI, world: World) -> None:
    finance = uuid.UUID(
        str(await value(world.engine, "SELECT id FROM project WHERE name = 'Finance review'"))
    )
    await rate(await world.browser(app, "admin"), finance, "red")
    result = await read_history(await world.browser(app, "viewer"), finance)
    assert (result.status, result.json()) == (403, FORBIDDEN)


# AC-04, POL-01: a user who cannot read the project gets the missing-project answer, the same as
# for a project that does not exist
@pytest.mark.parametrize(
    ("name", "project"),
    [("contributor", PRIVATE), ("stranger", RESEARCH), ("viewer", RESEARCH), ("owner", None)],
)
async def test_unreadable_project_not_found(
    app: FastAPI, world: World, name: str, project: uuid.UUID | None
) -> None:
    target = project if project is not None else uuid.uuid7()
    result = await read_history(await world.browser(app, name), target)
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC-10 note 6 (C): the audience is checked against the current owner at each request. After an
# owner change with SQL (no transfer route yet, I4-10), the former owner gets 403, and the new
# owner reads the entries. A downgraded owner gets 403 too (AC-10 note 3)
async def test_current_owner_checked_each_request(app: FastAPI, world: World) -> None:
    await three_changes(app, world)
    owner = await world.browser(app, "owner")
    assert (await read_history(owner, INTRANET)).status == 200
    await run(
        world.engine,
        "UPDATE project SET owner_id = :c WHERE id = :p",
        c=world.users["contributor"],
        p=INTRANET,
    )
    former = await read_history(owner, INTRANET)
    assert (former.status, former.json()) == (403, FORBIDDEN)
    new_owner = await read_history(await world.browser(app, "contributor"), INTRANET)
    assert (new_owner.status, new_owner.json()["total"]) == (200, 3)
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["contributor"],
    )
    downgraded = await read_history(await world.browser(app, "contributor"), INTRANET)
    assert (downgraded.status, downgraded.json()) == (403, FORBIDDEN)


# DEC-62.12: the history holds the packet 150 entries too, with their own keys. Task entries of
# the project are not project history. The history of an archived project is readable
async def test_entries_of_each_action(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    headers = write_headers(owner)
    headers["if-match"] = '"1"'
    body = json.dumps({"name": "Renamed", "lifecycle_status": "on_hold"}).encode()
    edited = await owner.send("PATCH", f"/api/v1/projects/{INTRANET}", headers=headers, body=body)
    assert edited.status == 200, edited.body
    headers["if-match"] = '"2"'
    body = json.dumps({"priority": "high"}).encode()
    assert (
        await owner.send("PATCH", f"/api/v1/projects/{INTRANET}", headers=headers, body=body)
    ).status == 200
    assert (await put_rag(owner, INTRANET, "red", "Late", if_match=3)).status == 200
    assert (await create_task(owner, PLATFORM, INTRANET, "Task entry")).status == 201
    items = (await read_history(owner, INTRANET)).json()["items"]
    assert [item["action"] for item in items] == [
        "project.rag_changed",
        "project.edited",
        "project.lifecycle_changed",
    ]
    assert items[1]["fields"] == ["priority"]
    assert {key: items[2][key] for key in ("fields", "from_status", "to_status")} == {
        "fields": ["name", "lifecycle_status"],
        "from_status": "active",
        "to_status": "on_hold",
    }
    archived = await read_history(await world.browser(app, "contributor"), OLD_PILOT)
    assert (archived.status, archived.json()["total"]) == (200, 0)


# DEC-62.11: pages of 50 by default, at most 200. The cursor gives the next page with no gap and
# no repeat. A limit over 200 gets 422
async def test_pages_of_fifty(app: FastAPI, world: World) -> None:
    await add_entries(world, INTRANET, 51)
    admin = await world.browser(app, "admin")
    first = (await read_history(admin, INTRANET)).json()
    assert (len(first["items"]), first["total"]) == (50, 51)
    assert first["next_cursor"] is not None
    second = (await read_history(admin, INTRANET, f"cursor={first['next_cursor']}")).json()
    assert (len(second["items"]), second["next_cursor"]) == (1, None)
    reasons = [item["reason"] for item in first["items"] + second["items"]]
    assert reasons == [f"Entry {n}" for n in range(1, 52)]
    assert (await read_history(admin, INTRANET, "limit=201")).status == 422
    assert len((await read_history(admin, INTRANET, "limit=200")).json()["items"]) == 51


# Adversarial: a cursor of another project and a forged cursor get 400, and name no entry
async def test_adversarial_cursor_of_other_project(app: FastAPI, world: World) -> None:
    await add_entries(world, INTRANET, 3)
    await add_entries(world, RESEARCH, 3)
    admin = await world.browser(app, "admin")
    other = (await read_history(admin, RESEARCH, "limit=1")).json()["next_cursor"]
    crossed = await read_history(admin, INTRANET, f"cursor={other}")
    forged = await read_history(admin, INTRANET, "cursor=abc")
    assert (crossed.status, forged.status) == (400, 400)
    assert "Entry" not in crossed.body.decode() + forged.body.decode()


# Adversarial: an entry of another audience or another project is never in the history
async def test_adversarial_other_audience(app: FastAPI, world: World) -> None:
    await run(
        world.engine,
        "INSERT INTO activity (id, actor_id, action, audience, project_id, details) VALUES"
        " (gen_random_uuid(), :u, 'project.rag_changed', 'administrators_only', :p,"
        ' \'{"rating": "red", "reason": "Hidden"}\')',
        u=world.users["admin"],
        p=INTRANET,
    )
    await add_entries(world, RESEARCH, 1)
    page: dict[str, Any] = (await read_history(await world.browser(app, "admin"), INTRANET)).json()
    assert (page["total"], page["items"]) == (0, [])
