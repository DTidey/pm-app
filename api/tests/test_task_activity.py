"""Task activity of the demo slice -- packet 012 AC17 to AC20.

ACT-01 (C): creation and workflow changes, with actor, server time, action and safe before/after
identifiers, written atomically with the task change. KX-08 (C): one activity event for each
narrow move. CON-01 (C): the event is in the same transaction. David's decision 2026-12-05
(DEC-36, revised: the slice records ACT-01 events, activity display and read API excluded).
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

import pm.modules.tasks.service as task_service
from access_support import World, run, value
from identity_support import execute
from pm.modules.activity.service import record_task_activity
from pm.operator.access_fixture import project_id, team_id
from task_support import create_task, force_move_overlap, move, post, task_row

PLATFORM, LEGACY = team_id("Platform"), team_id("Legacy")
INTRANET, PRIVATE = project_id("Intranet refresh"), project_id("Private budget")
ACTIVITY_KEYS = {
    "id",
    "occurred_at",
    "actor_id",
    "action",
    "audience",
    "task_id",
    "project_id",
    "details",
    "risk_issue_id",  # packet 159 (migration 0021)
}


async def _events(world: World, task_id: str | uuid.UUID | None = None) -> list[dict[str, Any]]:
    sql = (
        "SELECT coalesce(json_agg(row_to_json(a) ORDER BY a.occurred_at, a.id), '[]')"
        " FROM activity a"
    )
    if task_id is None:
        events: list[dict[str, Any]] = await value(world.engine, sql)
        return events
    found: list[dict[str, Any]] = await value(
        world.engine, sql + " WHERE task_id = :t", t=uuid.UUID(str(task_id))
    )
    return found


async def _new(world: World, app: FastAPI, name: str = "owner", project: Any = INTRANET) -> Any:
    result = await create_task(await world.browser(app, name), PLATFORM, project, "Card")
    assert result.status == 201, result.body
    return result.json()


# AC17 (ACT-01): a create writes exactly one task.created event with the exact keys, the actor,
# the server time of the task change and the safe identifiers of team and project
@pytest.mark.parametrize("project", [INTRANET, None], ids=["project", "operational"])
async def test_create_writes_one_event(app: FastAPI, world: World, project: Any) -> None:
    card = await _new(world, app, "contributor", project)
    (event,) = await _events(world)
    assert set(event) == ACTIVITY_KEYS
    row = await task_row(world.engine, card["id"])
    expected = {
        "actor_id": str(world.users["contributor"]),
        "action": "task.created",
        "audience": "task_readers",
        "task_id": card["id"],
        "project_id": str(project) if project else None,
        "details": {
            "team_id": str(PLATFORM),
            "project_id": str(project) if project else None,
            "state": "todo",
        },
    }
    assert {key: event[key] for key in expected} == expected
    assert event["occurred_at"] == row["created_at"]


# AC17 (KX-08, CON-01): each move writes exactly one workflow event with the before and after
# state, at the time that the task entered its new state
async def test_move_writes_one_event(app: FastAPI, world: World) -> None:
    card = await _new(world, app)
    mover = await world.browser(app, "contributor")
    moved = (await move(mover, card, "blocked")).json()
    (await move(mover, moved, "done")).json()
    created, first, second = await _events(world, card["id"])
    assert created["action"] == "task.created"
    for event, before, after in ((first, "todo", "blocked"), (second, "blocked", "done")):
        assert set(event) == ACTIVITY_KEYS
        assert event["action"] == "task.workflow_changed"
        assert event["details"] == {"from_state": before, "to_state": after}
        assert (event["actor_id"], event["audience"]) == (
            str(world.users["contributor"]),
            "task_readers",
        )
        assert event["project_id"] == str(INTRANET)
    row = await task_row(world.engine, card["id"])
    assert second["occurred_at"] == row["state_entered_at"]


# AC18: a move to the current state is a no-op and writes no event
async def test_same_state_move_writes_no_event(app: FastAPI, world: World) -> None:
    card = await _new(world, app)
    assert (await move(await world.browser(app, "owner"), card, "todo")).status == 200
    assert len(await _events(world)) == 1


# AC18: no event for a rejected create (403 viewer, 403 closed project, 422 reference, 422 body)
async def test_rejected_creates_write_no_event(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    assert (await create_task(viewer, PLATFORM, INTRANET)).status == 403
    owner = await world.browser(app, "owner")
    assert (await create_task(owner, LEGACY, INTRANET)).status == 422
    assert (await create_task(owner, PLATFORM, uuid.uuid7())).status == 422
    assert (
        await post(owner, "/api/v1/tasks", {"title": " ", "team_id": str(PLATFORM)})
    ).status == 422
    await run(world.engine, "UPDATE project SET lifecycle_status = 'completed' WHERE id = :id",
              id=INTRANET)  # fmt: skip
    assert (await create_task(owner, PLATFORM, INTRANET)).status == 403
    assert await _events(world) == []
    assert await value(world.engine, "SELECT count(*) FROM task") == 0


# AC18: no event for a rejected move (404 viewer, 404 invisible, 409 stale, 403 archived,
# 422 body)
async def test_rejected_moves_write_no_event(app: FastAPI, world: World) -> None:
    card = await _new(world, app)
    hidden = await _new(world, app, "owner", PRIVATE)
    assert (await move(await world.browser(app, "viewer"), card, "done")).status == 404
    assert (await move(await world.browser(app, "contributor"), hidden, "done")).status == 404
    owner = await world.browser(app, "owner")
    assert (await move(owner, card, "done", expected_workflow_revision=7)).status == 409
    assert (await move(owner, card, "finished")).status == 422
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
              id=uuid.UUID(card["id"]))  # fmt: skip
    assert (await move(owner, card, "done")).status == 403
    actions = [event["action"] for event in await _events(world)]
    assert actions == ["task.created", "task.created"]


def _fail_after_write(original: Any) -> Any:
    async def write_then_fail(connection: AsyncConnection, **kwargs: Any) -> None:
        await original(connection, **kwargs)
        raise RuntimeError("forced failure after the task and the event, before commit")

    return write_then_fail


async def _bad_event(connection: AsyncConnection, **kwargs: Any) -> None:
    """The event write fails in the database (a value that the check refuses)."""
    await connection.execute(
        text(
            "INSERT INTO activity (id, actor_id, action, audience, task_id)"
            " VALUES (:id, :actor, :action, 'nobody', :task)"
        ),
        {"id": uuid.uuid7(), "actor": kwargs["actor_id"], "action": kwargs["action"].value,
         "task": kwargs["task_id"]},
    )  # fmt: skip


# AC19 adversarial (ACT-01 atomicity): a failure after the task write and the event write, but
# before commit, keeps neither. The reverse: a failing event write keeps no task.
@pytest.mark.parametrize("failure", ["after-both", "event-write"])
async def test_create_is_atomic(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    patched = _fail_after_write(record_task_activity) if failure == "after-both" else _bad_event
    monkeypatch.setattr(task_service, "record_task_activity", patched)
    browser = await world.browser(app, "owner")
    with pytest.raises((RuntimeError, IntegrityError)):
        await create_task(browser, PLATFORM, INTRANET)
    assert await value(world.engine, "SELECT count(*) FROM task") == 0
    assert await _events(world) == []


@pytest.mark.parametrize("failure", ["after-both", "event-write"])
async def test_move_is_atomic(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    card = await _new(world, app)
    before = await task_row(world.engine, card["id"])
    patched = _fail_after_write(record_task_activity) if failure == "after-both" else _bad_event
    monkeypatch.setattr(task_service, "record_task_activity", patched)
    with pytest.raises((RuntimeError, IntegrityError)):
        await move(await world.browser(app, "owner"), card, "done")
    assert await task_row(world.engine, card["id"]) == before
    assert [event["action"] for event in await _events(world)] == ["task.created"]


# AC19 adversarial (AT-28, KX-08): of two concurrent moves with the same revision, exactly one
# workflow event is written. The barrier makes both moves read the task before either locks.
async def test_concurrent_moves_write_one_event(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    card = await _new(world, app)
    arrivals = force_move_overlap(monkeypatch)
    browsers = [await world.browser(app, name) for name in ("owner", "contributor")]
    results = await asyncio.gather(
        move(browsers[0], card, "done"), move(browsers[1], card, "blocked")
    )
    assert sorted(result.status for result in results) == [200, 409]
    (winner,) = [result.json() for result in results if result.status == 200]
    workflow = [e for e in await _events(world) if e["action"] == "task.workflow_changed"]
    assert [e["details"]["to_state"] for e in workflow] == [winner["status"]]
    assert arrivals == ["passed", "passed"]
    assert (await task_row(world.engine, card["id"]))["workflow_revision"] == 2


# AC20 (ARCHITECTURE.md 5.1): append-only. The runtime role can insert and read activity, but
# never update or delete it (the real grants of revision 0004)
@pytest.mark.parametrize(
    "statement",
    ["UPDATE activity SET audience = 'administrators_only'", "DELETE FROM activity",
     "TRUNCATE activity"],
)  # fmt: skip
async def test_runtime_role_cannot_change_activity(
    app: FastAPI, world: World, identity_urls: tuple[str, str], statement: str
) -> None:
    await _new(world, app)
    engine = create_engine(identity_urls[1])
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT count(*) FROM activity")).scalar() == 1
        with pytest.raises(DBAPIError, match="permission denied"):
            execute(engine, statement)
    finally:
        engine.dispose()
    assert len(await _events(world)) == 1
