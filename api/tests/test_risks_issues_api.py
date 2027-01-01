"""The risks and issues API: create, read, list, managed edit and counts -- packet 159 AC2-AC4,
AC6, AC8 and AC9.

I4-07 of spec 147, section b. DEC-10 (C): project, kind and a nonblank title required, default
Open, three statuses (AT-02). AC-11 (C): only the owner and administrators write. AC-02, AC-04 (C):
every reader of the project reads, a Portfolio viewer included, and cannot write (AT-38). LIF-03
(C): create and edit in Open and Closed, not on an archived project. DEC-27(7) (C): `RI-` display
IDs (AT-98). DEC-10, AT-12 (C): never a card, no task count changes. FND-01, DEC-54.1 (C): no
search branch (AT-137.12). DEC-62.11 (C): the limits, without truncation (AT-37). CON-01: stale
`If-Match` (AT-28).
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from detail_support import INTRANET, OLD_PILOT, PRIVATE, RESEARCH, new_task
from outbox_support import highest_pos, outbox_after
from pm.live.enums import EventType
from pm.live.fanout import event_frames
from pm.operator.access_fixture import project_id
from risk_support import (
    assert_no_write,
    before_write,
    create,
    create_body,
    created,
    disclosure,
    history_rows,
    patch,
    read,
    register,
    revision_rows,
    risk_row,
    risk_rows,
    withdraw,
)
from search_support import found
from task_support import FORBIDDEN, INVALID_REFERENCE, NOT_FOUND

FINANCE = project_id("Finance review")  # restricted, owned by the administrator, viewer grant
RISK_KEYS = {
    "id",
    "project_id",
    "display_id",
    "kind",
    "title",
    "description",
    "status",
    "responsible_person",
    "action_notes",
    "edited_at",
    "created_at",
    "created_by",
    "updated_at",
    "revision",
    "withdrawn",
    "withdrawal",
    "custom_values",  # packet 168 (spec 147 section f, AT-76)
}
MIXED = {
    "type": "correction_with_managed_edit",
    "title": "Correct the text without other fields.",
    "status": 422,
}


def changed(project: uuid.UUID, change: str = "risks_issues") -> tuple[str, dict[str, Any]]:
    return ("project.changed", {"project_id": str(project), "change": change, "changed_keys": []})


def event_pairs(rows: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    return [(row["event_type"], row["payload"]) for row in rows]


async def assert_nothing_written(world: World, project: uuid.UUID, pos: int, revision: int) -> None:
    """No risk/issue, no outbox row and the same disclosure revision."""
    assert await risk_rows(world, project) == []
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision


async def project_view(world: World, app: FastAPI, name: str, project: uuid.UUID) -> Any:
    result = await get(await world.browser(app, name), f"/api/v1/projects/{project}")
    assert result.status == 200, result.body
    return result.json()


# AC2 (AT-02.5, AT-02.53, AT-98.16, DEC-10, AC-11): the owner creates, and an administrator creates
# on a restricted project without a grant. Default status Open. One `created` revision and one
# history entry. One `project.changed {change: risks_issues}` row, no disclosure bump (AC-25 rule 20
# list)
@pytest.mark.parametrize(("name", "project"), [("owner", INTRANET), ("admin", PRIVATE)])
async def test_at02_managers_create(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    browser = await world.browser(app, name)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await create(browser, project, "issue", title="Server down", description="Rack 4")
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == RISK_KEYS
    assert (body["kind"], body["title"], body["description"]) == ("issue", "Server down", "Rack 4")
    assert (body["status"], body["revision"], result.header("etag")) == ("open", 1, '"1"')
    assert (body["edited_at"], body["withdrawn"], body["withdrawal"]) == (None, False, None)
    assert body["created_by"] == {"id": str(world.users[name]), "name": name.capitalize()}
    assert body["display_id"].startswith("RI-") and body["project_id"] == str(project)
    assert (await read(browser, body["id"])).json() == body
    assert [row["kind"] for row in await revision_rows(world, body["id"])] == ["created"]
    (entry,) = await history_rows(world, body["id"])
    assert entry["action"] == "risk_issue.created"
    assert entry["audience"] == "project_owner_and_administrators"
    assert entry["details"] == {"kind": "issue", "status": "open", "responsible_person_id": None}
    assert event_pairs(await outbox_after(world.engine, pos)) == [changed(project)]
    assert await disclosure(world) == revision


# AC2 (AT-98.16, AT-98.17, DEC-27(7)): `RI-` numbers come from their own sequence. Two
# risks/issues in two projects get different IDs. A task created between them takes no `RI-`
# number, and the risk/issue takes no task number
async def test_at98_display_ids(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first = await created(owner, INTRANET)
    task = await new_task(owner, title="Between")
    second = await created(owner, RESEARCH, "issue")
    numbers = [int(item["display_id"].removeprefix("RI-")) for item in (first, second)]
    assert numbers[1] == numbers[0] + 1
    assert not task["display_id"].startswith("RI-")
    last = await value(world.engine, "SELECT last_value FROM risk_issue_display_number_seq")
    assert last == numbers[1]


# AC2 (AT-98.18, AT-98.19): a status and kind change and a title correction keep the display ID
async def test_at98_display_id_stays(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    managed = await patch(owner, risk["id"], {"status": "closed", "kind": "issue"})
    corrected = await patch(owner, risk["id"], {"title": "Renamed", "reason": "Typo"}, 2)
    ids = {risk["display_id"], managed.json()["display_id"], corrected.json()["display_id"]}
    assert ids == {risk["display_id"]}


# AC2 (AT-02.10, AT-02.11, AT-38.30, AT-38.31, AC-02, AC-11): a Contributor who is not the owner and
# Portfolio viewers get 403 on a readable project. A user who cannot read the project gets 404.
# Nothing is written
@pytest.mark.parametrize(
    ("name", "project", "expected"),
    [
        ("contributor", INTRANET, FORBIDDEN),
        ("contributor", RESEARCH, FORBIDDEN),
        ("viewer", INTRANET, FORBIDDEN),
        ("viewer", FINANCE, FORBIDDEN),
        ("outsider", INTRANET, FORBIDDEN),
        ("contributor", PRIVATE, NOT_FOUND),
        ("viewer", PRIVATE, NOT_FOUND),
        ("stranger", RESEARCH, NOT_FOUND),
    ],
)
async def test_at38_create_denials(
    app: FastAPI, world: World, name: str, project: uuid.UUID, expected: dict[str, Any]
) -> None:
    browser = await world.browser(app, name)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await create(browser, project)
    assert (result.status, result.json()) == (expected["status"], expected)
    await assert_nothing_written(world, project, pos, revision)


# AC2 adversarial: a missing project gets the same 404 body as an unreadable one
async def test_create_missing_project(app: FastAPI, world: World) -> None:
    before = await before_write(world)
    result = await create(await world.browser(app, "admin"), uuid.uuid7())
    assert (result.status, result.json()) == (404, NOT_FOUND)
    await assert_no_write(world, before)


# AC3 (LIF-03 "Create or edit a risk/issue", AT-120.137 API part): an archived project refuses a
# create, for its owner and for an administrator. A Closed project allows it
@pytest.mark.parametrize("name", ["contributor", "admin"])
async def test_lif03_archived_refuses_create(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await create(browser, OLD_PILOT)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_nothing_written(world, OLD_PILOT, pos, revision)


# AC3 (LIF-03, AT-120.135 and AT-120.136 API parts): the Open states and the Closed states allow a
# create and a managed edit
@pytest.mark.parametrize("status", ["planned", "on_hold", "completed", "cancelled"])
async def test_lif03_open_and_closed_allow_create(app: FastAPI, world: World, status: str) -> None:
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = :s WHERE id = :id",
        s=status,
        id=INTRANET,
    )
    risk = await created(await world.browser(app, "owner"), INTRANET)
    edit = await patch(await world.browser(app, "owner"), risk["id"], {"status": "closed"})
    assert edit.status == 200, edit.body


# AC2 (AT-37.16, AT-37.17, AT-37.19, AT-37.20, AT-37.22, AT-37.23, DEC-62.11): each limit and a
# blank title, an unknown kind or status, a missing kind
# and an extra key get 422. Nothing is stored or truncated
@pytest.mark.parametrize(
    "body",
    [
        {"title": "No kind"},
        {"kind": "opportunity", "title": "T"},
        {"kind": "risk", "title": " \t "},
        {"kind": "risk", "title": "x" * 251},
        {"kind": "risk", "title": "T", "description": "x" * 20001},
        {"kind": "risk", "title": "T", "action_notes": "x" * 10001},
        {"kind": "risk", "title": "T", "status": "resolved"},
        {"kind": "risk", "title": "T", "project_id": str(RESEARCH)},
        {"kind": "risk", "title": "T", "display_number": 7},
        {"kind": "risk", "title": "Nul \x00"},
    ],
    ids=[
        "no-kind",
        "kind",
        "blank",
        "title",
        "description",
        "notes",
        "status",
        "project",
        "number",
        "nul",
    ],
)
async def test_at37_create_refusals(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    before = await before_write(world)
    result = await create_body(await world.browser(app, "owner"), INTRANET, body)
    assert result.status == 422, result.body
    assert await risk_rows(world, INTRANET) == []
    await assert_no_write(world, before)


# AC2 (AT-37.15, AT-37.18, AT-37.21): the limits themselves and Unicode text outside the Basic
# Multilingual Plane are stored unchanged
async def test_at37_limits_stored_unchanged(app: FastAPI, world: World) -> None:
    title = "\U0001f600" + "x" * 249
    risk = await created(
        await world.browser(app, "owner"),
        INTRANET,
        title=title,
        description="d" * 20000,
        action_notes="n" * 10000,
        status="in_progress",
    )
    row = await risk_row(world, risk["id"])
    assert row is not None
    assert (row["title"], len(row["description"]), len(row["action_notes"])) == (
        title,
        20000,
        10000,
    )
    assert row["status"] == "in_progress"


# AC4 (AT-38.21, AC-02, AC-04): every reader of the project reads a risk/issue, a
# Portfolio viewer included. A user who cannot read the project and a missing record get 404
async def test_at38_reads(app: FastAPI, world: World) -> None:
    risk = await created(await world.browser(app, "owner"), INTRANET)
    for name in ("viewer", "outsider", "contributor", "admin"):
        result = await read(await world.browser(app, name), risk["id"])
        assert (result.status, result.json()) == (200, risk)
    private = await created(await world.browser(app, "owner"), PRIVATE)
    for name in ("viewer", "contributor", "stranger"):
        result = await read(await world.browser(app, name), private["id"])
        assert (result.status, result.json()) == (404, NOT_FOUND)
    missing = await read(await world.browser(app, "admin"), uuid.uuid7())
    assert (missing.status, missing.json()) == (404, NOT_FOUND)


def titles(page: dict[str, Any]) -> list[str]:
    return [item["title"] for item in page["items"]]


async def listed(world: World, app: FastAPI, name: str, query: str = "") -> dict[str, Any]:
    result = await register(await world.browser(app, name), INTRANET, query)
    assert result.status == 200, result.body
    page: dict[str, Any] = result.json()
    return page


# AC4 (DEC-10, AT-38.20): the register is unresolved by default, newest first. The status and
# kind filters narrow it. A viewer reads the same list. An unreadable project gets 404
async def test_register_filters(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await created(owner, INTRANET, title="Open risk")
    await created(owner, INTRANET, "issue", title="Working issue", status="in_progress")
    await created(owner, INTRANET, title="Closed risk", status="closed")
    page = await listed(world, app, "viewer")
    assert (titles(page), page["total"]) == (["Working issue", "Open risk"], 2)
    assert titles(await listed(world, app, "owner", "status=closed")) == ["Closed risk"]
    every = "status=open&status=in_progress&status=closed"
    assert titles(await listed(world, app, "owner", every + "&kind=risk")) == [
        "Closed risk",
        "Open risk",
    ]
    assert titles(await listed(world, app, "owner", "kind=issue")) == ["Working issue"]
    result = await register(await world.browser(app, "contributor"), PRIVATE)
    assert (result.status, result.json()) == (404, NOT_FOUND)
    assert (await register(owner, INTRANET, "status=resolved")).status == 422


# AC4 (AT-37.29, AT-37.30, AT-37.31, 01 section 12.1, DEC-62.11): 60 risks/issues, 5 withdrawn.
# Pages of 50 by default, at most 200. The total is 55, and no page holds a withdrawn one. The
# cursor of one filter does not open another
async def test_register_pages(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    made = [await created(admin, INTRANET, title=f"R{number}") for number in range(60)]
    for risk in made[10:15]:
        assert (await withdraw(admin, risk["id"])).status == 204
    first = (await register(owner, INTRANET)).json()
    assert (len(first["items"]), first["total"]) == (50, 55)
    second = (await register(owner, INTRANET, f"cursor={first['next_cursor']}")).json()
    assert (len(second["items"]), second["next_cursor"]) == (5, None)
    shown = titles(first) + titles(second)
    assert sorted(shown) == sorted(f"R{n}" for n in range(60) if not 10 <= n < 15)
    other = await register(owner, INTRANET, f"kind=risk&cursor={first['next_cursor']}")
    assert other.status == 400
    assert (await register(owner, INTRANET, "limit=201")).status == 422
    assert len((await register(owner, INTRANET, "limit=200")).json()["items"]) == 55


# AC6 (AT-12.37, AT-02.54 with an owner, AC-11, Decision 2): a managed edit of the status, the kind
# and the responsible person needs no reason. It raises the revision and writes one history entry
# with the old and new values. It sets no "Edited" marker, appends no revision row and bumps no
# disclosure revision
async def test_managed_edit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    viewer = str(world.users["viewer"])
    body = {"status": "in_progress", "kind": "issue", "responsible_person_id": viewer}
    result = await patch(owner, risk["id"], body)
    assert result.status == 200, result.body
    edited = result.json()
    assert (edited["status"], edited["kind"], edited["revision"]) == ("in_progress", "issue", 2)
    assert edited["responsible_person"] == {"id": viewer, "name": "Viewer", "active": True}
    assert (edited["edited_at"], result.header("etag")) == (None, '"2"')
    assert [row["kind"] for row in await revision_rows(world, risk["id"])] == ["created"]
    entry = (await history_rows(world, risk["id"]))[-1]
    assert entry["action"] == "risk_issue.edited"
    assert entry["details"] == {
        "fields": ["kind", "status", "responsible_person_id"],
        "from_kind": "risk",
        "to_kind": "issue",
        "from_status": "open",
        "to_status": "in_progress",
        "from_responsible_person_id": None,
        "to_responsible_person_id": viewer,
    }
    rows = await outbox_after(world.engine, pos)
    assert event_pairs(rows) == [changed(INTRANET)]
    assert await disclosure(world) == revision
    (frame,) = event_frames(EventType.PROJECT_CHANGED, rows[0]["payload"])
    assert json.loads(frame.render("p")) == {
        "type": "project.changed",
        "sub": "p",
        "project_id": str(INTRANET),
        "change": "risks_issues",
    }


# AC6 adversarial: the same values change nothing and write nothing. Null clears the responsible
# person
async def test_managed_edit_same_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET, responsible_person_id=str(world.users["owner"]))
    pos = await highest_pos(world.engine)
    same = await patch(owner, risk["id"], {"status": "open", "kind": "risk"})
    assert (same.status, same.json()["revision"]) == (200, 1)
    assert await outbox_after(world.engine, pos) == []
    cleared = await patch(owner, risk["id"], {"responsible_person_id": None})
    assert (cleared.json()["responsible_person"], cleared.json()["revision"]) == (None, 2)


# AC6 (Decision 2): text and managed fields in one body get 422 `correction_with_managed_edit`,
# with or without a reason. Nothing changes
@pytest.mark.parametrize(
    "body",
    [
        {"title": "New", "status": "closed", "reason": "Both"},
        {"description": "New", "kind": "issue"},
        {"action_notes": None, "responsible_person_id": None, "reason": "Both"},
    ],
    ids=["title-status", "no-reason", "nulls"],
)
async def test_correction_with_managed_edit(
    app: FastAPI, world: World, body: dict[str, Any]
) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    before = await before_write(world)
    result = await patch(owner, risk["id"], body)
    assert (result.status, result.json()) == (422, MIXED)
    assert (await read(owner, risk["id"])).json() == risk
    await assert_no_write(world, before)


# AC6, AC7 (AT-37, DEC-62.11): a correction needs a reason, a managed edit takes none, an empty
# body and a null title, kind or status are refused. A correction over a text limit and a NUL in the
# reason are refused too. Each gets the validation 422, and nothing is stored or truncated
@pytest.mark.parametrize(
    "body",
    [
        {"title": "No reason"},
        {"status": "closed", "reason": "Not needed"},
        {},
        {"reason": "Only a reason"},
        {"title": None, "reason": "Clear"},
        {"kind": None},
        {"status": None},
        {"title": "New", "reason": " "},
        {"title": "New", "reason": "x" * 501},
        {"project_id": str(RESEARCH)},
        {"title": "x" * 251, "reason": "Long"},
        {"description": "x" * 20001, "reason": "Long"},
        {"action_notes": "x" * 10001, "reason": "Long"},
        {"title": "New", "reason": "Nul \x00"},
    ],
    ids=[
        "no-reason",
        "managed-reason",
        "empty",
        "reason",
        "null-title",
        "null-kind",
        "null-status",
        "blank-reason",
        "long-reason",
        "project",
        "long-title",
        "long-description",
        "long-notes",
        "nul-reason",
    ],
)
async def test_patch_validation(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    before = await before_write(world)
    result = await patch(owner, risk["id"], body)
    assert result.status == 422, result.body
    assert result.json().get("type") != "correction_with_managed_edit"
    assert (await read(owner, risk["id"])).json() == risk
    await assert_no_write(world, before)


# AC6 (AT-02.12, AT-02.13, AT-02.30-AT-02.35, AT-02.43, AT-02.44, AT-38.32, AT-38.33, AT-38.52,
# AT-38.53, AC-11): a Contributor who is not the owner, here the responsible person, and Portfolio
# viewers get 403 on a managed edit and a correction, even with a valid `If-Match`. A user who
# cannot read the project gets 404. Nothing changes
@pytest.mark.parametrize(
    "body",
    [{"status": "closed"}, {"kind": "issue"}, {"title": "New", "reason": "Why"}],
    ids=["status", "kind", "text"],
)
async def test_at38_patch_denials(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    responsible = str(world.users["contributor"])
    risk = await created(owner, INTRANET, responsible_person_id=responsible)
    private = await created(owner, PRIVATE)
    before = await before_write(world)
    for name in ("contributor", "viewer", "outsider"):
        result = await patch(await world.browser(app, name), risk["id"], body)
        assert (result.status, result.json()) == (403, FORBIDDEN)
    for name in ("contributor", "viewer", "stranger"):
        result = await patch(await world.browser(app, name), private["id"], body)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert (await read(owner, risk["id"])).json() == risk
    await assert_no_write(world, before)


# AC6 (AT-12.4, AT-12.5, AT-28.19, AT-28.20, CON-01): an administrator saves an edit after
# revision 1. The owner's write with revision 1 gets 409 with the current record, a missing
# `If-Match` 428. The record holds only the edit of the administrator
@pytest.mark.parametrize(
    "body", [{"status": "closed"}, {"title": "New", "reason": "Why"}], ids=["managed", "text"]
)
async def test_at28_stale_patch(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET)
    first = await patch(admin, risk["id"], {"status": "in_progress"})
    assert first.status == 200
    before = await before_write(world)
    stale = await patch(owner, risk["id"], body, if_match=1)
    assert stale.status == 409 and stale.json()["current"] == first.json()
    missing = await patch(owner, risk["id"], body, if_match=None)
    assert (missing.status, missing.json()["type"]) == (428, "if_match_required")
    assert (await read(owner, risk["id"])).json() == first.json()
    await assert_no_write(world, before)


# AC6 (LIF-03, spec 147 "Edge cases"): on an archived project a managed edit gets 403 for the
# owner and an administrator. The correction succeeds (AC7 covers it in the PUB-01 tests)
async def test_lif03_archived_refuses_managed_edit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    before = await before_write(world)
    for name in ("owner", "admin"):
        result = await patch(await world.browser(app, name), risk["id"], {"status": "closed"})
        assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_no_write(world, before)
    corrected = await patch(owner, risk["id"], {"title": "Fixed", "reason": "Typo"})
    assert corrected.status == 200, corrected.body


# AC5 (AT-02.14-AT-02.18, DEC-10, Decision 10): the responsible person is an unsuspended user who
# can read the project, a Portfolio viewer included. A suspended user, a user who cannot read the
# project and a missing user get 422 `invalid_reference`, on a create and on a managed edit
async def test_responsible_person_rules(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    viewer = await created(owner, INTRANET, responsible_person_id=str(world.users["viewer"]))
    assert viewer["responsible_person"]["active"] is True
    before = await before_write(world)
    refused = [world.users["suspended"], world.users["viewer"], uuid.uuid7()]
    for person in refused:
        result = await create(owner, PRIVATE, responsible_person_id=str(person))
        assert (result.status, result.json()) == (422, INVALID_REFERENCE)
    # A restricted Intranet refresh: the stranger has no grant and no team of the project.
    restrict = "UPDATE project SET visibility = 'restricted' WHERE id = :id"
    await run(world.engine, restrict, id=INTRANET)
    for person in (world.users["suspended"], world.users["stranger"], uuid.uuid7()):
        edit = await patch(owner, viewer["id"], {"responsible_person_id": str(person)})
        assert (edit.status, edit.json()) == (422, INVALID_REFERENCE)
    assert await risk_rows(world, PRIVATE) == []
    await assert_no_write(world, before)


# AC5 (spec 147 section b, CF-08 principle): a responsible person who is suspended later stays
# stored and reads as not active. A same-value edit keeps the person
async def test_suspended_responsible_person(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = str(world.users["contributor"])
    risk = await created(owner, INTRANET, responsible_person_id=contributor)
    await run(world.engine, 'UPDATE "user" SET suspended = true WHERE id = :id', id=contributor)
    found = (await read(owner, risk["id"])).json()
    assert found["responsible_person"] == {
        "id": contributor,
        "name": "Contributor",
        "active": False,
    }
    same = await patch(owner, risk["id"], {"responsible_person_id": contributor})
    assert (same.status, same.json()["revision"]) == (200, 1)


# AC8 (AT-12.39, 02 `risk_count` and `issue_count`, PUB-03): the project read and the project list
# hold the unresolved, non-withdrawn counts. Closed and withdrawn records do not count. A viewer
# reads them
async def test_counts(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await created(owner, INTRANET)
    await created(owner, INTRANET, status="in_progress")
    await created(owner, INTRANET, "issue")
    await created(owner, INTRANET, "issue", status="closed")
    gone = await created(owner, INTRANET, "issue")
    assert (await withdraw(owner, gone["id"])).status == 204
    view = await project_view(world, app, "viewer", INTRANET)
    assert (view["risk_count"], view["issue_count"]) == (2, 1)
    page = (await get(owner, "/api/v1/projects")).json()
    (listed_view,) = [item for item in page["items"] if item["id"] == str(INTRANET)]
    assert (listed_view["risk_count"], listed_view["issue_count"]) == (2, 1)
    research = await project_view(world, app, "owner", RESEARCH)
    assert (research["risk_count"], research["issue_count"]) == (0, 0)
    # An archived project keeps its counts: its register lists the same set (D-06)
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    archived = await project_view(world, app, "viewer", INTRANET)
    assert archived["archived"] is True
    assert (archived["risk_count"], archived["issue_count"]) == (2, 1)
    assert (await register(owner, INTRANET)).json()["total"] == 3


# AC8 (AT-12.1, AT-12.2, AT-12.3, DEC-10): a risk/issue is never a card. A create and a status
# change move no task and change no task count. The project board holds no risk/issue
async def test_at12_never_a_card(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await new_task(owner, title="Card")
    before = (await project_view(world, app, "owner", INTRANET))["task_counts"]
    tasks = await value(world.engine, "SELECT json_agg(row_to_json(t) ORDER BY id) FROM task t")
    risk = await created(owner, INTRANET, title="Not a card")
    assert (await patch(owner, risk["id"], {"status": "closed"})).status == 200
    assert (await project_view(world, app, "owner", INTRANET))["task_counts"] == before
    after = await value(world.engine, "SELECT json_agg(row_to_json(t) ORDER BY id) FROM task t")
    assert after == tasks
    board = await get(owner, f"/api/v1/projects/{INTRANET}/board")
    assert board.status == 200 and "Not a card" not in board.body.decode()


# AC9 (AT-137.12, AT-137.14, FND-01, DEC-54.1): with a risk/issue present, a search for its exact
# `RI-` display ID and for its title returns no risk/issue. The `RI-` term is ordinary text
async def test_at137_12_no_search_branch(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    risk = await created(admin, INTRANET, title="Quokka shortage")
    for name in ("admin", "owner"):
        browser = await world.browser(app, name)
        assert await found(browser, risk["display_id"]) == []
        assert await found(browser, "Quokka") == []
    task = await new_task(admin, title=f"Mentions {risk['display_id']}")
    assert await found(admin, risk["display_id"]) == [task["display_id"]]


async def _two_pages(world: World, app: FastAPI) -> tuple[Any, list[dict[str, Any]], str]:
    """Five unresolved risks/issues, read in pages of 2. Returns the owner, the records newest
    first and the cursor after the first page."""
    owner = await world.browser(app, "owner")
    made = [await created(owner, INTRANET, title=f"P{number}") for number in range(5)]
    first = (await register(owner, INTRANET, "limit=2")).json()
    assert titles(first) == ["P4", "P3"]
    return owner, made[::-1], first["next_cursor"]


# AC4: the anchor row leaves the filtered set between pages. The last row of page 1 is closed
# before page 2 is read. The old cursor still opens page 2 of the unresolved register, with no gap
# and no repeat
async def test_register_cursor_after_anchor_closes(app: FastAPI, world: World) -> None:
    owner, newest, cursor = await _two_pages(world, app)
    assert (await patch(owner, newest[1]["id"], {"status": "closed"})).status == 200
    second = await register(owner, INTRANET, f"limit=2&cursor={cursor}")
    assert second.status == 200, second.body
    assert titles(second.json()) == ["P2", "P1"]


# AC4: the anchor row leaves the filtered set between pages, here because it is withdrawn
async def test_register_cursor_after_anchor_withdrawn(app: FastAPI, world: World) -> None:
    owner, newest, cursor = await _two_pages(world, app)
    assert (await withdraw(owner, newest[1]["id"])).status == 204
    second = await register(owner, INTRANET, f"limit=2&cursor={cursor}")
    assert second.status == 200, second.body
    assert titles(second.json()) == ["P2", "P1"]


# AC4 adversarial: a register cursor of another project gets 400
async def test_register_cursor_of_other_project(app: FastAPI, world: World) -> None:
    owner, _newest, cursor = await _two_pages(world, app)
    assert (await register(owner, RESEARCH, f"limit=2&cursor={cursor}")).status == 400


# AC7 (AC-20): with `include_withdrawn=true` and no `status`, an administrator lists every
# status. A withdrawn Closed record is found without `status=closed`
async def test_administrator_list_holds_every_status(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    closed = await created(owner, INTRANET, title="Closed and gone", status="closed")
    await created(owner, INTRANET, title="Open one")
    assert (await withdraw(owner, closed["id"])).status == 204
    page = (await register(admin, INTRANET, "include_withdrawn=true")).json()
    assert titles(page) == ["Open one", "Closed and gone"] and page["total"] == 2
    assert page["items"][1]["withdrawn"] is True
    open_only = (await register(admin, INTRANET, "include_withdrawn=true&status=open")).json()
    assert titles(open_only) == ["Open one"]


# AC7 (AC-20): a reader who is not an administrator cannot use `include_withdrawn`, the
# owner included. Each gets 403
@pytest.mark.parametrize("name", ["owner", "contributor", "viewer"])
async def test_include_withdrawn_denied(app: FastAPI, world: World, name: str) -> None:
    result = await register(await world.browser(app, name), INTRANET, "include_withdrawn=true")
    assert (result.status, result.json()) == (403, FORBIDDEN)
