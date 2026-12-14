"""Session-bound reads (DEC-48) -- packet 051.

AC1-AC5 and AC7. A read under /api/v1 needs exactly one `X-PM-CSRF-Token` equal to the token of
the session cookie. Otherwise it gets `401 session_changed` and no data. No cookie and an expired
session stay `401 unauthenticated`. `GET /api/v1/me` hands out the token and needs none.
AC-29 and AT-108 (C): an old tab of A never reads the data of B.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from identity_support import USER_MARKER, Browser
from pm.auth.cookies import SESSION_COOKIE
from pm.auth.tokens import csrf_token
from pm.common.problems import CSRF_REJECTED, SESSION_CHANGED, UNAUTHENTICATED
from pm.operator.access_fixture import project_id, team_id
from task_support import board, create_task, write_headers

PRIVATE = project_id("Private budget")  # restricted, owner only
INTRANET = project_id("Intranet refresh")
PLATFORM = team_id("Platform")
SECRET_TITLE = "Owner-only budget line"


def _token(browser: Browser) -> str:
    assert browser.session_token is not None
    return csrf_token(browser.session_token)


async def _read(browser: Browser, path: str, **kwargs: object) -> tuple[int, object, bool]:
    """Status, JSON body and whether the answer set a cookie."""
    result = await browser.send("GET", path, **kwargs)  # type: ignore[arg-type]
    return result.status, result.json(), bool(result.set_cookies())


# AC1: the token of the session reads the route
async def test_matching_token_reads(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    headers = {"x-pm-csrf-token": _token(owner), **USER_MARKER}
    result = await owner.send("GET", "/api/v1/projects", headers=headers)
    assert result.status == 200
    assert "Private budget" in [item["name"] for item in result.json()["items"]]


def _cases(owner: Browser, other: Browser) -> dict[str, dict[str, object]]:
    token = _token(owner)
    return {
        "missing": {"bind": False},
        "empty": {"headers": {"x-pm-csrf-token": ""}},
        "wrong": {"headers": {"x-pm-csrf-token": "x" * 44}},
        "session-token-itself": {"headers": {"x-pm-csrf-token": owner.session_token or ""}},
        "other-session": {"headers": {"x-pm-csrf-token": _token(other)}},
        "twice": {"headers": {"x-pm-csrf-token": token}, "repeated": [("x-pm-csrf-token", token)]},
        "twice-one-wrong": {
            "headers": {"x-pm-csrf-token": token},
            "repeated": [("x-pm-csrf-token", "x" * 44)],
        },
        "upper-case-token": {"headers": {"x-pm-csrf-token": token.upper()}},
    }


CASES = [
    "missing",
    "empty",
    "wrong",
    "session-token-itself",
    "other-session",
    "twice",
    "twice-one-wrong",
    "upper-case-token",
]
READS = [
    "/api/v1/projects",
    f"/api/v1/projects/{PRIVATE}",
    f"/api/v1/projects/{PRIVATE}/board",
    f"/api/v1/projects/{PRIVATE}/board/columns/todo",
    "/api/v1/teams",
    "/api/v1/my-tasks",
    "/api/v1/me/notifications/unread-count",  # the background route
]


# AC2: a missing, empty, wrong, repeated or foreign token gets the fixed session_changed body on
# every kind of read. The cookie stays.
@pytest.mark.parametrize("case", CASES)
async def test_refused_tokens(app: FastAPI, world: World, case: str) -> None:
    owner = await world.browser(app, "owner")
    other = await world.browser(app, "contributor")
    kwargs = _cases(owner, other)[case]
    for path in READS:
        assert await _read(owner, path, **kwargs) == (401, SESSION_CHANGED, False), path
    assert owner.session_token is not None
    assert (await owner.me()).status == 200


# AC2: a refused read is no user activity, also on an interactive route with the marker
async def test_refused_read_is_not_activity(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    sql = "UPDATE session SET last_user_activity_at = now() - interval '120 seconds'"
    await run(world.engine, sql)
    before: datetime = await value(world.engine, "SELECT last_user_activity_at FROM session")
    refused = await owner.send("GET", "/api/v1/projects", bind=False, headers=USER_MARKER)
    assert refused.status == 401
    assert await value(world.engine, "SELECT last_user_activity_at FROM session") == before
    # The control: the same read with the token counts.
    assert (await owner.send("GET", "/api/v1/projects", headers=USER_MARKER)).status == 200
    assert await value(world.engine, "SELECT last_user_activity_at FROM session") > before


# AC3: no cookie, an expired session, a revoked session or an unknown session stay
# unauthenticated, with or without a token. The session check comes first. Round 2: the "without"
# cases send no token at all, a revoked session has `revoked_at`, and an invalid cookie is cleared.
@pytest.mark.parametrize("state", ["no-cookie", "expired", "revoked", "unknown"])
@pytest.mark.parametrize("with_token", [True, False])
async def test_no_session_stays_unauthenticated(
    app: FastAPI, world: World, state: str, with_token: bool
) -> None:
    owner = await world.browser(app, "owner")
    token = _token(owner)
    if state == "no-cookie":
        owner = Browser(app)
    elif state == "expired":
        await run(world.engine, "UPDATE session SET absolute_expires_at = now() - interval '1 s'")
    elif state == "revoked":
        await run(world.engine, "UPDATE session SET revoked_at = now()")
    else:
        await run(world.engine, "DELETE FROM session")
    kwargs: dict[str, Any] = (
        {"headers": {"x-pm-csrf-token": token}} if with_token else {"bind": False}
    )
    result = await owner.send("GET", f"/api/v1/projects/{PRIVATE}/board", **kwargs)
    assert (result.status, result.json()) == (401, UNAUTHENTICATED)
    sent = result.set_cookies().get(SESSION_COOKIE)
    if state == "no-cookie":
        assert sent is None
    else:
        assert sent is not None and "max-age=0" in sent.lower(), sent
        assert owner.session_token is None


# AC4: session A's token with session B's cookie gets session_changed and no board data. The
# token of B reads the board of B.
async def test_token_of_other_session_gets_no_board(app: FastAPI, world: World) -> None:
    first = await world.browser(app, "contributor")  # A
    second = await world.browser(app, "owner")  # B, signed in later in the same browser
    created = await create_task(second, PLATFORM, PRIVATE, SECRET_TITLE)
    assert created.status == 201
    path = f"/api/v1/projects/{PRIVATE}/board"
    stale = await second.send("GET", path, headers={"x-pm-csrf-token": _token(first)})
    assert (stale.status, stale.json()) == (401, SESSION_CHANGED)
    assert SECRET_TITLE.encode() not in stale.body
    assert b"Private budget" not in stale.body
    assert not stale.set_cookies()
    fresh = await board(second, PRIVATE)
    assert fresh.status == 200
    titles = [card["title"] for column in fresh.json()["columns"] for card in column["items"]]
    assert titles == [SECRET_TITLE]


# AC5: /api/v1/me needs no token and ignores a wrong one. The sign-in and health routes do not
# check it.
async def test_exempt_routes_need_no_token(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    for kwargs in ({"bind": False}, {"headers": {"x-pm-csrf-token": "x" * 44}}):
        me = await owner.send("GET", "/api/v1/me", **kwargs)
        assert me.status == 200
        assert me.json()["csrf_token"] == _token(owner)
    for path in ("/auth/signed-out", "/healthz"):
        assert (await owner.send("GET", path, bind=False)).status == 200, path


# AC7: writes keep the CSRF middleware. A wrong or foreign token gets 403 csrf_rejected, never
# session_changed, and the right token writes.
async def test_writes_unchanged(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    other = await world.browser(app, "contributor")
    body = json.dumps({"name": "Bound"}).encode()
    for token in ("x" * 44, _token(other)):
        headers = {**write_headers(owner), "x-pm-csrf-token": token}
        result = await owner.send("POST", "/api/v1/projects", headers=headers, body=body)
        assert (result.status, result.json()) == (403, CSRF_REJECTED)
    no_token = {k: v for k, v in write_headers(owner).items() if k != "x-pm-csrf-token"}
    result = await owner.send("POST", "/api/v1/projects", headers=no_token, body=body)
    assert (result.status, result.json()) == (403, CSRF_REJECTED)
    result = await owner.send("POST", "/api/v1/projects", headers=write_headers(owner), body=body)
    assert result.status == 201


# AC2 adversarial: a stale tab of A cannot read the intranet board of B either, although A can
# read that board with the token of A in its own session
async def test_stale_token_refused_on_shared_board(app: FastAPI, world: World) -> None:
    first = await world.browser(app, "contributor")
    second = await world.browser(app, "owner")
    path = f"/api/v1/projects/{INTRANET}/board"
    assert (await board(first, INTRANET)).status == 200
    stale = await second.send("GET", path, headers={"x-pm-csrf-token": _token(first)})
    assert (stale.status, stale.json()) == (401, SESSION_CHANGED)
