"""Forged cursor keys give 400, never a database error -- packet 008 AC6, AC8 (review round 2).

Each key passes JSON decoding, but PostgreSQL cannot compare it with the column: an int outside
BIGINT, a float, a bool, a NUL, an unpaired surrogate, a wrong length or another context.
"""

from __future__ import annotations

import base64
import json
import uuid
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI

import pm
from access_support import World, get, names, run
from conftest import RUNTIME_ROLE
from pm.common.pagination import (
    BIGINT_MAX,
    BIGINT_MIN,
    MAX_CURSOR_LENGTH,
    InvalidCursorError,
    bigint_key,
    decode_cursor,
    encode_cursor,
    text_key,
)
from pm.common.problems import INVALID_CURSOR
from pm.common.sealing import CursorSealer
from pm.modules.activity import reading as activity_reading
from pm.modules.audit import reading as audit_reading
from pm.modules.boards import service as boards_service
from pm.modules.boards import team_board
from pm.modules.boards.paging import ColumnContext, Position, fingerprint, open_cursor, seal_cursor
from pm.modules.boards.schemas import (
    BoardFilter,
    BoardOrder,
    DoneScope,
    FieldFilter,
    FieldSort,
    SortDirection,
)
from pm.modules.comments import reading as comments_reading
from pm.modules.fields import people as people_service
from pm.modules.memberships import service as memberships_service
from pm.modules.my_tasks import service as my_tasks_service
from pm.modules.my_tasks.schemas import MyTaskFilter, WorkOrigin
from pm.modules.notifications import inbox as inbox_service
from pm.modules.notifications.enums import InboxState
from pm.modules.progress_updates import reading as updates_reading
from pm.modules.projects import grant_reads, inactive_owners
from pm.modules.projects import history as project_history
from pm.modules.projects.enums import ArchiveScope, GranteeKind
from pm.modules.projects.service import cursor_context
from pm.modules.risks_issues import candidates as risk_candidates
from pm.modules.risks_issues import history as risk_history
from pm.modules.risks_issues import reading as risks_reading
from pm.modules.risks_issues.enums import Kind, Status
from pm.modules.search import service as search_service
from pm.modules.tasks import archived_views as archived_tasks
from pm.modules.tasks import assignees as assignees_service
from pm.modules.tasks import link_options
from pm.modules.tasks.enums import ArchiveSwitch, WorkflowState
from pm.modules.teams import outstanding as outstanding_tasks
from pm.modules.teams import service as teams_service
from pm.modules.teams.models import TEAM_NAME_MAX
from pm.modules.users import service as users_service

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


def _forge(context: str, key: list[Any]) -> str:
    """A client-made cursor. ASCII JSON escapes can carry a lone surrogate, which the server's
    UTF-8 encoder never writes."""
    raw = json.dumps({"c": context, "k": key}).encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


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
    result = await get(browser, "/api/v1/projects", f"cursor={_forge(PROJECTS, key)}")
    _assert_invalid_cursor(result.status, result.body, result.json())


# AC8 (review round 2): each forged team cursor gives the exact 400 problem body
@pytest.mark.parametrize("key", list(TEAM_KEYS.values()), ids=list(TEAM_KEYS))
async def test_team_cursor_keys(app: FastAPI, world: World, key: list[Any]) -> None:
    browser = await world.browser(app, "admin")
    result = await get(browser, "/api/v1/teams", f"cursor={_forge('teams', key)}")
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


# ---- Review round 3: the worst-case valid cursor of every list context fits the limit ----

TEAM_NAME_CHARACTERS = {
    "emoji": "\U0001f600",  # 4 UTF-8 bytes, a surrogate pair in a JSON escape
    "cjk-extension-b": "\U00020000",
    "control": "\x1f",  # 6 bytes as the JSON escape \u001f
    "quote": '"',  # 2 bytes as the JSON escape \"
    "ascii": "x",
}


