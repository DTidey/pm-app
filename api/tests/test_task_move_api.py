"""`POST /api/v1/tasks/{task_id}/move` -- packet 012 AC8, AC9 and AC10.

Section 3.1 (C), KX-04 (Move to), KX-08, D-05 and CON-01 (C). AC-08, AC-17, LIF-01, LIF-02 and
AC-19 (C parts). AT-06, AT-07 and AT-13 (C), AT-28 (C, part), AT-38 (C, part).
"""

from __future__ import annotations

import asyncio
import itertools
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from identity_support import Browser
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    CARD_KEYS,
    FORBIDDEN,
    NOT_FOUND,
    STATES,
    board,
    column,
    create_task,
    force_move_overlap,
    insert_task,
    move,
    task_row,
    titles,
)

PLATFORM, DATA = team_id("Platform"), team_id("Data")
INTRANET, RESEARCH = project_id("Intranet refresh"), project_id("Research pipeline")
PRIVATE = project_id("Private budget")


async def _new(browser: Browser, project: uuid.UUID | None = INTRANET, **kw: Any) -> Any:
    result = await create_task(browser, kw.get("team", PLATFORM), project, kw.get("title", "Card"))
    assert result.status == 201, result.body
    return result.json()


# AC8 (section 3.1, AT-13): every one of the 12 moves between two different states succeeds,
# also out of Done and out of Blocked
@pytest.mark.parametrize(("source", "target"), list(itertools.permutations(STATES, 2)))
async def test_any_state_to_any_other(app: FastAPI, world: World, source: str, target: str) -> None:
    browser = await world.browser(app, "owner")
    card = await _new(browser)
    if source != "todo":
        card = (await move(browser, card, source)).json()
    result = await move(browser, card, target)
    assert result.status == 200, result.body
    assert set(result.json()) == CARD_KEYS
    assert result.json()["status"] == target


# AC8 (CON-01): the move adds 1 to workflow_revision, sets state_entered_at and updated_by, and
# keeps detail_revision and scope_revision
async def test_move_changes_only_workflow_fields(app: FastAPI, world: World) -> None:
    card = await _new(await world.browser(app, "owner"))
    before = await task_row(world.engine, card["id"])
    await run(world.engine, "UPDATE task SET state_entered_at = now() - interval '2 days'"
              " WHERE id = :id", id=uuid.UUID(card["id"]))  # fmt: skip
    mover = await world.browser(app, "contributor")
    moved = (await move(mover, card, "blocked")).json()
    after = await task_row(world.engine, card["id"])
    assert (moved["workflow_revision"], moved["scope_revision"]) == (2, 1)
    assert (after["detail_revision"], after["scope_revision"]) == (1, 1)
    assert after["updated_by"] == str(world.users["contributor"])
    assert after["state_entered_at"] > before["state_entered_at"]
    for key in ("title", "description", "team_id", "project_id", "created_by", "archived"):
        assert after[key] == before[key], key


