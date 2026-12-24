"""AT-101 as written, with its project-link case and the N-005 reconnect case -- packet 095.

Spec 065 build plan row I3-22 (DEC-45, build-plan condition 3). AT-101 (C, AC-27 rule 12): task T
of restricted project A is on a team board. Watchers 1-4 read T. Watcher 1 loaded T, watcher 2 has
a filter that excludes T, watcher 3 did not load the page that holds T, and watcher 4 loaded T and
then reconnected. Watcher 5 is on the same board and cannot read A. T moves to a project that
none of them can read.

Fixture: A is Private budget (restricted to the owner). B is Finance review, which none of the
watchers reads. Watcher 1 is the owner. Watchers 2-4 are Contributor members of Platform with a
person grant to Private budget. Watcher 5 is a Contributor member of Platform with no grant. The
admin makes the move and watches the board as the control: it reads T in both scopes.

The server does not know what a client loaded, so watchers 1-3 differ only in their REST reads.
The browser part runs in `e2e/tests/at101-left-board.spec.ts`.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from websockets.asyncio.client import ClientConnection

from access_support import World, make_user, run
from admin_support import PLATFORM
from asgi_client import Result
from detail_support import FINANCE, add_member, new_task, patch_task, read_task
from identity_support import Browser
from link_support import is_not_found, link
from live_support import live_client
from pm.auth.models import Role
from pm.operator.access_fixture import project_id
from subscription_support import (
    INTRANET,
    PRIVATE,
    clean,
    frames_for,
    next_frame,
    running,
    subscribed,
    token_of,
)
from team_board_support import team_board, team_column

QUIET_SECONDS = 1.5  # long enough for a frame of the hub on a loaded host (RT-01 is about 1 s)
WATCHERS = ("w1", "w2", "w3", "w4")
TITLE = "AT-101 task T"
BOARD_PACK = project_id("Board pack")  # restricted, team grant to Data only


def team() -> str:
    return f"team-board:{PLATFORM}"


def left(sub: str, task_id: str) -> dict[str, Any]:
    return {"type": "task.left_board", "sub": sub, "task_id": task_id}


def created(sub: str) -> dict[str, Any]:
    return {"type": "column.changed", "sub": sub, "column": "todo", "change": "created"}


def scope(sub: str) -> dict[str, Any]:
    return {"type": "column.changed", "sub": sub, "column": "todo", "change": "scope"}


def without_refetch(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [item for item in frames if item["type"] != "view.refetch"]


def names(frames: list[dict[str, Any]], task_id: str) -> bool:
    return any(task_id in json.dumps(item) for item in frames)


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


async def _grant(world: World, name: str) -> None:
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :by)",
        id=uuid.uuid7(),
        p=PRIVATE,
        u=world.users[name],
        by=world.users["admin"],
    )


async def _watchers(world: World) -> None:
    """w1 is the owner. w2-w4 read Private budget by a person grant. w5 cannot read it."""
    world.users["w1"] = world.users["owner"]
    for name in ("w2", "w3", "w4", "w5"):
        world.users[name] = await make_user(world.engine, f"at101-{name}", Role.CONTRIBUTOR)
        await add_member(world.engine, PLATFORM, world.users[name])
    for name in ("w2", "w3", "w4"):
        await _grant(world, name)


async def _place_t(admin: Browser) -> dict[str, Any]:
    """One readable card above T, so a page of one card leaves T on the next page. Return T as
    the create answers it: its `id` and its `detail_revision` for `If-Match`."""
    await new_task(admin, PLATFORM, INTRANET, "AT-101 above")
    return await new_task(admin, PLATFORM, PRIVATE, TITLE)


def _ids(result: Result) -> set[str]:
    assert result.status == 200, result.body
    body = result.json()
    items = (
        body["items"] if "items" in body else [c for col in body["columns"] for c in col["items"]]
    )
    return {card["id"] for card in items}


async def _loaded_views(browsers: dict[str, Browser], task_id: str) -> dict[str, str | None]:
    """The REST reads of AT-101 before the move. Return the cursor of watcher 3. Each view that
    must omit T after the move holds T before it (or, for the filter, without the filter)."""
    assert task_id in _ids(await team_board(browsers["w1"], PLATFORM))  # watcher 1 loaded T
    assert task_id in _ids(await team_board(browsers["w2"], PLATFORM))  # T without the filter
    filtered = await team_board(browsers["w2"], PLATFORM, f"project={INTRANET}")
    assert task_id not in _ids(filtered)  # watcher 2: the filter excludes T
    assert "AT-101 above" in str(filtered.body)  # the filter keeps the Intranet refresh card
    first = (await team_board(browsers["w3"], PLATFORM, "limit=1")).json()
    todo = next(col for col in first["columns"] if col["status"] == "todo")
    assert [card["title"] for card in todo["items"]] == ["AT-101 above"]  # watcher 3: T not loaded
    cursor = todo["next_cursor"]
    assert cursor is not None
    behind = await team_column(browsers["w3"], PLATFORM, "todo", f"limit=1&cursor={cursor}")
    assert task_id in _ids(behind)  # T is on the next page of watcher 3
    assert task_id in _ids(await team_board(browsers["w4"], PLATFORM))  # watcher 4 loaded T
    for name in WATCHERS:
        assert (await read_task(browsers[name], task_id)).status == 200, name
    assert is_not_found(await read_task(browsers["w5"], task_id))  # watcher 5 cannot read T
    return {"w3": cursor}


async def _refetches_omit(browsers: dict[str, Browser], task_id: str, cursor: str | None) -> None:
    """Each refetch through the REST API omits T and names neither T nor the destination."""
    reads = {
        "w1": await team_board(browsers["w1"], PLATFORM),
        "w2": await team_board(browsers["w2"], PLATFORM, f"project={INTRANET}"),
        "w3": await team_column(browsers["w3"], PLATFORM, "todo", f"limit=1&cursor={cursor}"),
        "w4": await team_board(browsers["w4"], PLATFORM),
    }
    for name, result in reads.items():
        assert task_id not in _ids(result), name
        assert task_id not in str(result.body) and str(FINANCE) not in str(result.body), name
        assert is_not_found(await read_task(browsers[name], task_id)), name


async def _collect(clients: dict[str, ClientConnection], seconds: float) -> dict[str, Any]:
    found = await asyncio.gather(*(frames_for(client, seconds) for client in clients.values()))
    return dict(zip(clients, found, strict=True))


Mover = Callable[[Browser, dict[str, Any]], Awaitable[Result]]


async def _by_link(admin: Browser, task: dict[str, Any]) -> Result:
    return await link(admin, task["id"], FINANCE, if_match=task["detail_revision"])


async def _by_patch(admin: Browser, task: dict[str, Any]) -> Result:
    """Adversarial: the general update with `project_id` runs the same link change."""
    body = {"project_id": str(FINANCE)}
    return await patch_task(admin, task["id"], body, if_match=task["detail_revision"])


# AT-101 as written, project-link case (AC-27 rule 12, DEC-29.1). Watchers 1-4 each receive
# "task T left this board". Watcher 4 then reconnects: it receives no replay, and its refetch omits
# T. Watcher 5 receives no event that names T. No frame names the destination or carries a field
# value. The admin, who reads T in both scopes, keeps the card: it gets the column reload only
@pytest.mark.parametrize("mover", [_by_link, _by_patch], ids=["link", "patch"])
async def test_at101_project_link_case(app: FastAPI, world: World, url: str, mover: Mover) -> None:
    await _watchers(world)
    admin = await world.browser(app, "admin")
    task = await _place_t(admin)
    task_id = task["id"]
    everyone = (*WATCHERS, "w5", "admin")
    browsers = {name: await world.browser(app, name) for name in everyone}
    tokens = {name: await token_of(world, app, name) for name in everyone}
    cursor = (await _loaded_views(browsers, task_id))["w3"]
    async with (
        live_client(url, tokens["w1"]) as w1,
        live_client(url, tokens["w2"]) as w2,
        live_client(url, tokens["w3"]) as w3,
        live_client(url, tokens["w5"]) as w5,
        live_client(url, tokens["admin"]) as control,
    ):
        clients = {"w1": w1, "w2": w2, "w3": w3, "w5": w5, "admin": control}
        async with live_client(url, tokens["w4"]) as w4:
            for name, client in {**clients, "w4": w4}.items():
                await subscribed(client, name, team())
            assert (await mover(admin, task)).status == 200
            moved = await _collect({**clients, "w4": w4}, QUIET_SECONDS)
        async with live_client(url, tokens["w4"]) as w4:  # the reconnect of watcher 4
            await subscribed(w4, "w4", team())
            replay = await frames_for(w4, QUIET_SECONDS)
            await new_task(admin, PLATFORM, INTRANET, "AT-101 after")
            assert await next_frame(w4) == created("w4")  # the new subscription is live
            after = await _collect(clients, QUIET_SECONDS)
    await _refetches_omit(browsers, task_id, cursor)
    for name in WATCHERS:
        assert without_refetch(moved[name]) == [left(name, task_id)], name
    assert replay == []  # watcher 4: no replay of the departure and no other frame
    # Exact frame lists, `view.refetch` included (packet 107): watcher 5 gets nothing for the move,
    # and the admin gets one column reload. Each then gets the create, so each was live throughout
    assert moved["w5"] == []
    assert after["w5"] == [created("w5")]
    assert moved["admin"] == [scope("admin")]
    assert after["admin"] == [created("admin")]
    every = [frame for frames in (*moved.values(), *after.values(), replay) for frame in frames]
    assert clean(every)
    assert not any(str(FINANCE) in json.dumps(frame) for frame in every)
    assert not names([*moved["w5"], *after["w5"]], task_id)


# N-005 (DEC-37.12, DEC-45.15), the AT-101 reconnect case. One watcher has two tabs with the same
# team board topic and different loaded cards: tab a loaded T, tab b has a filter that excludes
# T. Tab a loses its connection before the move, and tab b stays connected. Tab b receives the
# departure. Each tab then reconnects with no resume token and receives no replay. Each tab's
# refetch of its own view omits T, and the refetch names neither T nor the destination
async def test_at101_n005_reconnect_two_tabs(app: FastAPI, world: World, url: str) -> None:
    await _watchers(world)
    admin = await world.browser(app, "admin")
    task = await _place_t(admin)
    task_id = task["id"]
    browser = await world.browser(app, "w2")
    token = await token_of(world, app, "w2")
    assert task_id in _ids(await team_board(browser, PLATFORM))  # tab a loaded T
    view_b = f"project={INTRANET}"
    filtered = await team_board(browser, PLATFORM, view_b)
    assert task_id not in _ids(filtered)  # tab b did not
    assert "AT-101 above" in str(filtered.body)  # the filter keeps the Intranet refresh card
    async with live_client(url, token) as tab_a:
        await subscribed(tab_a, "a", team())
    async with live_client(url, token) as tab_b:  # tab a is now disconnected
        await subscribed(tab_b, "b", team())
        assert (await _by_link(admin, task)).status == 200
        moved = without_refetch(await frames_for(tab_b, QUIET_SECONDS))
    async with live_client(url, token) as tab_a, live_client(url, token) as tab_b:
        await subscribed(tab_a, "a", team())
        await subscribed(tab_b, "b", team())
        replays = await _collect({"a": tab_a, "b": tab_b}, QUIET_SECONDS)
        await new_task(admin, PLATFORM, INTRANET, "AT-101 after")
        assert await next_frame(tab_a) == created("a")
        assert await next_frame(tab_b) == created("b")
    assert moved == [left("b", task_id)]
    assert replays == {"a": [], "b": []}
    for query in ("", view_b):
        refetch = await team_board(browser, PLATFORM, query)
        assert task_id not in _ids(refetch)
        assert task_id not in str(refetch.body) and str(FINANCE) not in str(refetch.body)


# Adversarial (AC-27 rule 12): T moves on from Finance review to Board pack. None of the watchers
# reads either project, so the second move sends them nothing. The admin reads both and gets a
# second column reload, so the second event did reach the hub
async def test_at101_second_move_sends_nothing(app: FastAPI, world: World, url: str) -> None:
    await _watchers(world)
    admin = await world.browser(app, "admin")
    task = await _place_t(admin)
    task_id = task["id"]
    tokens = {name: await token_of(world, app, name) for name in ("w2", "w5", "admin")}
    readers = {name: await world.browser(app, name) for name in ("w2", "w5")}
    assert (await read_task(readers["w2"], task_id)).status == 200
    assert is_not_found(await read_task(readers["w5"], task_id))
    async with (
        live_client(url, tokens["w2"]) as reader,
        live_client(url, tokens["w5"]) as stranger,
        live_client(url, tokens["admin"]) as control,
    ):
        clients = {"w2": reader, "w5": stranger, "admin": control}
        for name, client in clients.items():
            await subscribed(client, name, team())
        linked = await _by_link(admin, task)
        assert linked.status == 200
        first = await _collect(clients, QUIET_SECONDS)
        revision = linked.json()["detail_revision"]  # the revision of the first link answer
        assert (await link(admin, task_id, BOARD_PACK, if_match=revision)).status == 200
        second = await _collect(clients, QUIET_SECONDS)
    assert without_refetch(first["w2"]) == [left("w2", task_id)]
    assert without_refetch(second["w2"]) == []
    assert without_refetch(first["w5"]) == [] and without_refetch(second["w5"]) == []
    assert without_refetch(second["admin"]) == [scope("admin")]
    for name, session in readers.items():  # neither reads T in Board pack
        assert is_not_found(await read_task(session, task_id)), name
