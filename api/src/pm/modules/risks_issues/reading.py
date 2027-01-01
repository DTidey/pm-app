"""Read the risks/issues of a project, one risk/issue and its revisions (packet 159, spec 147
section b).

The project must be readable now through `visible_projects()`, so a missing project and an
unreadable one get the same 404 (AC-02, AC-04). Every reader of the project reads its risks/issues,
Portfolio viewers included. A withdrawn risk/issue is not in any ordinary read or count (PUB-01,
PUB-03). For a reader who is not an administrator it does not exist: each route answers 404 for it
(AC-20). Only administrators list withdrawn risks/issues and read the revisions.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ColumnElement, Select, func, null, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    bigint_key,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.fields.enums import RecordType
from pm.modules.fields.reading import readable_fields
from pm.modules.fields.record_values import record_field_values
from pm.modules.projects.models import project
from pm.modules.risks_issues.enums import DISPLAY_PREFIX, UNRESOLVED, Kind, RevisionKind, Status
from pm.modules.risks_issues.models import risk_issue, risk_issue_revision
from pm.modules.risks_issues.schemas import (
    ResponsiblePerson,
    RevisionPage,
    RevisionView,
    RiskIssuePage,
    RiskIssueView,
    Withdrawal,
)
from pm.modules.tasks.schemas import UserRef
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

OLDEST_FIRST = (risk_issue_revision.c.occurred_at, risk_issue_revision.c.id)


def _last_withdrawal_reason() -> Any:
    """The reason of the newest `withdrawn` revision of the risk/issue of the outer row."""
    revision = risk_issue_revision
    return (
        select(revision.c.reason)
        .where(
            revision.c.risk_issue_id == risk_issue.c.id,
            revision.c.kind == RevisionKind.WITHDRAWN.value,
        )
        .order_by(revision.c.occurred_at.desc(), revision.c.id.desc())
        .limit(1)
        .scalar_subquery()
    )


def risk_issue_statement(*, with_reason: bool = False) -> Select[tuple[object, ...]]:
    """Every risk/issue column with the names of the people it names. The caller limits the
    project and the withdrawn state. `with_reason`: also the last withdrawal reason, for the
    administrator list only. Every other read gets a null reason, so the row shape stays the
    same."""
    responsible = user.alias("responsible")
    creator = user.alias("creator")
    withdrawer = user.alias("withdrawer")
    reason = _last_withdrawal_reason() if with_reason else null()
    return (
        select(
            risk_issue,
            responsible.c.name.label("responsible_name"),
            responsible.c.suspended.label("responsible_suspended"),
            creator.c.name.label("creator_name"),
            withdrawer.c.name.label("withdrawer_name"),
            reason.label("withdrawal_reason"),
        )
        .join(creator, creator.c.id == risk_issue.c.created_by)
        .outerjoin(responsible, responsible.c.id == risk_issue.c.responsible_person_id)
        .outerjoin(withdrawer, withdrawer.c.id == risk_issue.c.withdrawn_by)
    )


def person(user_id: uuid.UUID | None, name: str | None, suspended: bool | None) -> Any:
    """DEC-10: a suspended responsible person stays stored and reads as not active."""
    if user_id is None:
        return None
    return ResponsiblePerson(id=user_id, name=name or "", active=not suspended)


def view_from_row(row: Any) -> RiskIssueView:
    """The risk/issue as its reader sees it. The callers give a withdrawn row to administrators
    only, so `withdrawal` is set only for them (AC-20)."""
    withdrawal = None
    if row.withdrawn:
        withdrawal = Withdrawal(
            withdrawn_at=row.withdrawn_at,
            withdrawn_by=UserRef(id=row.withdrawn_by, name=row.withdrawer_name),
            reason=row.withdrawal_reason,
        )
    return RiskIssueView(
        id=row.id,
        project_id=row.project_id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        kind=Kind(row.kind),
        title=row.title,
        description=row.description,
        status=Status(row.status),
        responsible_person=person(
            row.responsible_person_id, row.responsible_name, row.responsible_suspended
        ),
        action_notes=row.action_notes,
        edited_at=row.edited_at,
        created_at=row.created_at,
        created_by=UserRef(id=row.created_by, name=row.creator_name),
        updated_at=row.updated_at,
        revision=row.revision,
        withdrawn=row.withdrawn,
        withdrawal=withdrawal,
    )


async def views_with_values(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID, rows: list[Any]
) -> list[RiskIssueView]:
    """Packet 168 (spec 147 section f, AT-76, Decision 17 A): the views of risks/issues of one
    project with their readable custom values, from one definition query (`readable_fields()`)."""
    if not rows:
        return []
    fields = await readable_fields(connection, actor, RecordType.RISK_ISSUE, project_id)
    found = await record_field_values(connection, actor, fields, [r.custom_values for r in rows])
    return [
        view_from_row(row).model_copy(update={"custom_values": values})
        for row, values in zip(rows, found, strict=True)
    ]


async def readable_project(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> ProjectRecord:
    """404 unless the actor can read the project now (AC-02, AC-04)."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return ProjectRecord.from_row(row)


