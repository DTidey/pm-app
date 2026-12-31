"""The people search of a person field: `GET /api/v1/people` (packet 094, spec 065 section f).

- C (AC-26 rule 8): the request names the field and the task, or the project for a new task. The
  actor needs the edit authority for that field on that task, or the create authority in that
  project (`field.people.read`). Every other request gets the missing-record answer.
- Packet 102: a request with neither a task nor a project is the search of a new operational task
  on a team board. The field must be an organisation field, and the actor must be able to create
  an operational task. Operational tasks hold no project custom field (CF-07).
- Packet 163 (spec 147 section f, AC-26 rule 8): a person field on projects or risks/issues. The
  record is the project (`project_id` alone), a new project (`record_type=project`), a published
  risk/issue (`risk_issue_id`) or a new risk/issue (`record_type=risk_issue` and `project_id`).
  The record type of the field must be the record type of the request.
- C (CF-08, AC-26 rule 1): enabled users only. C (CF-16, AC-26 rule 9): each result holds the
  user ID, the name and the team names, and nothing else. No total (AC-26 rule 2).
- C (CF-16): a name search with pages. P (ARCHITECTURE.md 5.2): 20 for each page.

A read in `actor_snapshot()`: no lock. The cursor holds the ID of the last person. Its context
names the field and the record, and the anchor must match the same query.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace

from sqlalchemy import Select, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.fields.enums import FieldState, FieldType, RecordType, Tier
from pm.modules.fields.models import field_definition
from pm.modules.fields.reading import visible_project
from pm.modules.fields.schemas import PeoplePage, PersonCandidate
from pm.modules.risks_issues.models import risk_issue
from pm.modules.tasks.service import _read_row
from pm.modules.teams.models import team, team_membership
from pm.policy.actions import Action, PickerRecord, TaskRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.snapshot import actor_snapshot

PAGE_SIZE = 20


@dataclass(frozen=True)
class PeopleQuery:
    """The field, then a task or the project of a new task, and an optional name text. Neither a
    task nor a project: a new operational task (packet 102). Packet 163: `record_type` names the
    record type of the request, and `risk_issue_id` a published risk/issue."""

    field_id: uuid.UUID
    task_id: uuid.UUID | None
    project_id: uuid.UUID | None
    text: str | None
    record_type: RecordType = RecordType.TASK
    risk_issue_id: uuid.UUID | None = None


OPERATIONAL = "operational"  # packet 102: the cursor context record of a new operational task
NEW_PROJECT = "new_project"  # packet 163: the cursor context record of a new project
Scope = tuple[uuid.UUID | str, uuid.UUID | None, PickerRecord]


def people_context(field_id: uuid.UUID, record_id: uuid.UUID | str) -> str:
    """The cursor context of the people search of one field on one task or project, or on a new
    operational task (`OPERATIONAL`)."""
    return f"people:{field_id}:{record_id}"


async def _task_scope(
    connection: AsyncConnection, actor: Actor, task_id: uuid.UUID
) -> tuple[uuid.UUID | None, PickerRecord]:
    """The task that the actor reads (404 otherwise), with its project."""
    row = await _read_row(connection, actor, task_id)
    project_record = None
    if row.project_id is not None:
        project_record, _ = await visible_project(connection, actor, row.project_id)
    task_record = TaskRecord(row.id, row.team_id, row.archived, project_record)
    return row.project_id, PickerRecord(task_record, None)


async def _project_scope(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> tuple[uuid.UUID | None, PickerRecord]:
    """The project of a new task that the actor reads (404 otherwise)."""
    project_record, _ = await visible_project(connection, actor, project_id)
    return project_id, PickerRecord(None, project_record)


async def _risk_issue_scope(
    connection: AsyncConnection, actor: Actor, risk_issue_id: uuid.UUID
) -> tuple[uuid.UUID | None, PickerRecord]:
    """Packet 163: a published risk/issue of a project that the actor reads (404 otherwise). A
    withdrawn one takes no managed edit (PUB-01), so it gets 404 for every role too."""
    statement = select(risk_issue.c.project_id).where(
        risk_issue.c.id == risk_issue_id, risk_issue.c.withdrawn.is_(False)
    )
    project_id = await connection.scalar(statement)
    if project_id is None:
        raise NotFoundError()
    project_record, _ = await visible_project(connection, actor, project_id)
    return project_id, PickerRecord(None, project_record, record_type=RecordType.RISK_ISSUE)


async def _scope(connection: AsyncConnection, actor: Actor, query: PeopleQuery) -> Scope:
    """The cursor context record, the project of the field and the policy record."""
    if query.task_id is not None:
        return query.task_id, *await _task_scope(connection, actor, query.task_id)
    if query.risk_issue_id is not None:
        found = await _risk_issue_scope(connection, actor, query.risk_issue_id)
        return query.risk_issue_id, *found
    if query.project_id is not None:
        project_id, record = await _project_scope(connection, actor, query.project_id)
        return query.project_id, project_id, replace(record, record_type=query.record_type)
    if query.record_type is RecordType.PROJECT:  # packet 163: a new project
        return NEW_PROJECT, None, PickerRecord(None, None, record_type=RecordType.PROJECT)
    # packet 102: a new operational task, organisation fields only
    return OPERATIONAL, None, PickerRecord(None, None, operational=True)


async def _check_field(
    connection: AsyncConnection,
    field_id: uuid.UUID,
    record_type: RecordType,
    project_id: uuid.UUID | None,
) -> None:
    """An active person field of the record type: an organisation field or a field of the
    project."""
    statement = select(field_definition).where(field_definition.c.id == field_id)
    row = (await connection.execute(statement)).one_or_none()
    usable = (
        row is not None
        and row.record_type == record_type.value
        and row.type == FieldType.PERSON.value
        and row.state == FieldState.ACTIVE.value
        and (row.tier == Tier.ORGANISATION.value or row.project_id == project_id)
    )
    if not usable:
        raise NotFoundError()


def _candidates(text: str | None) -> Select[tuple[object, ...]]:
    """Enabled users, with the name text anywhere in the name, case-insensitive. `%`, `_` and `/`
    are escaped (`autoescape`)."""
    statement = select(user.c.id, user.c.name).where(user.c.suspended.is_(False))
    if text is not None:
        statement = statement.where(user.c.name.icontains(text, autoescape=True))
    return statement


async def _teams(connection: AsyncConnection, ids: list[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
    """The names of the teams that are not retired of each person, in name order."""
    statement = (
        select(team_membership.c.user_id, team.c.name)
        .join(team, team.c.id == team_membership.c.team_id)
        .where(team_membership.c.user_id.in_(ids), team.c.retired.is_(False))
        .order_by(team.c.name, team.c.id)
    )
    found: dict[uuid.UUID, list[str]] = {person: [] for person in ids}
    for row in await connection.execute(statement):
        found[row.user_id].append(row.name)
    return found


async def _page(
    connection: AsyncConnection,
    statement: Select[tuple[object, ...]],
    context: str,
    cursor: str | None,
) -> PeoplePage:
    """One page in name and ID order. The anchor must be in the same filtered set (packet 019
    rule), so a cursor of another query gives 400 `invalid_cursor`."""
    page = statement.order_by(user.c.name, user.c.id).limit(PAGE_SIZE + 1)
    if cursor is not None:
        (after,) = key_parts(decode_cursor(cursor, context), 1)
        anchor_statement = statement.where(user.c.id == uuid_key(after))
        anchor = (await connection.execute(anchor_statement)).one_or_none()
        if anchor is None:
            raise InvalidCursorError()
        page = page.where(tuple_(user.c.name, user.c.id) > tuple_(anchor.name, anchor.id))
    rows = (await connection.execute(page)).all()
    shown = rows[:PAGE_SIZE]
    next_cursor = None
    if len(rows) > PAGE_SIZE:
        next_cursor = encode_cursor(context, [str(shown[-1].id)])
    teams = await _teams(connection, [row.id for row in shown])
    items = [PersonCandidate(id=row.id, name=row.name, teams=teams[row.id]) for row in shown]
    return PeoplePage(items=items, next_cursor=next_cursor)


async def search_people(
    engine: AsyncEngine, actor: Actor, query: PeopleQuery, cursor: str | None
) -> PeoplePage:
    """AC-26 rules 1, 8 and 9. The record, the field and the authority each give 404."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record_id, project_id, record = await _scope(connection, actor, query)
        await _check_field(connection, query.field_id, record.record_type, project_id)
        if not authorize(actor, Action.FIELD_PEOPLE_READ, record):
            raise NotFoundError()
        context = people_context(query.field_id, record_id)
        return await _page(connection, _candidates(query.text), context, cursor)
