"""Team create, update and retire -- packet 018 AC6, AC7, AC8.

AC-16 (C): administrators manage teams. DEC-32.1 and DEC-33 (C): retiring a team is an access
change and removes access through the team at the next request. 01-work-management, section 5.1
(C, BK-02): reassign outstanding work before final retirement. AT-24 (C part).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, names, run, value
from admin_support import DATA, LEGACY, PLATFORM, TEAM_KEYS, audit_rows, revision, send
from pm.operator.access_fixture import project_id
from task_support import NOT_FOUND, insert_task

TEAM_NAME_TAKEN = {
    "type": "team_name_taken",
    "title": "A team with this name exists.",
    "status": 409,
}
TEAM_RETIRED = {"type": "team_retired", "title": "The team is retired.", "status": 409}
OUTSTANDING = {
    "type": "team_has_outstanding_work",
    "title": "The team has outstanding tasks.",
    "status": 409,
}


async def _create(app: FastAPI, world: World, body: dict[str, Any]) -> Any:
    return await send(await world.browser(app, "admin"), "POST", "/api/v1/teams", body)


async def _update(app: FastAPI, world: World, team: uuid.UUID, body: dict[str, Any]) -> Any:
    return await send(await world.browser(app, "admin"), "PATCH", f"/api/v1/teams/{team}", body)


async def _retire(app: FastAPI, world: World, team: uuid.UUID) -> Any:
    return await send(await world.browser(app, "admin"), "POST", f"/api/v1/teams/{team}/retire")


# AC6: 201 with TeamView and Location, one audit row without a target user, no revision change.
# Contributors and viewers see the new team at the next request.
async def test_create_team(app: FastAPI, world: World) -> None:
    before = await revision(world.engine)
    result = await _create(app, world, {"name": "Research", "description": "Lab work."})
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == TEAM_KEYS
    assert (body["name"], body["description"], body["retired"]) == ("Research", "Lab work.", False)
    assert result.header("location") == f"/api/v1/teams/{body['id']}"
    assert await revision(world.engine) == before
    (row,) = await audit_rows(world.engine)
    assert (row["action"], row["target_user_id"]) == ("team.created", None)
    assert row["details"] == {"team_id": body["id"], "name": "Research", "description": "Lab work."}
    for name in ("contributor", "viewer"):
        listed = (await get(await world.browser(app, name), "/api/v1/teams")).json()
        assert "Research" in names(listed), name
    creator = await value(world.engine, "SELECT created_by FROM team WHERE id = :id", id=body["id"])
    assert creator == world.users["admin"]


# AC6: the description is optional. A 100-character name is allowed.
async def test_create_minimal_and_longest(app: FastAPI, world: World) -> None:
    result = await _create(app, world, {"name": "x" * 100})
    assert (result.status, result.json()["description"]) == (201, None)


# AC6: a name that matches another team, also a retired team, ignoring case and outer spaces
@pytest.mark.parametrize("name", ["Platform", "platform", "  DATA  ", "legacy"])
async def test_create_duplicate_name(app: FastAPI, world: World, name: str) -> None:
    result = await _create(app, world, {"name": name})
    assert (result.status, result.json()) == (409, TEAM_NAME_TAKEN)
    assert await value(world.engine, "SELECT count(*) FROM team") == 3
    assert await audit_rows(world.engine) == []


# AC6: validation failures give 422 and write nothing
@pytest.mark.parametrize(
    "body",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 101},
        {"name": "a\x00b"},
        {"name": "\ud800"},
        {"name": "Extra", "members": []},
        {"name": "Long", "description": "x" * 20001},
        {"description": "No name"},
        {"name": None},
    ],
    ids=[
        "empty",
        "blank",
        "long",
        "nul",
        "surrogate",
        "extra",
        "long-description",
        "no-name",
        "null-name",
    ],  # fmt: skip
)
async def test_create_validation(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    result = await _create(app, world, body)
    assert result.status == 422, result.body
    assert await value(world.engine, "SELECT count(*) FROM team") == 3


# AC7: rename and description change, one audit row with the old and new values, no revision
# change. A null description clears it.
async def test_update_team(app: FastAPI, world: World) -> None:
    before = await revision(world.engine)
    result = await _update(app, world, DATA, {"name": "Data science", "description": "Models."})
    assert result.status == 200, result.body
    assert (result.json()["name"], result.json()["description"]) == ("Data science", "Models.")
    cleared = await _update(app, world, DATA, {"description": None})
    assert (cleared.json()["name"], cleared.json()["description"]) == ("Data science", None)
    assert await revision(world.engine) == before
    first, second = await audit_rows(world.engine)
    assert first["action"] == second["action"] == "team.updated"
    assert first["target_user_id"] is None
    assert first["details"] == {
        "team_id": str(DATA),
        "changes": {
            "name": {"from": "Data", "to": "Data science"},
            "description": {"from": None, "to": "Models."},
        },
    }
    assert second["details"]["changes"] == {"description": {"from": "Models.", "to": None}}


# AC7: a change of letter case of the own name is allowed. The same values change nothing.
async def test_update_own_name(app: FastAPI, world: World) -> None:
    result = await _update(app, world, DATA, {"name": "DATA"})
    assert (result.status, result.json()["name"]) == (200, "DATA")
    again = await _update(app, world, DATA, {"name": "DATA", "description": None})
    assert again.status == 200
    assert len(await audit_rows(world.engine)) == 1


# AC7: the name of another team gives 409. An empty body, a null name and an extra field give
# 422. An unknown team gives 404. Nothing changes.
async def test_update_errors(app: FastAPI, world: World) -> None:
    taken = await _update(app, world, DATA, {"name": " platform"})
    assert (taken.status, taken.json()) == (409, TEAM_NAME_TAKEN)
    for body in ({}, {"name": None}, {"name": "Ok", "retired": True}, {"name": "  "}):
        assert (await _update(app, world, DATA, body)).status == 422, body
    missing = await _update(app, world, uuid.uuid7(), {"name": "Ghost"})
    assert (missing.status, missing.json()) == (404, NOT_FOUND)
    assert await value(world.engine, "SELECT name FROM team WHERE id = :id", id=DATA) == "Data"
    assert await audit_rows(world.engine) == []


# AC7: an administrator can rename a retired team. It stays retired.
async def test_rename_retired_team(app: FastAPI, world: World) -> None:
    result = await _update(app, world, LEGACY, {"name": "Legacy (old)"})
    assert (result.status, result.json()["retired"]) == (200, True)


# AC8 (DEC-32.1, DEC-33, AT-24 C part): retirement increments the revision, writes one audit row
# and removes access through the team at the next request
async def test_retire_team(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    research = project_id("Research pipeline")  # restricted, granted to Platform
    assert (await get(contributor, f"/api/v1/projects/{research}")).status == 200
    before = await revision(world.engine)
    result = await _retire(app, world, PLATFORM)
    assert (result.status, result.json()["retired"]) == (200, True)
    assert await revision(world.engine) == before + 1
    (row,) = await audit_rows(world.engine)
    assert (row["action"], row["target_user_id"]) == ("team.retired", None)
    assert row["details"] == {"team_id": str(PLATFORM)}
    assert (await get(contributor, f"/api/v1/projects/{research}")).status == 404
    assert (await get(contributor, f"/api/v1/teams/{PLATFORM}")).status == 404
    assert PLATFORM not in (await world.actor("contributor")).team_ids


# AC8: a retired team cannot be retired again
async def test_retire_twice(app: FastAPI, world: World) -> None:
    before = await revision(world.engine)
    result = await _retire(app, world, LEGACY)
    assert (result.status, result.json()) == (409, TEAM_RETIRED)
    assert (await revision(world.engine), await audit_rows(world.engine)) == (before, [])


# AC8 (01-work-management 5.1, C): a team with an outstanding task stays active. Done and
# archived tasks are not outstanding, so the team then retires.
@pytest.mark.parametrize("state", ["todo", "in_progress", "blocked"])
async def test_retire_with_outstanding_work(app: FastAPI, world: World, state: str) -> None:
    admin = world.users["admin"]
    task = await insert_task(world.engine, DATA, None, state=state, created_by=admin)
    await insert_task(world.engine, DATA, None, state="done", created_by=admin)
    before = await revision(world.engine)
    result = await _retire(app, world, DATA)
    assert (result.status, result.json()) == (409, OUTSTANDING)
    assert await value(world.engine, "SELECT retired FROM team WHERE id = :id", id=DATA) is False
    assert (await revision(world.engine), await audit_rows(world.engine)) == (before, [])
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id", id=task)
    assert (await _retire(app, world, DATA)).status == 200


# AC8: an unknown team gives the 404 body
async def test_retire_unknown(app: FastAPI, world: World) -> None:
    result = await _retire(app, world, uuid.uuid7())
    assert (result.status, result.json()) == (404, NOT_FOUND)
