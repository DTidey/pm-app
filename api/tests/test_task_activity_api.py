"""`GET /api/v1/tasks/{task_id}/activity` -- packet 019 AC12.

ACT-01 and AC-22 (C): current task readers read the authorised activity. Old team labels that
the reader cannot read now are redacted. No entry holds old text. Newest first (spec assumption).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI

from access_support import World, run
from detail_support import (
    DATA,
    ENTRY_FIELDS,
    ENTRY_KEYS,
    INTRANET,
    PLATFORM,
    RESEARCH,
    activity,
    assign,
    new_task,
    patch_task,
    unassign,
)
from task_support import INVALID_CURSOR, NOT_FOUND, move


def _actions(page: dict[str, Any]) -> list[str]:
    return [entry["action"] for entry in page["items"]]


# AC12: every action with exactly its keys, newest first, with names resolved at read time.
# No entry holds the title or the description, old or new.
async def test_every_action_newest_first(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Secret old title")
    card = (await move(owner, created, "in_progress")).json()
    body = {"title": "Secret new title", "description": "Secret text", "team_id": str(DATA)}
    assert (await patch_task(owner, card["id"], body, if_match=1)).status == 200
    await assign(owner, card["id"], world.users["contributor"])
    await unassign(owner, card["id"], world.users["contributor"])
    result = await activity(owner, card["id"])
    assert result.status == 200
    page = result.json()
    assert set(page) == {"items", "total", "next_cursor"}
    assert _actions(page) == [
        "task.assignee_removed",
        "task.assignee_added",
        "task.team_changed",
        "task.edited",
        "task.workflow_changed",
        "task.created",
    ]
    assert (page["total"], page["next_cursor"]) == (6, None)
    for entry in page["items"]:
        assert set(entry) == ENTRY_KEYS | ENTRY_FIELDS[entry["action"]], entry["action"]
        assert entry["actor"] == {"id": str(world.users["owner"]), "name": "Owner"}
    removed, added, team, edited, workflow, created_entry = page["items"]
    assert removed["assignee"]["name"] == added["assignee"]["name"] == "Contributor"
    assert team["from_team"] == {"id": str(PLATFORM), "name": "Platform"}
    assert team["to_team"] == {"id": str(DATA), "name": "Data"}
    assert edited["fields"] == ["title", "description"]
    assert (workflow["from_state"], workflow["to_state"]) == ("todo", "in_progress")
    assert created_entry["state"] == "todo"
    assert created_entry["project"]["name"] == "Intranet refresh"
    assert created_entry["project"]["display_id"].startswith("P-")
    assert b"Secret" not in result.body


# AC12 (ACT-01 "redact inaccessible references"): a team that the reader cannot read now shows
# as null fields. An administrator still reads its name.
async def test_hidden_team_is_redacted(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, team=DATA)
    await patch_task(admin, created["id"], {"team_id": str(PLATFORM)}, if_match=1)
    await run(world.engine, "UPDATE team SET retired = true WHERE id = :id", id=DATA)
    contributor = await world.browser(app, "contributor")
    seen = (await activity(contributor, created["id"])).json()["items"]
    assert seen[0]["from_team"] == {"id": None, "name": None}
    assert seen[0]["to_team"]["name"] == "Platform"
    assert seen[1]["team"] == {"id": None, "name": None}
    admin_view = (await activity(admin, created["id"])).json()["items"]
    assert admin_view[0]["from_team"]["name"] == "Data"


# AC12: an operational task has no project in its creation entry
async def test_operational_creation(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=None)
    (entry,) = (await activity(owner, created["id"])).json()["items"]
    assert entry["project"] is None
    assert entry["team"]["name"] == "Platform"


# AC12: the cursor pages through every entry once, newest first. A bad cursor and a cursor of
# another task give 400.
async def test_activity_pages(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner)
    other = await new_task(owner)
    for number in range(4):
        await patch_task(owner, created["id"], {"title": f"T{number}"}, if_match=number + 1)
    seen: list[str] = []
    query = "limit=2"
    while True:
        page = (await activity(owner, created["id"], query)).json()
        assert page["total"] == 5
        seen += [entry["id"] for entry in page["items"]]
        if page["next_cursor"] is None:
            break
        cursor = page["next_cursor"]
        query = f"limit=2&cursor={cursor}"
    full = [entry["id"] for entry in (await activity(owner, created["id"])).json()["items"]]
    assert seen == full
    assert len(set(seen)) == 5
    for task_id, bad in ((created["id"], "x"), (other["id"], cursor)):
        result = await activity(owner, task_id, f"cursor={bad}")
        assert (result.status, result.json()) == (400, INVALID_CURSOR)


# AC12 adversarial (AC-02, AC-22): a viewer, a Contributor without access to the restricted
# project and a missing task get the same 404
async def test_activity_not_readable(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    research = await new_task(owner, project=RESEARCH)
    open_task = await new_task(owner, project=INTRANET)
    viewer = await world.browser(app, "viewer")
    stranger = await world.browser(app, "stranger")
    answers = [
        await activity(viewer, open_task["id"]),
        await activity(stranger, research["id"]),
        await activity(owner, "019ae4c0-0000-7000-8000-00000000ffff"),
    ]
    assert {(result.status, result.body) for result in answers} == {
        (404, (await activity(owner, "019ae4c0-0000-7000-8000-00000000ffff")).body)
    }
    assert answers[0].json() == NOT_FOUND