# AC8 (KX-04, ARCHITECTURE.md 5.3): Move to puts the card at the bottom of the destination
# column on the project board and on the team board
async def test_move_goes_to_bottom_on_both_boards(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    first, second, third = [await _new(browser, title=t) for t in ("One", "Two", "Three")]
    await move(browser, third, "in_progress")
    await move(browser, first, "in_progress")
    body = (await board(browser, INTRANET)).json()
    assert titles(body, "in_progress") == ["Three", "One"]
    assert titles(body, "todo") == ["Two"]
    rows = [await task_row(world.engine, card["id"]) for card in (third, first)]
    assert rows[0]["team_board_rank"] < rows[1]["team_board_rank"]
    assert rows[0]["project_board_rank"] < rows[1]["project_board_rank"]
    assert second["id"]


# AC8: a move to the current state changes nothing and keeps the revisions
async def test_move_to_same_state(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    card = await _new(browser)
    before = await task_row(world.engine, card["id"])
    result = await move(browser, card, "todo")
    assert (result.status, result.json()["workflow_revision"]) == (200, 1)
    assert await task_row(world.engine, card["id"]) == before


# AC8 (AC-08, AT-07): any Contributor who can view the task moves it, whatever the team. The
# owner, an administrator and a Contributor with a team grant move on a restricted project.
@pytest.mark.parametrize(
    ("name", "project"),
    [("admin", PRIVATE), ("owner", PRIVATE), ("contributor", RESEARCH), ("stranger", INTRANET)],
)
async def test_who_moves(app: FastAPI, world: World, name: str, project: uuid.UUID) -> None:
    card = await _new(await world.browser(app, "admin"), project, team=DATA)
    result = await move(await world.browser(app, name), card, "in_progress")
    assert result.status == 200, result.body


# AC8 (AC-17): an operational task moves for team members and administrators only
async def test_operational_move(app: FastAPI, world: World) -> None:
    card = await _new(await world.browser(app, "contributor"), None)
    for name, status in (("stranger", 404), ("owner", 200)):
        result = await move(await world.browser(app, name), card, "blocked")
        assert result.status == status, name
        card = result.json() if status == 200 else card
    assert (await move(await world.browser(app, "admin"), card, "done")).status == 200


# AC9 (CON-01, D-05, AT-28): a stale workflow revision gives 409 with the current card. Nothing
# changes.
async def test_stale_workflow_revision(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    card = await _new(browser)
    moved = (await move(browser, card, "in_progress")).json()
    before = await task_row(world.engine, card["id"])
    result = await move(await world.browser(app, "contributor"), card, "done")
    assert result.status == 409
    body = result.json()
    assert {k: body[k] for k in ("type", "title", "status")} == {
        "type": "revision_conflict",
        "title": "The record changed. Reload it and try again.",
        "status": 409,
    }
    assert set(body) == {"type", "title", "status", "current"}
    assert body["current"] == moved
    assert await task_row(world.engine, card["id"]) == before


# AC9 (CON-01): a move away and back still makes the old revision stale
async def test_move_away_and_back_is_stale(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    card = await _new(browser)
    back = (await move(browser, (await move(browser, card, "done")).json(), "todo")).json()
    assert back["status"] == card["status"] == "todo"
    result = await move(browser, card, "blocked")
    assert result.status == 409
    assert result.json()["current"]["workflow_revision"] == 3


# AC9 (CON-01): a changed scope revision rejects the move, also with a current workflow revision
async def test_stale_scope_revision(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    card = await _new(browser)
    await run(world.engine, "UPDATE task SET scope_revision = 2 WHERE id = :id",
              id=uuid.UUID(card["id"]))  # fmt: skip
    result = await move(browser, card, "done")
    assert result.status == 409
    assert result.json()["current"]["scope_revision"] == 2
    assert (await task_row(world.engine, card["id"]))["workflow_state"] == "todo"


# AC9 adversarial (AT-28): two concurrent moves with the same revision. A barrier makes both
# read the task before either locks a column, so they really overlap. Exactly one wins, the
# other gets 409, workflow_revision goes up by exactly 1, and one workflow event is written.
@pytest.mark.parametrize("targets", [("done", "blocked"), ("in_progress", "in_progress")])
async def test_adversarial_concurrent_moves(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, targets: tuple[str, str]
) -> None:
    card = await _new(await world.browser(app, "owner"))
    arrivals = force_move_overlap(monkeypatch)
    browsers = [await world.browser(app, name) for name in ("owner", "contributor")]
    results = await asyncio.gather(
        *(move(b, card, target) for b, target in zip(browsers, targets, strict=True))
    )
    assert sorted(result.status for result in results) == [200, 409]
    (winner,) = [result.json() for result in results if result.status == 200]
    row = await task_row(world.engine, card["id"])
    assert (row["workflow_state"], row["workflow_revision"]) == (winner["status"], 2)
    assert arrivals == ["passed", "passed"]
    events = await value(
        world.engine,
        "SELECT count(*) FROM activity WHERE action = 'task.workflow_changed' AND task_id = :t",
        t=uuid.UUID(card["id"]),
    )
    assert events == 1


# AC10 (AC-02, AT-38): a Portfolio viewer cannot read task records, so a move gives the same
# 404 as a missing task, also on a project that the viewer can see. Nothing changes.
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_viewer_move_is_not_found(app: FastAPI, world: World, name: str) -> None:
    card = await _new(await world.browser(app, "admin"), project_id("Finance review"), team=DATA)
    before = await task_row(world.engine, card["id"])
    result = await move(await world.browser(app, name), card, "done")
    assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await task_row(world.engine, card["id"]) == before


# AC10 adversarial (POL-01): a move on a task in an invisible project gives the same status,
# body and headers as a move on a task that does not exist
async def test_adversarial_invisible_task_same_as_missing(app: FastAPI, world: World) -> None:
    card = await _new(await world.browser(app, "owner"), PRIVATE)
    browser = await world.browser(app, "contributor")
    hidden = await move(browser, card, "done")
    missing = await move(browser, {**card, "id": str(uuid.uuid7())}, "done")
    assert hidden.status == missing.status == 404
    assert hidden.body == missing.body
    assert hidden.headers == missing.headers
    assert (await task_row(world.engine, card["id"]))["workflow_state"] == "todo"


# AC10 (LIF-01, LIF-02, AC-19): no move on an archived task, or in a Completed, Cancelled or
# archived project, also for an administrator. The answer is 403 and nothing changes.
@pytest.mark.parametrize(
    "change",
    [
        "UPDATE task SET archived = true WHERE id = :task",
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :project",
        "UPDATE project SET lifecycle_status = 'cancelled' WHERE id = :project",
        "UPDATE project SET archived = true WHERE id = :project",
    ],
    ids=["archived-task", "completed", "cancelled", "archived-project"],
)
async def test_closed_or_archived(app: FastAPI, world: World, change: str) -> None:
    card = await _new(await world.browser(app, "owner"))
    await run(world.engine, change, task=uuid.UUID(card["id"]), project=INTRANET)
    for name in ("owner", "admin"):
        result = await move(await world.browser(app, name), card, "done")
        assert (result.status, result.json()) == (403, FORBIDDEN), name
    assert (await task_row(world.engine, card["id"]))["workflow_state"] == "todo"


# AC10 (AC-04 C, AT-39): access loss and suspension apply at the next request
async def test_access_loss_applies_next_request(app: FastAPI, world: World) -> None:
    card = await _new(await world.browser(app, "owner"), RESEARCH)
    browser = await world.browser(app, "contributor")
    await run(world.engine, "DELETE FROM team_membership WHERE user_id = :u",
              u=world.users["contributor"])  # fmt: skip
    assert (await move(browser, card, "done")).status == 404
    owner = await world.browser(app, "owner")
    await run(world.engine, 'UPDATE "user" SET suspended = true WHERE id = :u',
              u=world.users["owner"])  # fmt: skip
    assert (await move(owner, card, "done")).status == 401


@pytest.mark.parametrize(
    "body",
    [
        {"status": "archived"},
        {"expected_workflow_revision": 0},
        {"expected_scope_revision": "x"},
        {"detail_revision": 1},
        {"title": "Changed"},
    ],
    ids=["bad-status", "zero-revision", "bad-scope", "detail", "title"],
)
async def test_move_validation(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    browser = await world.browser(app, "owner")
    card = await _new(browser)
    overrides = dict(body)
    result = await move(browser, card, overrides.pop("status", "done"), **overrides)
    assert result.status == 422
    assert column((await board(browser, INTRANET)).json(), "todo")["total"] == 1


async def test_move_on_row_written_outside_api(app: FastAPI, world: World) -> None:
    task_id = await insert_task(world.engine, PLATFORM, INTRANET, created_by=world.users["admin"])
    card = {"id": str(task_id), "workflow_revision": 1, "scope_revision": 1}
    result = await move(await world.browser(app, "owner"), card, "blocked")
    assert (result.status, result.json()["status"]) == (200, "blocked")
