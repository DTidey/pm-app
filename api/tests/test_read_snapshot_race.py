"""Read routes under an access change between the actor dependency and the snapshot -- packet 039.

POL-01 and POL-03 (C): a read route decides visibility with an actor that it reads in its own
snapshot. Each test hooks `load_actor()` of the FastAPI dependency: after the dependency read,
the hook commits an access change on the owner role. The route then opens its snapshot. Before
packet 039 the route used the old access with the new data. No sleeps: the hook runs in order.
"""

from __future__ import annotations

import re
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.policy.dependencies as dependencies
from access_support import World, get, names, run
from asgi_client import Result
from detail_support import DATA, FINANCE, PLATFORM, RESEARCH
from identity_support import Browser
from inbox_support import add_notification
from pm.operator.access_fixture import project_id
from pm.policy.actor import load_actor
from search_support import add_task, found
from task_support import FORBIDDEN, INVALID_CURSOR, NOT_FOUND
from test_teams_api import VIEWER_KEYS

UNAUTHENTICATED = {"type": "unauthenticated", "title": "Sign-in required.", "status": 401}
BOARD_PACK = project_id("Board pack")
LEAVE_PLATFORM = "DELETE FROM team_membership WHERE team_id = :team AND user_id = :user"
JOIN_TEAM = (
    "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:team, :user, :user)"
)
SUSPEND = 'UPDATE "user" SET suspended = true WHERE id = :user'
DEMOTE = "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :user"


def _after_dependency(
    monkeypatch: pytest.MonkeyPatch, world: World, sql: str, **params: Any
) -> list[int]:
    """Commit `sql` and a revision increment right after the first dependency actor read.

    Returns a list that holds one item once the hook ran, so a test can show it was not vacuous.
    """
    ran: list[int] = []
    original = load_actor

    async def hooked(connection: Any, user_id: uuid.UUID) -> Any:
        actor = await original(connection, user_id)
        if not ran:
            ran.append(1)
            await run(world.engine, "UPDATE disclosure_revision SET value = value + 1")
            await run(world.engine, sql, **params)
        return actor

    monkeypatch.setattr(dependencies, "load_actor", hooked)
    return ran


def _leave_platform(monkeypatch: pytest.MonkeyPatch, world: World) -> list[int]:
    """The Contributor loses Platform, whose team grant opens "Research pipeline"."""
    user = world.users["contributor"]
    return _after_dependency(monkeypatch, world, LEAVE_PLATFORM, team=PLATFORM, user=user)


async def _research_task(world: World) -> uuid.UUID:
    """A task of "Research pipeline", assigned to the Contributor. Its team is Data, so only the
    project opens it to the Contributor."""
    task_id = await add_task(world, 900390, "Zephyr race", DATA, RESEARCH)
    await run(
        world.engine,
        "INSERT INTO task_assignment (task_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=task_id,
        u=world.users["contributor"],
    )
    return task_id


# AC3: the board of a project that the membership opened. Before: 200 with the cards of the new
# snapshot. After: the 404 of a project that the actor cannot see
async def test_board_after_membership_loss(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    browser = await world.browser(app, "contributor")
    ran = _leave_platform(monkeypatch, world)
    result = await get(browser, f"/api/v1/projects/{RESEARCH}/board")
    assert ran == [1]
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC3: My tasks. Before: the task of the lost project. After: no row and a total of 0
async def test_my_tasks_after_membership_loss(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _research_task(world)
    browser = await world.browser(app, "contributor")
    ran = _leave_platform(monkeypatch, world)
    result = await get(browser, "/api/v1/my-tasks")
    assert ran == [1]
    assert result.status == 200, result.body
    assert result.json() == {"items": [], "total": 0, "next_cursor": None}


# Packet 031 (NT-02, packet 039 rule): the inbox and the count. Before: the notification of the
# lost project. After: no row and a total of 0, or an unread count of 0. Round 3: each route loses
# the membership in its own request, between its dependency actor read and its snapshot.
@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/api/v1/me/notifications", {"items": [], "total": 0, "next_cursor": None}),
        ("/api/v1/me/notifications/unread-count", {"unread": 0}),
    ],
    ids=["list", "unread-count"],
)
async def test_inbox_after_membership_loss(
    app: FastAPI,
    world: World,
    monkeypatch: pytest.MonkeyPatch,
    path: str,
    expected: dict[str, Any],
) -> None:
    task_id = await _research_task(world)
    await add_notification(
        world.engine,
        recipient=world.users["contributor"],
        task_id=task_id,
        actor=world.users["owner"],
        project=RESEARCH,
    )
    browser = await world.browser(app, "contributor")
    ran = _leave_platform(monkeypatch, world)
    result = await get(browser, path)
    assert ran == [1]
    assert result.status == 200, result.body
    assert result.json() == expected