async def read_risk_issue(
    connection: AsyncConnection, actor: Actor, risk_issue_id: uuid.UUID
) -> RiskIssueView:
    """One risk/issue of a project that the actor can read now. 404 for a missing one and for a
    withdrawn one when the actor is not an administrator (AC-20)."""
    readable = visible_projects(actor).with_only_columns(project.c.id).scalar_subquery()
    statement = risk_issue_statement().where(
        risk_issue.c.id == risk_issue_id, risk_issue.c.project_id.in_(readable)
    )
    if not actor.is_administrator:
        statement = statement.where(risk_issue.c.withdrawn.is_(False))
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    (view,) = await views_with_values(connection, actor, row.project_id, [row])
    return view


async def get_risk_issue(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID
) -> RiskIssueView:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        return await read_risk_issue(connection, actor, risk_issue_id)


async def risk_issue_project(
    connection: AsyncConnection, actor: Actor, risk_issue_id: uuid.UUID
) -> ProjectRecord:
    """The readable project of a risk/issue that the actor can see. 404 otherwise (AC-20)."""
    statement = select(risk_issue.c.project_id, risk_issue.c.withdrawn).where(
        risk_issue.c.id == risk_issue_id
    )
    found = (await connection.execute(statement)).one_or_none()
    if found is None or (found.withdrawn and not actor.is_administrator):
        raise NotFoundError()
    return await readable_project(connection, actor, found.project_id)


def cursor_context(
    project_id: uuid.UUID, kind: Kind | None, statuses: list[Status], include_withdrawn: bool
) -> str:
    """A cursor is valid only for the same project, filters and administrator scope."""
    scope = "all" if include_withdrawn else "published"
    kinds = kind.value if kind is not None else "any"
    return f"risks-issues:{project_id}:{kinds}:{','.join(s.value for s in statuses)}:{scope}"


def _listed(
    project_id: uuid.UUID, kind: Kind | None, statuses: list[Status], include_withdrawn: bool
) -> ColumnElement[bool]:
    condition = (risk_issue.c.project_id == project_id) & risk_issue.c.status.in_(
        [status.value for status in statuses]
    )
    if kind is not None:
        condition = condition & (risk_issue.c.kind == kind.value)
    if not include_withdrawn:
        condition = condition & risk_issue.c.withdrawn.is_(False)
    return condition


async def _after(
    connection: AsyncConnection, project_id: uuid.UUID, context: str, cursor: str
) -> int:
    """The display number of the cursor row, a risk/issue of this project. 400 otherwise. The
    context binds the filters. The row itself can leave the filtered set between two pages, for
    example when it is closed or withdrawn. The display number is unique, so the next page still
    starts after it, with no gap and no repeat (as `_update_anchor()` of packet 155)."""
    (key,) = key_parts(decode_cursor(cursor, context), 1)
    number = bigint_key(key, minimum=1)
    statement = select(risk_issue.c.id).where(
        risk_issue.c.project_id == project_id, risk_issue.c.display_number == number
    )
    if (await connection.execute(statement)).one_or_none() is None:
        raise InvalidCursorError()
    return number


