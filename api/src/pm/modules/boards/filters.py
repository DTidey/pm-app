"""Board filters (KX-03), packet 024: the filter conditions, the check of the filter references
and the filter digest of the column cursor. Packet 075 adds the team board filters: project and
Project/Operational origin, as on My tasks.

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
from pm.modules.boards.field_filters import field_condition
from pm.modules.boards.schemas import AssignmentMode, BoardFilter
from pm.modules.my_tasks.schemas import WorkOrigin
from pm.modules.projects.models import project
from pm.modules.tasks.models import task, task_assignment
from pm.modules.teams.models import team
from pm.policy.actor import Actor
from pm.policy.errors import InvalidReferenceError
from pm.policy.selectors import needs_active_assignee, visible_projects, visible_teams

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
    if mode is AssignmentMode.NEEDS_ACTIVE:
        return needs_active_assignee()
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
    if board_filter.projects:
        # KX-03: "A project filter excludes operational work". NULL is never IN the list.
        conditions.append(task.c.project_id.in_(board_filter.projects))
    if board_filter.origins == (WorkOrigin.PROJECT,):
        conditions.append(task.c.project_id.is_not(None))
    elif board_filter.origins == (WorkOrigin.OPERATIONAL,):
        conditions.append(task.c.project_id.is_(None))
    # Packet 097 (CF-13): the checked custom field filters, AND across fields.
    conditions += [field_condition(field) for field in board_filter.fields]
    return conditions


async def _count(connection: AsyncConnection, statement: Select[tuple[object, ...]]) -> int:
    counted = select(func.count()).select_from(statement.subquery())
    return int(await connection.scalar(counted) or 0)


async def check_references(
    connection: AsyncConnection,
    actor: Actor,
    eligible_people: Select[tuple[object, ...]],
    board_filter: BoardFilter,
) -> None:
    """422 `invalid_reference` for a team or project that the actor cannot see, a missing one,
    and a person who is not in `eligible_people` (the people choices of the board). One answer
    for every cause, so a restricted project and an unknown project look the same (AC-18)."""
    if board_filter.teams:
        teams = visible_teams(actor).where(team.c.id.in_(board_filter.teams))
        if await _count(connection, teams) != len(board_filter.teams):
            raise InvalidReferenceError()
    if board_filter.projects:
        projects = visible_projects(actor).where(project.c.id.in_(board_filter.projects))
        if await _count(connection, projects) != len(board_filter.projects):
            raise InvalidReferenceError()
    if board_filter.people:
        people = eligible_people.where(user.c.id.in_(board_filter.people))
        if await _count(connection, people) != len(board_filter.people):
            raise InvalidReferenceError()


def filter_digest(board_filter: BoardFilter) -> str:
    """SHA-256 over the canonical filter. The cursor binds it (KX-04: a page request is bound to
    the filters). Its length does not depend on the text.

    Packet 075: the project and origin keys are present only when set, so a project board filter
    keeps the digest of packet 024. Packet 097 (KX-01): the checked custom field filters, by
    key, with their normalised values and range, under the same rule."""
    canonical: dict[str, object] = {
        "q": board_filter.text,
        "m": board_filter.mode.value,
        "p": [str(person) for person in board_filter.people],
        "t": [str(team_id) for team_id in board_filter.teams],
    }
    if board_filter.projects:
        canonical["j"] = [str(project_id) for project_id in board_filter.projects]
    if board_filter.origins:
        canonical["o"] = [origin.value for origin in board_filter.origins]
    if board_filter.fields:
        canonical["cf"] = [
            [field.key, list(field.values), field.low, field.high] for field in board_filter.fields
        ]
    raw = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
