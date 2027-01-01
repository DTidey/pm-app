"""The Increment 4 catalogue cases of the owner transfer -- packet 165 AC2, AC4, AC5 and AC7.

`docs/acceptance/increment-4-catalogue.md`, the I4-10 rows of AT-19, AT-39, AT-103 and AT-143.
C (D-02, AT-19, DEC-62.3): the new owner gets the owner powers, the former owner loses them and
keeps only the access of other routes. C (AC-01): the role stays. P (D-02 historical references):
updates and history entries keep their author. C (ON-02, DEC-52.9): an administrator transfers a
project whose owner is inactive, and the project leaves the queue.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

import risk_support
from access_support import World, get, run
from detail_support import INTRANET, PRIVATE, RESEARCH
from grant_support import add_grant, list_grants
from live_support import live_client
from owner_support import project_state, put_owner
from rag_support import put_rag, rate, read_history, read_project
from subscription_support import frames_for, running, subscribed, token_of
from task_support import FORBIDDEN, INVALID_REFERENCE
from test_project_edit_api import patch_project
from update_support import correct, published, updates

CLOSURE_SECONDS = 5.0  # P (AC-27 rule 18)
SUSPEND = 'UPDATE "user" SET suspended = true WHERE id = :u'
DOWNGRADE = "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :u"
INACTIVE = "/api/v1/admin/inactive-owner-projects"


# AT-19.1 to AT-19.5, AT-39.7, AT-39.9: after the transfer the new owner sets the rating and adds a
# grant. The former owner's RAG change and target date edit are denied, the role stays
# Contributor, and the RAG entry of the former owner still names that owner as its actor
async def test_at19_1_5_39_7_9_owner_powers_move(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    current = await rate(owner, INTRANET, "green")
    assert (await put_owner(owner, INTRANET, world.users["contributor"], current)).status == 204
    new_owner = await world.browser(app, "contributor")
    changed = await put_rag(new_owner, INTRANET, "amber", "New owner", if_match=current + 1)
    assert changed.status == 200, changed.body
    granted = await add_grant(new_owner, INTRANET, user=world.users["stranger"])
    assert granted.status == 201, granted.body
    denied = await put_rag(owner, INTRANET, "red", "Former owner", if_match=current + 2)
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    edit = await patch_project(owner, INTRANET, {"target_date": "2027-06-30"}, if_match=current + 2)
    assert (edit.status, edit.json()) == (403, FORBIDDEN)
    role = await get(owner, "/api/v1/me")
    assert role.json()["role"] == "contributor"
    items = (await read_history(new_owner, INTRANET)).json()["items"]
    oldest = items[-1]
    assert oldest["action"] == "project.rag_changed"
    assert oldest["actor"]["id"] == str(world.users["owner"])


# AT-19.7, AT-39.6 (DEC-62.3, AC-04): the former owner keeps the read of a restricted project
# through another route: the granted Platform team (Research) or an own user grant (Private)
@pytest.mark.parametrize("route", ["team-grant", "user-grant"])
async def test_at19_7_39_6_former_owner_keeps_other_route(
    app: FastAPI, world: World, route: str
) -> None:
    owner = await world.browser(app, "owner")
    if route == "team-grant":  # the owner is a Platform member in the fixture
        project = RESEARCH
    else:
        added = await add_grant(owner, PRIVATE, user=world.users["owner"])
        assert added.status == 201, added.body
        project = PRIVATE
    assert (await put_owner(owner, project, world.users["contributor"])).status == 204
    read = await read_project(owner, project)
    assert read.status == 200 and "grants" not in read.json()


# AT-19.22 to AT-19.24: a transfer to an active administrator. The former owner's RAG change is
# denied. The administrator owner transfers on to a Contributor and still sets the rating
async def test_at19_22_24_transfer_to_and_from_administrator(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    assert (await put_owner(owner, INTRANET, world.users["admin"])).status == 204
    assert (await project_state(world, INTRANET))["owner_id"] == str(world.users["admin"])
    denied = await put_rag(owner, INTRANET, "red", "Former owner", if_match=2)
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert (await put_owner(admin, INTRANET, world.users["contributor"], if_match=2)).status == 204
    changed = await put_rag(admin, INTRANET, "green", "Administrator", if_match=3)
    assert changed.status == 200, changed.body


# AT-19.25, AT-19.26, AT-39.8, AT-39.10 (D-02, AC-10, AC-11, AC-20): after the transfer the former
# owner cannot correct an update or withdraw a risk. The update still names the former owner as
# its author, and the new owner corrects it
async def test_at19_25_26_39_8_10_former_owner_records(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    update = await published(owner, INTRANET, "Kick-off held")
    risk = await risk_support.created(owner, INTRANET)
    assert (await put_owner(owner, INTRANET, world.users["contributor"])).status == 204
    refused = await correct(owner, update, "Changed", "Former owner")
    assert (refused.status, refused.json()) == (403, FORBIDDEN)
    withdrawn = await risk_support.withdraw(owner, risk["id"], "Former owner")
    assert (withdrawn.status, withdrawn.json()) == (403, FORBIDDEN)
    new_owner = await world.browser(app, "contributor")
    (item,) = (await updates(new_owner, INTRANET)).json()["items"]
    assert item["author"]["id"] == str(world.users["owner"])
    fixed = await correct(new_owner, update, "Kick-off held on Monday", "Named the day")
    assert fixed.status == 200, fixed.body


async def _inactive_ids(app: FastAPI, world: World) -> list[str]:
    admin = await world.browser(app, "admin")
    page = await get(admin, INACTIVE)
    assert page.status == 200, page.body
    return [item["id"] for item in page.json()["items"]]


# AT-143.20, AT-143.21, AT-143.23, AT-143.24 (ON-02, DEC-52.9, D-02): the owner is suspended. A
# transfer to a Portfolio viewer is refused, and the owner stays. A transfer to an active
# Contributor makes the Contributor the owner, and the project leaves the queue
async def test_at143_20_21_23_24_suspended_owner(app: FastAPI, world: World) -> None:
    await run(world.engine, SUSPEND, u=world.users["owner"])
    assert str(INTRANET) in await _inactive_ids(app, world)
    admin = await world.browser(app, "admin")
    refused = await put_owner(admin, INTRANET, world.users["viewer"])
    assert (refused.status, refused.json()) == (422, INVALID_REFERENCE)
    assert (await project_state(world, INTRANET))["owner_id"] == str(world.users["owner"])
    assert (await put_owner(admin, INTRANET, world.users["stranger"])).status == 204
    assert (await project_state(world, INTRANET))["owner_id"] == str(world.users["stranger"])
    assert str(INTRANET) not in await _inactive_ids(app, world)


# AT-143.22 (ON-02, DEC-56.4): the owner is a Portfolio viewer. The administrator transfers the
# project to an active Contributor, and the project leaves the queue
async def test_at143_22_viewer_owner(app: FastAPI, world: World) -> None:
    await run(world.engine, DOWNGRADE, u=world.users["owner"])
    assert str(INTRANET) in await _inactive_ids(app, world)
    admin = await world.browser(app, "admin")
    assert (await put_owner(admin, INTRANET, world.users["contributor"])).status == 204
    assert str(INTRANET) not in await _inactive_ids(app, world)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


def _types(frames: list[dict[str, Any]]) -> list[str]:
    return sorted(frame["type"] for frame in frames)


# AT-103.16, AT-103.17, AT-103.20, AT-103.21 (AC-10 note 6, AC-29 rule 2): the owner of Research
# keeps the read through the Platform grant and has the page open. After the transfer the page
# refetches. The refetch holds the current rating and no grant list, and the history is 403
async def test_at103_16_17_20_21_former_owner_page_refetches(
    app: FastAPI, world: World, url: str
) -> None:
    owner = await world.browser(app, "owner")  # a Platform member in the fixture
    current = await rate(owner, RESEARCH, "green", "red", "amber")
    async with live_client(url, await token_of(world, app, "owner")) as client:
        await subscribed(client, "p", f"project:{RESEARCH}")
        transfer = await put_owner(owner, RESEARCH, world.users["contributor"], current)
        assert transfer.status == 204, transfer.body
        frames = await frames_for(client, CLOSURE_SECONDS)
    assert _types(frames) == ["project.changed", "view.refetch"]
    refetch = await read_project(owner, RESEARCH)
    assert refetch.status == 200 and "grants" not in refetch.json()
    assert refetch.json()["rag"]["rating"] == "amber"
    assert "Reason for green" not in refetch.body.decode()
    assert (await read_history(owner, RESEARCH)).status == 403
    assert (await list_grants(owner, RESEARCH)).status == 403
