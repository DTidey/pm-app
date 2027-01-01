"""Global search (FND-01, AC-21), packet 037.

Projects come from `visible_projects()` and tasks from `visible_tasks()`, so authorisation
applies before matching, the total and pagination (POL-01, POL-03). A Portfolio viewer gets no
task (AC-02). Only unarchived records match (D-06 "Unarchived only"), unless the request sets
`archive_scope=include_archived` (packet 167, DEC-62.5, FND-01). Include archived adds the
effectively archived records after the selectors decided visibility (AC-21). The order does not
change.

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
    and_,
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
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.search.schemas import SearchPage, SearchProject, SearchResult, SearchTask
from pm.modules.search.terms import SearchTerm, number_match, parse_term
from pm.modules.tasks.enums import DISPLAY_PREFIX as TASK_PREFIX
from pm.modules.tasks.enums import ArchiveSwitch, archive_labels
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import ProjectRef, TeamRef
from pm.modules.tasks.service import card_statement
from pm.policy.actor import Actor
from pm.policy.selectors import visible_projects, visible_tasks
from pm.policy.snapshot import actor_snapshot

GROUP_EXACT, GROUP_PREFIX, GROUP_TEXT = 0, 1, 2
KIND_PROJECT, KIND_TASK = 0, 1


def _id_match(
    number: ColumnElement[int], term: SearchTerm
) -> tuple[ColumnElement[bool], ColumnElement[int]] | None:
    """The display-ID condition and group, or None when the term compares no display ID.

    Only display-number predicates, so the unique display-number index serves the branch. The
    prefix match uses number ranges (round 3: never joined by OR to a text predicate)."""
    if term.every_id:
        # `T-` or `P-` alone: every display ID of the type starts with it (FND-01).
        return true(), literal(GROUP_PREFIX, Integer)
    found = number_match(term.digits) if term.digits is not None else None
    if found is None:
        return None
    exact = number == found.exact
    if not found.prefix_ranges:
        return exact, literal(GROUP_EXACT, Integer)
    prefix = or_(*(number.between(low, high) for low, high in found.prefix_ranges))
    return or_(exact, prefix), case((exact, GROUP_EXACT), else_=GROUP_PREFIX)


def _text_match(
    label: ColumnElement[str], id_condition: ColumnElement[bool] | None, term: SearchTerm
) -> ColumnElement[bool] | None:
    """The name or title condition, or None when the term matches no text. A row that the
    display-ID branch already returns is left out, so each record appears once, in its best
    group. PM-16 A (David, 2026-12-08): this branch can use a sequential scan."""
    if not term.text:
        return None
    # Case-insensitive "contains", with `%`, `_` and `/` taken literally (KX-03 rule).
    contains = label.icontains(term.term, autoescape=True)
    return contains if id_condition is None else and_(contains, ~id_condition)


def _branches(
    base: Select[Any],
    kind: int,
    columns: tuple[ColumnElement[Any], ColumnElement[int], ColumnElement[str]],
    term: SearchTerm,
) -> list[Select[Any]]:
    """The display-ID branch and the text branch of one record type, each on the same
    authorised and unarchived statement. `columns` holds the ID, the display number and the
    name or title."""
    ident, number, label = columns

    def branch(
        condition: ColumnElement[bool], group: ColumnElement[int]
    ) -> Select[*tuple[Any, ...]]:
        return base.with_only_columns(
            group.label("grp"),
            literal(kind, Integer).label("kind"),
            number.label("number"),
            ident.label("id"),
            label.label("label"),
        ).where(condition)

    branches: list[Select[Any]] = []
    matched = _id_match(number, term)
    if matched is not None:
        branches.append(branch(*matched))
    text = _text_match(label, matched[0] if matched is not None else None, term)
    if text is not None:
        branches.append(branch(text, literal(GROUP_TEXT, Integer)))
    return branches


UNARCHIVED = ArchiveSwitch.UNARCHIVED_ONLY


def _projects(actor: Actor, term: SearchTerm, switch: ArchiveSwitch) -> list[Select[Any]]:
    if not term.projects:
        return []
    base = visible_projects(actor)
    if switch is UNARCHIVED:
        base = base.where(project.c.archived.is_(False))
    columns = (project.c.id, project.c.display_number, project.c.name)
    return _branches(base, KIND_PROJECT, columns, term)


def _tasks(actor: Actor, term: SearchTerm, switch: ArchiveSwitch) -> list[Select[Any]]:
    if not term.tasks:
        return []
    base = visible_tasks(actor)
    if switch is UNARCHIVED:
        base = base.where(
            task.c.archived.is_(False),
            task.c.project_id.is_(None) | project.c.archived.is_(False),
        )
    return _branches(base, KIND_TASK, (task.c.id, task.c.display_number, task.c.title), term)


def search_branches(
    actor: Actor, term: SearchTerm, switch: ArchiveSwitch = UNARCHIVED
) -> list[Select[Any]]:
    """Round 3: the display-ID branch and the text branch of each record type, projects first.
    Public for the query plan test, which explains each branch on its own."""
    return _projects(actor, term, switch) + _tasks(actor, term, switch)


def search_hits(
    actor: Actor, term: SearchTerm, switch: ArchiveSwitch = UNARCHIVED
) -> Subquery | None:
    """The authorised matching rows (grp, kind, number, id, label), or None when the term can
    match nothing. Public for the query plan test.

    Round 3: the branches are joined by UNION ALL. They never overlap, so no record repeats and
    the total stays exact."""
    branches = search_branches(actor, term, switch)
    if not branches:
        return None
    if len(branches) == 1:
        return branches[0].subquery("hit")
    return union_all(*branches).subquery("hit")


def cursor_context(term: str, switch: ArchiveSwitch = UNARCHIVED) -> str:
    """The list, the archive scope (packet 167) and a digest of the trimmed term, so a cursor of
    another term or scope gives 400."""
    return f"search:{switch.value}:{hashlib.sha256(term.encode('utf-8')).hexdigest()}"


def _small_key(value: Any, maximum: int) -> int:
    found = bigint_key(value, minimum=0)
    if found > maximum:
        raise InvalidCursorError()
    return found


def _after(cursor: str, context: str) -> tuple[int, int, int]:
    group, kind, number = key_parts(decode_cursor(cursor, context), 3)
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
        archive_labels=archive_labels(row.archived, row.project_archived),
    )


async def _archived_projects(
    connection: AsyncConnection, actor: Actor, project_ids: list[uuid.UUID]
) -> set[uuid.UUID]:
    """Packet 167 (D-06): the archived projects of the page, through `visible_projects()`
    again, so each project result carries its own archive flag."""
    if not project_ids:
        return set()
    statement = (
        visible_projects(actor)
        .with_only_columns(project.c.id)
        .where(project.c.id.in_(project_ids), project.c.archived.is_(True))
    )
    return set((await connection.scalars(statement)).all())


def _result(hit: Any, details: dict[uuid.UUID, Any], archived: set[uuid.UUID]) -> SearchResult:
    if hit.kind == KIND_PROJECT:
        return SearchProject(
            id=hit.id,
            display_id=f"{PROJECT_PREFIX}{hit.number}",
            name=hit.label,
            archived=hit.id in archived,
        )
    return _task_result(details[hit.id])


async def search(
    engine: AsyncEngine,
    actor: Actor,
    term: str,
    limit: int,
    cursor: str | None,
    switch: ArchiveSwitch = UNARCHIVED,
) -> SearchPage:
    context = cursor_context(term, switch)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        after = _after(cursor, context) if cursor is not None else None
        hits = search_hits(actor, parse_term(term), switch)
        if hits is None:
            return SearchPage(items=[], total=0, next_cursor=None)
        key = (hits.c.grp, hits.c.kind, hits.c.number)
        page = select(hits).order_by(*key).limit(limit + 1)
        if after is not None:
            page = page.where(tuple_(*key) > tuple_(*after))
        total = int(await connection.scalar(select(func.count()).select_from(hits)) or 0)
        rows = (await connection.execute(page)).all()
        shown = rows[:limit]
        task_ids = [row.id for row in shown if row.kind == KIND_TASK]
        details = await _task_details(connection, actor, task_ids)
        project_ids = [row.id for row in shown if row.kind == KIND_PROJECT]
        archived = await _archived_projects(connection, actor, project_ids)
    next_cursor = None
    if len(rows) > limit:
        last = shown[-1]
        next_cursor = encode_cursor(context, [last.grp, last.kind, last.number])
    return SearchPage(
        items=[_result(row, details, archived) for row in shown],
        total=total,
        next_cursor=next_cursor,
    )
