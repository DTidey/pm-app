"""The RAG change and access -- packet 154 AC6 to AC8.

Note 8 (C, DEC-61.1): "Setting or changing the RAG rating never grants or removes access." The
write runs in the shared mode of `run_protected_write()`, never calls
`bump_disclosure_revision()` and writes no `access.changed` (spec 147 section g).

AT-106 (C, AC-28, DEC-47.2): controlled pauses run the owner-only RAG change against each
revocation in both orders. No route changes a role grant or an owner yet in this test, so the
revocations are the SQL access changes of `test_project_link_access.py` (packet 120, spec 147
section d). A grant removal proves the commit order only (DEC-50.6).

AT-103 (LIVE): a RAG change reaches the open project page as `project.changed {change: detail}`
with no value, and the refetch holds the current rating only.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import select

import pm.modules.projects.rag as rag_module
import pm.policy.write as write_module
from access_support import World, make_user, run, value
from asgi_client import Result
from detail_support import INTRANET, PLATFORM, RESEARCH, new_task
from identity_support import Browser
from live_support import live_client
from outbox_support import highest_pos
from pm.auth.models import Role
from pm.modules.projects.models import project_access_grant
from pm.modules.tasks.models import task
from pm.policy.selectors import visible_projects, visible_tasks
from rag_support import (
    access_rows,
    disclosure,
    put_rag,
    rag_entries,
    rag_state,
    rate,
    read_history,
    read_project,
)
from subscription_support import clean, next_frame, running, subscribed, token_of
from task_support import FORBIDDEN
from test_project_link_access import (
    GRANT_REMOVAL,
    OWNER_TRANSFER,
    _grant_result,
    _revoke,
    _revoke_first,
    _transfer_result,
)
from test_task_team_access import (
    REVISION_FOR_SHARE,
    REVISION_FOR_UPDATE,
    Hold,
    _hold_after,
    _ordered,
    _record_statements,
)

DOWNGRADE = "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :owner"
NOTE8_USERS = ("owner", "admin", "granted", "contributor", "stranger", "viewer")


# ---- Note 8 proof (spec 147 section g, AT-91.20 to AT-91.25) ----


async def _note8_world(world: World) -> None:
    """Step 1: Research is restricted, with its owner and the Platform team grant. `contributor`
    is a Platform member. A new Contributor `granted` and the Portfolio viewer get user grants.
    `stranger` is an ungranted Contributor. One task of Research gives the task sets."""
    world.users["granted"] = await make_user(world.engine, "granted", Role.CONTRIBUTOR)
    for name in ("granted", "viewer"):
        await run(
            world.engine,
            "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
            " VALUES (gen_random_uuid(), :p, :u, :a)",
            p=RESEARCH,
            u=world.users[name],
            a=world.users["admin"],
        )


async def _access_state(app: FastAPI, world: World) -> dict[str, Any]:
    """Step 2: the disclosure revision, the visible projects and tasks of each user, the grant
    rows of the project and the status code of each user's project read."""
    state: dict[str, Any] = {"revision": await disclosure(world)}
    async with world.engine.connect() as connection:
        for name in NOTE8_USERS:
            actor = await world.actor(name)
            projects = await connection.execute(visible_projects(actor))
            tasks = await connection.execute(visible_tasks(actor).with_only_columns(task.c.id))
            state[f"{name}:projects"] = sorted(str(row.id) for row in projects)
            state[f"{name}:tasks"] = sorted(str(row.id) for row in tasks)
        grants = select(project_access_grant).where(project_access_grant.c.project_id == RESEARCH)
        state["grants"] = sorted(str(row._mapping) for row in await connection.execute(grants))
    for name in NOTE8_USERS:
        read = await read_project(await world.browser(app, name), RESEARCH)
        state[f"{name}:read"] = read.status
    return state


# AT-91.20 to AT-91.25 (C, DEC-61.1, note 8): the owner sets Amber, changes it to Red, then
# returns it to Not rated. After each step the disclosure revision, every visible project and
# task set and the grant rows are unchanged, no `access.changed` row is in the outbox, and each
# user's project read gives the same status code as before
async def test_at91_20_25_note8_proof(app: FastAPI, world: World) -> None:
    await _note8_world(world)
    owner = await world.browser(app, "owner")
    await new_task(owner, project=RESEARCH, title="Research task")
    before = await _access_state(app, world)
    assert before["stranger:read"] == 404 and before["viewer:read"] == 200
    assert before["granted:read"] == before["contributor:read"] == 200
    assert before["contributor:tasks"] and before["viewer:tasks"] == []
    pos = await highest_pos(world.engine)
    revision = 1
    for rating in ("amber", "red", "not_rated"):
        result = await put_rag(owner, RESEARCH, rating, f"Step {rating}", revision)
        assert result.status == 200, result.body
        revision = result.json()["revision"]
        assert await _access_state(app, world) == before
        assert await access_rows(world, pos) == 0
    assert len(await rag_entries(world, RESEARCH)) == 3


