"""Forged cursor keys give 400, never a database error -- packet 008 AC6, AC8 (review round 2).

Each key passes JSON decoding, but PostgreSQL cannot compare it with the column: an int outside
BIGINT, a float, a bool, a NUL, an unpaired surrogate, a wrong length or another context.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get
from conftest import RUNTIME_ROLE
from pm.common.pagination import (
    BIGINT_MAX,
    BIGINT_MIN,
    InvalidCursorError,
    bigint_key,
    encode_cursor,
    text_key,
)
from pm.common.problems import INVALID_CURSOR

TEAM_ID = str(uuid.uuid7())
PROJECTS = "projects:unarchived_only"

PROJECT_KEYS: dict[str, list[Any]] = {
    "bigint-overflow": [BIGINT_MAX + 1],
    "negative-overflow": [BIGINT_MIN - 1],
    "below-domain": [0],
    "float": [1.5],
    "bool": [True],
    "nul": ["\x00"],
    "surrogate": ["\ud800"],
    "too-long": [1, 2],
    "empty": [],
}
TEAM_KEYS: dict[str, list[Any]] = {
    "nul": ["Plat\x00form", TEAM_ID],
    "surrogate": ["\ud800", TEAM_ID],
    "name-too-long": ["x" * 101, TEAM_ID],
    "bigint-overflow": [BIGINT_MAX + 1, TEAM_ID],
    "float": [1.5, TEAM_ID],
    "bool": [True, TEAM_ID],
    "bad-uuid": ["Platform", "not-a-uuid"],
    "uuid-not-text": ["Platform", 7],
    "too-short": ["Platform"],
    "too-long": ["Platform", TEAM_ID, 1],
}


def _assert_invalid_cursor(status: int, body: bytes, json_body: Any) -> None:
    assert status == 400
    assert json_body == INVALID_CURSOR
    lowered = body.lower()
    for leak in (b"select", b"postgres", b"psycopg", b"sql", RUNTIME_ROLE.encode(), b"localhost"):
        assert leak not in lowered


# AC6 (review round 2): each forged project cursor gives the exact 400 problem body
@pytest.mark.parametrize("key", list(PROJECT_KEYS.values()), ids=list(PROJECT_KEYS))
async def test_project_cursor_keys(app: FastAPI, world: World, key: list[Any]) -> None:
    browser = await world.browser(app, "admin")
    result = await get(browser, "/api/v1/projects", f"cursor={encode_cursor(PROJECTS, key)}")
    _assert_invalid_cursor(result.status, result.body, result.json())


# AC8 (review round 2): each forged team cursor gives the exact 400 problem body
@pytest.mark.parametrize("key", list(TEAM_KEYS.values()), ids=list(TEAM_KEYS))
async def test_team_cursor_keys(app: FastAPI, world: World, key: list[Any]) -> None:
    browser = await world.browser(app, "admin")
    result = await get(browser, "/api/v1/teams", f"cursor={encode_cursor('teams', key)}")
    _assert_invalid_cursor(result.status, result.body, result.json())


# AC6, AC8 adversarial: a valid key of the other list's context is refused by both lists
@pytest.mark.parametrize(
    ("path", "cursor"),
    [
        ("/api/v1/projects", encode_cursor("teams", ["Platform", TEAM_ID])),
        ("/api/v1/teams", encode_cursor(PROJECTS, [1])),
    ],
    ids=["teams-cursor-on-projects", "projects-cursor-on-teams"],
)
async def test_other_context_cursor(app: FastAPI, world: World, path: str, cursor: str) -> None:
    result = await get(await world.browser(app, "admin"), path, f"cursor={cursor}")
    _assert_invalid_cursor(result.status, result.body, result.json())


# AC6, AC8: the edges of the valid ranges still work
async def test_cursor_key_edges(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    last = encode_cursor(PROJECTS, [BIGINT_MAX])
    page = (await get(browser, "/api/v1/projects", f"cursor={last}")).json()
    assert (page["items"], page["total"]) == ([], 5)
    name = encode_cursor("teams", ["x" * 100, TEAM_ID])
    assert (await get(browser, "/api/v1/teams", f"cursor={name}")).json()["items"] == []


# AC6, AC8: the helpers alone, without a database
@pytest.mark.parametrize("value", [BIGINT_MAX + 1, BIGINT_MIN - 1, 1.0, False, "1", None])
def test_bigint_key_refuses(value: Any) -> None:
    with pytest.raises(InvalidCursorError):
        bigint_key(value)


@pytest.mark.parametrize("value", ["a\x00", "\udfff", "x" * 11, 5, None])
def test_text_key_refuses(value: Any) -> None:
    with pytest.raises(InvalidCursorError):
        text_key(value, 10)
