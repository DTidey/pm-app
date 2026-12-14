"""`PATCH /api/v1/tasks/{task_id}`: the general task update -- packet 019 AC3, AC4, AC5, AC14.

KX-07, D-05 and CON-01 (C): the detail revision in `If-Match`, a stale edit gives 409 with the
current state. ACT-01 (C): edit events without old text, team change events with both team IDs.
KX-04 (C): a team change enters the new team board at the bottom of its column. AC-15 (C): the
general update has no project field. AC-17 (C): re-teaming operational work. AT-28 (C).

Packet 049 (DEC-47.6) adds AT-98: the display ID stays after a team change.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.edit as edit_module
from access_support import World, run
from detail_support import (
    DATA,
    DETAIL_KEYS,
    IF_MATCH_REQUIRED,
    INTRANET,
    LEGACY,
    PLATFORM,
    events,
    new_task,
    patch_task,
    read_task,
)
from pm.modules.activity.service import record_task_activity
from search_support import hits
from task_support import (
    INVALID_REFERENCE,
    board,
    board_order,
    column,
    insert_task,
    move,
    task_row,
)

UNCHANGED_COLUMNS = ("workflow_revision", "scope_revision", "project_board_rank", "team_board_rank")


# AC3: title and description change, detail_revision + 1, the other revisions and both ranks stay,
# one task.edited event names the fields and holds no text
async def test_edit_title_and_description(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Old title")
    before = await task_row(world.engine, created["id"])
    editor = await world.browser(app, "contributor")
    body = {"title": "New title", "description": "New text"}
    result = await patch_task(editor, created["id"], body, if_match=1)
    assert result.status == 200, result.body
    assert set(result.json()) == DETAIL_KEYS
    assert result.header("etag") == '"2"'
    assert (result.json()["title"], result.json()["description"]) == ("New title", "New text")
    after = await task_row(world.engine, created["id"])
    assert after["detail_revision"] == 2
    assert after["updated_by"] == str(world.users["contributor"])
    for key in UNCHANGED_COLUMNS:
        assert after[key] == before[key], key
    edited = (await events(world.engine, created["id"]))[-1]
    assert edited["action"] == "task.edited"
    assert edited["details"] == {"fields": ["title", "description"]}
    assert edited["actor_id"] == str(world.users["contributor"])


# AC3: values equal to the stored ones change nothing and write nothing. description null clears
async def test_unchanged_values_and_clearing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Same")
    result = await patch_task(owner, created["id"], {"title": "Same", "description": None})
    assert result.status == 200
    assert result.json()["detail_revision"] == 1
    assert len(await events(world.engine, created["id"])) == 1  # the creation only
    described = await patch_task(owner, created["id"], {"description": "Some"}, if_match=1)
    cleared = await patch_task(owner, created["id"], {"description": None}, if_match=2)
    assert described.json()["description"] == "Some"
    assert cleared.json()["description"] is None
    assert [e["details"] for e in await events(world.engine, created["id"])][1:] == [
        {"fields": ["description"]},
        {"fields": ["description"]},
    ]


# AC4 (KX-04, CON-01): the team changes, detail and scope revisions + 1, the project rank stays,
# and the card enters the new team board at the bottom of its current column (Blocked)
async def test_team_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Moving team")
    card = (await move(owner, created, "blocked")).json()
    await insert_task(world.engine, DATA, None, title="Data first", state="blocked", rank="a5",
                      created_by=world.users["admin"])  # fmt: skip
    before = await task_row(world.engine, card["id"])
    result = await patch_task(owner, card["id"], {"team_id": str(DATA)}, if_match=1)
    assert result.status == 200, result.body
    assert result.json()["team"] == {"id": str(DATA), "name": "Data"}
    after = await task_row(world.engine, card["id"])
    assert (after["detail_revision"], after["scope_revision"]) == (2, 2)
    assert after["workflow_revision"] == before["workflow_revision"]
    assert after["project_board_rank"] == before["project_board_rank"]
    assert await board_order(world.engine, "team", DATA, "blocked") == ["Data first", "Moving team"]
    changed = (await events(world.engine, card["id"]))[-1]
    assert changed["action"] == "task.team_changed"
    assert changed["details"] == {"from_team_id": str(PLATFORM), "to_team_id": str(DATA)}


# AC4: one PATCH with a title and a team writes two events. The same team changes nothing.
async def test_title_and_team_two_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    same = await patch_task(owner, created["id"], {"team_id": str(PLATFORM)}, if_match=1)
    assert same.json()["detail_revision"] == 1
    body = {"title": "Both", "team_id": str(DATA)}
    assert (await patch_task(owner, created["id"], body, if_match=1)).status == 200
    actions = [event["action"] for event in await events(world.engine, created["id"])]
    assert actions == ["task.created", "task.edited", "task.team_changed"]


# AC4 adversarial: a missing team, a retired team and (for an administrator too) the same 422
@pytest.mark.parametrize("who", ["owner", "admin"])
@pytest.mark.parametrize("team", ["missing", "retired"])
async def test_unusable_team(app: FastAPI, world: World, who: str, team: str) -> None:
    browser = await world.browser(app, who)
    created = await new_task(browser)
    target = uuid.uuid7() if team == "missing" else LEGACY
    result = await patch_task(browser, created["id"], {"team_id": str(target)}, if_match=1)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    assert (await task_row(world.engine, created["id"]))["team_id"] == str(PLATFORM)


# AC4 (AC-17): re-teaming an operational task needs membership of the destination team. An
# administrator passes. A project task needs no membership of the new team.
async def test_operational_team_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    operational = await new_task(owner, project=None)
    denied = await patch_task(owner, operational["id"], {"team_id": str(DATA)}, if_match=1)
    assert denied.status == 403
    project_task = await new_task(owner)
    allowed = await patch_task(owner, project_task["id"], {"team_id": str(DATA)}, if_match=1)
    assert allowed.status == 200
    admin = await world.browser(app, "admin")
    moved = await patch_task(admin, operational["id"], {"team_id": str(DATA)}, if_match=1)
    assert moved.status == 200
    # The owner is not in Data: the operational task is no longer readable for them.
    assert (await read_task(owner, operational["id"])).status == 404


# AC5: a missing or malformed If-Match gives 428 and changes nothing
@pytest.mark.parametrize(
    "if_match",
    [None, "1", 'W/"1"', '"abc"', "*", '"1", "2"', '""', '"1234567890123456789"', '"-1"'],
)
async def test_if_match_required(app: FastAPI, world: World, if_match: str | None) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Kept")
    result = await patch_task(owner, created["id"], {"title": "Lost"}, if_match=if_match)
    assert (result.status, result.json()) == (428, IF_MATCH_REQUIRED)
    assert (await task_row(world.engine, created["id"]))["title"] == "Kept"


# AC5 (D-05, AT-28): a stale If-Match gives 409 with the current detail. Nothing changes.
async def test_stale_revision(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    first = await patch_task(owner, created["id"], {"title": "First"}, if_match=1)
    assert first.status == 200
    other = await world.browser(app, "contributor")
    stale = await patch_task(other, created["id"], {"title": "Second"}, if_match=1)
    assert stale.status == 409
    body = stale.json()
    assert set(body) == {"type", "title", "status", "current"}
    assert body["type"] == "revision_conflict"
    assert set(body["current"]) == DETAIL_KEYS
    assert (body["current"]["title"], body["current"]["detail_revision"]) == ("First", 2)
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["detail_revision"]) == ("First", 2)
    assert len(await events(world.engine, created["id"])) == 2


# AC5: an empty body and invalid values give 422. Packet 043 (AT-18): `project_id` is now a field
# of the general update with the AC-15 checks, so only a malformed value or a body that also
# changes the team gives 422 here (test_project_link_api.py has the link cases).
@pytest.mark.parametrize(
    "body",
    [
        {"project_id": "not-a-uuid"},
        {"team_id": str(DATA), "project_id": None},
        {},
        {"title": " "},
        {"title": None},
        {"title": "x" * 251},
        {"team_id": None},
        {"description": "x" * 20001},
        {"detail_revision": 5},
    ],
)
async def test_invalid_body(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Kept")
    before = await task_row(world.engine, created["id"])
    result = await patch_task(owner, created["id"], body, if_match=1)
    assert result.status == 422
    assert await task_row(world.engine, created["id"]) == before


# AC3: an edit of a task whose team is retired is allowed (only a new team must be usable)
async def test_edit_task_of_retired_team(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, team=DATA)
    await run(world.engine, "UPDATE team SET retired = true WHERE id = :id", id=DATA)
    result = await patch_task(admin, created["id"], {"title": "Still editable"}, if_match=1)
    assert result.status == 200


# AC14 (ACT-01 atomicity): a failure after the task write and the event write keeps neither
async def test_edit_is_atomic(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    async def fail_after(*args: Any, **kwargs: Any) -> Any:
        await record_task_activity(*args, **kwargs)
        raise RuntimeError("after the writes")

    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Kept")
    monkeypatch.setattr(edit_module, "record_task_activity", fail_after)
    with pytest.raises(RuntimeError):
        await patch_task(owner, created["id"], {"title": "Lost"}, if_match=1)
    row = await task_row(world.engine, created["id"])
    assert (row["title"], row["detail_revision"]) == ("Kept", 1)
    assert len(await events(world.engine, created["id"])) == 1


# Packet 049 AC5 (KX-02, FND-01, AT-98): the display ID stays after a team change and after a
# change back. The detail, the card and an exact ID search show the same task with the same ID.
# The next task gets the next number, so the team changes took no number from the sequence.
async def test_display_id_stays_after_team_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Keeps its ID")
    display_id = created["display_id"]
    number = (await task_row(world.engine, created["id"]))["display_number"]
    for revision, team in enumerate((DATA, PLATFORM), start=1):
        result = await patch_task(owner, created["id"], {"team_id": str(team)}, if_match=revision)
        assert result.status == 200, result.body
        assert result.json()["team"]["id"] == str(team)
        assert result.json()["display_id"] == display_id
        assert (await read_task(owner, created["id"])).json()["display_id"] == display_id
        row = await task_row(world.engine, created["id"])
        assert (row["team_id"], row["display_number"]) == (str(team), number)
        (card,) = column((await board(owner, INTRANET)).json(), "todo")["items"]
        assert (card["id"], card["display_id"]) == (created["id"], display_id)
        assert await hits(owner, display_id) == [(created["id"], display_id)]
    later = await new_task(owner, title="Later")  # no other task is created in this test
    assert (await task_row(world.engine, later["id"]))["display_number"] == number + 1
