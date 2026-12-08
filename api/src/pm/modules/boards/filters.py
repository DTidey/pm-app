"""Project board filters (KX-03), packet 024: the filter conditions, the check of the filter
references and the filter digest of the column cursor.

Different fields combine with AND, values within one field with OR. The assignment modes read
the stored assignees (`task_assignment`, TK-03). "Unassigned" means no stored assignment (ON-03,
`unassigned_outstanding`). Every condition narrows a `visible_tasks()` statement, so nothing here
widens the actor's scope (POL-01).
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid

from sqlalchemy import ColumnElement, Select, Text, cast, exists, func, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import user
from pm.modules.boards.schemas import AssignmentMode, BoardFilter
from pm.modules.tasks.models import task, task_assignment
from pm.modules.teams.models import team
from pm.policy.actor import Actor
from pm.policy.errors import InvalidReferenceError
from pm.policy.selectors import eligible_project_people, visible_teams

# FND-01 display-ID rule: `T-104` matches display IDs only, `104` also matches title text.
# Review round 2: any number of digits. A number longer than a BIGINT matches no display ID, and
# a `T-` term then matches nothing, never a title.
_DISPLAY_ID = re.compile(r"(t-)?([0-9]+)", re.IGNORECASE)


def _text_condition(text: str) -> ColumnElement[bool]:
    """Title anywhere, case-insensitive, with `%`, `_` and `/` escaped (`autoescape`). A number
    also matches the display numbers that start with it."""
    title = task.c.title.icontains(text, autoescape=True)
    found = _DISPLAY_ID.fullmatch(text)
    if found is None:
        return title
    number = cast(task.c.display_number, Text).startswith(found.group(2), autoescape=True)
    return number if found.group(1) else title | number


def _assigned(people: list[uuid.UUID]) -> ColumnElement[bool]:
    return exists().where(
        task_assignment.c.task_id == task.c.id, task_assignment.c.user_id.in_(people)
    )


def _assignment_condition(actor: Actor, board_filter: BoardFilter) -> ColumnElement[bool] | None:
    mode = board_filter.mode
    if mode is AssignmentMode.ME:
        return _assigned([actor.user_id])
    if mode is AssignmentMode.PEOPLE:
        return _assigned(list(board_filter.people))
    if mode is AssignmentMode.UNASSIGNED:
        return ~exists().where(task_assignment.c.task_id == task.c.id)
    return None


def filter_conditions(actor: Actor, board_filter: BoardFilter) -> list[ColumnElement[bool]]:
    """The WHERE conditions of a filter on `task`. An empty list for no filter."""
    conditions: list[ColumnElement[bool]] = []
    if board_filter.text is not None:
        conditions.append(_text_condition(board_filter.text))
    assignment = _assignment_condition(actor, board_filter)
    if assignment is not None:
        conditions.append(assignment)
    if board_filter.teams:
        conditions.append(task.c.team_id.in_(board_filter.teams))
    return conditions


async def _count(connection: AsyncConnection, statement: Select[tuple[object, ...]]) -> int:
    counted = select(func.count()).select_from(statement.subquery())
    return int(await connection.scalar(counted) or 0)


async def check_references(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID, board_filter: BoardFilter
) -> None:
    """422 `invalid_reference` for a team that the actor cannot see, a missing team, and a person
    who is not an eligible person of the project. One answer for every cause."""
    if board_filter.teams:
        teams = visible_teams(actor).where(team.c.id.in_(board_filter.teams))
        if await _count(connection, teams) != len(board_filter.teams):
            raise InvalidReferenceError()
    if board_filter.people:
        people = eligible_project_people(project_id).where(user.c.id.in_(board_filter.people))
        if await _count(connection, people) != len(board_filter.people):
            raise InvalidReferenceError()


def filter_digest(board_filter: BoardFilter) -> str:
    """SHA-256 over the canonical filter. The cursor binds it (KX-04: a page request is bound to
    the filters). Its length does not depend on the text."""
    canonical = {
        "q": board_filter.text,
        "m": board_filter.mode.value,
        "p": [str(person) for person in board_filter.people],
        "t": [str(team_id) for team_id in board_filter.teams],
    }
    raw = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
