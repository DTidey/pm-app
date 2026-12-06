"""Direct requests to the administration routes by every other caller -- packet 018 AC11.

AC-16 (C): only service administrators manage users, teams and memberships. POL-02 (C): negative
tests of direct requests. ARCHITECTURE.md 4.5: 404 for a record that the actor cannot see, 403
for a denied action on a visible record. A hidden web link is not a control (03-access-control,
section 2.2), so these requests skip the web app.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get
from admin_support import DATA, LEGACY, send, state
from asgi_client import Result
from identity_support import USER_MARKER, Browser
from task_support import FORBIDDEN, NOT_FOUND, write_headers

UNAUTHENTICATED = {"type": "unauthenticated", "title": "Sign-in required.", "status": 401}
CSRF_REJECTED = {"type": "csrf_rejected", "title": "The request was refused.", "status": 403}

Request = tuple[str, str, dict[str, Any] | None]


def _user_requests(world: World, target: uuid.UUID) -> list[Request]:
    return [
        ("GET", "/api/v1/users", None),
        ("PATCH", f"/api/v1/users/{target}", {"role": "service_administrator"}),
        ("POST", f"/api/v1/users/{target}/suspend", None),
        ("POST", f"/api/v1/users/{target}/reactivate", None),
    ]


def _team_requests(world: World, team: uuid.UUID) -> list[Request]:
    return [
        ("PATCH", f"/api/v1/teams/{team}", {"name": "Taken over"}),
        ("POST", f"/api/v1/teams/{team}/retire", None),
        ("GET", f"/api/v1/teams/{team}/memberships", None),
        ("POST", f"/api/v1/teams/{team}/memberships", {"user_id": str(world.users["stranger"])}),
        ("DELETE", f"/api/v1/teams/{team}/memberships/{world.users['contributor']}", None),
    ]


def _all_requests(world: World) -> list[Request]:
    return [
        *_user_requests(world, world.users["admin"]),
        ("POST", "/api/v1/teams", {"name": "Mine"}),
        *_team_requests(world, DATA),
        *_team_requests(world, LEGACY),
    ]


async def _call(browser: Browser, method: str, path: str, body: dict[str, Any] | None) -> Result:
    if method == "GET":
        return await get(browser, path)
    return await send(browser, method, path, body)


# AC11 (AC-16, POL-02): a Contributor and a Portfolio viewer get 403 on every user route and on
# every route of a visible team, and 404 on the routes of a retired team. Nothing changes.
@pytest.mark.parametrize("name", ["contributor", "viewer", "owner", "stranger", "outsider"])
async def test_non_administrators_denied(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    before = await state(world.engine)
    expected = [
        *[(403, FORBIDDEN)] * 4,
        (403, FORBIDDEN),
        *[(403, FORBIDDEN)] * 5,
        *[(404, NOT_FOUND)] * 5,
    ]
    for (method, path, body), (status, problem) in zip(_all_requests(world), expected, strict=True):
        result = await _call(browser, method, path, body)
        assert (result.status, result.json()) == (status, problem), (method, path)
    assert await state(world.engine) == before


# AC11 adversarial: a non-administrator gets the same 403 for a missing user as for a real one,
# so the user routes do not disclose which IDs exist
async def test_user_ids_not_disclosed(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "contributor")
    answers = set()
    for target in (world.users["owner"], uuid.uuid7()):
        for method, path, body in _user_requests(world, target)[1:]:
            result = await _call(browser, method, path, body)
            answers.add((result.status, result.body))
    assert answers == {(403, (await _call(browser, "GET", "/api/v1/users", None)).body)}


# AC11 (OPS-02): a suspended user's session gives 401 on every route. Nothing changes. A 401
# clears the cookie, so each request gets its own session.
async def test_suspended_user_denied(app: FastAPI, world: World) -> None:
    before = await state(world.engine)
    del before["open_sessions"]  # each request below opens a session
    for method, path, body in _all_requests(world):
        browser = await world.browser(app, "suspended")
        result = await _call(browser, method, path, body)
        assert (result.status, result.json()) == (401, UNAUTHENTICATED), (method, path)
    after = await state(world.engine)
    del after["open_sessions"]
    assert after == before


# AC11: without a session, a GET gives 401 and an unsafe method fails the CSRF check first
async def test_anonymous_denied(app: FastAPI, world: World) -> None:
    browser = Browser(app)
    before = await state(world.engine)
    for method, path, _body in _all_requests(world):
        if method == "GET":
            result = await browser.send(method, path, headers=USER_MARKER)
            assert (result.status, result.json()) == (401, UNAUTHENTICATED), path
        else:
            result = await browser.send(method, path, headers={"origin": "https://x.invalid"})
            assert (result.status, result.json()) == (403, CSRF_REJECTED), (method, path)
    assert await state(world.engine) == before


# AC11 (packet 007 CSRF): an administrator without the CSRF token, or with another origin, is
# refused on every unsafe route. Nothing changes.
@pytest.mark.parametrize("fault", ["no-token", "wrong-token", "other-origin"])
async def test_administrator_needs_csrf(app: FastAPI, world: World, fault: str) -> None:
    browser = await world.browser(app, "admin")
    headers = write_headers(browser)
    if fault == "no-token":
        del headers["x-pm-csrf-token"]
    elif fault == "wrong-token":
        headers["x-pm-csrf-token"] = "x" * 43
    else:
        headers["origin"] = "https://attacker.invalid"
    before = await state(world.engine)
    for method, path, _body in _all_requests(world):
        if method == "GET":
            continue
        result = await browser.send(method, path, headers=headers, body=b'{"name": "Mine"}')
        assert (result.status, result.json()) == (403, CSRF_REJECTED), (method, path)
    assert await state(world.engine) == before
