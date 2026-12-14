"""A task of a retired team does not leave Done -- packet 023 AC1 to AC6.

David's decision 2026-12-07 (DEC-43, recorded by the docs packet docs-019-sync): the move of a
task out of Done gives `409 team_retired` when the responsible team of the task is retired. A
reorder inside Done stays allowed. 01-work-management section 5.1 (P: retirement blocks new
assignments, C: DEC-41.1, DEC-32.1, DEC-33), KX-08 (C), CON-01 (C), AC-28 and DEC-29.4 (C).
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from admin_support import DATA, PLATFORM, send
from identity_support import Browser
from pm.modules.tasks import service
from pm.operator.access_fixture import project_id
from task_support import FORBIDDEN, NOT_FOUND, create_task, move, reorder, task_row
from test_admin_concurrency import _while_change_holds
from test_lock_order_assignees import _hold_after_with_pid, _wait_until_blocked_by
from test_task_team_access import HOLD_SECONDS
from test_team_writes_api import OUTSTANDING, TEAM_RETIRED

INTRANET, PRIVATE = project_id("Intranet refresh"), project_id("Private budget")
OUT_OF_DONE = ["todo", "in_progress", "blocked"]


async def _done_card(
    browser: Browser, project: uuid.UUID | None = INTRANET, team: uuid.UUID = DATA
) -> dict[str, Any]:
    """A new task (of Data by default), moved to Done through the API."""
    created = await create_task(browser, team, project, "Finished")
    assert created.status == 201, created.body
    moved = await move(browser, created.json(), "done")
    assert moved.status == 200, moved.body
    card: dict[str, Any] = moved.json()
    return card


async def _retire_data(app: FastAPI, world: World, team: uuid.UUID = DATA) -> None:
    admin = await world.browser(app, "admin")
    result = await send(admin, "POST", f"/api/v1/teams/{team}/retire")
    assert result.status == 200, result.body


async def _events(world: World, card: dict[str, Any]) -> int:
    return int(
        await value(
            world.engine,
            "SELECT count(*) FROM activity WHERE task_id = :t",
            t=uuid.UUID(card["id"]),
        )
    )


# AC1 (DEC-43): each move out of Done gives 409 team_retired, for the owner and an
# administrator. The row, its revisions and the activity do not change.
@pytest.mark.parametrize("target", OUT_OF_DONE)
@pytest.mark.parametrize("name", ["owner", "admin"])
async def test_out_of_done_refused(app: FastAPI, world: World, name: str, target: str) -> None:
    card = await _done_card(await world.browser(app, "owner"))
    await _retire_data(app, world)
    before, events = await task_row(world.engine, card["id"]), await _events(world, card)
    result = await move(await world.browser(app, name), card, target)
    assert (result.status, result.json()) == (409, TEAM_RETIRED)
    assert dict(result.headers)["content-type"] == "application/problem+json"
    assert await task_row(world.engine, card["id"]) == before
    assert await _events(world, card) == events


# AC1 and AC4: an operational task of a retired team. Only an administrator still reads it, and
# gets 409. A former member of the team gets the 404 of a missing task (DEC-32.1).
async def test_operational_out_of_done(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    card = await _done_card(owner, None, PLATFORM)
    await _retire_data(app, world, PLATFORM)
    result = await move(await world.browser(app, "admin"), card, "todo")
    assert (result.status, result.json()) == (409, TEAM_RETIRED)
    hidden = await move(owner, card, "todo")
    missing = await move(owner, {**card, "id": str(uuid.uuid7())}, "todo")
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    assert hidden.headers == missing.headers
    assert (await task_row(world.engine, card["id"]))["workflow_state"] == "done"


# AC2 (KX-10): a reorder inside Done and a move from Done to Done still succeed
async def test_reorder_and_same_state_allowed(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first, second = await _done_card(owner), await _done_card(owner)
    await _retire_data(app, world)
    result = await reorder(owner, second["id"], column="done", to="top")
    assert (result.status, result.json()["status"]) == (200, "done")
    same = await move(owner, first, "done")
    assert (same.status, same.json()["workflow_revision"]) == (200, first["workflow_revision"])


# AC3: a Done task of an active team still leaves Done for every target, next to a retired
# team's task on the same board
async def test_active_team_unaffected(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    retired = await _done_card(owner)
    await _retire_data(app, world)
    created = await create_task(owner, PLATFORM, INTRANET, "Active")
    card = (await move(owner, created.json(), "done")).json()
    for target in OUT_OF_DONE:
        result = await move(owner, card, target)
        assert (result.status, result.json()["status"]) == (200, target)
        card = (await move(owner, result.json(), "done")).json()
    assert (await task_row(world.engine, retired["id"]))["workflow_state"] == "done"


# AC4 (POL-01): a reader who cannot see the task gets the same 404 as for a missing task. The
# 409 discloses nothing.
@pytest.mark.parametrize("name", ["contributor", "viewer"])
async def test_invisible_task_same_as_missing(app: FastAPI, world: World, name: str) -> None:
    card = await _done_card(await world.browser(app, "owner"), PRIVATE)
    await _retire_data(app, world)
    browser = await world.browser(app, name)
    hidden = await move(browser, card, "todo")
    missing = await move(browser, {**card, "id": str(uuid.uuid7())}, "todo")
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    assert hidden.body == missing.body
    assert hidden.headers == missing.headers


# AC5: the check order. A stale revision gives revision_conflict, an archived task or a closed
# project gives 403, before the retired check.
@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ("UPDATE task SET workflow_revision = workflow_revision + 1 WHERE id = :task", 409),
        ("UPDATE task SET archived = true WHERE id = :task", 403),
        ("UPDATE project SET lifecycle_status = 'completed' WHERE id = :project", 403),
    ],
    ids=["stale", "archived-task", "completed-project"],
)
async def test_check_order(app: FastAPI, world: World, change: str, expected: int) -> None:
    card = await _done_card(await world.browser(app, "owner"))
    await _retire_data(app, world)
    await run(world.engine, change, task=uuid.UUID(card["id"]), project=INTRANET)
    result = await move(await world.browser(app, "admin"), card, "todo")
    assert result.status == expected
    if expected == 403:
        assert result.json() == FORBIDDEN
    else:
        assert result.json()["type"] == "revision_conflict"


# AC6 (AC-28, DEC-29.4): a move that waits for a concurrent retirement is checked against the
# retired team: 409 team_retired, and the task stays in Done
async def test_move_after_concurrent_retirement(app: FastAPI, world: World) -> None:
    card = await _done_card(await world.browser(app, "owner"))
    write = move(await world.browser(app, "owner"), card, "todo")
    result = await _while_change_holds(
        world, "UPDATE team SET retired = true WHERE id = :data", write
    )
    assert (result.status, result.json()) == (409, TEAM_RETIRED)
    assert (await task_row(world.engine, card["id"]))["workflow_state"] == "done"


# AC6 adversarial: a retirement that waits for a move out of Done sees the outstanding task:
# 409 team_has_outstanding_work, and the team stays active. Packet 052: the retirement starts only
# after the move holds its locks, and the test waits until a backend waits for a lock of the move.
async def test_retirement_after_concurrent_move(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    card = await _done_card(await world.browser(app, "owner"))
    hold = _hold_after_with_pid(monkeypatch, service, "_apply_move")
    moving = asyncio.ensure_future(move(await world.browser(app, "owner"), card, "todo"))
    async with asyncio.timeout(HOLD_SECONDS):
        await hold.arrived.wait()
    assert hold.pid is not None
    admin = await world.browser(app, "admin")
    retiring = asyncio.ensure_future(send(admin, "POST", f"/api/v1/teams/{DATA}/retire"))
    await _wait_until_blocked_by(world.engine, hold.pid)
    assert not retiring.done()
    hold.release.set()
    moved, retired = await asyncio.gather(moving, retiring)
    assert (moved.status, moved.json()["status"]) == (200, "todo")
    assert (retired.status, retired.json()) == (409, OUTSTANDING)
    assert await value(world.engine, "SELECT retired FROM team WHERE id = :t", t=DATA) is False


# AC1 (DEC-19): OpenAPI names every 409 problem type of the move route. Packet 044 adds the
# reorder conflict of a drop position.
def test_openapi_move_conflicts(app: FastAPI) -> None:
    move_route = app.openapi()["paths"]["/api/v1/tasks/{task_id}/move"]["post"]
    examples = move_route["responses"]["409"]["content"]["application/problem+json"]["examples"]
    assert set(examples) == {"revision_conflict", "team_retired", "reorder_conflict"}
    assert examples["team_retired"]["value"] == TEAM_RETIRED


# Packet 044 round 3 (Codex finding 8): OpenAPI names both 422 formats of the move route, and the
# drop tests check the answers (`test_task_drop_api.py`)
def test_openapi_move_validation_formats(app: FastAPI) -> None:
    move_route = app.openapi()["paths"]["/api/v1/tasks/{task_id}/move"]["post"]
    content = move_route["responses"]["422"]["content"]
    assert set(content) == {"application/problem+json", "application/json"}
    assert content["application/problem+json"]["example"]["type"] == "invalid_reference"
    assert set(content["application/json"]["example"]) == {"detail"}
    # Round 4 (Codex finding 3): the generated validation schema stays, and it resolves
    schema = content["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/HTTPValidationError"}
    assert "HTTPValidationError" in app.openapi()["components"]["schemas"]
