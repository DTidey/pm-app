"""Who can edit, assign and unassign -- packet 019 AC11.

AC-08 (C): any Contributor or administrator who can view the task, whatever the team or the
assignment (AT-07). AC-17 (C): operational tasks. AC-02 (C): a Portfolio viewer gets the same 404
as for a missing task (AT-38, AT-41). LIF-01 to LIF-03 (C): Closed, archived project and archived
task give 403. CSRF on every unsafe method.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI

import fake_issuer
from access_support import World, run
from asgi_client import Result
from detail_support import (
    INTRANET,
    RESEARCH,
    assign,
    candidates,
    events,
    new_task,
    patch_task,
    unassign,
)
from identity_support import USER_MARKER, Browser
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from task_support import FORBIDDEN, NOT_FOUND, task_row

MISSING = "019ae4c0-0000-7000-8000-00000000ffff"
Operation = Callable[[Browser, str, World], Awaitable[Result]]


async def _patch(browser: Browser, task_id: str, world: World) -> Result:
    return await patch_task(browser, task_id, {"title": "Edited"}, if_match=1)


async def _assign(browser: Browser, task_id: str, world: World) -> Result:
    return await assign(browser, task_id, world.users["contributor"])


async def _unassign(browser: Browser, task_id: str, world: World) -> Result:
    return await unassign(browser, task_id, world.users["contributor"])


async def _candidates(browser: Browser, task_id: str, world: World) -> Result:
    return await candidates(browser, task_id)


OPERATIONS: dict[str, Operation] = {
    "patch": _patch,
    "assign": _assign,
    "unassign": _unassign,
    "candidates": _candidates,
}


# AC11 (AC-08, AT-07): an administrator, the project owner, a Contributor of the team and a
# Contributor of no team (organisation project) edit, assign and unassign
@pytest.mark.parametrize("who", ["admin", "owner", "contributor", "stranger"])
@pytest.mark.parametrize("operation", list(OPERATIONS))
async def test_who_can_write(app: FastAPI, world: World, who: str, operation: str) -> None:
    created = await new_task(await world.browser(app, "owner"), project=INTRANET)
    result = await OPERATIONS[operation](await world.browser(app, who), created["id"], world)
    assert result.status in (200, 201), result.body


# AC11 adversarial (AC-02, AC-17, POL-01): a viewer, a Contributor without access to the
# restricted project and a Contributor outside the team of an operational task get the 404 of a
# missing task. Nothing changes.
@pytest.mark.parametrize(
    ("who", "where"),
    [("viewer", "intranet"), ("stranger", "research"), ("stranger", "operational")],
)
@pytest.mark.parametrize("operation", list(OPERATIONS))
async def test_not_readable(
    app: FastAPI, world: World, who: str, where: str, operation: str
) -> None:
    owner = await world.browser(app, "owner")
    project = {"intranet": INTRANET, "research": RESEARCH, "operational": None}[where]
    created = await new_task(owner, project=project)
    before = await task_row(world.engine, created["id"])
    browser = await world.browser(app, who)
    denied = await OPERATIONS[operation](browser, created["id"], world)
    missing = await OPERATIONS[operation](browser, MISSING, world)
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    assert await task_row(world.engine, created["id"]) == before
    assert len(await events(world.engine, created["id"])) == 1


# AC11 (LIF-01 to LIF-03): a Closed project, an archived project and an archived task give 403
@pytest.mark.parametrize("state", ["completed", "cancelled", "archived-project", "archived-task"])
@pytest.mark.parametrize("operation", list(OPERATIONS))
async def test_lifecycle_denies(app: FastAPI, world: World, state: str, operation: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET)
    if state == "archived-task":
        await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
                  id=uuid.UUID(created["id"]))  # fmt: skip
    elif state == "archived-project":
        await run(world.engine, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    else:
        await run(world.engine, "UPDATE project SET lifecycle_status = :s WHERE id = :id",
                  s=state, id=INTRANET)  # fmt: skip
    result = await OPERATIONS[operation](owner, created["id"], world)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert len(await events(world.engine, created["id"])) == 1


# AC11: no session gives 401. An unsafe request without the CSRF token gives 403.
@pytest.mark.parametrize(
    ("method", "suffix"),
    [("PATCH", ""), ("POST", "/assignees"), ("DELETE", f"/assignees/{MISSING}")],
)
async def test_session_and_csrf(app: FastAPI, world: World, method: str, suffix: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    path = f"/api/v1/tasks/{created['id']}{suffix}"
    body: dict[str, Any] = {"user_id": str(world.users["owner"]), "title": "X"}
    headers = {"content-type": "application/json", "if-match": '"1"', **USER_MARKER}
    encoded = json.dumps(body).encode()
    # A made-up session token with its matching CSRF token: the CSRF check passes and the
    # session check refuses (packet 012 pattern).
    made_up = Browser(app, cookies={SESSION_COOKIE: "made-up-session"})
    csrf = {"origin": fake_issuer.ORIGIN, "x-pm-csrf-token": csrf_token("made-up-session")}
    anonymous = await made_up.send(method, path, headers=headers | csrf, body=encoded)
    assert (anonymous.status, anonymous.json()["type"]) == (401, "unauthenticated")
    no_csrf = await owner.send(method, path, headers=headers, body=encoded)
    assert (no_csrf.status, no_csrf.json()["type"]) == (403, "csrf_rejected")
    assert len(await events(world.engine, created["id"])) == 1
