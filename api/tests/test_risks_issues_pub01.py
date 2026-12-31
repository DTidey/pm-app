"""Risk/issue corrections, withdrawals, restorations, revisions and history -- packet 159 AC5,
AC7 and AC10.

I4-07 of spec 147, sections b, c and g. PUB-01 (C, Decision 2): a text change is a correction
with a reason and a revision, and readers see an "Edited" marker. PUB-01, PUB-03, AC-20 (C):
withdrawal with a reason by the owner or an administrator, restoration and revisions for
administrators only, a withdrawn record leaves every ordinary read. LIF-03 (C): every project
state. AC-25 rule 20 (C): a correction, a withdrawal and a restoration bump the disclosure
revision and write `access.changed` with the project ID (AT-87 style events, AT-12 bump cases).
CF-12, AC-10 note 6 (C): the owner and administrators read the history.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, run, value
from detail_support import INTRANET, PRIVATE
from lock_wait_support import WAIT_SECONDS
from outbox_support import highest_pos, outbox_after
from pm.modules.risks_issues import service
from pm.policy import write
from risk_support import (
    assert_no_write,
    before_write,
    created,
    disclosure,
    history,
    history_rows,
    patch,
    read,
    register,
    restore,
    revision_rows,
    revisions,
    risk_row,
    withdraw,
)
from task_support import FORBIDDEN, NOT_FOUND

WITHDRAWN = {
    "type": "risk_issue_withdrawn",
    "title": "The risk or issue is withdrawn.",
    "status": 409,
}
NOT_WITHDRAWN = {
    "type": "risk_issue_not_withdrawn",
    "title": "The risk or issue is not withdrawn.",
    "status": 409,
}


def event_pairs(rows: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    return [(row["event_type"], row["payload"]) for row in rows]


def bumped(kind: str, change: str = "risks_issues") -> list[tuple[str, dict[str, Any]]]:
    """The two outbox rows of a PUB-01 change: `access.changed` with the project ID, then
    `project.changed` with no text."""
    return [
        ("access.changed", {"kind": kind, "project_id": str(INTRANET)}),
        ("project.changed", {"project_id": str(INTRANET), "change": change, "changed_keys": []}),
    ]


# AC7 (AT-12.30, AT-12.36, PUB-01, Decision 2, AC-25 rule 20): the owner corrects the title, the
# description and the action notes with a reason. The record gets the "Edited" marker and revision
# 2. One `corrected` revision holds the new text and the reason. One history entry names the fields
# only. The disclosure revision rises by one, and `access.changed` names the project
async def test_at02_correction(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET, title="Old", description="Old text")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    body = {"title": "New", "description": "New text", "action_notes": "Call", "reason": "Typo"}
    result = await patch(owner, risk["id"], body)
    assert result.status == 200, result.body
    corrected = result.json()
    assert (corrected["title"], corrected["description"], corrected["action_notes"]) == (
        "New",
        "New text",
        "Call",
    )
    assert corrected["edited_at"] is not None and corrected["revision"] == 2
    assert corrected["created_at"] == risk["created_at"] and corrected["status"] == "open"
    rows = await revision_rows(world, risk["id"])
    assert [(row["kind"], row["title"], row["reason"]) for row in rows] == [
        ("created", "Old", None),
        ("corrected", "New", "Typo"),
    ]
    entry = (await history_rows(world, risk["id"]))[-1]
    assert entry["action"] == "risk_issue.corrected"
    assert entry["details"] == {"fields": ["title", "description", "action_notes"]}
    assert "Typo" not in str(entry) and "New text" not in str(entry)
    assert await disclosure(world) == revision + 1
    assert event_pairs(await outbox_after(world.engine, pos)) == bumped("risk_issue.corrected")
    viewer = (await read(await world.browser(app, "viewer"), risk["id"])).json()
    assert viewer["edited_at"] == corrected["edited_at"]


# AC7 adversarial: a correction with the stored text changes nothing, writes no revision, no
# history and no event, and bumps nothing. Null clears the description as a correction
async def test_same_text_correction(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET, description="Keep")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    same = await patch(owner, risk["id"], {"title": risk["title"], "reason": "None"})
    assert (same.status, same.json()) == (200, risk)
    assert await outbox_after(world.engine, pos) == [] and await disclosure(world) == revision
    cleared = await patch(owner, risk["id"], {"description": None, "reason": "Remove"})
    assert (cleared.json()["description"], cleared.json()["revision"]) == (None, 2)
    assert await disclosure(world) == revision + 1


# AC7 (AC-28, DEC-62.15): a correction runs in the access-change mode with the timeouts of
# DEC-62.15. A managed edit runs in the shared mode with no timeouts
async def test_write_modes(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[bool, object]] = []
    original = write.run_protected_write

    async def spy(*args: Any, **kwargs: Any) -> Any:
        calls.append((kwargs.get("access_change", False), kwargs.get("timeouts")))
        return await original(*args, **kwargs)

    monkeypatch.setattr(service, "run_protected_write", spy)
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    assert (await patch(owner, risk["id"], {"status": "closed"})).status == 200
    assert (
        await patch(owner, risk["id"], {"title": "T2", "reason": "R"}, if_match=2)
    ).status == 200
    assert (await withdraw(owner, risk["id"], if_match=3)).status == 204
    admin = await world.browser(app, "admin")
    assert (await restore(admin, risk["id"])).status == 200
    assert calls == [
        (False, None),
        (False, None),
        (True, service.ACCESS_TIMEOUTS),
        (True, service.ACCESS_TIMEOUTS),
        (True, service.ACCESS_TIMEOUTS),
    ]


# AC7 (AT-12.31, AT-12.40, AT-12.44, PUB-01, AC-20, PUB-03): the owner withdraws with a reason. The
# record leaves the register, the counts and every ordinary read: the owner and a viewer get 404. An
# administrator reads it with the withdrawal. The bump names the project, and the event is
# `withdrawn`
async def test_withdrawal(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET, title="Secret title")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await withdraw(owner, risk["id"], "Wrong project")
    assert (result.status, result.body) == (204, b"")
    assert await disclosure(world) == revision + 1
    pairs = event_pairs(await outbox_after(world.engine, pos))
    assert pairs == bumped("risk_issue.withdrawn", "withdrawn")
    assert "Secret" not in str(pairs) and "Wrong" not in str(pairs)
    for name in ("owner", "viewer", "contributor"):
        browser = await world.browser(app, name)
        assert (
            (await read(browser, risk["id"])).status,
            (await register(browser, INTRANET)).json()["total"],
        ) == (404, 0)
    seen = (await read(admin, risk["id"])).json()
    assert seen["withdrawn"] is True
    assert seen["withdrawal"]["reason"] is None  # the reason is in the administrator list
    listed = (await register(admin, INTRANET, "include_withdrawn=true")).json()
    assert listed["items"][0]["withdrawal"]["reason"] == "Wrong project"
    assert listed["items"][0]["withdrawal"]["withdrawn_by"]["id"] == str(world.users["owner"])
    assert (await register(owner, INTRANET, "include_withdrawn=true")).status == 403
    rows = await revision_rows(world, risk["id"])
    assert (rows[-1]["kind"], rows[-1]["title"], rows[-1]["reason"]) == (
        "withdrawn",
        "Secret title",
        "Wrong project",
    )


# AC7 adversarial: after a withdrawal the owner gets 404 on every route of the record. An
# administrator gets 409 `risk_issue_withdrawn` on a correction, a managed edit and a second
# withdrawal. Nothing changes
async def test_withdrawn_record_writes(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET)
    assert (await withdraw(owner, risk["id"])).status == 204
    before = await before_write(world)
    for call in (
        patch(owner, risk["id"], {"title": "X", "reason": "R"}, if_match=2),
        patch(owner, risk["id"], {"status": "closed"}, if_match=2),
        withdraw(owner, risk["id"], if_match=2),
        history(owner, risk["id"]),
        restore(owner, risk["id"]),
    ):
        result = await call
        assert (result.status, result.json()) == (404, NOT_FOUND)
    for call in (
        patch(admin, risk["id"], {"title": "X", "reason": "R"}, if_match=2),
        patch(admin, risk["id"], {"status": "closed"}, if_match=2),
        withdraw(admin, risk["id"], if_match=2),
    ):
        result = await call
        assert (result.status, result.json()) == (409, WITHDRAWN)
    assert (await risk_row(world, risk["id"]) or {})["revision"] == 2
    await assert_no_write(world, before)


# AC7 (AT-12.32, AT-12.41, PUB-01, AC-20): only administrators restore, with a reason. The record
# returns to the register with its original creation time. The bump names the project. The owner
# gets 403 on a record that is not withdrawn, an administrator 409. A missing reason gets 422
async def test_restoration(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET)
    before = await before_write(world)
    restore_live = await restore(owner, risk["id"])
    assert (restore_live.status, restore_live.json()) == (403, FORBIDDEN)
    assert ((await restore(admin, risk["id"])).json()) == NOT_WITHDRAWN
    await assert_no_write(world, before)
    assert (await withdraw(owner, risk["id"])).status == 204
    before = await before_write(world)
    assert (await restore(admin, risk["id"], None)).status == 422
    await assert_no_write(world, before)
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    result = await restore(admin, risk["id"], "Reviewed")
    assert result.status == 200, result.body
    restored = result.json()
    assert (restored["withdrawn"], restored["revision"], restored["created_at"]) == (
        False,
        3,
        risk["created_at"],
    )
    assert await disclosure(world) == revision + 1
    assert event_pairs(await outbox_after(world.engine, pos)) == bumped("risk_issue.restored")
    assert (await register(owner, INTRANET)).json()["total"] == 1
    actions = [row["action"] for row in await history_rows(world, risk["id"])]
    assert actions == ["risk_issue.created", "risk_issue.withdrawn", "risk_issue.restored"]


# AC7 (LIF-03 "Correct, withdraw or restore published text", spec 147 "Edge cases"): on an
# archived project the owner corrects and withdraws, and an administrator restores
@pytest.mark.parametrize("status", ["active", "completed"])
async def test_lif03_archived_allows_pub01(app: FastAPI, world: World, status: str) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET)
    await run(
        world.engine,
        "UPDATE project SET archived = true, lifecycle_status = :s WHERE id = :id",
        s=status,
        id=INTRANET,
    )
    assert (await patch(owner, risk["id"], {"title": "Fixed", "reason": "Typo"})).status == 200
    assert (await withdraw(owner, risk["id"], if_match=2)).status == 204
    assert (await restore(admin, risk["id"])).status == 200


# AC7 (AT-02.36, AT-02.37, AT-02.45, AT-02.46, AT-38.34, AT-38.35, PUB-01): a Contributor who is
# not the owner, here the responsible person, and a viewer get 403 on a withdrawal with a valid
# `If-Match`. A user who cannot read the project gets 404. A stale `If-Match` gets 409 with the
# current record (AT-28), a missing one 428. The record stays in the register
async def test_at38_withdrawal_denials(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET, responsible_person_id=str(world.users["contributor"]))
    private = await created(owner, PRIVATE)
    before = await before_write(world)
    for name in ("contributor", "viewer"):
        result = await withdraw(await world.browser(app, name), risk["id"])
        assert (result.status, result.json()) == (403, FORBIDDEN)
        hidden = await withdraw(await world.browser(app, name), private["id"])
        assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    stale = await withdraw(owner, risk["id"], if_match=5)
    assert (stale.status, stale.json()["current"]) == (409, risk)
    assert (await withdraw(owner, risk["id"], if_match=None)).status == 428
    assert (await withdraw(owner, risk["id"], reason=" ")).status == 422
    assert (await read(owner, risk["id"])).json() == risk
    assert (await register(owner, INTRANET)).json()["total"] == 1
    await assert_no_write(world, before)


# AC7 (AT-02.40, AT-02.41, AT-12.46, AT-12.47, AT-38.58, AT-38.59, AC-20): the owner, a Contributor
# who is not the owner and a viewer try to restore a withdrawn risk/issue. Each request is denied
# with the missing-record answer, because only administrators read withdrawn content. It stays
# withdrawn
async def test_restore_denials(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    assert (await withdraw(owner, risk["id"])).status == 204
    before = await before_write(world)
    for name in ("owner", "contributor", "viewer"):
        result = await restore(await world.browser(app, name), risk["id"])
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert (await risk_row(world, risk["id"]) or {})["withdrawn"] is True
    await assert_no_write(world, before)


# AC7 (AT-02.49, AT-02.50, AT-02.53, AT-02.54, AC-11, AC-20): an administrator without a grant to
# a restricted project creates, changes the status, corrects the title and withdraws
async def test_administrator_on_restricted_project(app: FastAPI, world: World) -> None:
    admin, owner = await world.browser(app, "admin"), await world.browser(app, "owner")
    risk = await created(admin, PRIVATE)
    assert risk["status"] == "open"
    status = await patch(admin, risk["id"], {"status": "in_progress"})
    assert status.json()["status"] == "in_progress"
    corrected = await patch(admin, risk["id"], {"title": "Admin title", "reason": "Fix"}, 2)
    assert corrected.json()["title"] == "Admin title"
    assert (await withdraw(admin, risk["id"], if_match=3)).status == 204
    assert (await register(owner, PRIVATE)).json()["items"] == []


# AC7 (AT-12.38, AT-12.45, AT-12.48, AT-12.49, AC-20, PUB-01): administrators read every revision,
# oldest first, with the text, reason, actor and time. The owner and a viewer get 403, an unreadable
# record 404
async def test_revisions(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET, title="First", action_notes="Old notes")
    body = {"title": "Second", "action_notes": "New notes", "reason": "Why"}
    assert (await patch(owner, risk["id"], body)).status == 200
    page = (await revisions(admin, risk["id"])).json()
    assert [
        (item["kind"], item["title"], item["action_notes"], item["reason"])
        for item in page["items"]
    ] == [("created", "First", "Old notes", None), ("corrected", "Second", "New notes", "Why")]
    assert page["items"][1]["actor"] == {"id": str(world.users["owner"]), "name": "Owner"}
    assert (page["total"], page["next_cursor"]) == (2, None)
    for name in ("owner", "viewer", "contributor"):
        result = await revisions(await world.browser(app, name), risk["id"])
        assert (result.status, result.json()) == (403, FORBIDDEN)
    private = await created(owner, PRIVATE)
    hidden = await revisions(await world.browser(app, "contributor"), private["id"])
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)


# AC7 (AC-20, PUB-01): the revisions page with a cursor, oldest first, with no gap and no repeat. A
# cursor of another risk/issue gets 400
async def test_revisions_pages(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET, title="T0")
    other = await created(owner, INTRANET)
    for number in (1, 2):
        body = {"title": f"T{number}", "reason": "Why"}
        assert (await patch(owner, risk["id"], body, number)).status == 200
    first = (await revisions(admin, risk["id"], "limit=1")).json()
    assert [item["title"] for item in first["items"]] == ["T0"] and first["total"] == 3
    second = (await revisions(admin, risk["id"], f"limit=1&cursor={first['next_cursor']}")).json()
    assert [item["title"] for item in second["items"]] == ["T1"]
    third = (await revisions(admin, risk["id"], f"limit=1&cursor={second['next_cursor']}")).json()
    assert [item["title"] for item in third["items"]] == ["T2"] and third["next_cursor"] is None
    wrong = await revisions(admin, other["id"], f"cursor={first['next_cursor']}")
    assert wrong.status == 400


# AC10 (CF-12, AC-10 note 6): the owner and administrators read the history, newest first, with
# the managed edit values and the responsible person names. The entries hold no text and no
# reason. A Contributor who is not the owner and a viewer get 403, an unreadable record 404
async def test_history(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    viewer_id = str(world.users["viewer"])
    risk = await created(owner, INTRANET, title="Hidden text")
    edit = {"status": "closed", "responsible_person_id": viewer_id}
    assert (await patch(owner, risk["id"], edit)).status == 200
    assert (await patch(owner, risk["id"], {"title": "T", "reason": "Secret"}, 2)).status == 200
    for name in ("owner", "admin"):
        result = await history(await world.browser(app, name), risk["id"])
        assert result.status == 200, result.body
        page = result.json()
        assert [item["action"] for item in page["items"]] == [
            "risk_issue.corrected",
            "risk_issue.edited",
            "risk_issue.created",
        ]
        corrected, edited, first = page["items"]
        assert corrected["fields"] == ["title"]
        assert edited["status"] == {"from_value": "open", "to_value": "closed"}
        assert edited["kind"] is None
        assert edited["responsible_person"] == {
            "from_person": None,
            "to_person": {"id": viewer_id, "name": "Viewer", "active": True},
        }
        assert (first["kind"], first["status"], first["responsible_person"]) == (
            "risk",
            "open",
            None,
        )
        assert "Secret" not in result.body.decode() and "Hidden" not in result.body.decode()
    for name in ("contributor", "viewer"):
        result = await history(await world.browser(app, name), risk["id"])
        assert (result.status, result.json()) == (403, FORBIDDEN)
    private = await created(owner, PRIVATE)
    hidden = await history(await world.browser(app, "viewer"), private["id"])
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)


# AC10 adversarial: the history pages with a cursor of the same record only. Another record's
# cursor gets 400
async def test_history_pages(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    other = await created(owner, INTRANET)
    for revision, status in enumerate(("in_progress", "closed", "open"), start=1):
        assert (await patch(owner, risk["id"], {"status": status}, revision)).status == 200
    first = (await history(owner, risk["id"], "limit=2")).json()
    assert (len(first["items"]), first["total"]) == (2, 4)
    second = (await history(owner, risk["id"], f"limit=2&cursor={first['next_cursor']}")).json()
    assert [item["action"] for item in second["items"]][-1] == "risk_issue.created"
    wrong = await history(owner, other["id"], f"cursor={first['next_cursor']}")
    assert wrong.status == 400


# AC7 (AC-10, AC-28): after an owner change, the former owner gets 403 on a correction and the new
# owner corrects
async def test_owner_change(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    risk = await created(owner, INTRANET)
    await run(
        world.engine,
        "UPDATE project SET owner_id = :u WHERE id = :id",
        u=world.users["contributor"],
        id=INTRANET,
    )
    before = await before_write(world)
    denied = await patch(owner, risk["id"], {"title": "X", "reason": "R"})
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    await assert_no_write(world, before)
    new_owner = await world.browser(app, "contributor")
    assert (await patch(new_owner, risk["id"], {"title": "X", "reason": "R"})).status == 200


# The backends that wait for a lock. The second restoration waits behind the first in the row lock
# queue, so `pg_blocking_pids()` names the first one, not the holder.
WAITING = "SELECT count(*) FROM pg_stat_activity WHERE cardinality(pg_blocking_pids(pid)) > 0"


async def _wait_for_waiters(world: World, count: int) -> None:
    """Wait until `count` backends wait for a lock, at most WAIT_SECONDS."""
    async with asyncio.timeout(WAIT_SECONDS):
        while await value(world.engine, WAITING) < count:
            await asyncio.sleep(0.05)  # a poll interval, not an ordering sleep


# AC7 (PUB-01, AC-20): two administrators restore the same withdrawn risk/issue at once. A test
# transaction holds `disclosure_revision` FOR UPDATE until both restorations wait for it, then
# releases it. The state check orders them: one succeeds, the other gets 409
# `risk_issue_not_withdrawn`. One disclosure bump, one `restored` revision and one history entry
async def test_concurrent_restorations(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first, second = await world.browser(app, "admin"), await world.browser(app, "admin")
    risk = await created(owner, INTRANET)
    assert (await withdraw(owner, risk["id"])).status == 204
    revision = await disclosure(world)
    async with world.engine.connect() as holder:
        transaction = await holder.begin()
        await holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
        tasks = [
            asyncio.create_task(restore(first, risk["id"], "First")),
            asyncio.create_task(restore(second, risk["id"], "Second")),
        ]
        await _wait_for_waiters(world, 2)
        await transaction.rollback()
        results = await asyncio.gather(*tasks)
    assert sorted(result.status for result in results) == [200, 409]
    (refused,) = [result for result in results if result.status == 409]
    assert refused.json() == NOT_WITHDRAWN
    assert await disclosure(world) == revision + 1
    kinds = [row["kind"] for row in await revision_rows(world, risk["id"])]
    assert kinds.count("restored") == 1
    actions = [row["action"] for row in await history_rows(world, risk["id"])]
    assert actions.count("risk_issue.restored") == 1
