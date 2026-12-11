"""Denials of the project-link change -- packet 043 AC4-AC6.

AT-105 (C): an owner of the destination who is not a member of the team of an operational task
cannot attach it, through the link endpoint or the general update. Both denials get the same
answer as for a missing task (03-access-control section 2.1, DEC-37.8). An administrator can
attach it. AC-17: a detachment needs membership of the team. LIF-03: Open only.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

import pytest
from fastapi import FastAPI

from access_support import World, run
from asgi_client import Result
from detail_support import DATA, FINANCE, INTRANET, PRIVATE, new_task, patch_task
from identity_support import Browser
from link_support import is_not_found, link, operational_task, owned_project, revision
from task_support import task_row


async def _patch_link(browser: Browser, task_id: str, project: uuid.UUID | None) -> Result:
    target = str(project) if project is not None else None
    return await patch_task(browser, task_id, {"project_id": target}, if_match=1)


WritePath = Callable[[Browser, str, uuid.UUID | None], Awaitable[Result]]
PATHS: list[WritePath] = [lambda b, t, p: link(b, t, p), _patch_link]
PATH_IDS = ["link-endpoint", "general-update"]


# AC4 (AT-105, first case): the owner of Intranet is not a member of Data. Both write paths give
# the missing-task answer, and nothing changes. An administrator can attach the task.
async def test_at105_owner_not_member(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    created = await operational_task(admin, team=DATA, title="Data work")
    before = await task_row(world.engine, created["id"])
    start = await revision(world)
    missing = await link(owner, str(uuid.uuid7()), INTRANET)
    by_link = await link(owner, created["id"], INTRANET)
    by_patch = await _patch_link(owner, created["id"], INTRANET)
    assert is_not_found(missing)
    assert (by_link.status, by_link.json()) == (missing.status, missing.json())
    assert (by_patch.status, by_patch.json()) == (missing.status, missing.json())
    assert await task_row(world.engine, created["id"]) == before
    assert await revision(world) == start
    attached = await link(admin, created["id"], INTRANET)
    assert attached.status == 200, attached.body
    assert attached.json()["project"]["id"] == str(INTRANET)


# AC4 (section 2.1, DEC-37.8): every kind of denial gets the missing-task answer on both paths
@pytest.mark.parametrize("path", PATHS, ids=PATH_IDS)
@pytest.mark.parametrize(
    ("actor", "source", "destination"),
    [
        ("viewer", INTRANET, None),  # reads no task (AC-02)
        ("contributor", INTRANET, None),  # reads the task, does not own the source
        ("owner", INTRANET, FINANCE),  # a destination that the owner cannot see
        ("owner", INTRANET, "unknown"),  # a destination that does not exist
        ("stranger", PRIVATE, INTRANET),  # cannot read the task, owns nothing
        ("contributor", PRIVATE, INTRANET),  # cannot read the task
    ],
)
async def test_denials_match_missing_task(
    app: FastAPI,
    world: World,
    path: WritePath,
    actor: str,
    source: uuid.UUID,
    destination: uuid.UUID | str | None,
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=source)
    target = uuid.uuid7() if destination == "unknown" else destination
    assert target is None or isinstance(target, uuid.UUID)
    before = await task_row(world.engine, created["id"])
    start = await revision(world)
    browser = await world.browser(app, actor)
    result = await path(browser, created["id"], target)
    assert is_not_found(result), result.body
    assert await task_row(world.engine, created["id"]) == before
    assert await revision(world) == start


# AC5 (AC-17, 01-work-management "Change task project link"): a detachment needs membership of
# the team. The owner of Intranet is not a member of Data.
@pytest.mark.parametrize("path", PATHS, ids=PATH_IDS)
async def test_detach_needs_membership(app: FastAPI, world: World, path: WritePath) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_task(owner, team=DATA, title="Data in Intranet")
    assert is_not_found(await path(owner, created["id"], None))
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(INTRANET)
    assert (await link(admin, created["id"], None)).status == 200


async def _set_project(world: World, project: uuid.UUID, **values: object) -> None:
    for column, value in values.items():
        sql = f"UPDATE project SET {column} = :v WHERE id = :p"  # nosec B608 - test constants
        await run(world.engine, sql, v=value, p=project)


# AC6 (LIF-03): a closed or archived source or destination, and an archived task, give 404
@pytest.mark.parametrize(
    ("end", "change"),
    [
        ("destination", {"lifecycle_status": "completed"}),
        ("destination", {"lifecycle_status": "cancelled"}),
        ("destination", {"archived": True}),
        ("source", {"lifecycle_status": "completed"}),
        ("source", {"archived": True}),
        ("task", {}),
    ],
)
async def test_lifecycle_denials(
    app: FastAPI, world: World, end: str, change: dict[str, object]
) -> None:
    owner = await world.browser(app, "owner")
    source = await owned_project(owner, "Source")
    destination = await owned_project(owner, "Destination")
    created = await new_task(owner, project=source, title="Lifecycle")
    if end == "task":
        await run(world.engine, "UPDATE task SET archived = true WHERE id = :t", t=created["id"])
    else:
        await _set_project(world, source if end == "source" else destination, **change)
    before = await task_row(world.engine, created["id"])
    assert is_not_found(await link(owner, created["id"], destination))
    if end != "destination":  # a detachment out of an Open source stays allowed
        assert is_not_found(await link(owner, created["id"], None))
    assert await task_row(world.engine, created["id"]) == before


# AC6 (round 2, finding 7): a request that names `project_id` on an archived task gets the
# missing-task 404 on both write paths, also with the current project. A text-only update keeps
# the packet 019 answer, 403.
async def test_archived_task_link_requests(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Archived")
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :t", t=created["id"])
    before = await task_row(world.engine, created["id"])
    for path in PATHS:
        assert is_not_found(await path(owner, created["id"], INTRANET))
        assert is_not_found(await path(owner, created["id"], None))
    text_only = await patch_task(owner, created["id"], {"title": "New"}, if_match=1)
    assert text_only.status == 403
    assert await task_row(world.engine, created["id"]) == before
