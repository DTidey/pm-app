"""`access.changed` and `NOTIFY disclosure_changed` from every access change -- packet 026 AC4.

ARCHITECTURE.md 6.4 and AC-25 rule 20 (C): every disclosure revision increment publishes the
internal `access.changed` event. P (6.4): `bump_disclosure_revision()` also sends `NOTIFY
disclosure_changed` in the same transaction. AC-28 (C): a write by an old-team user that waits on
a team change is then denied, and writes no outbox row (spec 025, build plan 026).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.tasks.edit as edit_module
from access_support import World
from admin_support import DATA, PLATFORM, revision, send
from asgi_client import Result
from detail_support import patch_task
from outbox_support import highest_pos, listener, outbox_after, received
from task_support import NOT_FOUND, create_task, task_row
from test_task_team_access import _hold_after, _ordered

Write = Callable[[FastAPI, World], Awaitable[Result]]


async def _admin(app: FastAPI, world: World, method: str, path: str, body: Any = None) -> Result:
    return await send(await world.browser(app, "admin"), method, path, body)


async def _role(app: FastAPI, world: World) -> Result:
    path = f"/api/v1/users/{world.users['contributor']}"
    return await _admin(app, world, "PATCH", path, {"role": "portfolio_viewer"})


async def _suspend(app: FastAPI, world: World) -> Result:
    return await _admin(app, world, "POST", f"/api/v1/users/{world.users['contributor']}/suspend")


async def _add_member(app: FastAPI, world: World) -> Result:
    body = {"user_id": str(world.users["contributor"])}
    return await _admin(app, world, "POST", f"/api/v1/teams/{DATA}/memberships", body)


async def _remove_member(app: FastAPI, world: World) -> Result:
    path = f"/api/v1/teams/{PLATFORM}/memberships/{world.users['contributor']}"
    return await _admin(app, world, "DELETE", path)


def _user(kind: str, **extra: str) -> Callable[[World], dict[str, Any]]:
    return lambda world: {"kind": kind, "user_id": str(world.users["contributor"]), **extra}


def _member(kind: str, team: uuid.UUID) -> Callable[[World], dict[str, Any]]:
    return lambda world: {
        "kind": kind,
        "team_id": str(team),
        "user_id": str(world.users["contributor"]),
    }


ROLE_CHANGE = _user("user.role_changed", from_role="contributor", to_role="portfolio_viewer")


# AC4: each administrator access change writes one access.changed with its kind and IDs, sends
# one NOTIFY disclosure_changed, and increments the revision once
@pytest.mark.parametrize(
    ("write", "expected"),
    [
        (_role, ROLE_CHANGE),
        (_suspend, _user("user.suspended")),
        (_add_member, _member("team.membership_added", DATA)),
        (_remove_member, _member("team.membership_removed", PLATFORM)),
    ],
    ids=["role", "suspend", "add-member", "remove-member"],
)
async def test_access_change_publishes(
    app: FastAPI,
    world: World,
    identity_urls: tuple[str, str],
    write: Write,
    expected: Callable[[World], dict[str, Any]],
) -> None:
    start, before = await highest_pos(world.engine), await revision(world.engine)
    async with listener(identity_urls[0], "disclosure_changed") as listening:
        result = await write(app, world)
        assert result.status in (200, 201, 204), result.body
        assert await received(listening) == [("disclosure_changed", "")]
    rows = await outbox_after(world.engine, start)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        ("access.changed", expected(world))
    ]
    assert await revision(world.engine) == before + 1


# AC4: reactivation and team retirement also publish
async def test_reactivate_and_retire_publish(app: FastAPI, world: World) -> None:
    assert (await _suspend(app, world)).status == 200
    created = await _admin(app, world, "POST", "/api/v1/teams", {"name": "Short lived"})
    team = created.json()["id"]
    start = await highest_pos(world.engine)
    path = f"/api/v1/users/{world.users['contributor']}/reactivate"
    assert (await _admin(app, world, "POST", path)).status == 200
    assert (await _admin(app, world, "POST", f"/api/v1/teams/{team}/retire")).status == 200
    rows = await outbox_after(world.engine, start)
    assert [row["payload"] for row in rows] == [
        _user("user.reactivated")(world),
        {"kind": "team.retired", "team_id": team},
    ]


# AC4 adversarial: an access change request that changes nothing (same role, second suspension)
# or is refused (403 for a Contributor, 409 for a duplicate membership) publishes nothing
async def test_no_change_publishes_nothing(
    app: FastAPI, world: World, identity_urls: tuple[str, str]
) -> None:
    assert (await _suspend(app, world)).status == 200
    start = await highest_pos(world.engine)
    async with listener(identity_urls[0], "disclosure_changed") as listening:
        assert (await _suspend(app, world)).status == 200
        path = f"/api/v1/users/{world.users['owner']}"
        assert (await _admin(app, world, "PATCH", path, {"role": "contributor"})).status == 200
        owner = await world.browser(app, "owner")
        assert (
            await send(owner, "POST", f"/api/v1/users/{world.users['viewer']}/suspend")
        ).status == 403
        body = {"user_id": str(world.users["owner"])}
        duplicate = await _admin(app, world, "POST", f"/api/v1/teams/{PLATFORM}/memberships", body)
        assert duplicate.status == 409
        assert await received(listening) == []
    assert await outbox_after(world.engine, start) == []


async def _operational_task(app: FastAPI, world: World) -> dict[str, Any]:
    result = await create_task(await world.browser(app, "admin"), PLATFORM, None, "Operational")
    assert result.status == 201, result.body
    created: dict[str, Any] = result.json()
    return created


# AC4 (spec 025 d3, AC-25 rule 20): an operational-task team change increments the revision and
# writes access.changed with the old and new team, after its scope events
async def test_operational_team_change(app: FastAPI, world: World) -> None:
    created = await _operational_task(app, world)
    start, before = await highest_pos(world.engine), await revision(world.engine)
    admin = await world.browser(app, "admin")
    assert (
        await patch_task(admin, created["id"], {"team_id": str(DATA)}, if_match=1)
    ).status == 200
    rows = await outbox_after(world.engine, start)
    assert [row["event_type"] for row in rows] == [
        "task.left_board",  # packet 081: the old team board
        "column.changed",
        "task.changed",
        "access.changed",
    ]
    assert rows[0]["payload"] == {
        "task_id": created["id"],
        "project_id": None,
        "team_id": str(PLATFORM),
        "boards": ["team"],
    }
    assert rows[3]["payload"] == {
        "kind": "task.team_changed",
        "task_id": created["id"],
        "project_id": None,
        "from_team_id": str(PLATFORM),
        "to_team_id": str(DATA),
    }
    assert rows[1]["payload"]["boards"] == ["team"]
    assert await revision(world.engine) == before + 1


# AC4 (AC-28): an old-team user's write waits on the exclusive lock of the team change, then is
# denied with the missing-task 404. Only the team change writes outbox rows.
async def test_old_team_write_waits_then_denied(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = await _operational_task(app, world)
    admin, contributor = await world.browser(app, "admin"), await world.browser(app, "contributor")
    start = await highest_pos(world.engine)
    hold = _hold_after(monkeypatch, edit_module, "bump_disclosure_revision")
    changed, late = await _ordered(
        world,
        hold,
        patch_task(admin, created["id"], {"team_id": str(DATA)}, if_match=1),
        patch_task(contributor, created["id"], {"title": "Late"}, if_match=1),
    )
    assert changed.status == 200, changed.body
    assert (late.status, late.json()) == (404, NOT_FOUND)
    rows = await outbox_after(world.engine, start)
    assert [row["event_type"] for row in rows] == [
        "task.left_board",  # packet 081: the old team board
        "column.changed",
        "task.changed",
        "access.changed",
    ]
    assert all(row["payload"]["task_id"] == created["id"] for row in rows)
    assert (await task_row(world.engine, created["id"]))["title"] == "Operational"


# AC3 and AC4 adversarial (Codex round 2, generalising check): a reactivation of an enabled user,
# a removal of a non-member (404) and a second retirement (409) publish nothing and send no
# disclosure_changed
async def test_more_noop_access_writes(
    app: FastAPI, world: World, identity_urls: tuple[str, str]
) -> None:
    created = await _admin(app, world, "POST", "/api/v1/teams", {"name": "Retired twice"})
    team = created.json()["id"]
    assert (await _admin(app, world, "POST", f"/api/v1/teams/{team}/retire")).status == 200
    start = await highest_pos(world.engine)
    async with listener(identity_urls[0], "disclosure_changed") as listening:
        path = f"/api/v1/users/{world.users['contributor']}/reactivate"
        assert (await _admin(app, world, "POST", path)).status == 200
        path = f"/api/v1/teams/{DATA}/memberships/{world.users['contributor']}"
        assert (await _admin(app, world, "DELETE", path)).status == 404
        assert (await _admin(app, world, "POST", f"/api/v1/teams/{team}/retire")).status == 409
        assert await received(listening) == []
    assert await outbox_after(world.engine, start) == []
