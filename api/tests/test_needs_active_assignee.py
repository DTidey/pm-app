"""The handover flag and its board filter -- packet 096 AC8 and AC9 (I3-10, spec 065 section e).

C (ON-03, DEC-52.9): `needs_active_assignee` is "state not Done and no stored assignee currently
eligible". Increment 3 shows it as a card flag and a board filter value (`assignment=needs_active`).
Eligible is the P sentence of ON-02 and the rule of `eligible_assignees()`: an enabled Contributor
or administrator who can read the project of a project task now, or a member of the responsible
team, not retired, for an operational task.

Fixture: the owner and the contributor are members of Platform. `suspended` is a suspended
Platform member. `stranger` is a Contributor with no relation. Intranet is an organisation
project. Private budget is restricted to the owner.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI
from sqlalchemy import select

from access_support import World, get, run, value
from admin_support import PLATFORM
from detail_support import INTRANET, LEGACY, PRIVATE
from pm.modules.projects.models import project
from pm.modules.tasks.models import task
from pm.policy.selectors import needs_active_assignee
from task_support import board, column, insert_task, move
from team_board_support import team_board


async def _task(world: World, title: str, project: uuid.UUID | None, rank: str, **kw: Any) -> str:
    owner = world.users["owner"]
    task_id = await insert_task(
        world.engine, PLATFORM, project, title=title, rank=rank, created_by=owner, **kw
    )
    return str(task_id)


async def _assign(world: World, task_id: str, *names: str) -> None:
    for name in names:
        await run(
            world.engine,
            "INSERT INTO task_assignment (task_id, user_id, created_by) VALUES (:t, :u, :u)",
            t=uuid.UUID(task_id),
            u=world.users[name],
        )


def _flags(body: dict[str, Any]) -> dict[str, bool]:
    found: dict[str, bool] = {}
    for status_column in body["columns"]:
        for card in status_column["items"]:
            found[card["title"]] = card["needs_active_assignee"]
    return found


async def _intranet_world(world: World) -> dict[str, str]:
    ids = {
        "unassigned": await _task(world, "unassigned", INTRANET, "a0"),
        "eligible": await _task(world, "eligible", INTRANET, "a1"),
        "suspended only": await _task(world, "suspended only", INTRANET, "a2"),
        "mixed": await _task(world, "mixed", INTRANET, "a3"),
        "done no one": await _task(world, "done no one", INTRANET, "a4", state="done"),
        "viewer only": await _task(world, "viewer only", INTRANET, "a5"),
    }
    await _assign(world, ids["eligible"], "contributor")
    await _assign(world, ids["suspended only"], "suspended")
    await _assign(world, ids["mixed"], "suspended", "contributor")
    await _assign(world, ids["viewer only"], "viewer")
    return ids


async def test_on03_card_flag_on_project_board(app: FastAPI, world: World) -> None:
    await _intranet_world(world)
    browser = await world.browser(app, "owner")
    body = (await board(browser, INTRANET, "done=all")).json()
    assert _flags(body) == {
        "unassigned": True,  # ON-03: overlaps with unassigned_outstanding
        "eligible": False,
        "suspended only": True,
        "mixed": False,
        "done no one": False,  # Done is never flagged
        "viewer only": True,  # AC-04: a Portfolio viewer is not eligible
    }


async def test_on03_card_flag_follows_project_access(app: FastAPI, world: World) -> None:
    """A stored assignee who cannot read the restricted project now is not eligible."""
    no_access = await _task(world, "no access", PRIVATE, "a0")
    reads = await _task(world, "reads", PRIVATE, "a1")
    await _assign(world, no_access, "contributor")
    await _assign(world, reads, "owner")
    browser = await world.browser(app, "owner")
    body = (await board(browser, PRIVATE)).json()
    assert _flags(body) == {"no access": True, "reads": False}


async def test_on03_card_flag_operational_needs_membership(app: FastAPI, world: World) -> None:
    """AC-17: an operational task needs a member of the responsible team. An administrator who is
    not a member is not eligible, as in `eligible_assignees()`."""
    await run(
        world.engine,
        "DELETE FROM team_membership WHERE team_id = :t AND user_id = :u",
        t=PLATFORM,
        u=world.users["admin"],
    )
    member = await _task(world, "member", None, "a0")
    stranger = await _task(world, "stranger", None, "a1")
    admin = await _task(world, "admin", None, "a2")
    await _assign(world, member, "contributor")
    await _assign(world, stranger, "stranger")
    await _assign(world, admin, "admin")
    browser = await world.browser(app, "owner")
    flags = _flags((await team_board(browser, PLATFORM, "origin=operational")).json())
    assert flags == {"member": False, "stranger": True, "admin": True}


async def test_on03_card_flag_administrator_on_project_task(app: FastAPI, world: World) -> None:
    """An administrator reads every project, so an administrator assignee of a restricted project
    task is eligible without a grant or a membership (AC-02, TK-03.P)."""
    admin = await _task(world, "admin", PRIVATE, "a0")
    await _assign(world, admin, "admin")
    browser = await world.browser(app, "owner")
    assert _flags((await board(browser, PRIVATE)).json()) == {"admin": False}


async def _flag_of(world: World, task_id: str) -> bool:
    statement = (
        select(needs_active_assignee())
        .select_from(task.outerjoin(project, project.c.id == task.c.project_id))
        .where(task.c.id == uuid.UUID(task_id))
    )
    async with world.engine.connect() as connection:
        return bool(await connection.scalar(statement))


async def test_on03_card_flag_retired_team(app: FastAPI, world: World) -> None:
    """DEC-32.1: membership of a retired team gives no access, so a member of Legacy (retired) is
    not an eligible assignee of a Legacy operational task. No board shows a retired team, so the
    condition is read directly. The Platform task is the control."""
    # The fixture makes the contributor a member of Legacy. Only the retirement excludes them.
    membership = "SELECT count(*) FROM team_membership WHERE team_id = :t AND user_id = :u"
    assert await value(world.engine, membership, t=LEGACY, u=world.users["contributor"]) == 1
    owner = world.users["owner"]
    retired = str(await insert_task(world.engine, LEGACY, None, title="retired", created_by=owner))
    active = await _task(world, "active", None, "a0")
    await _assign(world, retired, "contributor")
    await _assign(world, active, "contributor")
    assert await _flag_of(world, retired) is True
    assert await _flag_of(world, active) is False


async def test_on03_flag_on_move_answer(app: FastAPI, world: World) -> None:
    """Every card answer has the flag, so a move answer agrees with the board."""
    ids = await _intranet_world(world)
    browser = await world.browser(app, "owner")
    cards = {c["id"]: c for c in column((await board(browser, INTRANET)).json(), "todo")["items"]}
    for name, expected in (("unassigned", True), ("eligible", False)):
        moved = await move(browser, cards[ids[name]], "in_progress")
        assert moved.status == 200, moved.body
        assert moved.json()["needs_active_assignee"] is expected, name


async def test_on02_filter_needs_active_on_project_board(app: FastAPI, world: World) -> None:
    await _intranet_world(world)
    browser = await world.browser(app, "owner")
    body = (await board(browser, INTRANET, "done=all&assignment=needs_active")).json()
    assert set(_flags(body)) == {"unassigned", "suspended only", "viewer only"}
    assert all(_flags(body).values())
    assert column(body, "todo")["total"] == 3
    assert column(body, "done")["total"] == 0


async def test_on02_filter_needs_active_on_column_page(app: FastAPI, world: World) -> None:
    await _intranet_world(world)
    browser = await world.browser(app, "owner")
    path = f"/api/v1/projects/{INTRANET}/board/columns/todo"
    page = await get(browser, path, "done=recent&assignment=needs_active&limit=2")
    assert page.status == 200, page.body
    assert page.json()["total"] == 3
    assert [card["needs_active_assignee"] for card in page.json()["items"]] == [True, True]


async def test_on02_filter_needs_active_on_team_board(app: FastAPI, world: World) -> None:
    await _intranet_world(world)
    operational = await _task(world, "operational member", None, "b0")
    await _assign(world, operational, "contributor")
    browser = await world.browser(app, "contributor")
    body = (await team_board(browser, PLATFORM, "assignment=needs_active")).json()
    titles = set(_flags(body))
    assert {"unassigned", "suspended only", "viewer only"} <= titles
    assert "operational member" not in titles
    assert "eligible" not in titles


async def test_on02_filter_needs_active_refuses_people(app: FastAPI, world: World) -> None:
    """Adversarial: selected people go with `assignment=people` only."""
    browser = await world.browser(app, "owner")
    query = f"assignment=needs_active&assignee={world.users['contributor']}"
    assert (await board(browser, INTRANET, query)).status == 422


async def test_on02_filter_unknown_mode_refused(app: FastAPI, world: World) -> None:
    """Adversarial: a near-miss of the new value is not a mode."""
    browser = await world.browser(app, "owner")
    assert (await board(browser, INTRANET, "assignment=needs_active_assignee")).status == 422


async def test_on02_filter_cursor_bound_to_mode(app: FastAPI, world: World) -> None:
    """Adversarial: a column cursor of `needs_active` is refused under another mode (KX-04)."""
    await _intranet_world(world)
    browser = await world.browser(app, "owner")
    path = f"/api/v1/projects/{INTRANET}/board/columns/todo"
    first = await get(browser, path, "done=recent&assignment=needs_active&limit=1")
    cursor = first.json()["next_cursor"]
    assert cursor is not None
    other = await get(browser, path, f"done=recent&assignment=unassigned&limit=1&cursor={cursor}")
    assert other.status == 400