def _worst_cases() -> list[tuple[str, list[Any]]]:
    """Every list context with its largest valid keys (limits from the columns)."""
    cases: list[tuple[str, list[Any]]] = []
    for scope in ArchiveScope:
        cases += [(cursor_context(scope), [BIGINT_MAX]), (cursor_context(scope), [1])]
    for character in TEAM_NAME_CHARACTERS.values():
        name = character * TEAM_NAME_MAX
        cases.append((teams_service.CURSOR_CONTEXT, [name, str(uuid.UUID(int=2**128 - 1))]))
    # Packet 018: the user list and the member list hold only a user ID.
    largest = str(uuid.UUID(int=2**128 - 1))
    cases.append((users_service.CURSOR_CONTEXT, [largest]))
    cases.append((memberships_service.cursor_context(uuid.UUID(largest)), [largest]))
    # Packet 019: the candidate list and the activity list hold only a row ID.
    cases.append((assignees_service.candidates_context(uuid.UUID(largest)), [largest]))
    cases.append((activity_reading.cursor_context(uuid.UUID(largest)), [largest]))
    # Packet 087: the outstanding tasks of a team hold only a task ID.
    cases.append((outstanding_tasks.cursor_context(uuid.UUID(largest)), [largest]))
    # Packet 096: the inactive-owner list holds only a project ID.
    cases.append((inactive_owners.CURSOR_CONTEXT, [largest]))
    # Packet 154: the project history holds one activity ID.
    cases.append((project_history.cursor_context(uuid.UUID(largest)), [largest]))
    # Packet 158: the grant candidates hold one user or team ID.
    for kind in GranteeKind:
        cases.append((grant_reads.candidates_context(uuid.UUID(largest), kind), [largest]))
    # Packet 077: the discussion holds only a comment ID.
    cases.append((comments_reading.cursor_context(uuid.UUID(largest)), [largest]))
    # Packet 077 round 2: the preview comments hold a comment ID and two revisions.
    preview = link_options.preview_context(uuid.UUID(largest))
    cases.append((preview, [largest, BIGINT_MAX, BIGINT_MAX]))
    # Packet 024: the people of the board filter (a user ID) and My tasks (a display number,
    # under a context with a fixed-length filter digest).
    cases.append((boards_service.people_context(uuid.UUID(largest)), [largest]))
    # Packet 075: the people of the team board filter (a user ID).
    cases.append((team_board.team_people_context(uuid.UUID(largest)), [largest]))
    cases.append((my_tasks_service.cursor_context(_largest_filter()), [BIGINT_MAX]))
    # Packet 037: search holds (group, record type, display number) under a context with a
    # fixed-length term digest.
    cases.append((search_service.cursor_context("x" * 200), [2, 1, BIGINT_MAX]))
    # Packet 084: the administrator audit holds only an audit row ID.
    cases.append((audit_reading.cursor_context("field_id", uuid.UUID(largest)), [largest]))
    # Packet 094: the people search holds only a user ID, under a field and record context.
    people = people_service.people_context(uuid.UUID(largest), uuid.UUID(largest))
    cases.append((people, [largest]))
    # Packet 031: the inbox holds only a notification ID, under a context for each filter.
    for state in InboxState:
        cases.append((inbox_service.cursor_context(state), [largest]))
    # Packet 155: the update list and the revisions hold only a row ID.
    for include in (False, True):
        cases.append((updates_reading.cursor_context(uuid.UUID(largest), include), [largest]))
    cases.append((updates_reading.revision_context(uuid.UUID(largest)), [largest]))
    # Packet 159: the register holds a display number under a context with every filter. The
    # revisions, the history and the candidates hold only a row ID.
    for include in (False, True):
        context = risks_reading.cursor_context(
            uuid.UUID(largest), Kind.ISSUE, list(Status), include
        )
        cases.append((context, [BIGINT_MAX]))
    cases.append((risks_reading.revision_context(uuid.UUID(largest)), [largest]))
    cases.append((risk_history.cursor_context(uuid.UUID(largest)), [largest]))
    cases.append((risk_candidates.cursor_context(uuid.UUID(largest)), [largest]))
    # Packet 167: the archived task lists hold a display number. Search and My tasks name the
    # archive scope in their contexts.
    for entry in ("project", "team"):
        context = archived_tasks.cursor_context(entry, uuid.UUID(largest))
        cases.append((context, [BIGINT_MAX]))
    included = ArchiveSwitch.INCLUDE_ARCHIVED
    cases.append((search_service.cursor_context("x" * 200, included), [2, 1, BIGINT_MAX]))
    widest = replace(_largest_filter(), archive=included)
    cases.append((my_tasks_service.cursor_context(widest), [BIGINT_MAX]))
    return cases


