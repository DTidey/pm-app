"""The written progress updates API -- packet 155 AC1-AC8.

I4-05 of spec 147, section c. 01 section 2.2 (C): author, immutable publication time and text. A
new update appends a record (AT-12). AC-10 (C): the owner and administrators publish, correct and
withdraw (AT-02). AC-02 (C): a Portfolio viewer reads and cannot write (AT-38). PUB-01, PUB-02,
PUB-03 and AC-20 (C): correction and withdrawal with a reason, administrator-only restoration and
revisions, no new progress date. LIF-03 (C): no publication on an archived project, PUB-01 in
every state. AC-25 rule 20 (C): a correction, a withdrawal and a restoration bump the disclosure
revision. DEC-62.11 (C): the body and reason limits (AT-37). D-05, CON-01: `If-Match` (AT-28).
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from detail_support import INTRANET, OLD_PILOT, PLATFORM, PRIVATE, RESEARCH, new_task, patch_task
from outbox_support import highest_pos, outbox_after
from pm.live.enums import EventType
from pm.live.fanout import event_frames
from pm.modules.progress_updates import service
from pm.operator.access_fixture import project_id
from pm.policy import write
from task_support import FORBIDDEN, NOT_FOUND
from test_project_edit_api import patch_project, project_row
from update_support import (
    correct,
    disclosure,
    publish,
    published,
    restore,
    revision_rows,
    revisions,
    update_row,
    update_rows,
    updates,
    withdraw,
)

FINANCE = project_id("Finance review")  # restricted, owned by the administrator, viewer grant
UPDATE_KEYS = {
    "id",
    "project_id",
    "author",
    "progress_published_at",
    "edited_at",
    "body",
    "revision",
    "withdrawn",
    "withdrawal",
}
UPDATE_WITHDRAWN = {
    "type": "update_withdrawn",
    "title": "The progress update is withdrawn.",
    "status": 409,
}
UPDATE_NOT_WITHDRAWN = {
    "type": "update_not_withdrawn",
    "title": "The progress update is not withdrawn.",
    "status": 409,
}


async def listed(world: World, app: FastAPI, name: str, project: uuid.UUID) -> dict[str, Any]:
    result = await updates(await world.browser(app, name), project)
    assert result.status == 200, result.body
    page: dict[str, Any] = result.json()
    return page


def bodies(page: dict[str, Any]) -> list[str]:
    return [item["body"] for item in page["items"]]


async def assert_nothing_written(world: World, project: uuid.UUID, pos: int, revision: int) -> None:
    """No update, no outbox row and the same disclosure revision."""
    assert await update_rows(world, project) == []
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision


def event_pairs(rows: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    return [(row["event_type"], row["payload"]) for row in rows]


# AC2 (AT-02.4, AT-02.52, AC-10, PUB-02): the owner publishes, and an administrator publishes on a
# restricted project without a grant. The server sets the publication time. The author is the
# publisher. One `published` revision. The answer holds the ETag of revision 1
@pytest.mark.parametrize(("name", "project"), [("owner", INTRANET), ("admin", PRIVATE)])
async def test_at02_managers_publish(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    browser = await world.browser(app, name)
    result = await publish(browser, project, "Phase 1 done.")
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == UPDATE_KEYS
    assert body["author"] == {"id": str(world.users[name]), "name": name.capitalize()}
    assert (body["body"], body["revision"], result.header("etag")) == ("Phase 1 done.", 1, '"1"')
    assert (body["edited_at"], body["withdrawn"], body["withdrawal"]) == (None, False, None)
    assert body["progress_published_at"] is not None
    page = await listed(world, app, name, project)
    assert page["items"] == [body] and page["total"] == 1
    rows = await revision_rows(world, body["id"])
    assert rows == [
        {
            "kind": "published",
            "body": "Phase 1 done.",
            "reason": None,
            "actor_id": body["author"]["id"],
        }
    ]


# AC2 (AT-12.33, AC-25 rule 20, spec 147 section h): a publication bumps no disclosure revision.
# It writes exactly one `project.changed {change: updates}` row with no text and no key
async def test_at12_33_publish_no_bump(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    assert (await publish(owner, INTRANET, "Secret progress")).status == 201
    rows = await outbox_after(world.engine, pos)
    assert event_pairs(rows) == [
        (
            "project.changed",
            {"project_id": str(INTRANET), "change": "updates", "changed_keys": []},
        )
    ]
    assert await disclosure(world) == revision
    (frame,) = event_frames(EventType.PROJECT_CHANGED, rows[0]["payload"])
    assert json.loads(frame.render("p")) == {
        "type": "project.changed",
        "sub": "p",
        "project_id": str(INTRANET),
        "change": "updates",
    }


# AC2 (AT-02.8, AT-02.9, AT-38.24, AT-38.25, AC-02, AC-10): a Contributor who is not the owner
# and a Portfolio viewer get 403 on a readable project. A user who cannot read the project and a
# missing project get 404. Nothing is stored and nothing is written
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
async def test_at38_publish_denials(
    app: FastAPI, world: World, name: str, project: uuid.UUID, expected: dict[str, Any]
) -> None:
    browser = await world.browser(app, name)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await publish(browser, project, "Not mine")
    assert (result.status, result.json()) == (expected["status"], expected)
    await assert_nothing_written(world, project, pos, revision)


# AC2 adversarial: a missing project gets the same 404 body as an unreadable one
async def test_publish_missing_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    result = await publish(admin, uuid.uuid7(), "Ghost")
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC2 (LIF-03 "Add a progress update"): an archived project refuses a publication, for its owner
# and for an administrator. Nothing is stored
@pytest.mark.parametrize("name", ["contributor", "admin"])
async def test_archived_project_refuses_publish(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await publish(browser, OLD_PILOT, "Too late")
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_nothing_written(world, OLD_PILOT, pos, revision)


# AC2 (LIF-03): a Closed project allows a publication
@pytest.mark.parametrize("status", ["completed", "cancelled"])
async def test_closed_project_allows_publish(app: FastAPI, world: World, status: str) -> None:
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = :s WHERE id = :id",
        s=status,
        id=INTRANET,
    )
    owner = await world.browser(app, "owner")
    assert (await publish(owner, INTRANET, "Closing note")).status == 201


# AC2 (AT-12.6, AT-12.7, AT-12.8, 01 section 2.2): a new update appends a record. The earlier
# updates keep their bodies and publication times. The list is newest first. The project row
# does not change: no status, priority, date or revision change
async def test_at12_append(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    before = await project_row(world, INTRANET)
    first = await published(owner, INTRANET, "One")
    second = await published(owner, INTRANET, "Two")
    kept = [await update_row(world, first), await update_row(world, second)]
    third = await published(owner, INTRANET, "Three")
    assert [await update_row(world, first), await update_row(world, second)] == kept
    page = await listed(world, app, "owner", INTRANET)
    assert [item["id"] for item in page["items"]] == [third, second, first]
    assert bodies(page) == ["Three", "Two", "One"] and page["total"] == 3
    assert await project_row(world, INTRANET) == before


# AC2 (AT-38.19, AC-02): a Portfolio viewer reads both updates of a readable project. A user who
# cannot read the project gets 404 on the list
async def test_at38_viewer_reads_list(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    await published(admin, FINANCE, "First")
    await published(admin, FINANCE, "Second")
    assert bodies(await listed(world, app, "viewer", FINANCE)) == ["Second", "First"]
    for name, project in [("outsider", FINANCE), ("contributor", PRIVATE), ("stranger", RESEARCH)]:
        result = await updates(await world.browser(app, name), project)
        assert (result.status, result.json()) == (404, NOT_FOUND)


# AC7 (AT-37.12, AT-37.13, AT-37.14, DEC-62.11): a body of 10,000 characters is stored in full. A
# body of 10,001 characters, a blank body, a NUL character and a missing body get 422, and
# nothing is stored, so no text is truncated
async def test_at37_body_limits(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    full = await publish(owner, INTRANET, "x" * 10000)
    assert full.status == 201 and len(full.json()["body"]) == 10000
    pos = await highest_pos(world.engine)
    for body in ["x" * 10001, "", " \t\n", "a\x00b", None]:
        result = await publish(owner, INTRANET, body)
        assert result.status == 422, (body, result.body)
    assert len(await update_rows(world, INTRANET)) == 1
    assert await outbox_after(world.engine, pos) == []


# AC7 (AT-37.27): text outside the Basic Multilingual Plane reads back unchanged. A character
# counts once, so 10,000 of them are allowed
async def test_at37_unicode_body(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    text = "Release \U0001f680 été \U00020000"
    update = await published(owner, INTRANET, text)
    assert bodies(await listed(world, app, "viewer", INTRANET)) == [text]
    assert (await update_row(world, update) or {})["body"] == text
    assert (await publish(owner, INTRANET, "\U0001f680" * 10000)).status == 201


# AC7 adversarial (PUB-02: no backdating): a publication that names the publication time, the
# author or the revision gets 422, and nothing is stored
@pytest.mark.parametrize(
    "extra",
    [
        {"progress_published_at": "2020-01-01T00:00:00Z"},
        {"author_id": "019ae4c0-0000-7000-8000-000000000001"},
        {"revision": 5},
    ],
)
async def test_publish_extra_fields_refused(
    app: FastAPI, world: World, extra: dict[str, Any]
) -> None:
    from update_support import _post

    owner = await world.browser(app, "owner")
    path = f"/api/v1/projects/{INTRANET}/updates"
    result = await _post(owner, path, {"body": "Backdated", **extra})
    assert result.status == 422, result.body
    assert await update_rows(world, INTRANET) == []


# AC3, AC4, AC6 (AT-12.9, AT-12.12, AT-12.27, PUB-02): "correction does not refresh progress
# age". The owner corrects with a reason. The body changes, `progress_published_at` stays and
# `edited_at` is set. The revision and the ETag rise. The disclosure revision rises by one
async def test_correction_does_not_refresh_progress_age(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Original")
    before = await update_row(world, update) or {}
    revision = await disclosure(world)
    result = await correct(owner, update, "Corrected text", "Wrong figure")
    assert result.status == 200, result.body
    body = result.json()
    assert (body["body"], body["revision"], result.header("etag")) == ("Corrected text", 2, '"2"')
    assert body["edited_at"] is not None
    after = await update_row(world, update) or {}
    assert after["progress_published_at"] == before["progress_published_at"]
    assert after["edited_at"] is not None and before["edited_at"] is None
    assert await disclosure(world) == revision + 1
    (item,) = (await listed(world, app, "viewer", INTRANET))["items"]
    assert (item["body"], item["edited_at"]) == ("Corrected text", body["edited_at"])
    assert item["progress_published_at"] == body["progress_published_at"]


# AC6 (AC-25 rule 20, AT-87.11, AC-27 rules 6 and 14): a correction writes `access.changed` with
# the kind and the project ID only, and `project.changed {change: updates}`. No outbox row and no
# frame holds the old or the new text
async def test_at87_11_correction_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Old secret text")
    pos = await highest_pos(world.engine)
    assert (await correct(owner, update, "New secret text", "Reason text")).status == 200
    rows = await outbox_after(world.engine, pos)
    assert event_pairs(rows) == [
        ("access.changed", {"kind": "progress_update.corrected", "project_id": str(INTRANET)}),
        ("project.changed", {"project_id": str(INTRANET), "change": "updates", "changed_keys": []}),
    ]
    frames = [
        item.render("p") for item in event_frames(EventType.PROJECT_CHANGED, rows[1]["payload"])
    ]
    assert event_frames(EventType.ACCESS_CHANGED, rows[0]["payload"]) == []
    text = json.dumps(rows) + "".join(frames)
    assert all(secret not in text for secret in ("secret", "Reason text"))


# AC3 (AT-12.10, AT-12.11, AT-37.24, AT-37.25, AT-37.26, DEC-62.11): a correction needs a
# nonblank reason of at most 500 characters and a valid body. A refused correction changes
# nothing. A reason of 500 characters is accepted
async def test_at37_correction_reason_limits(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Original")
    before = await update_row(world, update)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    for body, reason in [
        ("New", None),
        ("New", ""),
        ("New", "  \t"),
        ("New", "r" * 501),
        ("", "Reason"),
        ("x" * 10001, "Reason"),
    ]:
        result = await correct(owner, update, body, reason)
        assert result.status == 422, (body, reason, result.body)
    assert await update_row(world, update) == before
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision
    accepted = await correct(owner, update, "New", "r" * 500)
    assert accepted.status == 200, accepted.body


# AC3 adversarial: a correction with the stored body changes nothing. No revision, no event and
# no disclosure bump
async def test_same_body_correction_writes_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Same")
    before = await update_row(world, update)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await correct(owner, update, "Same", "No change")
    assert (result.status, result.json()["revision"]) == (200, 1)
    assert await update_row(world, update) == before
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision
    assert len(await revision_rows(world, update)) == 1


# AC3 (AT-02.26-AT-02.29, AT-38.26-AT-38.29, AC-02, AC-10): a Contributor who is not the owner
# and a Portfolio viewer get 403 on a correction and a withdrawal. A user who cannot read the
# project gets 404. The update and the disclosure revision do not change
@pytest.mark.parametrize(
    ("name", "project", "expected"),
    [
        ("contributor", INTRANET, FORBIDDEN),
        ("viewer", INTRANET, FORBIDDEN),
        ("viewer", FINANCE, FORBIDDEN),
        ("contributor", PRIVATE, NOT_FOUND),
        ("stranger", RESEARCH, NOT_FOUND),
    ],
)
async def test_at38_correct_withdraw_denials(
    app: FastAPI, world: World, name: str, project: uuid.UUID, expected: dict[str, Any]
) -> None:
    manager = await world.browser(app, "admin")
    update = await published(manager, project, "Published")
    before = await update_row(world, update)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    browser = await world.browser(app, name)
    for result in [
        await correct(browser, update, "Taken", "Mine now"),
        await correct(browser, update, "Taken", "Mine now", if_match=9),
        await withdraw(browser, update, "Gone"),
        await withdraw(browser, update, "Gone", if_match=9),
    ]:
        assert (result.status, result.json()) == (expected["status"], expected)
        assert "Published" not in result.body.decode()
    assert await update_row(world, update) == before
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision


# AC4, AC6 (AT-12.15, AT-12.28, AT-87.6, AT-87.7, PUB-01, AC-27 rule 11): the owner withdraws with
# a reason. The answer is 204 with no body. The update leaves the list and the total of every
# ordinary reader. The disclosure revision rises by one. The events are `access.changed` with the
# project ID and `project.changed {change: withdrawn}`, and no event or frame holds text
async def test_at12_withdrawal(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Withdrawn secret")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await withdraw(owner, update, "Posted twice")
    assert (result.status, result.body) == (204, b"")
    assert await disclosure(world) == revision + 1
    for name in ["owner", "contributor", "viewer"]:
        page = await listed(world, app, name, INTRANET)
        assert (page["items"], page["total"]) == ([], 0)
    rows = await outbox_after(world.engine, pos)
    assert event_pairs(rows) == [
        ("access.changed", {"kind": "progress_update.withdrawn", "project_id": str(INTRANET)}),
        (
            "project.changed",
            {"project_id": str(INTRANET), "change": "withdrawn", "changed_keys": []},
        ),
    ]
    (frame,) = event_frames(EventType.PROJECT_CHANGED, rows[1]["payload"])
    assert json.loads(frame.render("p")) == {
        "type": "project.changed",
        "sub": "p",
        "project_id": str(INTRANET),
        "change": "withdrawn",
    }
    assert "secret" not in json.dumps(rows) and "Posted twice" not in json.dumps(rows)
    row = await update_row(world, update) or {}
    assert (row["withdrawn"], row["withdrawn_by"], row["revision"]) == (
        True,
        str(world.users["owner"]),
        2,
    )
    assert row["body"] == "Withdrawn secret"  # AC-20: retained for administrators


# AC4 (AT-12.16, AT-12.17, DEC-62.11): a withdrawal without a reason, with a blank reason or with a
# reason of 501 characters gets 422. The update stays published
async def test_at12_withdrawal_needs_reason(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Stays")
    revision = await disclosure(world)
    for reason in [None, "", " ", "r" * 501]:
        result = await withdraw(owner, update, reason)
        assert result.status == 422, (reason, result.body)
    assert bodies(await listed(world, app, "viewer", INTRANET)) == ["Stays"]
    assert await disclosure(world) == revision


# AC4 (AT-12.18, AC-20, spec 147 "Test guidance"): for a reader who is not an administrator, a
# withdrawn update does not exist. The owner, a Contributor and a viewer get 404 with no
# withdrawn content on every update route. Nothing changes
async def test_at12_18_withdrawn_is_not_found(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Hidden body")
    assert (await withdraw(owner, update, "Gone")).status == 204
    before = await update_row(world, update)
    revision = await disclosure(world)
    for name in ["owner", "contributor", "viewer"]:
        browser = await world.browser(app, name)
        for result in [
            await correct(browser, update, "Back", "Try", if_match=2),
            await withdraw(browser, update, "Again", if_match=2),
            await restore(browser, update, "Back"),
            await revisions(browser, update),
        ]:
            assert (result.status, result.json()) == (404, NOT_FOUND)
            assert "Hidden body" not in result.body.decode()
    assert await update_row(world, update) == before
    assert await disclosure(world) == revision


# AC4 (AT-12.19, PUB-02): after a withdrawal, the latest remaining update is the latest update.
# When none remains, the list is empty ("No written update")
async def test_at12_19_latest_after_withdrawal(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    older = await published(owner, INTRANET, "Older")
    newer = await published(owner, INTRANET, "Newer")
    older_time = (await update_row(world, older) or {})["progress_published_at"]
    assert (await withdraw(owner, newer, "Mistake")).status == 204
    (latest,) = (await listed(world, app, "viewer", INTRANET))["items"]
    assert (latest["id"], latest["body"]) == (older, "Older")
    assert latest["progress_published_at"].replace("Z", "+00:00")[:19] == older_time[:19]
    assert (await withdraw(owner, older, "Also wrong")).status == 204
    page = await listed(world, app, "viewer", INTRANET)
    assert (page["items"], page["total"], page["next_cursor"]) == ([], 0, None)


# AC5 (AT-12.21, AT-12.22, AT-12.29, PUB-01, AC-20): an administrator restores with a reason. The
# update is in the ordinary list again, with its original publication time. The disclosure
# revision rises by one. The events are `access.changed` and `project.changed {updates}`
async def test_at12_restoration(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "Back again")
    original = (await update_row(world, update) or {})["progress_published_at"]
    assert (await withdraw(owner, update, "Unsure")).status == 204
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await restore(admin, update, "Checked with the owner")
    assert result.status == 200, result.body
    body = result.json()
    assert (body["withdrawn"], body["withdrawal"], body["revision"]) == (False, None, 3)
    assert result.header("etag") == '"3"'
    row = await update_row(world, update) or {}
    assert (row["progress_published_at"], row["edited_at"]) == (original, None)
    assert await disclosure(world) == revision + 1
    (item,) = (await listed(world, app, "viewer", INTRANET))["items"]
    assert (item["id"], item["body"]) == (update, "Back again")
    assert event_pairs(await outbox_after(world.engine, pos)) == [
        ("access.changed", {"kind": "progress_update.restored", "project_id": str(INTRANET)}),
        ("project.changed", {"project_id": str(INTRANET), "change": "updates", "changed_keys": []}),
    ]


# AC5 (AT-12.23, AT-02.38, AT-02.39, AT-38.54, AT-38.55, AC-20): only administrators restore. The
# owner, a Contributor and a viewer are denied (the 404 of AC4 for a withdrawn update). A
# published update gets 403 for the owner. The update stays withdrawn
async def test_at12_23_restore_denials(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    shown = await published(owner, INTRANET, "Shown")
    update = await published(owner, INTRANET, "Withdrawn")
    assert (await withdraw(owner, update, "Gone")).status == 204
    revision = await disclosure(world)
    for name in ["owner", "contributor", "viewer"]:
        result = await restore(await world.browser(app, name), update, "Bring back")
        assert (result.status, result.json()) == (404, NOT_FOUND)
    result = await restore(owner, shown, "Not withdrawn")
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert (await update_row(world, update) or {})["withdrawn"] is True
    assert await disclosure(world) == revision


# AC4, AC5 adversarial: an administrator gets 409 for a write that the state does not allow: a
# correction or a second withdrawal of a withdrawn update, and a restoration of a published one.
# Nothing changes
async def test_state_conflicts(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    update = await published(admin, INTRANET, "State")
    result = await restore(admin, update, "Not withdrawn")
    assert (result.status, result.json()) == (409, UPDATE_NOT_WITHDRAWN)
    assert (await withdraw(admin, update, "Gone")).status == 204
    before, revision = await update_row(world, update), await disclosure(world)
    for result in [
        await correct(admin, update, "Edit", "Try", if_match=2),
        await withdraw(admin, update, "Again", if_match=2),
    ]:
        assert (result.status, result.json()) == (409, UPDATE_WITHDRAWN)
    assert await update_row(world, update) == before
    assert await disclosure(world) == revision


# AC5 (AT-12.24, PUB-01, AC-20): the revisions hold the original body and the corrected body,
# each with its actor, time and reason, oldest first. Also the withdrawal and the restoration
async def test_at12_24_revisions(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "First text")
    assert (await correct(owner, update, "Second text", "Typo")).status == 200
    assert (await withdraw(owner, update, "Duplicate", if_match=2)).status == 204
    assert (await restore(admin, update, "Not a duplicate")).status == 200
    result = await revisions(admin, update)
    assert result.status == 200, result.body
    page = result.json()
    items = page["items"]
    assert [(i["kind"], i["body"], i["reason"]) for i in items] == [
        ("published", "First text", None),
        ("corrected", "Second text", "Typo"),
        ("withdrawn", "Second text", "Duplicate"),
        ("restored", "Second text", "Not a duplicate"),
    ]
    owner_ref = {"id": str(world.users["owner"]), "name": "Owner"}
    admin_ref = {"id": str(world.users["admin"]), "name": "Admin"}
    assert [item["actor"] for item in items] == [owner_ref, owner_ref, owner_ref, admin_ref]
    times = [item["occurred_at"] for item in items]
    assert times == sorted(times) and page["total"] == 4 and page["next_cursor"] is None


# AC5 (AT-12.25, AT-02.42, AT-38.60, AC-20, spec 147 "Test guidance"): the owner, a Contributor
# and a Portfolio viewer who read the project get 403 on the revisions. A user who cannot read the
# project gets 404. No answer holds a retained body
@pytest.mark.parametrize(
    ("name", "expected"),
    [("owner", FORBIDDEN), ("contributor", FORBIDDEN), ("viewer", FORBIDDEN), ("stranger", None)],
)
async def test_at12_25_revisions_denied(
    app: FastAPI, world: World, name: str, expected: dict[str, Any] | None
) -> None:
    owner = await world.browser(app, "owner")
    project = INTRANET if expected is not None else RESEARCH
    update = await published(owner, project, "Original body")
    assert (await correct(owner, update, "Corrected body", "Fix")).status == 200
    result = await revisions(await world.browser(app, name), update)
    wanted = expected or NOT_FOUND
    assert (result.status, result.json()) == (wanted["status"], wanted)
    assert "Original body" not in result.body.decode()


# AC5 (AC-20, spec 147 section c): the administrator list holds the withdrawn updates with the
# withdrawal actor, time and reason. Another reader who asks for it gets 403
async def test_administrator_list_of_withdrawn(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    kept = await published(owner, INTRANET, "Kept")
    gone = await published(owner, INTRANET, "Gone")
    assert (await withdraw(owner, gone, "Wrong team")).status == 204
    result = await updates(admin, INTRANET, "include_withdrawn=true")
    assert result.status == 200, result.body
    page = result.json()
    assert [item["id"] for item in page["items"]] == [gone, kept] and page["total"] == 2
    withdrawal = page["items"][0]["withdrawal"]
    assert withdrawal["reason"] == "Wrong team"
    assert withdrawal["withdrawn_by"] == {"id": str(world.users["owner"]), "name": "Owner"}
    assert page["items"][0]["withdrawn"] is True and page["items"][1]["withdrawal"] is None
    for name in ["owner", "contributor", "viewer"]:
        denied = await updates(await world.browser(app, name), INTRANET, "include_withdrawn=true")
        assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert bodies((await updates(admin, INTRANET)).json()) == ["Kept"]


# AC3, AC4 (AC-10, PUB-01): after an owner change, the current owner corrects and withdraws an
# update of the former owner. The former owner gets 403
async def test_current_owner_corrects_former_owner_update(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "By the former owner")
    await run(
        world.engine,
        "UPDATE project SET owner_id = :u WHERE id = :id",
        u=world.users["contributor"],
        id=INTRANET,
    )
    result = await correct(owner, update, "Former", "Mine")
    assert (result.status, result.json()) == (403, FORBIDDEN)
    current = await world.browser(app, "contributor")
    corrected = await correct(current, update, "By the current owner", "Handover")
    assert corrected.status == 200, corrected.body
    assert corrected.json()["author"]["id"] == str(world.users["owner"])
    assert (await withdraw(current, update, "Outdated", if_match=2)).status == 204


# AC3, AC4, AC5 (LIF-03 "Correct, withdraw or restore published text", LIF-02): on an archived
# project the owner corrects and withdraws, and an administrator restores. Each bumps the
# disclosure revision
async def test_archived_project_allows_pub01(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "Before archive")
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    revision = await disclosure(world)
    assert (await correct(owner, update, "After archive", "Late fix")).status == 200
    assert (await withdraw(owner, update, "Obsolete", if_match=2)).status == 204
    assert (await restore(admin, update, "Keep it")).status == 200
    assert await disclosure(world) == revision + 3
    assert (await publish(owner, INTRANET, "New")).status == 403


# AC3 (AT-28.17, AT-28.18, D-05, CON-01): two editors of revision 1. The first correction wins.
# The second gets 409 with the current update and changes nothing
async def test_at28_stale_correction(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "Draft")
    assert (await correct(owner, update, "Correction A", "A")).status == 200
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    for result in [
        await correct(admin, update, "Correction B", "B"),
        await withdraw(admin, update, "B gone"),
    ]:
        assert result.status == 409, result.body
        problem = result.json()
        assert problem["type"] == "revision_conflict"
        assert (problem["current"]["body"], problem["current"]["revision"]) == ("Correction A", 2)
    assert bodies(await listed(world, app, "viewer", INTRANET)) == ["Correction A"]
    assert await outbox_after(world.engine, pos) == []
    assert await disclosure(world) == revision


# AC3 (CON-01): a missing or malformed `If-Match` gets 428 on a correction and a withdrawal
@pytest.mark.parametrize("if_match", [None, "1", 'W/"1"', '"x"', "*"])
async def test_if_match_required(app: FastAPI, world: World, if_match: str | None) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Tagged")
    for result in [
        await correct(owner, update, "New", "Reason", if_match=if_match),
        await withdraw(owner, update, "Reason", if_match=if_match),
    ]:
        assert (result.status, result.json()["type"]) == (428, "if_match_required")
    assert bodies(await listed(world, app, "viewer", INTRANET)) == ["Tagged"]


# AC3 adversarial (AC-28): the fresh actor decides. An owner downgraded to Portfolio viewer gets
# 403 on a publication and on a correction
async def test_downgraded_owner_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Before")
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["owner"],
    )
    for result in [
        await publish(owner, INTRANET, "After"),
        await correct(owner, update, "After", "Downgraded"),
        await withdraw(owner, update, "Downgraded"),
    ]:
        assert (result.status, result.json()) == (403, FORBIDDEN)
    assert bodies(await listed(world, app, "viewer", INTRANET)) == ["Before"]


# AC8 (AT-45.1, AT-45 sentence 3): a task edit, a task move and a project edit do not refresh a
# written update. Its publication time, `edited_at` and revision stay
async def test_at45_1_task_edit_keeps_update(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Status note")
    before = await update_row(world, update)
    contributor = await world.browser(app, "contributor")
    task = await new_task(contributor, PLATFORM, INTRANET, title="Work")
    assert (await patch_task(contributor, task["id"], {"title": "Work, edited"})).status == 200
    assert (await patch_project(owner, INTRANET, {"name": "Intranet, edited"})).status == 200
    assert await update_row(world, update) == before
    (latest,) = (await listed(world, app, "viewer", INTRANET))["items"]
    assert (latest["id"], latest["edited_at"], latest["revision"]) == (update, None, 1)


# AC2 (AT-37.28, 01 section 12.1): pages of 50 by default and at most 200. A page size of 201
# gets 422. A page of 2 continues with the cursor, newest first, with the full total
async def test_at37_28_paging(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    made = [await published(owner, INTRANET, f"Update {n}") for n in range(5)]
    assert (await updates(owner, INTRANET, "limit=201")).status == 422
    seen: list[str] = []
    query = "limit=2"
    while True:
        page = (await updates(owner, INTRANET, query)).json()
        assert page["total"] == 5
        seen += [item["id"] for item in page["items"]]
        if page["next_cursor"] is None:
            break
        query = f"limit=2&cursor={page['next_cursor']}"
    assert seen == list(reversed(made))


# AC2 adversarial: a cursor of the ordinary list does not open the administrator list, and a
# cursor of one project does not open another. Both get 400
async def test_cursor_bound_to_list(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    for n in range(3):
        await published(admin, INTRANET, f"Update {n}")
    cursor = (await updates(admin, INTRANET, "limit=1")).json()["next_cursor"]
    assert cursor is not None
    for project, extra in [(INTRANET, "&include_withdrawn=true"), (RESEARCH, "")]:
        result = await updates(admin, project, f"cursor={cursor}{extra}")
        assert (result.status, result.json()["type"]) == (400, "invalid_cursor")


# AC6 (AC-25 rule 20, DEC-62.15): a publication runs in the shared mode. A correction, a withdrawal
# and a restoration run in the access-change mode with `Timeouts(lock="2s", statement="10s")`
async def test_write_modes(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[bool, Any]] = []
    original = write.run_protected_write

    async def spy(*args: Any, access_change: bool = False, timeouts: Any = None) -> Any:
        calls.append((access_change, timeouts))
        return await original(*args, access_change=access_change, timeouts=timeouts)

    monkeypatch.setattr(service, "run_protected_write", spy)
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "Mode")
    assert (await correct(owner, update, "Mode 2", "Fix")).status == 200
    assert (await withdraw(owner, update, "Gone", if_match=2)).status == 204
    assert (await restore(admin, update, "Back")).status == 200
    timeouts = service.ACCESS_TIMEOUTS
    assert (timeouts.lock, timeouts.statement) == ("2s", "10s")
    assert calls == [(False, None), (True, timeouts), (True, timeouts), (True, timeouts)]


# Round 2. AC3, AC4, AC5, AC6 (AT-02.47, AT-02.48, AC-10, AC-20, AC-25 rule 20): an
# administrator without a grant to the restricted project corrects, withdraws and restores an
# update of its owner. Each answer, each revision row and one disclosure bump for each change.
# After the withdrawal, the owner, an ordinary reader, does not list the update
async def test_at02_47_ungranted_admin_on_restricted(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, PRIVATE, "Budget note")
    revision = await disclosure(world)
    corrected = await correct(admin, update, "Budget note, fixed", "Wrong total")
    assert corrected.status == 200, corrected.body
    assert (corrected.json()["body"], corrected.json()["revision"]) == ("Budget note, fixed", 2)
    assert await disclosure(world) == revision + 1
    assert (await withdraw(admin, update, "Not for this project", if_match=2)).status == 204
    assert await disclosure(world) == revision + 2
    page = (await updates(owner, PRIVATE)).json()
    assert (page["items"], page["total"]) == ([], 0)
    restored = await restore(admin, update, "Checked")
    assert (restored.status, restored.json()["revision"]) == (200, 4)
    assert await disclosure(world) == revision + 3
    owner_id, admin_id = str(world.users["owner"]), str(world.users["admin"])
    assert await revision_rows(world, update) == [
        {"kind": "published", "body": "Budget note", "reason": None, "actor_id": owner_id},
        {
            "kind": "corrected",
            "body": "Budget note, fixed",
            "reason": "Wrong total",
            "actor_id": admin_id,
        },
        {
            "kind": "withdrawn",
            "body": "Budget note, fixed",
            "reason": "Not for this project",
            "actor_id": admin_id,
        },
        {
            "kind": "restored",
            "body": "Budget note, fixed",
            "reason": "Checked",
            "actor_id": admin_id,
        },
    ]
    assert bodies((await updates(owner, PRIVATE)).json()) == ["Budget note, fixed"]


# Round 2. AC5 (AC-02, AC-20): a user who cannot read the project gets 404 on a restoration, for
# a withdrawn and for a published update. Nothing changes
async def test_restore_non_reader_not_found(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    gone = await published(owner, PRIVATE, "Gone")
    shown = await published(owner, PRIVATE, "Shown")
    assert (await withdraw(owner, gone, "Remove")).status == 204
    revision = await disclosure(world)
    for name in ["contributor", "viewer", "stranger"]:
        browser = await world.browser(app, name)
        for update in [gone, shown]:
            result = await restore(browser, update, "Mine")
            assert (result.status, result.json()) == (404, NOT_FOUND)
    assert (await update_row(world, gone) or {})["withdrawn"] is True
    assert await disclosure(world) == revision


# Round 2. AC3, AC4 (PUB-02): one clock reading for each change. `progress_published_at`, the
# `edited_at` of a correction and the `withdrawn_at` of a withdrawal equal the `occurred_at` of
# their revision rows
async def test_change_times_match_revisions(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "Timed")
    corrected = (await correct(owner, update, "Timed again", "Fix")).json()
    assert (await withdraw(owner, update, "Gone", if_match=2)).status == 204
    listed_admin = (await updates(admin, INTRANET, "include_withdrawn=true")).json()["items"][0]
    times = {
        item["kind"]: item["occurred_at"]
        for item in (await revisions(admin, update)).json()["items"]
    }
    assert corrected["progress_published_at"] == times["published"]
    assert corrected["edited_at"] == times["corrected"]
    assert listed_admin["withdrawal"]["withdrawn_at"] == times["withdrawn"]
    order = [
        datetime.fromisoformat(times[kind]) for kind in ("published", "corrected", "withdrawn")
    ]
    assert order == sorted(order) and len(set(order)) == 3


async def _walk(browser: Any, path_query: Any, size: int) -> tuple[list[str], list[int]]:
    """Every page of a list with `limit=size`: the item IDs in order and the total of each page."""
    seen: list[str] = []
    totals: list[int] = []
    cursor: str | None = None
    while True:
        query = f"limit={size}" + (f"&cursor={cursor}" if cursor else "")
        result = await path_query(browser, query)
        assert result.status == 200, result.body
        page = result.json()
        assert len(page["items"]) <= size
        seen += [item["id"] for item in page["items"]]
        totals.append(page["total"])
        cursor = page["next_cursor"]
        if cursor is None:
            return seen, totals


# Round 2. AC5 (AC-20, 01 section 12.1): the revisions page by 2 with the cursor, oldest first,
# with the full total on each page and no duplicate or gap
async def test_revisions_paging(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    update = await published(owner, INTRANET, "Version 1")
    for number in (2, 3, 4):
        result = await correct(owner, update, f"Version {number}", f"Step {number}", number - 1)
        assert result.status == 200, result.body
    assert (await withdraw(owner, update, "Gone", if_match=4)).status == 204
    assert (await restore(admin, update, "Back")).status == 200
    full = (await revisions(admin, update)).json()["items"]
    expected = [item["id"] for item in full]
    assert [item["kind"] for item in full] == [
        "published",
        "corrected",
        "corrected",
        "corrected",
        "withdrawn",
        "restored",
    ]
    seen, totals = await _walk(admin, lambda b, q: revisions(b, update, q), 2)
    assert seen == expected and len(set(seen)) == 6
    assert totals == [6, 6, 6]
    result = await revisions(admin, update, "limit=201")
    assert result.status == 422


# Round 2. AC5 (AC-20): the administrator list pages by 2 with the cursor, newest first, with the
# withdrawn updates in place, the full total on each page and no duplicate or gap
async def test_administrator_list_paging(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    made = [await published(owner, INTRANET, f"Update {n}") for n in range(5)]
    for update in (made[1], made[3]):
        assert (await withdraw(owner, update, "Gone")).status == 204
    seen, totals = await _walk(
        admin, lambda b, q: updates(b, INTRANET, f"{q}&include_withdrawn=true"), 2
    )
    assert seen == list(reversed(made))
    assert totals == [5, 5, 5]
    ordinary, ordinary_totals = await _walk(admin, lambda b, q: updates(b, INTRANET, q), 2)
    assert ordinary == [made[4], made[2], made[0]] and ordinary_totals == [3, 3]
