"""`PUT /api/v1/projects/{project_id}/rag` and the RAG rating at creation -- packet 154 AC2-AC4.

I4-04 of spec 147, section g. PR-02 and PR-05 (C): a rating with a nonblank reason of at most
500 characters (DEC-62.11), a new history entry for each change, no change of status, priority or
date. AC-10 notes 2 to 5 (C): only the owner with the Contributor role and administrators. An
archived project refuses a change (DEC-27). AT-91, AT-93 and AT-28 (RAG) of the Increment 4
catalogue name the cases.
"""

from __future__ import annotations

import asyncio
import datetime
import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from detail_support import INTRANET, OLD_PILOT, PLATFORM, RESEARCH
from outbox_support import highest_pos, outbox_after
from pm.auth.models import Role
from pm.modules.projects.enums import LifecycleStatus
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from rag_support import (
    REASON,
    access_rows,
    disclosure,
    put_rag,
    rag_entries,
    rag_state,
    rate,
    read_project,
)
from task_support import FORBIDDEN, NOT_FOUND, create_task, move, write_headers
from test_authorize import ADMIN, CONTRIBUTOR, ME, OTHER, VIEWER

NOT_RATED = {"rating": "not_rated", "reason": None, "set_at": None, "set_by": None}
RAG_UNCHANGED = {
    "type": "rag_unchanged",
    "title": "The project is already Not rated.",
    "status": 422,
}


async def create(browser: Any, body: dict[str, Any]) -> Any:
    encoded = json.dumps(body).encode()
    headers = write_headers(browser)
    return await browser.send("POST", "/api/v1/projects", headers=headers, body=encoded)


async def assert_unchanged(
    world: World, project: uuid.UUID, state: dict[str, Any], entries: list[Any], pos: int
) -> None:
    """Nothing of the refused change committed: the RAG columns, the history and the outbox."""
    assert await rag_state(world, project) == state
    assert await rag_entries(world, project) == entries
    assert await outbox_after(world.engine, pos) == []


async def snapshot(world: World, project: uuid.UUID) -> tuple[dict[str, Any], list[Any], int]:
    return (
        await rag_state(world, project),
        await rag_entries(world, project),
        await highest_pos(world.engine),
    )


# AT-93.1 (PR-02, DEC-62.11): a project created without a rating is Not rated, with no entry
async def test_at93_1_new_project_not_rated(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    result = await create(owner, {"name": "Unrated"})
    assert result.status == 201, result.body
    assert result.json()["rag"] == NOT_RATED
    created = uuid.UUID(result.json()["id"])
    assert await rag_entries(world, created) == []
    assert (await read_project(owner, created)).json()["rag"] == NOT_RATED


# AT-93.2 to AT-93.5, AT-93.12 (PR-05): the owner sets Amber. The project shows the rating, the
# reason, who set it and when. One entry holds the value, the reason, the actor and the time.
# The revision rises by one, with the ETag
async def test_at93_2_5_12_owner_sets_amber(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    before = datetime.datetime.now(datetime.UTC)
    result = await put_rag(owner, INTRANET, "amber")
    assert result.status == 200, result.body
    rag = result.json()["rag"]
    assert (rag["rating"], rag["reason"]) == ("amber", REASON)
    assert rag["set_by"] == {"id": str(world.users["owner"]), "name": "Owner"}
    set_at = datetime.datetime.fromisoformat(rag["set_at"])
    assert before - datetime.timedelta(seconds=5) <= set_at
    assert (result.json()["revision"], result.header("etag")) == (2, '"2"')
    (entry,) = await rag_entries(world, INTRANET)
    assert entry["details"] == {"rating": "amber", "reason": REASON}
    assert entry["actor_id"] == str(world.users["owner"])
    assert entry["audience"] == "project_owner_and_administrators"
    assert datetime.datetime.fromisoformat(entry["occurred_at"]) == set_at
    assert (await read_project(owner, INTRANET)).json()["rag"] == rag


# AT-93.6, AT-93.7, AT-93.30 (PR-02, DEC-27): no reason, a blank reason or a reason of white
# space only is refused with 422, also for a return to Not rated. Nothing changes
@pytest.mark.parametrize(
    ("rating", "reason"),
    [("amber", None), ("amber", ""), ("amber", "   "), ("amber", "\t\n"), ("not_rated", None)],
)
async def test_at93_6_7_30_reason_required(
    app: FastAPI, world: World, rating: str, reason: str | None
) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "red")
    state, entries, pos = await snapshot(world, INTRANET)
    result = await put_rag(owner, INTRANET, rating, reason, revision)
    assert result.status == 422, result.body
    await assert_unchanged(world, INTRANET, state, entries, pos)


# AT-93.8 to AT-93.11 (PR-02, DEC-62.11, AT-37): 500 characters are accepted. 501 are refused
# without truncation, and the rating and the history stay. A character is a code point
async def test_at93_8_11_reason_limit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "green")
    state, entries, pos = await snapshot(world, INTRANET)
    refused = await put_rag(owner, INTRANET, "amber", "é" * 501, revision)
    assert refused.status == 422, refused.body
    await assert_unchanged(world, INTRANET, state, entries, pos)
    assert state["rag"] == "green"
    accepted = await put_rag(owner, INTRANET, "amber", "é" * 500, revision)
    assert accepted.status == 200, accepted.body
    assert (await rag_state(world, INTRANET))["rag_reason"] == "é" * 500