def _largest_filter() -> MyTaskFilter:
    ids = tuple(uuid.UUID(int=2**128 - 1 - index) for index in range(50))
    return MyTaskFilter(teams=ids, projects=ids, origins=tuple(WorkOrigin))


# AC6, AC8 (review round 3): each worst-case cursor round-trips and fits MAX_CURSOR_LENGTH
@pytest.mark.parametrize(("context", "key"), _worst_cases())
def test_worst_case_cursor_round_trips(context: str, key: list[Any]) -> None:
    cursor = encode_cursor(context, key)
    assert len(cursor) <= MAX_CURSOR_LENGTH
    assert decode_cursor(cursor, context) == key


# AC6, AC8 (review round 3): the cases above cover every module that makes a cursor, so a new
# list context without a worst case fails here
def test_every_cursor_context_has_a_worst_case() -> None:
    source = Path(pm.__file__).parent
    callers = sorted(
        str(path.relative_to(source))
        for path in source.rglob("*.py")
        if "encode_cursor(" in path.read_text(encoding="utf-8") and path.name != "pagination.py"
    )
    assert callers == [
        "modules/activity/reading.py",  # packet 019
        "modules/audit/reading.py",  # packet 084
        "modules/comments/reading.py",  # packet 077
        "modules/fields/people.py",  # packet 094
        "modules/my_tasks/service.py",  # packet 024
        "modules/notifications/inbox.py",  # packet 031
        "modules/progress_updates/reading.py",  # packet 155
        "modules/projects/grant_reads.py",  # packet 158
        "modules/projects/history.py",  # packet 154
        "modules/projects/inactive_owners.py",  # packet 096
        "modules/projects/service.py",
        "modules/risks_issues/candidates.py",  # packet 159
        "modules/risks_issues/history.py",  # packet 159
        "modules/risks_issues/reading.py",  # packet 159
        "modules/search/service.py",  # packet 037
        "modules/tasks/archived_views.py",  # packet 167
        "modules/tasks/assignees.py",  # packet 019
        "modules/tasks/link_options.py",  # packet 077 round 2
        "modules/teams/outstanding.py",  # packet 087
        "modules/teams/service.py",
        # Packet 018: the user list and the member list (through `read_user_page()`).
        "modules/users/service.py",
    ]
    contexts = {context for context, _ in _worst_cases()}
    largest = uuid.UUID(int=2**128 - 1)
    assert contexts == {cursor_context(s) for s in ArchiveScope} | {
        "teams",
        "users",
        memberships_service.cursor_context(largest),
        assignees_service.candidates_context(largest),
        activity_reading.cursor_context(largest),
        comments_reading.cursor_context(largest),
        link_options.preview_context(largest),
        boards_service.people_context(largest),
        team_board.team_people_context(largest),
        my_tasks_service.cursor_context(_largest_filter()),
        search_service.cursor_context("x" * 200),
        audit_reading.cursor_context("field_id", largest),
        outstanding_tasks.cursor_context(largest),
        people_service.people_context(largest, largest),
        inactive_owners.CURSOR_CONTEXT,
        project_history.cursor_context(largest),
        updates_reading.revision_context(largest),
        *(grant_reads.candidates_context(largest, kind) for kind in GranteeKind),
    } | {inbox_service.cursor_context(state) for state in InboxState} | {
        updates_reading.cursor_context(largest, include) for include in (False, True)
    } | {
        risks_reading.cursor_context(largest, Kind.ISSUE, list(Status), include)
        for include in (False, True)
    } | {
        risks_reading.revision_context(largest),
        risk_history.cursor_context(largest),
        risk_candidates.cursor_context(largest),
    } | {  # packet 167
        *(archived_tasks.cursor_context(entry, largest) for entry in ("project", "team")),
        search_service.cursor_context("x" * 200, ArchiveSwitch.INCLUDE_ARCHIVED),
        my_tasks_service.cursor_context(
            replace(_largest_filter(), archive=ArchiveSwitch.INCLUDE_ARCHIVED)
        ),
    }


