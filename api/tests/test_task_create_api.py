"""`POST /api/v1/tasks` -- packet 012 AC5.

TK-02, KX-06 (server part), AC-06, AC-07, AC-17, LIF-01, LIF-02 and AC-19 (C parts). AT-13 (C):
a new task starts in To Do with no assignee. AT-38 (C, part): viewers cannot create.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    FORBIDDEN,
    INVALID_REFERENCE,
    TASK_KEYS,
    create_task,
    post,
    task_row,
)

PLATFORM, DATA, LEGACY = team_id("Platform"), team_id("Data"), team_id("Legacy")
INTRANET, RESEARCH = project_id("Intranet refresh"), project_id("Research pipeline")
FINANCE, PRIVATE = project_id("Finance review"), project_id("Private budget")
OLD_PILOT = project_id("Old pilot")


async def _task_count(world: World) -> int:
    count: int = await value(world.engine, "SELECT count(*) FROM task")
    return count


# AC5 (AC-06, KX-06, AT-13): a Contributor or administrator who can view the project creates a
# task in To Do with a T- display ID. The answer has exactly the TaskView keys.
@pytest.mark.parametrize(
    ("name", "project"),
    [
        ("admin", PRIVATE),  # administrator, no grant needed
        ("owner", PRIVATE),  # owner of a restricted project
        ("contributor", RESEARCH),  # team grant through Platform
        ("stranger", INTRANET),  # organisation project, no relation
    ],
)
async def test_create_project_task(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    result = await create_task(await world.browser(app, name), DATA, project, "Draft the plan")
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == TASK_KEYS
    assert body["display_id"].startswith("T-")
    assert body["status"] == "todo"
    assert body["team"] == {"id": str(DATA), "name": "Data"}
    assert body["project"]["id"] == str(project)
    assert body["project"]["display_id"].startswith("P-")
    assert (body["detail_revision"], body["workflow_revision"], body["scope_revision"]) == (1, 1, 1)
    row = await task_row(world.engine, body["id"])
    assert (row["created_by"], row["updated_by"]) == (str(world.users[name]),) * 2
    assert row["project_board_rank"] and row["team_board_rank"]


# AC5 (DEC-26): display numbers come from their own sequence and never repeat
async def test_display_numbers_increase(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "owner")
    first = (await create_task(browser, PLATFORM, INTRANET, "One")).json()
    second = (await create_task(browser, PLATFORM, INTRANET, "Two")).json()
    assert int(second["display_id"][2:]) > int(first["display_id"][2:])


# AC5 (AC-07, AC-17): an operational task needs membership of the team or the administrator role
@pytest.mark.parametrize(
    ("name", "team", "status"),
    [
        ("contributor", PLATFORM, 201),  # member
        ("admin", DATA, 201),  # administrator, not a member
        ("stranger", PLATFORM, 403),  # not a member
        ("contributor", DATA, 403),  # member of another team
    ],
)
async def test_operational_task(
    app: FastAPI, world: World, name: str, team: uuid.UUID, status: int
) -> None:
    result = await create_task(await world.browser(app, name), team, None, "Rota")
    assert result.status == status, result.body
    if status == 201:
        assert result.json()["project"] is None
    else:
        assert result.json() == FORBIDDEN


# AC5 (AC-02, AT-38): Portfolio viewers create nothing, also with a grant (Finance review) or a
# team membership (Data). The role check comes first, so a bad reference also gives 403.
@pytest.mark.parametrize("name", ["viewer", "outsider"])
@pytest.mark.parametrize(
    ("team", "project"),
    [(DATA, FINANCE), (DATA, None), (DATA, INTRANET), (uuid.uuid7(), uuid.uuid7())],
)
async def test_viewer_cannot_create(
    app: FastAPI, world: World, name: str, team: uuid.UUID, project: uuid.UUID | None
) -> None:
    result = await create_task(await world.browser(app, name), team, project)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await _task_count(world) == 0


# AC5 adversarial (AC-03, POL-01): a project that the actor cannot see gives the same 422 body
# as a project that does not exist. Nothing is written.
@pytest.mark.parametrize(
    ("name", "project"),
    [
        ("stranger", RESEARCH),  # restricted, team grant to Platform only
        ("contributor", PRIVATE),  # restricted, no grant
        ("contributor", FINANCE),  # grant to the retired team Legacy opens nothing
        ("stranger", uuid.uuid7()),  # does not exist
    ],
)
async def test_adversarial_invisible_project_same_as_missing(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    result = await create_task(await world.browser(app, name), PLATFORM, project)
    assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    assert result.header("content-type") == "application/problem+json"
    assert await _task_count(world) == 0


# AC5 (01-work-management 5.1): a retired team cannot become the responsible team, also for an
# administrator, who can read retired teams. It gives the same body as a missing team.
@pytest.mark.parametrize("name", ["admin", "contributor"])
@pytest.mark.parametrize("team", [LEGACY, uuid.uuid7()], ids=["retired", "missing"])
async def test_retired_or_missing_team(
    app: FastAPI, world: World, name: str, team: uuid.UUID
) -> None:
    for project in (INTRANET, None):
        result = await create_task(await world.browser(app, name), team, project)
        assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    assert await _task_count(world) == 0


# AC5 (LIF-01, LIF-02, AC-19): no new task in a Completed, Cancelled or archived project, also
# for an administrator. On Hold is still open.
@pytest.mark.parametrize(
    ("status", "archived", "expected"),
    [
        ("completed", False, 403),
        ("cancelled", False, 403),
        ("active", True, 403),
        ("on_hold", False, 201),
        ("planned", False, 201),
    ],
)
async def test_lifecycle(
    app: FastAPI, world: World, status: str, archived: bool, expected: int
) -> None:
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = :s, archived = :a WHERE id = :id",
        s=status,
        a=archived,
        id=INTRANET,
    )
    for name in ("owner", "admin"):
        result = await create_task(await world.browser(app, name), PLATFORM, INTRANET)
        assert result.status == expected, (name, result.body)


# AC5 (LIF-02): the archived fixture project Old pilot is read-only for its owner too
async def test_archived_fixture_project(app: FastAPI, world: World) -> None:
    result = await create_task(await world.browser(app, "contributor"), PLATFORM, OLD_PILOT)
    assert (result.status, result.json()) == (403, FORBIDDEN)


# AC5 (KX-06, section 12.1): title and description bounds, and extra fields refused
@pytest.mark.parametrize(
    "body",
    [
        {"title": "  "},
        {"title": "x" * 251},
        {"title": "Ok", "description": "x" * 20001},
        {"title": "Ok", "team_id": "not-a-uuid"},
        {"title": "Ok", "status": "done"},
        {"title": "Ok", "project_board_rank": "a0"},
        {"title": "Ok", "display_number": 1},
    ],
    ids=["blank", "long-title", "long-description", "bad-team", "status", "rank", "number"],
)
async def test_validation(app: FastAPI, world: World, body: dict[str, object]) -> None:
    payload = {"team_id": str(PLATFORM), "project_id": str(INTRANET), **body}
    result = await post(await world.browser(app, "owner"), "/api/v1/tasks", payload)
    assert result.status == 422
    assert await _task_count(world) == 0


# AC5 (TK-02): a task without a responsible team is refused
async def test_team_required(app: FastAPI, world: World) -> None:
    body = {"title": "No team", "project_id": str(INTRANET)}
    result = await post(await world.browser(app, "owner"), "/api/v1/tasks", body)
    assert result.status == 422
    assert await _task_count(world) == 0


# AC5 (KX-06): a 250-character title is the limit, and it is kept as written
async def test_longest_title(app: FastAPI, world: World) -> None:
    title = "é" * 250
    result = await create_task(await world.browser(app, "owner"), PLATFORM, INTRANET, title)
    assert result.status == 201
    assert result.json()["title"] == title