async def risk_issue_page(
    engine: AsyncEngine,
    actor: Actor,
    project_id: uuid.UUID,
    page: tuple[int, str | None],
    filters: tuple[Kind | None, list[Status], bool],
) -> RiskIssuePage:
    """DEC-10, the 02 register: the unresolved risks/issues by default, newest display number
    first. `filters` are the kind, the statuses and `include_withdrawn`. Without statuses, the
    ordinary register lists the unresolved ones, and the administrator list lists every status.
    A withdrawn risk/issue is left out of the items and the total (PUB-01). `include_withdrawn`
    is for administrators only, others get 403 (AC-20). One snapshot (packet 039)."""
    limit, cursor = page
    kind, statuses, include_withdrawn = filters
    default = list(Status) if include_withdrawn else list(UNRESOLVED)
    statuses = sorted(set(statuses or default))
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record = await readable_project(connection, actor, project_id)
        if include_withdrawn and not authorize(actor, Action.RISK_ISSUE_REVISIONS_READ, record):
            raise ForbiddenError()
        context = cursor_context(project_id, kind, statuses, include_withdrawn)
        listed = _listed(project_id, kind, statuses, include_withdrawn)
        rows_statement = risk_issue_statement(with_reason=include_withdrawn).where(listed)
        if cursor is not None:
            after = await _after(connection, project_id, context, cursor)
            rows_statement = rows_statement.where(risk_issue.c.display_number < after)
        ordered = rows_statement.order_by(risk_issue.c.display_number.desc()).limit(limit + 1)
        rows = list((await connection.execute(ordered)).all())
        total = int(await connection.scalar(select(func.count()).where(listed)) or 0)
        shown = rows[:limit]
        items = await views_with_values(connection, actor, project_id, shown)
    next_cursor = None
    if len(rows) > limit:
        next_cursor = encode_cursor(context, [shown[-1].display_number])
    return RiskIssuePage(items=items, total=total, next_cursor=next_cursor)


def revision_context(risk_issue_id: uuid.UUID) -> str:
    """The cursor context of the revisions of one risk/issue."""
    return f"risk-issue-revisions:{risk_issue_id}"


def _revision_view(row: Any) -> RevisionView:
    return RevisionView(
        id=row.id,
        kind=RevisionKind(row.kind),
        title=row.title,
        description=row.description,
        action_notes=row.action_notes,
        reason=row.reason,
        actor=UserRef(id=row.actor_id, name=row.actor_name),
        occurred_at=row.occurred_at,
    )


async def _revision_anchor(
    connection: AsyncConnection, risk_issue_id: uuid.UUID, cursor: str
) -> tuple[Any, Any]:
    (key,) = key_parts(decode_cursor(cursor, revision_context(risk_issue_id)), 1)
    statement = select(*OLDEST_FIRST).where(
        risk_issue_revision.c.risk_issue_id == risk_issue_id,
        risk_issue_revision.c.id == uuid_key(key),
    )
    anchor = (await connection.execute(statement)).one_or_none()
    if anchor is None:
        raise InvalidCursorError()
    return anchor.occurred_at, anchor.id


async def revision_page(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, limit: int, cursor: str | None
) -> RevisionPage:
    """AC-20, PUB-01: administrators read every revision with its text, reason, actor and time,
    oldest first. Another reader of the project gets 403. One snapshot (packet 039)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        record = await risk_issue_project(connection, actor, risk_issue_id)
        if not authorize(actor, Action.RISK_ISSUE_REVISIONS_READ, record):
            raise ForbiddenError()
        revision = risk_issue_revision
        mine = revision.c.risk_issue_id == risk_issue_id
        statement = (
            select(revision, user.c.name.label("actor_name"))
            .join(user, user.c.id == revision.c.actor_id)
            .where(mine)
        )
        if cursor is not None:
            after = await _revision_anchor(connection, risk_issue_id, cursor)
            statement = statement.where(tuple_(*OLDEST_FIRST) > tuple_(*after))
        ordered = statement.order_by(*OLDEST_FIRST).limit(limit + 1)
        rows = list((await connection.execute(ordered)).all())
        total = int(await connection.scalar(select(func.count()).where(mine)) or 0)
    shown = rows[:limit]
    context = revision_context(risk_issue_id)
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    return RevisionPage(
        items=[_revision_view(row) for row in shown], total=total, next_cursor=next_cursor
    )