# AC6 (review round 3): one character over the limit gives the exact 400 body before decoding
async def test_cursor_one_over_limit(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    for path in ("/api/v1/projects", "/api/v1/teams"):
        result = await get(browser, path, f"cursor={'A' * (MAX_CURSOR_LENGTH + 1)}")
        _assert_invalid_cursor(result.status, result.body, result.json())


# AC8 (review round 3): teams with maximum-length non-BMP names page one by one through the
# server's own next_cursor. Every page is 200 and every team appears exactly once.
async def test_team_pages_with_non_bmp_names(app: FastAPI, world: World) -> None:
    for character in TEAM_NAME_CHARACTERS.values():
        await run(
            world.engine,
            "INSERT INTO team (id, name, created_by, updated_by) VALUES (:id, :name, :u, :u)",
            id=uuid.uuid7(),
            name=character * TEAM_NAME_MAX,
            u=world.users["admin"],
        )
    browser = await world.browser(app, "admin")
    seen: list[str] = []
    query = "limit=1"
    while True:
        result = await get(browser, "/api/v1/teams", query)
        assert result.status == 200, result.body
        page = result.json()
        assert page["total"] == 3 + len(TEAM_NAME_CHARACTERS)
        seen += names(page)
        if page["next_cursor"] is None:
            break
        assert len(page["next_cursor"]) <= MAX_CURSOR_LENGTH
        query = f"limit=1&cursor={page['next_cursor']}"
    expected = {"Platform", "Data", "Legacy"} | {
        c * TEAM_NAME_MAX for c in TEAM_NAME_CHARACTERS.values()
    }
    assert len(seen) == len(expected)
    assert set(seen) == expected


# Packet 097 (CF-15, KX-04): the sealed board cursor with a custom field sort and the largest
# custom field filter (10 fields, 100 values each) round-trips and fits MAX_CURSOR_LENGTH. The
# filter digest has a fixed length, so the values never make the cursor longer.
@pytest.mark.parametrize("sort", [f"f_{'z' * 6}", "f_000000"])
def test_board_field_sort_cursor_fits(sort: str) -> None:
    fields = tuple(
        FieldFilter(f"f_{index:06d}", tuple(f"opt_{n:06d}" for n in range(100)))
        for index in range(10)
    )
    largest = uuid.UUID(int=2**128 - 1)
    order = BoardOrder(direction=SortDirection.DESC, field=FieldSort(sort))
    context = ColumnContext(
        largest, WorkflowState.DONE, order, DoneScope.ALL, largest, BoardFilter(fields=fields)
    )
    position = Position(largest, 2**31, fingerprint(2**31, [largest]), None)
    sealer = CursorSealer.random()
    token = seal_cursor(sealer, context, position)
    assert len(token) <= MAX_CURSOR_LENGTH
    assert open_cursor(sealer, token, context) == position
    for other in (BoardOrder(direction=SortDirection.DESC), BoardOrder(field=FieldSort(sort))):
        with pytest.raises(InvalidCursorError):
            open_cursor(sealer, token, ColumnContext(
                largest, WorkflowState.DONE, other, DoneScope.ALL, largest,
                BoardFilter(fields=fields),
            ))  # fmt: skip