# Note 8 (spec 147 section g): the shared mode. One `disclosure_revision` FOR SHARE first, then
# the project row FOR NO KEY UPDATE. No FOR UPDATE of the revision row and no increment
async def test_note8_shared_mode(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    statements = _record_statements(app)
    assert (await put_rag(owner, INTRANET, "amber")).status == 200
    assert statements.count(REVISION_FOR_SHARE) == 1
    assert REVISION_FOR_UPDATE not in statements
    assert not any(s.startswith("UPDATE disclosure_revision") for s in statements)
    shared = statements.index(REVISION_FOR_SHARE)
    locks = [s for s in statements[shared:] if " FOR " in s]
    assert locks[0] == REVISION_FOR_SHARE
    assert locks[1].endswith("FOR NO KEY UPDATE OF project")


# Note 8: the RAG write never calls `bump_disclosure_revision()`. A replacement that fails the
# write if it runs leaves the change working
async def test_note8_never_bumps(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def forbidden(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("a RAG change bumped the disclosure revision")

    monkeypatch.setattr(write_module, "bump_disclosure_revision", forbidden)
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "amber", "red")
    assert (await put_rag(owner, INTRANET, "not_rated", "Paused", revision)).status == 200


# ---- AT-106, the owner-only RAG change (AC-28, DEC-47.2) ----


async def _rag_first(world: World, owner: Browser, hold: Hold, revocation: Any) -> Result:
    """The RAG change holds its locks after its history entry. The revocation waits, then
    commits after the RAG change."""
    change = put_rag(owner, INTRANET, "red", "Before the revocation")
    rag, _ = await _ordered(world, hold, change, revocation)
    return rag


async def _assert_rejected(world: World, result: Result, start: int) -> None:
    """Revocation first: the RAG change gets 403 and nothing of it commits."""
    assert (result.status, result.json()) == (403, FORBIDDEN)
    state = await rag_state(world, INTRANET)
    assert (state["rag"], state["revision"]) == (None, 1)
    assert await rag_entries(world, INTRANET) == []
    assert await disclosure(world) == start + 1  # the revocation only


async def _assert_rag_stays(world: World, owner: Browser, rag: Result) -> None:
    """RAG change first: it stays, and the next RAG change of the former owner is denied."""
    assert rag.status == 200, rag.body
    assert (await rag_state(world, INTRANET))["rag"] == "red"
    following = await put_rag(owner, INTRANET, "green", "Next", if_match=2)
    assert (following.status, following.json()) == (403, FORBIDDEN)
    assert (await rag_state(world, INTRANET))["rag"] == "red"
    assert len(await rag_entries(world, INTRANET)) == 1


async def _downgrade_result(world: World) -> Result:
    await _revoke(world, DOWNGRADE, owner=world.users["owner"])
    return Result(status=200, headers=[], body=b"")


# AT-106.25 to AT-106.29 (AC-28 rules 1, 5 and 8): a downgrade of the owner to Portfolio viewer.
# Revocation first: the RAG change is rejected, the rating and the history stay. RAG change first:
# it stays, and the next RAG change is denied
@pytest.mark.parametrize("first", ["revocation", "rag"])
async def test_at106_25_29_downgrade(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    start = await disclosure(world)
    if first == "revocation":
        hold = Hold()
        downgrade = _revoke(world, DOWNGRADE, hold, owner=world.users["owner"])
        change = put_rag(owner, INTRANET, "red", "After the revocation")
        await _assert_rejected(world, await _revoke_first(world, hold, downgrade, change), start)
        return
    hold = _hold_after(monkeypatch, rag_module, "record_project_activity")
    rag = await _rag_first(world, owner, hold, _downgrade_result(world))
    await _assert_rag_stays(world, owner, rag)


# AT-106.30 to AT-106.34 (AC-28 rules 1, 5 and 8): an owner transfer to another Contributor.
# Revocation first: the RAG change is rejected and nothing commits. RAG change first: it stays,
# and the next RAG change of the former owner is denied
@pytest.mark.parametrize("first", ["revocation", "rag"])
async def test_at106_30_34_owner_transfer(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    start = await disclosure(world)
    params = {"admin": world.users["contributor"], "project": INTRANET}
    if first == "revocation":
        hold = Hold()
        transfer = _revoke(world, OWNER_TRANSFER, hold, **params)
        change = put_rag(owner, INTRANET, "red", "After the revocation")
        await _assert_rejected(world, await _revoke_first(world, hold, transfer, change), start)
        return
    hold = _hold_after(monkeypatch, rag_module, "record_project_activity")
    rag = await _rag_first(world, owner, hold, _transfer_result(world, params))
    await _assert_rag_stays(world, owner, rag)
    owner_id = await value(world.engine, "SELECT owner_id FROM project WHERE id = :p", p=INTRANET)
    assert owner_id == world.users["contributor"]


# AT-106.35, AT-106.36 (DEC-50.6, spec 147 section d): the removal of the Platform team grant to
# Research. The owner's RAG change does not depend on a grant, so it commits in both orders. The
# pair proves the commit order only. The grantee loses the read in both orders
@pytest.mark.parametrize("first", ["revocation", "rag"])
async def test_at106_35_36_grant_removal(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    owner = await world.browser(app, "owner")
    grantee = await world.browser(app, "contributor")
    assert (await read_project(grantee, RESEARCH)).status == 200
    start = await disclosure(world)
    params = {"project": RESEARCH, "team": PLATFORM}
    change = put_rag(owner, RESEARCH, "amber", "Order only")
    if first == "revocation":
        hold = Hold()
        removal = _revoke(world, GRANT_REMOVAL, hold, **params)
        result = await _revoke_first(world, hold, removal, change)
    else:
        hold = _hold_after(monkeypatch, rag_module, "record_project_activity")
        result, _ = await _ordered(world, hold, change, _grant_result(world, params))
    assert result.status == 200, result.body
    assert (await rag_state(world, RESEARCH))["rag"] == "amber"
    assert len(await rag_entries(world, RESEARCH)) == 1
    assert await disclosure(world) == start + 1  # the removal only
    assert (await read_project(grantee, RESEARCH)).status == 404


# ---- AT-103 LIVE: the open project page ----


@pytest.fixture
async def url(app: FastAPI) -> Any:
    async with running(app) as found:
        yield found


# AT-103.9, AT-103.10, AT-103.18, AT-103.19, AT-62.41 (AC-10 note 6, DEC-29, RT-01): a Portfolio
# viewer and a non-owner Contributor with the page open get one `detail` frame with no value. The
# refetch holds the current rating and no earlier entry. The history stays 403 for both
async def test_at103_9_10_18_19_live_refetch(app: FastAPI, world: World, url: str) -> None:
    owner = await world.browser(app, "owner")
    revision = await rate(owner, INTRANET, "green", "red")
    async with (
        live_client(url, await token_of(world, app, "viewer")) as viewer,
        live_client(url, await token_of(world, app, "contributor")) as contributor,
    ):
        await subscribed(viewer, "v", f"project:{INTRANET}")
        await subscribed(contributor, "c", f"project:{INTRANET}")
        assert (await put_rag(owner, INTRANET, "amber", "Third change", revision)).status == 200
        seen = [await next_frame(viewer), await next_frame(contributor)]
    assert [frame["change"] for frame in seen] == ["detail", "detail"]
    assert all(set(frame) == {"type", "sub", "project_id", "change"} for frame in seen)
    assert clean(seen) and "Third" not in json.dumps(seen)
    for name in ("viewer", "contributor"):
        browser = await world.browser(app, name)
        refetch = (await read_project(browser, INTRANET)).body.decode()
        assert '"rating":"amber"' in refetch and "Third change" in refetch
        assert "Reason for green" not in refetch and "Reason for red" not in refetch
        assert (await read_history(browser, INTRANET)).status == 403


# Adversarial (AC-27 rule 7): a user who cannot read the project gets no frame. The `detail`
# frame goes only to readers of the page
async def test_adversarial_unreadable_page_gets_nothing(
    app: FastAPI, world: World, url: str
) -> None:
    admin = await world.browser(app, "admin")
    async with live_client(url, await token_of(world, app, "stranger")) as stranger:
        await subscribed(stranger, "i", f"project:{INTRANET}")
        assert (await put_rag(admin, RESEARCH, "red", "Hidden change")).status == 200
        assert (await put_rag(admin, INTRANET, "amber", "Visible change")).status == 200
        frame = await next_frame(stranger)
    assert (frame["sub"], frame["project_id"]) == ("i", str(INTRANET))
    assert str(RESEARCH) not in json.dumps(frame)
