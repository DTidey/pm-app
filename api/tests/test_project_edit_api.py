"""`PATCH /api/v1/projects/{project_id}` -- packet 150 AC1-AC9.

I4-01 of spec 147, section a. AC-10 (C): only the owner with the Contributor role and
administrators edit the project fields. PR-02 (C): the standard fields. PR-03 (C), AT-03, AT-51:
the status changes only when the edit names it. D-05, CON-01: `If-Match` on `project.revision`
(AT-28). AT-38 (C): a Portfolio viewer cannot edit. DEC-62.12: one project history entry.
Spec 147 section h: one `project.changed` outbox row and no client frame.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from asgi_client import Result
from detail_support import INTRANET, OLD_PILOT, PLATFORM, PRIVATE, RESEARCH
from identity_support import Browser
from outbox_support import highest_pos, outbox_after
from pm.live.enums import EventType
from pm.live.fanout import event_frames, safe_event_frames
from pm.live.outbox import admissible
from pm.operator.access_fixture import project_id
from task_support import FORBIDDEN, NOT_FOUND, create_task, move, write_headers

FINANCE = project_id("Finance review")
DATES_NOT_VALID = {
    "type": "project_dates_not_valid",
    "title": "The target date cannot be before the start date.",
    "status": 422,
}


async def patch_project(
    browser: Browser, project: uuid.UUID | str, body: dict[str, Any], if_match: str | int | None = 1
) -> Result:
    """PATCH with `If-Match: "<n>"` for an int, the raw value for a string, none for None."""
    headers = write_headers(browser)
    if isinstance(if_match, int):
        headers["if-match"] = f'"{if_match}"'
    elif if_match is not None:
        headers["if-match"] = if_match
    encoded = json.dumps(body).encode()
    return await browser.send("PATCH", f"/api/v1/projects/{project}", headers=headers, body=encoded)


async def project_row(world: World, project: uuid.UUID) -> dict[str, Any]:
    row: dict[str, Any] = await value(
        world.engine, "SELECT row_to_json(p) FROM project p WHERE id = :id", id=project
    )
    return row


async def history(world: World, project: uuid.UUID) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('id', id, 'action', action, 'audience',"
        " audience, 'actor_id', actor_id, 'task_id', task_id, 'details', details) ORDER BY id),"
        " '[]') FROM activity WHERE project_id = :id AND action LIKE 'project.%'",
        id=project,
    )
    return rows


async def disclosure(world: World) -> int:
    return int(await value(world.engine, "SELECT value FROM disclosure_revision"))


async def assert_unchanged(
    world: World, project: uuid.UUID, before: dict[str, Any], pos: int
) -> None:
    """Nothing changed: the project row, no history entry and no outbox row."""
    assert await project_row(world, project) == before
    assert await history(world, project) == []
    assert await outbox_after(world.engine, pos) == []


# AC1 (AT-02, PR-02): the owner edits every standard field. The answer is the manager view with
# the new revision in the body and the ETag. The owner and the visibility stay
async def test_owner_edits_fields(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    fields = {
        "name": "Intranet relaunch",
        "description": "New scope.",
        "start_date": "2027-01-04",
        "target_date": "2027-06-30",
        "priority": "high",
        "lifecycle_status": "on_hold",
    }
    result = await patch_project(owner, INTRANET, fields)
    assert result.status == 200, result.body
    body = result.json()
    assert {key: body[key] for key in fields} == fields
    assert (body["revision"], result.header("etag")) == (2, '"2"')
    assert body["owner"]["id"] == str(world.users["owner"])
    assert body["visibility"] == "organisation" and body["archived"] is False
    row = await project_row(world, INTRANET)
    assert {key: row[key] for key in fields} == fields
    assert row["updated_by"] == str(world.users["owner"])
    read = (await get(owner, f"/api/v1/projects/{INTRANET}")).json()
    assert read == body


# AC1: only the named fields change
async def test_only_named_fields_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    before = await project_row(world, INTRANET)
    result = await patch_project(owner, INTRANET, {"priority": "low"})
    assert result.status == 200, result.body
    after = await project_row(world, INTRANET)
    changed = {key for key in after if after[key] != before[key]}
    assert changed == {"priority", "revision", "updated_at", "updated_by"}
    assert after["updated_by"] == str(world.users["owner"])


# AC1: a body that changes nothing, empty or with the stored values, returns the project. No
# revision, no history entry and no event
@pytest.mark.parametrize(
    "body", [{}, {"name": "Intranet refresh", "lifecycle_status": "active", "description": None}]
)
async def test_unchanged_body_writes_nothing(
    app: FastAPI, world: World, body: dict[str, Any]
) -> None:
    owner = await world.browser(app, "owner")
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    result = await patch_project(owner, INTRANET, body)
    assert result.status == 200, result.body
    assert (result.json()["revision"], result.header("etag")) == (1, '"1"')
    await assert_unchanged(world, INTRANET, before, pos)


# AC2 (AC-10, AT-02): the owner and administrators edit. An administrator edits a project that
# another user owns, and a restricted project. The owner does not change
@pytest.mark.parametrize(
    ("name", "project", "owner"),
    [("owner", INTRANET, "owner"), ("admin", INTRANET, "owner"), ("admin", FINANCE, "admin")],
)
async def test_at02_managers_edit(
    app: FastAPI, world: World, name: str, project: uuid.UUID, owner: str
) -> None:
    browser = await world.browser(app, name)
    result = await patch_project(browser, project, {"name": "Renamed"})
    assert result.status == 200, result.body
    assert result.json()["name"] == "Renamed"
    assert (await project_row(world, project))["owner_id"] == str(world.users[owner])


# AC2 (AT-38, AC-02, AC-10): a Portfolio viewer and a Contributor who is not the owner get 403 on
# a readable project. A user who cannot read the project gets the 404 of a missing project.
# Nothing changes
@pytest.mark.parametrize(
    ("name", "project", "expected"),
    [
        ("viewer", INTRANET, FORBIDDEN),
        ("outsider", INTRANET, FORBIDDEN),
        ("viewer", FINANCE, FORBIDDEN),
        ("contributor", INTRANET, FORBIDDEN),
        ("contributor", RESEARCH, FORBIDDEN),
        ("contributor", PRIVATE, NOT_FOUND),
        ("viewer", PRIVATE, NOT_FOUND),
        ("stranger", RESEARCH, NOT_FOUND),
    ],
)
async def test_at38_denials(
    app: FastAPI, world: World, name: str, project: uuid.UUID, expected: dict[str, Any]
) -> None:
    browser = await world.browser(app, name)
    before, pos = await project_row(world, project), await highest_pos(world.engine)
    result = await patch_project(browser, project, {"name": "Taken", "lifecycle_status": "active"})
    assert (result.status, result.json()) == (expected["status"], expected)
    await assert_unchanged(world, project, before, pos)


# The manager-view keys that a 409 body holds under `current`. A denial body holds none of them
MANAGER_KEYS = {"current", "grants", "owner", "revision", "task_counts", "name", "visibility"}


def assert_denial_body(result: Result, expected: dict[str, Any], project: uuid.UUID) -> None:
    """The plain denial body: no `current` project, no grant and no other manager-view field."""
    body = result.json()
    assert (result.status, body) == (expected["status"], expected)
    assert not MANAGER_KEYS & set(body)
    assert str(project) not in result.body.decode()


# AC2, AC4 adversarial (AT-38, AC-10, CON-01): the access check runs before the revision check.
# A denied user who sends a stale `If-Match` gets the 403 or 404, never the 409 with the manager
# view and its grants. Nothing changes
@pytest.mark.parametrize(
    ("name", "project", "expected"),
    [
        ("viewer", INTRANET, FORBIDDEN),
        ("outsider", INTRANET, FORBIDDEN),
        ("contributor", INTRANET, FORBIDDEN),
        ("viewer", FINANCE, FORBIDDEN),
        ("contributor", PRIVATE, NOT_FOUND),
        ("stranger", RESEARCH, NOT_FOUND),
    ],
)
async def test_at38_denials_with_stale_revision(
    app: FastAPI, world: World, name: str, project: uuid.UUID, expected: dict[str, Any]
) -> None:
    browser = await world.browser(app, name)
    before, pos = await project_row(world, project), await highest_pos(world.engine)
    result = await patch_project(browser, project, {"name": "Taken"}, if_match=7)
    assert_denial_body(result, expected, project)
    await assert_unchanged(world, project, before, pos)


# AC2 adversarial: a missing project gets the same 404 body as an unreadable one
async def test_missing_project_not_found(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    result = await patch_project(admin, uuid.uuid7(), {"name": "Ghost"})
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC2 (LIF-02, LIF-03 "Edit project information"): an archived project refuses the edit, for its
# owner and for an administrator
@pytest.mark.parametrize("name", ["contributor", "admin"])
async def test_archived_project_refused(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    before, pos = await project_row(world, OLD_PILOT), await highest_pos(world.engine)
    result = await patch_project(browser, OLD_PILOT, {"lifecycle_status": "active"})
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_unchanged(world, OLD_PILOT, before, pos)


# AC2, AC4 adversarial (LIF-03): the archived refusal comes before the revision check. A stale
# `If-Match` on an archived project gets 403, not 409
@pytest.mark.parametrize("name", ["contributor", "admin"])
async def test_archived_refused_with_stale_revision(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    before, pos = await project_row(world, OLD_PILOT), await highest_pos(world.engine)
    result = await patch_project(browser, OLD_PILOT, {"name": "Revived"}, if_match=7)
    assert_denial_body(result, FORBIDDEN, OLD_PILOT)
    await assert_unchanged(world, OLD_PILOT, before, pos)


# AC2 (LIF-03): a Closed project allows the edit, including reopening
async def test_closed_project_edit_allowed(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    closed = await patch_project(owner, INTRANET, {"lifecycle_status": "cancelled"})
    assert closed.status == 200, closed.body
    renamed = await patch_project(owner, INTRANET, {"name": "Intranet v2"}, if_match=2)
    assert renamed.status == 200, renamed.body
    reopened = await patch_project(owner, INTRANET, {"lifecycle_status": "planned"}, if_match=3)
    assert reopened.status == 200, reopened.body
    assert (reopened.json()["lifecycle_status"], reopened.json()["revision"]) == ("planned", 4)


# AC3 (AC-28, AT-39 P part): the fresh actor decides. An owner downgraded to Portfolio viewer
# gets 403 on the next request. A suspended owner loses the session: 401
async def test_downgraded_owner_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["owner"],
    )
    result = await patch_project(owner, INTRANET, {"name": "Downgraded"})
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'contributor', suspended = true WHERE id = :id",
        id=world.users["owner"],
    )
    result = await patch_project(owner, INTRANET, {"name": "Suspended"})
    assert result.status == 401, result.body  # the session ends with the suspension
    assert (await project_row(world, INTRANET))["name"] == "Intranet refresh"


# AC3, AC4 adversarial (AC-28): the downgraded owner with a stale `If-Match` gets 403, not the
# 409 with the manager view. Nothing changes
async def test_downgraded_owner_refused_with_stale_revision(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["owner"],
    )
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    result = await patch_project(owner, INTRANET, {"name": "Downgraded"}, if_match=7)
    assert_denial_body(result, FORBIDDEN, INTRANET)
    await assert_unchanged(world, INTRANET, before, pos)


# AC4 (CON-01): a missing or malformed `If-Match` gets 428, and nothing changes
@pytest.mark.parametrize("if_match", [None, "1", 'W/"1"', '"x"', '"1", "2"', "*"])
async def test_if_match_required(app: FastAPI, world: World, if_match: str | None) -> None:
    owner = await world.browser(app, "owner")
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    result = await patch_project(owner, INTRANET, {"name": "No tag"}, if_match=if_match)
    assert (result.status, result.json()["type"]) == (428, "if_match_required")
    await assert_unchanged(world, INTRANET, before, pos)


# AC4 (AT-28, D-05): two editors of revision 1. The first save wins. The second gets 409 with the
# current project, and none of its changes commit
async def test_at28_stale_revision(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    first = await patch_project(owner, INTRANET, {"name": "First"})
    assert first.status == 200, first.body
    pos = await highest_pos(world.engine)
    stale = await patch_project(admin, INTRANET, {"name": "Second", "priority": "low"})
    assert stale.status == 409, stale.body
    problem = stale.json()
    assert problem["type"] == "revision_conflict"
    assert (problem["current"]["name"], problem["current"]["revision"]) == ("First", 2)
    assert set(problem["current"]) >= {"grants", "revision", "task_counts"}
    row = await project_row(world, INTRANET)
    assert (row["name"], row["priority"], row["revision"]) == ("First", "medium", 2)
    assert await outbox_after(world.engine, pos) == []
    assert len(await history(world, INTRANET)) == 1


# AC4 adversarial: a revision ahead of the stored one is stale too
async def test_future_revision_conflict(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await patch_project(owner, INTRANET, {"name": "Ahead"}, if_match=7)
    assert (result.status, result.json()["type"]) == (409, "revision_conflict")


# AC5 (spec 147 section a, DEC-62.4): the owner, visibility, the archive flag, the RAG rating,
# grants, custom values and every other key have their own routes or none. 422, nothing changes
@pytest.mark.parametrize(
    "extra",
    [
        {"owner_id": "00000000-0000-7000-8000-000000000001"},
        {"visibility": "restricted"},
        {"archived": True},
        {"rag": "red"},
        {"rag_reason": "Late"},
        {"grants": []},
        {"custom_values": {}},
        {"revision": 9},
        {"display_id": "P-1"},
        {"task_counts": {"todo": 1}},
    ],
)
async def test_extra_fields_refused(app: FastAPI, world: World, extra: dict[str, Any]) -> None:
    admin = await world.browser(app, "admin")
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    result = await patch_project(admin, INTRANET, {"name": "Extra", **extra})
    assert result.status == 422, result.body
    assert "detail" in result.json()
    await assert_unchanged(world, INTRANET, before, pos)


# AC5 adversarial: the body check comes before the revision check. A refused field or a limit
# with a stale `If-Match` gets 422, not 409 with the manager view
@pytest.mark.parametrize("body", [{"name": "Extra", "visibility": "restricted"}, {"name": ""}])
async def test_refused_body_with_stale_revision(
    app: FastAPI, world: World, body: dict[str, Any]
) -> None:
    admin = await world.browser(app, "admin")
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    result = await patch_project(admin, INTRANET, body, if_match=7)
    assert result.status == 422, result.body
    assert "current" not in result.json()
    await assert_unchanged(world, INTRANET, before, pos)


# AC5 (PR-02, DEC-62.11, 01 section 12.1): a blank or null name, a name over 200 characters, a
# description over 20,000 characters, a null priority or status and unknown values get 422.
# Nothing is truncated
@pytest.mark.parametrize(
    "body",
    [
        {"name": ""},
        {"name": "   "},
        {"name": None},
        {"name": "n" * 201},
        {"description": "d" * 20001},
        {"priority": None},
        {"priority": "urgent"},
        {"lifecycle_status": None},
        {"lifecycle_status": "closed"},
        {"start_date": "2027-02-30"},
        {"name": "Bad \ud800"},
    ],
)
async def test_limits_refused(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    result = await patch_project(owner, INTRANET, body)
    assert result.status == 422, result.body
    await assert_unchanged(world, INTRANET, before, pos)


# AC5: the limits themselves are accepted and stored in full
async def test_limits_accepted_in_full(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    body = {"name": "n" * 200, "description": "d" * 20000}
    result = await patch_project(owner, INTRANET, body)
    assert result.status == 200, result.body
    row = await project_row(world, INTRANET)
    assert (len(row["name"]), len(row["description"])) == (200, 20000)


# AC6 (PR-02): a target before the start, in the body or against a stored date, gets 422
# `project_dates_not_valid`. Nothing changes
async def test_dates_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    pos = await highest_pos(world.engine)
    both = await patch_project(
        owner, INTRANET, {"start_date": "2027-02-01", "target_date": "2027-01-31"}
    )
    assert (both.status, both.json()) == (422, DATES_NOT_VALID)
    start = await patch_project(owner, INTRANET, {"start_date": "2027-02-01"})
    assert start.status == 200, start.body
    before, pos = await project_row(world, INTRANET), await highest_pos(world.engine)
    target = await patch_project(owner, INTRANET, {"target_date": "2027-01-31"}, if_match=2)
    assert (target.status, target.json()) == (422, DATES_NOT_VALID)
    assert await project_row(world, INTRANET) == before
    assert await outbox_after(world.engine, pos) == []
    same_day = await patch_project(owner, INTRANET, {"target_date": "2027-02-01"}, if_match=2)
    assert same_day.status == 200, same_day.body


# AC6: null clears a date and the description. Clearing the start allows an earlier target
async def test_null_clears_dates(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    body = {"start_date": "2027-02-01", "target_date": "2027-03-01", "description": "Text"}
    assert (await patch_project(owner, INTRANET, body)).status == 200
    cleared = await patch_project(
        owner, INTRANET, {"start_date": None, "target_date": "2027-01-01"}, if_match=2
    )
    assert cleared.status == 200, cleared.body
    assert (cleared.json()["start_date"], cleared.json()["target_date"]) == (None, "2027-01-01")
    result = await patch_project(owner, INTRANET, {"target_date": None, "description": None}, 3)
    assert result.status == 200, result.body
    assert (result.json()["target_date"], result.json()["description"]) == (None, None)


async def _tasks_in_every_column(app: FastAPI, world: World) -> list[dict[str, Any]]:
    owner = await world.browser(app, "owner")
    cards = []
    for state in ("todo", "in_progress", "blocked", "done"):
        created = await create_task(owner, PLATFORM, INTRANET, f"Task {state}")
        assert created.status == 201, created.body
        card = created.json()
        if state != "todo":
            moved = await move(owner, card, state)
            assert moved.status == 200, moved.body
            card = moved.json()
        cards.append(card)
    return cards


def _listed(page: dict[str, Any], project: uuid.UUID) -> dict[str, Any]:
    found: list[dict[str, Any]] = [item for item in page["items"] if item["id"] == str(project)]
    (only,) = found
    return only


# AC7 (AT-03, PR-03): the project list shows the manual status and the four counts. Finishing all
# tasks does not change the status. Only the edit changes it
async def test_at03_task_completion_keeps_status(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    cards = await _tasks_in_every_column(app, world)
    listed = _listed((await get(owner, "/api/v1/projects")).json(), INTRANET)
    expected = {"todo": 1, "in_progress": 1, "blocked": 1, "done": 1}
    assert (listed["lifecycle_status"], listed["task_counts"]) == ("active", expected)
    for card in cards[:3]:
        assert (await move(owner, card, "done")).status == 200
    listed = _listed((await get(owner, "/api/v1/projects")).json(), INTRANET)
    done = {"todo": 0, "in_progress": 0, "blocked": 0, "done": 4}
    assert (listed["lifecycle_status"], listed["task_counts"]) == ("active", done)
    assert (await project_row(world, INTRANET))["revision"] == 1
    result = await patch_project(owner, INTRANET, {"lifecycle_status": "completed"})
    assert result.status == 200, result.body
    viewer = await world.browser(app, "viewer")
    listed = _listed((await get(viewer, "/api/v1/projects")).json(), INTRANET)
    assert (listed["lifecycle_status"], listed["task_counts"]) == ("completed", done)


# AC7 (AT-51, PR-02): exactly the five manual statuses, each set only by the edit
async def test_at51_five_statuses(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = 1
    for status in ("planned", "on_hold", "completed", "cancelled", "active"):
        result = await patch_project(owner, INTRANET, {"lifecycle_status": status}, revision)
        assert result.status == 200, result.body
        assert result.json()["lifecycle_status"] == status
        revision += 1


# AC7 (LIF-01): closing and reopening a project never changes the state or a revision of a task
async def test_lif01_reopen_keeps_task_states(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await _tasks_in_every_column(app, world)
    tasks_sql = (
        "SELECT json_agg(json_build_object('id', id, 'state', workflow_state, 'w',"
        " workflow_revision, 'd', detail_revision, 's', scope_revision) ORDER BY id)"
        " FROM task WHERE project_id = :id"
    )
    before = await value(world.engine, tasks_sql, id=INTRANET)
    closed = await patch_project(owner, INTRANET, {"lifecycle_status": "completed"})
    assert closed.status == 200, closed.body
    reopened = await patch_project(owner, INTRANET, {"lifecycle_status": "active"}, if_match=2)
    assert reopened.status == 200, reopened.body
    assert await value(world.engine, tasks_sql, id=INTRANET) == before


# AC8 (DEC-62.12, ACT-01): one entry for each edit with the audience of the owner and
# administrators and no task. A status change is `project.lifecycle_changed`, otherwise
# `project.edited`. The details hold key names and statuses, never text. Earlier entries stay
async def test_history_entries(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    secret = "Secret relaunch name"
    assert (
        await patch_project(owner, INTRANET, {"name": secret, "description": "x"})
    ).status == 200
    (first,) = await history(world, INTRANET)
    body = {"lifecycle_status": "completed", "target_date": "2027-03-31", "priority": "medium"}
    assert (await patch_project(admin, INTRANET, body, if_match=2)).status == 200
    entries = await history(world, INTRANET)
    assert entries[0] == first
    common = {"audience": "project_owner_and_administrators", "task_id": None}
    assert entries == [
        {
            **common,
            "id": first["id"],
            "action": "project.edited",
            "actor_id": str(world.users["owner"]),
            "details": {"fields": ["name", "description"]},
        },
        {
            **common,
            "id": entries[1]["id"],
            "action": "project.lifecycle_changed",
            "actor_id": str(world.users["admin"]),
            "details": {
                "fields": ["target_date", "lifecycle_status"],
                "from_status": "active",
                "to_status": "completed",
            },
        },
    ]
    assert secret not in json.dumps(entries)


# AC9 (spec 147 section h): one `project.changed` row with exactly `project_id`, `change` and
# `changed_keys`. The edit is no access change: no `access.changed`, the disclosure revision
# stays (DEC-62.4)
async def test_outbox_event(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    body = {"lifecycle_status": "on_hold", "name": "Paused"}
    assert (await patch_project(owner, INTRANET, body)).status == 200
    rows = await outbox_after(world.engine, pos)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        (
            "project.changed",
            {
                "project_id": str(INTRANET),
                "change": "detail",
                "changed_keys": ["name", "lifecycle_status"],
            },
        )
    ]
    assert await disclosure(world) == revision
    row = await project_row(world, INTRANET)
    assert (row["visibility"], row["owner_id"]) == ("organisation", str(world.users["owner"]))


# AC9 (AC-27 rules 6 and 14): the hub admits `project.changed`. Packet 153: it gives one frame on
# the project page topic, with the project ID and the change type only. The frame holds no
# `changed_keys`. No error is logged, so it is not a dropped event
async def test_project_changed_gives_one_page_frame(
    app: FastAPI, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    owner = await world.browser(app, "owner")
    pos = await highest_pos(world.engine)
    assert (await patch_project(owner, INTRANET, {"name": "Framed"})).status == 200
    (row,) = await outbox_after(world.engine, pos)
    payload = row["payload"]
    assert admissible(EventType.PROJECT_CHANGED, payload)
    (item,) = event_frames(EventType.PROJECT_CHANGED, payload)
    assert json.loads(item.render("p")) == {
        "type": "project.changed",
        "sub": "p",
        "project_id": str(INTRANET),
        "change": "detail",
    }
    with caplog.at_level(logging.ERROR, logger="pm.live.fanout"):
        assert len(safe_event_frames(row["pos"], EventType.PROJECT_CHANGED, payload)) == 1
    assert caplog.records == []


# AC9 adversarial: a `project.changed` payload with another key, for example a value or a `pos`,
# is not admissible, so the collector refuses it and the hub drops it
@pytest.mark.parametrize("extra", [{"name": "Leak"}, {"pos": 1}, {"task_id": "t"}])
def test_project_changed_payload_keys(extra: dict[str, Any]) -> None:
    payload = {"project_id": str(INTRANET), "change": "detail", "changed_keys": ["name"]}
    assert admissible(EventType.PROJECT_CHANGED, payload)
    assert not admissible(EventType.PROJECT_CHANGED, {**payload, **extra})