# AT-93.13, AT-93.14 (PR-05): a third rating keeps the two earlier entries unchanged, and the
# newest entry equals the current rating
async def test_at93_13_14_earlier_entries_stay(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "green", "amber")
    earlier = await rag_entries(world, INTRANET)
    result = await put_rag(owner, INTRANET, "red", "Third", revision)
    assert result.status == 200, result.body
    entries = await rag_entries(world, INTRANET)
    assert entries[:2] == earlier and len(entries) == 3
    current = result.json()["rag"]
    assert entries[-1]["details"] == {"rating": current["rating"], "reason": current["reason"]}


# AT-93.15 to AT-93.17 (PR-05): a RAG change changes no status, priority or date. Only the RAG
# columns, the revision and the update metadata change
async def test_at93_15_17_no_other_field(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await run(
        world.engine,
        "UPDATE project SET start_date = '2027-01-04', target_date = '2027-06-30',"
        " priority = 'high' WHERE id = :id",
        id=INTRANET,
    )
    before = (await read_project(owner, INTRANET)).json()
    result = await put_rag(owner, INTRANET, "red")
    assert result.status == 200, result.body
    after = result.json()
    changed = {key for key in after if after[key] != before[key]}
    assert changed == {"rag", "revision"}
    for key in ("lifecycle_status", "priority", "start_date", "target_date"):
        assert after[key] == before[key]


# AT-93.18 (PR-05): tasks of a rated project that move to Done never change the rating
async def test_at93_18_tasks_never_change_rating(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await rate(owner, INTRANET, "amber")
    state = await rag_state(world, INTRANET)
    for title in ("One", "Two"):
        created = await create_task(owner, PLATFORM, INTRANET, title)
        assert created.status == 201, created.body
        assert (await move(owner, created.json(), "done")).status == 200
    assert await rag_state(world, INTRANET) == state


# AT-93.19 to AT-93.21 (PR-05, DEC-27, AC-10 note 5): a status change to Completed keeps the
# rating. A Completed and a Cancelled project accept a change
@pytest.mark.parametrize("status", ["completed", "cancelled"])
async def test_at93_19_21_closed_projects_accept(app: FastAPI, world: World, status: str) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "amber")
    headers = write_headers(owner)
    headers["if-match"] = f'"{revision}"'
    body = json.dumps({"lifecycle_status": status}).encode()
    edited = await owner.send("PATCH", f"/api/v1/projects/{INTRANET}", headers=headers, body=body)
    assert edited.status == 200, edited.body
    assert edited.json()["rag"]["rating"] == "amber"
    result = await put_rag(owner, INTRANET, "green", "Closed well", revision + 1)
    assert result.status == 200, result.body
    assert (result.json()["lifecycle_status"], result.json()["rag"]["rating"]) == (status, "green")


# AT-93.22 to AT-93.25 (PR-05, DEC-27, LIF-03): an archived project refuses a change from its owner
# and from an administrator with 403. The rating and the history stay
@pytest.mark.parametrize("name", ["contributor", "admin"])
async def test_at93_22_25_archived_refused(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    await run(
        world.engine,
        "UPDATE project SET rag = 'red', rag_reason = 'Old', rag_set_at = now(),"
        " rag_set_by = :u WHERE id = :id",
        u=world.users["admin"],
        id=OLD_PILOT,
    )
    state, entries, pos = await snapshot(world, OLD_PILOT)
    result = await put_rag(browser, OLD_PILOT, "green", if_match=state["revision"])
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_unchanged(world, OLD_PILOT, state, entries, pos)


# AT-93.28, AT-93.29 (DEC-27): a project rated Red returns to Not rated with a reason. The
# project keeps the reason, the time and the person, and a new entry holds Not rated
async def test_at93_28_29_return_to_not_rated(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "red")
    result = await put_rag(owner, INTRANET, "not_rated", "Rating paused", revision)
    assert result.status == 200, result.body
    rag = result.json()["rag"]
    assert (rag["rating"], rag["reason"]) == ("not_rated", "Rating paused")
    assert rag["set_by"]["id"] == str(world.users["owner"]) and rag["set_at"] is not None
    state = await rag_state(world, INTRANET)
    assert (state["rag"], state["rag_reason"]) == (None, "Rating paused")
    entry = (await rag_entries(world, INTRANET))[-1]
    assert entry["details"] == {"rating": "not_rated", "reason": "Rating paused"}


# Spec 147 section g: Not rated on a project that is Not rated gets 422 rag_unchanged, for a new
# project and for a project returned to Not rated. Nothing changes
async def test_not_rated_twice_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    state, entries, pos = await snapshot(world, INTRANET)
    first = await put_rag(owner, INTRANET, "not_rated")
    assert (first.status, first.json()) == (422, RAG_UNCHANGED)
    await assert_unchanged(world, INTRANET, state, entries, pos)
    revision = await rate(owner, INTRANET, "amber", "not_rated")
    state, entries, pos = await snapshot(world, INTRANET)
    again = await put_rag(owner, INTRANET, "not_rated", "Again", revision)
    assert (again.status, again.json()) == (422, RAG_UNCHANGED)
    await assert_unchanged(world, INTRANET, state, entries, pos)


# Spec 147 section g: the same colour with a new reason is a new entry, and the revision rises
async def test_same_colour_new_reason_is_new_entry(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "amber")
    result = await put_rag(owner, INTRANET, "amber", "Still at risk", revision)
    assert result.status == 200, result.body
    assert result.json()["revision"] == revision + 1
    entries = await rag_entries(world, INTRANET)
    assert [entry["details"]["reason"] for entry in entries] == [
        "Reason for amber",
        "Still at risk",
    ]


# Spec 147 sections g and h: one `project.changed {change: detail}` row with the key `rag`. The
# write is no access change: no `access.changed` and no disclosure revision increment (note 8)
async def test_outbox_event(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    pos, revision = await highest_pos(world.engine), await disclosure(world)
    assert (await put_rag(owner, INTRANET, "red", "Secret reason text")).status == 200
    rows = await outbox_after(world.engine, pos)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        (
            "project.changed",
            {"project_id": str(INTRANET), "change": "detail", "changed_keys": ["rag"]},
        )
    ]
    assert "Secret" not in json.dumps(rows)
    assert await disclosure(world) == revision and await access_rows(world, pos) == 0


# AT-91.1 to AT-91.4, AT-91.26, AT-91.27 (AC-10 notes 2 and 4, AC-02): a Portfolio viewer and a
# non-owner Contributor who read the project get 403, for a change and for a first rating. The
# rating and the history stay. AT-91.5 and AT-91.6 are the web cases
@pytest.mark.parametrize("name", ["outsider", "viewer", "contributor", "stranger"])
@pytest.mark.parametrize("rated", [True, False], ids=["rated", "first-rating"])
async def test_at91_1_4_26_27_readers_denied(
    app: FastAPI, world: World, name: str, rated: bool
) -> None:
    if rated:
        await rate(await world.browser(app, "owner"), INTRANET, "amber")
    browser = await world.browser(app, name)
    assert (await read_project(browser, INTRANET)).status == 200
    state, entries, pos = await snapshot(world, INTRANET)
    result = await put_rag(browser, INTRANET, "red", if_match=state["revision"])
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_unchanged(world, INTRANET, state, entries, pos)


# AT-91.7, AT-91.8, AT-91.28 (AC-10 note 2, PR-05): the owner and an administrator set the first
# rating and change it. An administrator rates a restricted project of another owner
@pytest.mark.parametrize(("name", "project"), [("owner", INTRANET), ("admin", RESEARCH)])
async def test_at91_7_8_28_managers_rate(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    browser = await world.browser(app, name)
    first = await put_rag(browser, project, "amber")
    assert first.status == 200, first.body
    changed = await put_rag(browser, project, "green", "Recovered", if_match=2)
    assert changed.status == 200, changed.body
    assert changed.json()["rag"]["rating"] == "green"
    assert changed.json()["rag"]["set_by"]["id"] == str(world.users[name])


# AT-91.9, AT-91.10 (AC-10 note 3, AC-04): a former owner who is now a Portfolio viewer gets 403.
# The rating stays Amber
async def test_at91_9_10_downgraded_owner_denied(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "amber")
    await run(
        world.engine,
        "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :id",
        id=world.users["owner"],
    )
    state, entries, pos = await snapshot(world, INTRANET)
    result = await put_rag(owner, INTRANET, "red", if_match=revision)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    await assert_unchanged(world, INTRANET, state, entries, pos)
    assert state["rag"] == "amber"


# AT-91.11, AT-91.12 (AC-10 note 3, AC-04, OPS-02): a suspended owner with the old session is
# denied. The rating stays Amber
async def test_at91_11_12_suspended_owner_denied(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "amber")
    await run(
        world.engine, 'UPDATE "user" SET suspended = true WHERE id = :id', id=world.users["owner"]
    )
    state, entries, pos = await snapshot(world, INTRANET)
    result = await put_rag(owner, INTRANET, "red", if_match=revision)
    assert result.status == 401, result.body
    await assert_unchanged(world, INTRANET, state, entries, pos)


# AT-91.13, AT-91.14, AT-103.5 to AT-103.8 (AC-02, AC-10 note 6): a Portfolio viewer and a
# non-owner Contributor read the current rating, the reason, the date and who set it, on the
# detail and in the list. No answer holds an earlier entry
@pytest.mark.parametrize("name", ["viewer", "outsider", "contributor"])
async def test_at91_13_14_readers_read_current(app: FastAPI, world: World, name: str) -> None:
    owner = await world.browser(app, "owner")
    await rate(owner, INTRANET, "green", "red", "amber")
    current = (await read_project(owner, INTRANET)).json()["rag"]
    browser = await world.browser(app, name)
    detail = (await read_project(browser, INTRANET)).json()
    assert detail["rag"] == current and current["rating"] == "amber"
    assert set(current) == {"rating", "reason", "set_at", "set_by"}
    listed = next(
        item
        for item in (await get(browser, "/api/v1/projects")).json()["items"]
        if item["id"] == str(INTRANET)
    )
    assert listed["rag"] == current
    for earlier in ("Reason for green", "Reason for red"):
        assert earlier not in json.dumps(detail) and earlier not in json.dumps(listed)


# AT-91.17 to AT-91.19 (AC-04, POL-01, POL-03): a Contributor who cannot read a rated restricted
# project gets the missing-project answer for the detail and for a change. The list holds no
# rating or reason of it
async def test_at91_17_19_unreadable_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    await rate(admin, RESEARCH, "red")
    stranger = await world.browser(app, "stranger")
    detail = await read_project(stranger, RESEARCH)
    assert (detail.status, detail.json()) == (404, NOT_FOUND)
    listed = json.dumps((await get(stranger, "/api/v1/projects")).json())
    assert str(RESEARCH) not in listed and "Reason for red" not in listed
    state, entries, pos = await snapshot(world, RESEARCH)
    change = await put_rag(stranger, RESEARCH, "green", if_match=state["revision"])
    missing = await put_rag(stranger, uuid.uuid7(), "green")
    assert (change.status, change.json()) == (404, NOT_FOUND)
    assert (missing.status, missing.json()) == (404, NOT_FOUND)
    await assert_unchanged(world, RESEARCH, state, entries, pos)


# AT-28.14 to AT-28.16 (D-05, CON-01): editors A and B read revision n. A saves a change. B
# sends a change with revision n and gets 409 with the current project. The rating and the
# history hold only the change of A
async def test_at28_14_16_stale_revision(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    assert (await put_rag(owner, INTRANET, "amber", "From A")).status == 200
    stale = await put_rag(admin, INTRANET, "red", "From B")
    assert stale.status == 409, stale.body
    assert stale.json()["type"] == "revision_conflict"
    assert stale.json()["current"]["rag"]["reason"] == "From A"
    assert stale.json()["current"]["revision"] == 2
    entries = await rag_entries(world, INTRANET)
    assert [entry["details"]["reason"] for entry in entries] == ["From A"]
    assert (await rag_state(world, INTRANET))["rag"] == "amber"


# CON-01 adversarial: no If-Match, a weak tag and a list get 428. Nothing changes
@pytest.mark.parametrize("if_match", [None, 'W/"1"', '"1", "2"', "*"])
async def test_if_match_required(app: FastAPI, world: World, if_match: str | None) -> None:
    owner = await world.browser(app, "owner")
    state, entries, pos = await snapshot(world, INTRANET)
    result = await put_rag(owner, INTRANET, "amber", if_match=if_match)
    assert result.status == 428, result.body
    await assert_unchanged(world, INTRANET, state, entries, pos)


# Adversarial: an unknown rating, an extra field and a lifecycle status in the body get 422. The
# project PATCH still refuses `rag` and `rag_reason` (packet 150). Nothing changes
@pytest.mark.parametrize(
    "extra",
    [{"rating": "purple"}, {"rating": "AMBER"}, {"lifecycle_status": "completed"}, {"rag": "red"}],
)
async def test_adversarial_body_refused(app: FastAPI, world: World, extra: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    state, entries, pos = await snapshot(world, INTRANET)
    rating = extra.pop("rating", "amber")
    result = await put_rag(owner, INTRANET, rating, **extra)
    assert result.status == 422, result.body
    headers = write_headers(owner)
    headers["if-match"] = '"1"'
    body = json.dumps({"rag": "red", "rag_reason": "x"}).encode()
    patch = await owner.send("PATCH", f"/api/v1/projects/{INTRANET}", headers=headers, body=body)
    assert patch.status == 422, patch.body
    await assert_unchanged(world, INTRANET, state, entries, pos)


# Adversarial (AC-28 rule 8): two concurrent changes with the same If-Match are ordered. One
# succeeds, the other gets 409, and exactly one entry is written
async def test_adversarial_concurrent_changes(app: FastAPI, world: World) -> None:
    owner, admin = await world.browser(app, "owner"), await world.browser(app, "admin")
    results = await asyncio.gather(
        put_rag(owner, INTRANET, "amber", "Owner"), put_rag(admin, INTRANET, "red", "Admin")
    )
    assert sorted(result.status for result in results) == [200, 409]
    assert len(await rag_entries(world, INTRANET)) == 1
    assert (await rag_state(world, INTRANET))["revision"] == 2


# AT-93.33 (PR-02, PR-05): a Contributor creates a project with Amber and a reason. The project
# holds the rating, and one entry is written in the create transaction
async def test_at93_33_create_with_rating(app: FastAPI, world: World) -> None:
    contributor = await world.browser(app, "contributor")
    result = await create(contributor, {"name": "Rated", "rag": "amber", "rag_reason": REASON})
    assert result.status == 201, result.body
    body = result.json()
    assert (body["rag"]["rating"], body["rag"]["reason"]) == ("amber", REASON)
    assert body["rag"]["set_by"]["id"] == str(world.users["contributor"])
    assert body["revision"] == 1
    (entry,) = await rag_entries(world, uuid.UUID(body["id"]))
    assert entry["details"] == {"rating": "amber", "reason": REASON}
    assert entry["actor_id"] == str(world.users["contributor"])


# AT-93.34, AT-93.35 (PR-02, PR-05): a rating without a reason, a reason without a rating, a
# blank or too long reason and `not_rated` at creation get 422. No project is created
@pytest.mark.parametrize(
    "extra",
    [
        {"rag": "amber"},
        {"rag_reason": REASON},
        {"rag": "amber", "rag_reason": " "},
        {"rag": "amber", "rag_reason": "x" * 501},
        {"rag": "not_rated", "rag_reason": REASON},
        {"rag": "amber", "rag_reason": None},
    ],
)
async def test_at93_34_35_create_refused(app: FastAPI, world: World, extra: dict[str, Any]) -> None:
    contributor = await world.browser(app, "contributor")
    count = "SELECT count(*) FROM project WHERE name = 'Refused'"
    result = await create(contributor, {"name": "Refused", **extra})
    assert result.status == 422, result.body
    assert await value(world.engine, count) == 0


# AC-10 notes 2 to 6 (unit, no Docker): `project.set_rag` allows the owner with the Contributor
# role and an administrator on a project that is not archived. `project.history.read` allows them
# in every state. A viewer owner, a disabled owner and other users are denied
@pytest.mark.parametrize(
    ("role", "owned", "enabled", "archived", "set_rag", "history"),
    [
        (ADMIN, False, True, False, True, True),
        (ADMIN, False, True, True, False, True),
        (CONTRIBUTOR, True, True, False, True, True),
        (CONTRIBUTOR, True, True, True, False, True),
        (CONTRIBUTOR, False, True, False, False, False),
        (VIEWER, True, True, False, False, False),
        (VIEWER, False, True, False, False, False),
        (CONTRIBUTOR, True, False, False, False, False),
    ],
)
def test_rag_and_history_rules(
    role: Role, owned: bool, enabled: bool, archived: bool, set_rag: bool, history: bool
) -> None:
    actor = Actor(ME, role, enabled, frozenset(), 0)
    record = ProjectRecord(
        id=uuid.uuid7(),
        owner_id=ME if owned else OTHER,
        archived=archived,
        lifecycle_status=LifecycleStatus.COMPLETED,
    )
    assert authorize(actor, Action.PROJECT_SET_RAG, record) is set_rag
    assert authorize(actor, Action.PROJECT_HISTORY_READ, record) is history
