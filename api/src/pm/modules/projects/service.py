"""Project reads through the policy selectors (POL-01, PR-01) and project creation (AC-05).

The list total comes from the same selector and archive scope as the page, before the cursor
and the limit, in one snapshot (POL-03, FL-01). The task counts (PR-03) come from
`counted_project_tasks()` in the same snapshot.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import bigint_key, decode_cursor, encode_cursor, key_parts
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_project_activity
from pm.modules.fields.enums import RecordType
from pm.modules.fields.reading import readable_fields
from pm.modules.fields.record_values import (
    PROJECT_VALUES,
    plan_record_values,
    record_field_values,
    record_value_history,
)
from pm.modules.fields.schemas import RecordFieldValue
from pm.modules.fields.task_values import lock_definitions, value_timeouts
from pm.modules.projects.enums import DISPLAY_PREFIX, ArchiveScope, LifecycleStatus, RagRating
from pm.modules.projects.models import project, project_access_grant
from pm.modules.projects.schemas import (
    GrantView,
    NamedRef,
    ProjectCreate,
    ProjectManagerView,
    ProjectPage,
    ProjectView,
    RagView,
    TaskCounts,
)
from pm.modules.risks_issues.enums import UNRESOLVED, Kind
from pm.modules.risks_issues.models import risk_issue
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import counted_project_tasks, project_grants, visible_projects
from pm.policy.snapshot import actor_snapshot
from pm.policy.write import WriteAuthority, run_protected_write


def _scoped(actor: Actor, scope: ArchiveScope) -> Select[tuple[object, ...]]:
    """The selector with the D-06 archive scope."""
    statement = visible_projects(actor)
    if scope is ArchiveScope.UNARCHIVED_ONLY:
        return statement.where(project.c.archived.is_(False))
    if scope is ArchiveScope.ARCHIVED_ONLY:
        return statement.where(project.c.archived.is_(True))
    return statement


# Packet 154: the person who set the current RAG entry.
rag_setter = user.alias("rag_setter")


def _with_owner(statement: Select[tuple[object, ...]]) -> Select[tuple[object, ...]]:
    """The owner name, and the name of the person who set the current RAG entry (packet 154)."""
    return (
        statement.join(user, user.c.id == project.c.owner_id)
        .outerjoin(rag_setter, rag_setter.c.id == project.c.rag_set_by)
        .add_columns(user.c.name.label("owner_name"), rag_setter.c.name.label("rag_set_by_name"))
    )


def rag_view(row: Any) -> RagView:
    """Packet 154 (PR-05, AC-10 note 6): the current entry only. A null `rag` is Not rated."""
    setter = None
    if row.rag_set_by is not None:
        setter = NamedRef(id=row.rag_set_by, name=row.rag_set_by_name)
    return RagView(
        rating=RagRating(row.rag) if row.rag is not None else RagRating.NOT_RATED,
        reason=row.rag_reason,
        set_at=row.rag_set_at,
        set_by=setter,
    )


def _view_fields(row: Any, counts: TaskCounts, risks: RiskCounts) -> dict[str, Any]:
    return {
        "id": row.id,
        "display_id": f"{DISPLAY_PREFIX}{row.display_number}",
        "name": row.name,
        "owner": NamedRef(id=row.owner_id, name=row.owner_name),
        "visibility": row.visibility,
        "lifecycle_status": row.lifecycle_status,
        "archived": row.archived,
        "description": row.description,
        "start_date": row.start_date,
        "target_date": row.target_date,
        "priority": row.priority,
        "task_counts": counts,
        "rag": rag_view(row),
        "risk_count": risks.get(row.id, {}).get(Kind.RISK.value, 0),
        "issue_count": risks.get(row.id, {}).get(Kind.ISSUE.value, 0),
    }


async def custom_values(
    connection: AsyncConnection, actor: Actor, rows: list[Any]
) -> dict[uuid.UUID, list[RecordFieldValue]]:
    """Packet 168 (spec 147 section f, AT-76): the readable custom values of each project, from
    one definition query for the whole answer (`readable_fields()`)."""
    if not rows:
        return {}
    fields = await readable_fields(connection, actor, RecordType.PROJECT)
    found = await record_field_values(connection, actor, fields, [r.custom_values for r in rows])
    return {row.id: values for row, values in zip(rows, found, strict=True)}


# Packet 159: the unresolved risk and issue counts of each project, by kind.
RiskCounts = dict[uuid.UUID, dict[str, int]]


async def _risk_counts(connection: AsyncConnection, project_ids: list[uuid.UUID]) -> RiskCounts:
    """Packet 159 (02 `risk_count` and `issue_count`, DEC-10, PUB-03): the Open and In Progress
    risks/issues of each project that are not withdrawn. The callers pass visible projects only,
    and every reader of a project reads its risks/issues (AC-04). A risk/issue changes no task
    count (AT-12)."""
    if not project_ids:
        return {}
    statement = (
        select(risk_issue.c.project_id, risk_issue.c.kind, func.count())
        .where(
            risk_issue.c.project_id.in_(project_ids),
            risk_issue.c.withdrawn.is_(False),
            risk_issue.c.status.in_([status.value for status in UNRESOLVED]),
        )
        .group_by(risk_issue.c.project_id, risk_issue.c.kind)
    )
    found: RiskCounts = {}
    for project_id, kind, count in (await connection.execute(statement)).all():
        found.setdefault(project_id, {})[kind] = int(count)
    return found


async def _task_counts(
    connection: AsyncConnection,
    actor: Actor,
    project_ids: list[uuid.UUID],
    scope: ArchiveScope = ArchiveScope.UNARCHIVED_ONLY,
) -> dict[uuid.UUID, TaskCounts]:
    """PR-03: the task count of each column for each project, from the policy selector. Packet
    167 (D-06, DEC-62.7): the counts follow the archive scope of the list or the page."""
    if not project_ids:
        return {}
    counted = counted_project_tasks(actor, scope).where(project.c.id.in_(project_ids)).subquery()
    statement = select(counted.c.project_id, counted.c.workflow_state, func.count()).group_by(
        counted.c.project_id, counted.c.workflow_state
    )
    found: dict[uuid.UUID, dict[str, int]] = {}
    for project_id, state, count in (await connection.execute(statement)).all():
        found.setdefault(project_id, {})[state] = int(count)
    return {project_id: TaskCounts(**counts) for project_id, counts in found.items()}


async def _page_counts(
    connection: AsyncConnection,
    actor: Actor,
    project_id: uuid.UUID,
    archived: bool,
    scope: ArchiveScope = ArchiveScope.UNARCHIVED_ONLY,
) -> TaskCounts:
    """Packet 152 (D-06, DEC-62.7): the counts of one project in the archive scope of the page,
    Unarchived only by default. There, an archived project shows zero in each column. Packet 167:
    the page sends the scope choice."""
    if archived and scope is ArchiveScope.UNARCHIVED_ONLY:
        return TaskCounts()
    counts = await _task_counts(connection, actor, [project_id], scope)
    return counts.get(project_id, TaskCounts())


def cursor_context(scope: ArchiveScope) -> str:
    """The cursor context of the project list: a cursor is valid only in its archive scope."""
    return f"projects:{scope.value}"


def _after(cursor: str, scope: ArchiveScope) -> int:
    """The display number in a cursor of the same archive scope. Display numbers start at 1."""
    (after,) = key_parts(decode_cursor(cursor, cursor_context(scope)), 1)
    return bigint_key(after, minimum=1)


async def list_projects(
    engine: AsyncEngine, actor: Actor, scope: ArchiveScope, limit: int, cursor: str | None
) -> ProjectPage:
    """PR-01: the projects that the actor can see, in display-number order."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        after = _after(cursor, scope) if cursor is not None else None
        scoped = _scoped(actor, scope)
        page = _with_owner(scoped).order_by(project.c.display_number).limit(limit + 1)
        if after is not None:
            page = page.where(project.c.display_number > after)
        total = await connection.scalar(select(func.count()).select_from(scoped.subquery()))
        rows = (await connection.execute(page)).all()
        shown = [row.id for row in rows[:limit]]
        counts = await _task_counts(connection, actor, shown, scope)
        risks = await _risk_counts(connection, shown)
        values = await custom_values(connection, actor, list(rows[:limit]))
    items = [
        ProjectView(
            **_view_fields(row, counts.get(row.id, TaskCounts()), risks),
            custom_values=values[row.id],
        )
        for row in rows[:limit]
    ]
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(cursor_context(scope), [rows[limit - 1].display_number])
    return ProjectPage(items=items, total=int(total or 0), next_cursor=next_cursor)