# AC3: the task detail. Before: 200. After: 404
async def test_task_detail_after_membership_loss(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = await _research_task(world)
    browser = await world.browser(app, "contributor")
    ran = _leave_platform(monkeypatch, world)
    result = await get(browser, f"/api/v1/tasks/{task_id}")
    assert ran == [1]
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC3: the project list. Before: "Research pipeline" in the rows and in the total
async def test_project_list_after_membership_loss(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    browser = await world.browser(app, "contributor")
    ran = _leave_platform(monkeypatch, world)
    result = await get(browser, "/api/v1/projects")
    assert ran == [1]
    assert result.status == 200, result.body
    assert names(result.json()) == ["Intranet refresh"]
    assert result.json()["total"] == 1


# AC3: search. Before: the task of the lost project
async def test_search_after_membership_loss(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _research_task(world)
    browser = await world.browser(app, "contributor")
    ran = _leave_platform(monkeypatch, world)
    assert await found(browser, "zephyr race") == []
    assert ran == [1]


async def _read_paths(world: World) -> list[str]:
    task_id = await _research_task(world)
    return [
        "/api/v1/projects",
        f"/api/v1/projects/{RESEARCH}",
        f"/api/v1/projects/{RESEARCH}/board",
        f"/api/v1/projects/{RESEARCH}/board/columns/todo",
        f"/api/v1/projects/{RESEARCH}/board/people",
        "/api/v1/my-tasks",
        "/api/v1/my-tasks/filter-options",
        f"/api/v1/tasks/{task_id}",
        f"/api/v1/tasks/{task_id}/assignee-candidates",
        f"/api/v1/tasks/{task_id}/activity",
        "/api/v1/search?q=zephyr",
        "/api/v1/teams",
        f"/api/v1/teams/{PLATFORM}",
        f"/api/v1/teams/{PLATFORM}/memberships",
        "/api/v1/users",
        # Packet 031: the inbox list (a cursor route) and the unread count.
        "/api/v1/me/notifications",
        "/api/v1/me/notifications/unread-count",
    ]


async def _send(browser: Browser, path: str) -> Result:
    route, _, query = path.partition("?")
    return await get(browser, route, query)


def _answer(result: Result) -> tuple[int, Any, dict[str, str]]:
    """Status, body and cookies. A cleared cookie's `expires` is the current second, so it goes;
    `Max-Age=0` stays and shows the clearing."""
    cookies = {
        name: re.sub(r"expires=[^;]*; ", "", value) for name, value in result.set_cookies().items()
    }
    return result.status, result.json(), cookies


# AC4: a user suspended in the window gets the answer of a suspended user today, on every read
# route. Before: the old access answered (200, or 403 for the administrator-only lists)
@pytest.mark.parametrize("index", range(17))
async def test_suspended_in_window(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, index: int
) -> None:
    path = (await _read_paths(world))[index]
    expected = _answer(await _send(await world.browser(app, "suspended"), path))
    assert expected[:2] == (401, UNAUTHENTICATED)
    browser = await world.browser(app, "contributor")
    ran = _after_dependency(monkeypatch, world, SUSPEND, user=world.users["contributor"])
    assert _answer(await _send(browser, path)) == expected, path
    assert ran == [1]


# The read routes that take a cursor. Round 2 (Codex F1): projects, search and the board column
# decoded the cursor before the snapshot, so a bad cursor gave 400 with the cookie kept.
CURSOR_PATHS = [0, 3, 4, 5, 8, 9, 10, 11, 13, 14, 15]
BAD_CURSOR = "cursor=not-a-cursor"


# AC4, round 2: a suspended user with a bad cursor gets 401, not 400, on every cursor route
@pytest.mark.parametrize("index", CURSOR_PATHS)
async def test_suspended_in_window_bad_cursor(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, index: int
) -> None:
    path = (await _read_paths(world))[index]
    path += ("&" if "?" in path else "?") + BAD_CURSOR
    expected = _answer(await _send(await world.browser(app, "suspended"), path))
    assert expected[:2] == (401, UNAUTHENTICATED)
    browser = await world.browser(app, "contributor")
    ran = _after_dependency(monkeypatch, world, SUSPEND, user=world.users["contributor"])
    assert _answer(await _send(browser, path)) == expected, path
    assert ran == [1]


# Round 2: a bad cursor and a project that the actor cannot see keep the order of 5dcd4b0. The
# column checks the cursor first (400). The people list checks the project first (404)
@pytest.mark.parametrize(
    ("suffix", "expected"),
    [("board/columns/todo", (400, INVALID_CURSOR)), ("board/people", (404, NOT_FOUND))],
)
async def test_bad_cursor_order_kept(
    app: FastAPI, world: World, suffix: str, expected: tuple[int, Any]
) -> None:
    browser = await world.browser(app, "contributor")
    result = await get(browser, f"/api/v1/projects/{FINANCE}/{suffix}", BAD_CURSOR)
    assert (result.status, result.json()) == expected


# Adversarial: access gained in the window shows at once. Data has a team grant on "Board pack"
async def test_project_list_after_membership_gain(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    browser = await world.browser(app, "contributor")
    user = world.users["contributor"]
    ran = _after_dependency(monkeypatch, world, JOIN_TEAM, team=DATA, user=user)
    result = await get(browser, "/api/v1/projects")
    assert ran == [1]
    assert names(result.json()) == ["Intranet refresh", "Research pipeline", "Board pack"]
    assert result.json()["total"] == 3


# Adversarial: an administrator demoted in the window. The role check of the user list runs
# with the snapshot actor. Before: 200 with every user
async def test_user_list_after_demotion(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    browser = await world.browser(app, "admin")
    ran = _after_dependency(monkeypatch, world, DEMOTE, user=world.users["admin"])
    result = await get(browser, "/api/v1/users")
    assert ran == [1]
    assert (result.status, result.json()) == (403, FORBIDDEN)


# Adversarial: the view choice of the team list uses the snapshot actor too. Before: the full
# view with the retired team Legacy, which a Portfolio viewer never sees
async def test_team_list_after_demotion(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    browser = await world.browser(app, "admin")
    ran = _after_dependency(monkeypatch, world, DEMOTE, user=world.users["admin"])
    result = await get(browser, "/api/v1/teams")
    assert ran == [1]
    assert result.status == 200, result.body
    assert names(result.json()) == ["Data", "Platform"]
    assert {key for item in result.json()["items"] for key in item} == VIEWER_KEYS


# Adversarial: the board of a project that stays visible, after the demotion of an administrator
# to Portfolio viewer. AC-02: a viewer sees the project, never its board
async def test_board_after_demotion(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    browser = await world.browser(app, "admin")
    ran = _after_dependency(monkeypatch, world, DEMOTE, user=world.users["admin"])
    result = await get(browser, f"/api/v1/projects/{BOARD_PACK}/board")
    assert ran == [1]
    assert (result.status, result.json()) == (403, FORBIDDEN)
