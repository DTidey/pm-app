"""Global search (FND-01, AC-21), packet 037.

Projects come from `visible_projects()` and tasks from `visible_tasks()`, so authorisation
applies before matching, the total and pagination (POL-01, POL-03). A Portfolio viewer gets no
task (AC-02). Only unarchived records match (D-06 "Unarchived only").

The FND-01 order is the group (exact display ID, display-ID prefix, name or title), then
projects before tasks, then display number ascending. Display numbers are unique per record
type, so (group, type, number) is a unique keyset key. The total and the page come from one
snapshot.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Integer,
    Select,
    Subquery,
    case,
    func,
    literal,
    or_,
    select,
    true,
    tuple_,
    union_all,
)
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.pagination import (
    InvalidCursorError,
    bigint_key,
    decode_cursor,
    encode_cursor,
    key_parts,
)
from pm.db.engine import read_snapshot
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.search.schemas import SearchPage, SearchProject, SearchResult, SearchTask
from pm.modules.search.terms import SearchTerm, number_match, parse_term
from pm.modules.tasks.enums import DISPLAY_PREFIX as TASK_PREFIX
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import ProjectRef, TeamRef
from pm.modules.tasks.service import card_statement
from pm.policy.actor import Actor
from pm.policy.selectors import visible_projects, visible_tasks

GROUP_EXACT, GROUP_PREFIX, GROUP_TEXT = 0, 1, 2
KIND_PROJECT, KIND_TASK = 0, 1


def _match(
    number: ColumnElement[int], label: ColumnElement[str], term: SearchTerm
) -> tuple[ColumnElement[bool], ColumnElement[int]] | None:
    """The match condition and the group of a row, or None when nothing can match.

    The prefix match uses number ranges, so the unique display-number index serves it."""
    if term.every_id:
        # `T-` or `P-` alone: every display ID of the type starts with it (FND-01).
        return true(), literal(GROUP_PREFIX, Integer)
    conditions: list[ColumnElement[bool]] = []
    groups: list[tuple[ColumnElement[bool], int]] = []
    found = number_match(term.digits) if term.digits is not None else None
    if found is not None:
        exact = number == found.exact
        conditions.append(exact)
        groups.append((exact, GROUP_EXACT))
        if found.prefix_ranges:
            prefix = or_(*(number.between(low, high) for low, high in found.prefix_ranges))
            conditions.append(prefix)
            groups.append((prefix, GROUP_PREFIX))
    if term.text:
        # Case-insensitive "contains", with `%`, `_` and `/` taken literally (KX-03 rule).
        conditions.append(label.icontains(term.term, autoescape=True))
    if not conditions:
        return None
    group = case(*groups, else_=GROUP_TEXT) if groups else literal(GROUP_TEXT, Integer)
    return or_(*conditions), group


def _projects(actor: Actor, term: SearchTerm) -> Select[Any] | None:
    matched = _match(project.c.display_number, project.c.name, term) if term.projects else None
    if matched is None:
        return None
    condition, group = matched
    return (
        visible_projects(actor)
        .with_only_columns(
            group.label("grp"),
            literal(KIND_PROJECT, Integer).label("kind"),
            project.c.display_number.label("number"),
            project.c.id.label("id"),
            project.c.name.label("label"),
        )
        .where(project.c.archived.is_(False), condition)
    )


def _tasks(actor: Actor, term: SearchTerm) -> Select[Any] | None:
    matched = _match(task.c.display_number, task.c.title, term) if term.tasks else None
    if matched is None:
        return None
    condition, group = matched
    return (
        visible_tasks(actor)
        .with_only_columns(
            group.label("grp"),
            literal(KIND_TASK, Integer).label("kind"),
            task.c.display_number.label("number"),
            task.c.id.label("id"),
            task.c.title.label("label"),
        )
        .where(
            task.c.archived.is_(False),
            task.c.project_id.is_(None) | project.c.archived.is_(False),
            condition,
        )
    )


def search_hits(actor: Actor, term: SearchTerm) -> Subquery | None:
    """The authorised matching rows (grp, kind, number, id, label), or None when the term can
    match nothing. Public for the query plan test."""
    branches = [b for b in (_projects(actor, term), _tasks(actor, term)) if b is not None]
    if not branches:
        return None
    if len(branches) == 1:
        return branches[0].subquery("hit")
    return union_all(*branches).subquery("hit")


def cursor_context(term: str) -> str:
    """The list and a digest of the trimmed term, so a cursor of another term gives 400."""
    return f"search:{hashlib.sha256(term.encode('utf-8')).hexdigest()}"


def _small_key(value: Any, maximum: int) -> int:
    found = bigint_key(value, minimum=0)
    if found > maximum:
        raise InvalidCursorError()
    return found


def _after(cursor: str, term: str) -> tuple[int, int, int]:
    group, kind, number = key_parts(decode_cursor(cursor, cursor_context(term)), 3)
    return (
        _small_key(group, GROUP_TEXT),
        _small_key(kind, KIND_TASK),
        bigint_key(number, minimum=1),
    )


async def _task_details(
    connection: AsyncConnection, actor: Actor, task_ids: list[uuid.UUID]
) -> dict[uuid.UUID, Any]:
    """The task fields of the page, through `visible_tasks()` again."""
    if not task_ids:
        return {}
    statement = card_statement(actor).where(task.c.id.in_(task_ids))
    return {row.id: row for row in (await connection.execute(statement)).all()}


def _task_result(row: Any) -> SearchTask:
    project_ref = None
    if row.project_id is not None:
        project_ref = ProjectRef(
            id=row.project_id,
            display_id=f"{PROJECT_PREFIX}{row.project_display_number}",
            name=row.project_name,
        )
    return SearchTask(
        id=row.id,
        display_id=f"{TASK_PREFIX}{row.display_number}",
        title=row.title,
        status=row.workflow_state,
        team=TeamRef(id=row.team_id, name=row.team_name),
        project=project_ref,
    )


def _result(hit: Any, details: dict[uuid.UUID, Any]) -> SearchResult:
    if hit.kind == KIND_PROJECT:
        return SearchProject(id=hit.id, display_id=f"{PROJECT_PREFIX}{hit.number}", name=hit.label)
    return _task_result(details[hit.id])


async def search(
    engine: AsyncEngine, actor: Actor, term: str, limit: int, cursor: str | None
) -> SearchPage:
    after = _after(cursor, term) if cursor is not None else None
    hits = search_hits(actor, parse_term(term))
    if hits is None:
        return SearchPage(items=[], total=0, next_cursor=None)
    key = (hits.c.grp, hits.c.kind, hits.c.number)
    page = select(hits).order_by(*key).limit(limit + 1)
    if after is not None:
        page = page.where(tuple_(*key) > tuple_(*after))
    async with read_snapshot(engine) as connection:
        total = int(await connection.scalar(select(func.count()).select_from(hits)) or 0)
        rows = (await connection.execute(page)).all()
        shown = rows[:limit]
        task_ids = [row.id for row in shown if row.kind == KIND_TASK]
        details = await _task_details(connection, actor, task_ids)
    next_cursor = None
    if len(rows) > limit:
        last = shown[-1]
        next_cursor = encode_cursor(cursor_context(term), [last.grp, last.kind, last.number])
    return SearchPage(
        items=[_result(row, details) for row in shown], total=total, next_cursor=next_cursor
    )