async def _grants(connection: AsyncConnection, actor: Actor, project_id: uuid.UUID) -> list[Any]:
    # UUIDv7 IDs: creation order.
    statement = project_grants(actor, project_id).order_by(project_access_grant.c.id)
    return list((await connection.execute(statement)).all())


async def grant_views(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> list[GrantView]:
    """Packet 158: the grant list of a project that the caller already checked (AC-12)."""
    return [_grant_view(row) for row in await _grants(connection, actor, project_id)]


def _grant_view(row: Any) -> GrantView:
    if row.user_id is not None:
        return GrantView(
            id=row.id, grantee_type="user", grantee=NamedRef(id=row.user_id, name=row.user_name)
        )
    return GrantView(
        id=row.id, grantee_type="team", grantee=NamedRef(id=row.team_id, name=row.team_name)
    )


async def get_project(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    scope: ArchiveScope = ArchiveScope.UNARCHIVED_ONLY,
) -> ProjectView | ProjectManagerView:
    """One visible project. The manager schema only for the owner and administrators (AC-12).
    Packet 167: the task counts follow `scope` (D-06, DEC-62.7)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        statement = _with_owner(visible_projects(actor)).where(project.c.id == project_id)
        row = (await connection.execute(statement)).one_or_none()
        if row is None:
            raise NotFoundError()
        record = ProjectRecord.from_row(row)
        if not authorize(actor, Action.PROJECT_READ, record):
            raise ForbiddenError()
        counts = await _page_counts(connection, actor, project_id, record.archived, scope)
        risks = await _risk_counts(connection, [project_id])
        values = (await custom_values(connection, actor, [row]))[project_id]
        if not authorize(actor, Action.PROJECT_MANAGE_ACCESS, record):
            return ProjectView(**_view_fields(row, counts, risks), custom_values=values)
        grants = await _grants(connection, actor, project_id)
    return ProjectManagerView(
        **_view_fields(row, counts, risks),
        custom_values=values,
        revision=row.revision,
        grants=[_grant_view(g) for g in grants],
    )


async def manager_view(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> ProjectManagerView:
    """Packet 150: the manager view of a project that the caller already checked in this
    transaction (the edit answer and its 409 `current`)."""
    statement = _with_owner(visible_projects(actor)).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one()
    counts = await _page_counts(connection, actor, project_id, row.archived)
    risks = await _risk_counts(connection, [project_id])
    grants = await _grants(connection, actor, project_id)
    values = (await custom_values(connection, actor, [row]))[project_id]
    return ProjectManagerView(
        **_view_fields(row, counts, risks),
        custom_values=values,
        revision=row.revision,
        grants=[_grant_view(g) for g in grants],
    )


async def create_project(
    engine: AsyncEngine, actor: Actor, body: ProjectCreate
) -> ProjectManagerView:
    """AC-05: any Contributor or administrator. The creator is the owner. PR-02 defaults: status
    Planned, priority Medium, organisation visibility. A new project has no grants. Packet 154
    (PR-02, PR-05): a rating at creation writes its history entry in the same transaction.
    Without one the project is Not rated (DEC-62.11)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> ProjectManagerView:
        fresh = authority.actor
        if not authorize(fresh, Action.PROJECT_CREATE):
            raise ForbiddenError()
        requested = body.custom_values or {}
        definitions = await lock_definitions(connection, list(requested))
        plan = await plan_record_values(
            connection, PROJECT_VALUES, None, definitions, requested, {}
        )
        project_id = uuid.uuid7()
        await connection.execute(
            project.insert().values(
                id=project_id,
                name=body.name,
                description=body.description,
                start_date=body.start_date,
                target_date=body.target_date,
                priority=body.priority.value,
                visibility=body.visibility.value,
                lifecycle_status=LifecycleStatus.PLANNED.value,
                owner_id=fresh.user_id,
                created_by=fresh.user_id,
                updated_by=fresh.user_id,
                **_first_rating(body, fresh.user_id),
                custom_values=plan.set,
            )
        )
        record = (project_id, None)
        await record_value_history(connection, fresh.user_id, PROJECT_VALUES, record, plan)
        if body.rag is not None:
            await record_project_activity(
                connection,
                actor_id=fresh.user_id,
                action=ActivityAction.PROJECT_RAG_CHANGED,
                project_id=project_id,
                details=rag_details(body.rag, body.rag_reason),
            )
        statement = _with_owner(visible_projects(fresh)).where(project.c.id == project_id)
        row = (await connection.execute(statement)).one()
        values = (await custom_values(connection, fresh, [row]))[project_id]
        return ProjectManagerView(
            **_view_fields(row, TaskCounts(), {}),
            custom_values=values,
            revision=row.revision,
            grants=[],
        )

    timeouts = value_timeouts(body.custom_values)  # packet 168: a value write waits 2 s a lock
    return await run_protected_write(engine, actor.user_id, {}, work, timeouts=timeouts)


def _first_rating(body: ProjectCreate, actor_id: uuid.UUID) -> dict[str, Any]:
    """Packet 154: the RAG columns of a rating at creation. None: Not rated, all null."""
    if body.rag is None:
        return {}
    return {
        "rag": body.rag.value,
        "rag_reason": body.rag_reason,
        "rag_set_at": func.now(),
        "rag_set_by": actor_id,
    }


def rag_details(rating: RagRating, reason: str | None) -> dict[str, Any]:
    """Packet 154 (PR-05): the value and the reason of one RAG entry. The activity row holds the
    actor and the time. The audience is the owner and administrators (AC-10 note 6)."""
    return {"rating": rating.value, "reason": reason}
