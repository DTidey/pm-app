"""Risk/issue writes (packet 159, spec 147 section b): create, managed edit and correction.

Every write runs in `run_protected_write()` (AC-28) in the DEC-29.4 lock order:
`disclosure_revision`, the fresh actor, the project row FOR SHARE, then the risk/issue row.

- Create and managed edit (AC-11, LIF-03 "Create or edit a risk/issue"): the shared mode, the Open
  and Closed states, not on an archived project. No disclosure bump: the AC-25 rule 20 list is
  complete. One history entry each.
- Correction (PUB-01, Decision 2): a change of the title, the description or the action notes,
  with a reason, in every state. AC-25 rule 20 lists it as a disclosure revision trigger, so it
  runs in the access-change mode with the DEC-62.15 timeouts and calls
  `bump_disclosure_revision()` with the project ID in the same transaction.

`withdrawal.py` holds the withdrawal and the restoration. Each change writes `project.changed`
with no text (AC-27 rule 6).
"""

from __future__ import annotations

import datetime
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.problems import RISK_ISSUE_WITHDRAWN, ConflictError
from pm.live.enums import Change
from pm.live.outbox import project_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_risk_issue_activity
from pm.modules.fields.record_values import (
    RISK_ISSUE_VALUES,
    changed_keys,
    plan_record_values,
    record_value_history,
)
from pm.modules.fields.task_values import (
    ValuePlan,
    lock_definitions,
    value_timeouts,
    values_expression,
)
from pm.modules.risks_issues.enums import AccessKind, RevisionKind
from pm.modules.risks_issues.models import risk_issue, risk_issue_revision
from pm.modules.risks_issues.reading import read_risk_issue
from pm.modules.risks_issues.schemas import RiskIssueCreate, RiskIssuePatch, RiskIssueView
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, InvalidReferenceError, NotFoundError
from pm.policy.selectors import responsible_candidates
from pm.policy.write import (
    LockMode,
    Timeouts,
    WriteAuthority,
    bump_disclosure_revision,
    lock_projects,
    run_protected_write,
)

# DEC-62.15 (C): every access-change write sets these. A holder statement past 10 seconds fails
# its write. A write behind a long shared holder gets 503 after 4 lock timeouts and fails safe.
ACCESS_TIMEOUTS = Timeouts(lock="2s", statement="10s")


async def clock(connection: AsyncConnection) -> datetime.datetime:
    """One reading of the server clock for the whole change, after the locks."""
    at: datetime.datetime = await connection.scalar(select(func.clock_timestamp()))
    return at


@dataclass(frozen=True)
class Revision:
    """PUB-01: one append-only revision: the text after the event, the reason, actor and time."""

    kind: RevisionKind
    row: Any  # the text columns after the event
    actor_id: uuid.UUID
    reason: str | None = None


async def append_revision(
    connection: AsyncConnection,
    risk_issue_id: uuid.UUID,
    revision: Revision,
    at: datetime.datetime,
) -> None:
    await connection.execute(
        risk_issue_revision.insert().values(
            id=uuid.uuid7(),
            risk_issue_id=risk_issue_id,
            kind=revision.kind.value,
            title=revision.row["title"],
            description=revision.row["description"],
            action_notes=revision.row["action_notes"],
            reason=revision.reason,
            actor_id=revision.actor_id,
            occurred_at=at,
        )
    )


async def history(
    connection: AsyncConnection,
    authority: WriteAuthority,
    row: Any,
    action: ActivityAction,
    details: dict[str, Any],
) -> None:
    """One risk/issue history entry (CF-12). `row` names the risk/issue and its project."""
    await record_risk_issue_activity(
        connection,
        actor_id=authority.actor.user_id,
        action=action,
        risk_issue_id=row.id,
        project_id=row.project_id,
        details=details,
    )


async def _check_responsible(
    connection: AsyncConnection, project_id: uuid.UUID, user_id: uuid.UUID | None
) -> None:
    """DEC-10 (C): a selected responsible person is active and can view the project. 422
    `invalid_reference` otherwise, the same body for a missing user (packet 012)."""
    if user_id is None:
        return
    statement = responsible_candidates(project_id).where(user.c.id == user_id)
    if (await connection.execute(statement)).one_or_none() is None:
        raise InvalidReferenceError()


def _stored(value: Any) -> Any:
    """The column value of a body value: the text of a kind or a status."""
    return value.value if isinstance(value, StrEnum) else value


def _id(value: uuid.UUID | None) -> str | None:
    return str(value) if value is not None else None


async def create_risk_issue(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, body: RiskIssueCreate
) -> RiskIssueView:
    """AC-11: the owner with the Contributor role or an administrator. LIF-03: Open and Closed,
    not on an archived project (403). 404 for a project that the actor cannot read (AC-02).
    The display number comes from `risk_issue_display_number_seq` (AT-98)."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> RiskIssueView:
        fresh = authority.actor
        if not authorize(fresh, Action.RISK_ISSUE_WRITE, authority.projects[project_id]):
            raise ForbiddenError()
        await _check_responsible(connection, project_id, body.responsible_person_id)
        requested = body.custom_values or {}
        definitions = await lock_definitions(connection, list(requested))
        plan = await plan_record_values(
            connection, RISK_ISSUE_VALUES, project_id, definitions, requested, {}
        )
        at = await clock(connection)
        values = {
            "id": uuid.uuid7(),
            "project_id": project_id,
            "kind": body.kind.value,
            "title": body.title,
            "description": body.description,
            "status": body.status.value,
            "responsible_person_id": body.responsible_person_id,
            "action_notes": body.action_notes,
            "custom_values": plan.set,
        }
        stamps = {"created_at": at, "updated_at": at}
        people = {"created_by": fresh.user_id, "updated_by": fresh.user_id}
        await connection.execute(risk_issue.insert().values(**values, **stamps, **people))
        statement = select(risk_issue).where(risk_issue.c.id == values["id"])
        created = (await connection.execute(statement)).one()
        revision = Revision(RevisionKind.CREATED, created._mapping, fresh.user_id)
        await append_revision(connection, created.id, revision, at)
        details = {
            "kind": created.kind,
            "status": created.status,
            "responsible_person_id": _id(created.responsible_person_id),
        }
        await history(connection, authority, created, ActivityAction.RISK_ISSUE_CREATED, details)
        record = (project_id, created.id)
        await record_value_history(connection, fresh.user_id, RISK_ISSUE_VALUES, record, plan)
        project_changed(authority.events, project_id, Change.RISKS_ISSUES, [])
        return await read_risk_issue(connection, fresh, created.id)

    locks = {project_id: LockMode.SHARE}
    timeouts = value_timeouts(body.custom_values)  # packet 168: a value write waits 2 s a lock
    return await run_protected_write(engine, actor.user_id, locks, work, timeouts=timeouts)


async def locked_risk_issue(
    connection: AsyncConnection, actor: Actor, risk_issue_id: uuid.UUID
) -> tuple[Any, ProjectRecord]:
    """The project FOR SHARE, then the risk/issue row FOR UPDATE (DEC-29.4). 404 for a missing
    risk/issue, one of a project that the actor cannot read, and a withdrawn one when the actor is
    not an administrator (AC-20). The project link never changes (P, ARCHITECTURE.md 5.1), so the
    first unlocked read names the project lock."""
    named = select(risk_issue.c.project_id).where(risk_issue.c.id == risk_issue_id)
    project_id = await connection.scalar(named)
    if project_id is None:
        raise NotFoundError()
    locked = await lock_projects(connection, actor, {project_id: LockMode.SHARE})
    statement = select(risk_issue).where(risk_issue.c.id == risk_issue_id).with_for_update()
    row = (await connection.execute(statement)).one()
    if row.withdrawn and not actor.is_administrator:
        raise NotFoundError()
    return row, locked[project_id]


async def checked_risk_issue(
    connection: AsyncConnection,
    actor: Actor,
    risk_issue_id: uuid.UUID,
    action: Action,
    expected: int,
) -> Any:
    """The locked row after the checks of every `If-Match` write, in this order: 404, 403 for the
    action, 409 `risk_issue_withdrawn`, 409 `revision_conflict` with the current record."""
    row, record = await locked_risk_issue(connection, actor, risk_issue_id)
    if not authorize(actor, action, record):
        raise ForbiddenError()
    if row.withdrawn:
        raise ConflictError(RISK_ISSUE_WITHDRAWN)
    if row.revision != expected:
        raise RevisionConflictError(await read_risk_issue(connection, actor, risk_issue_id))
    return row


async def update_row(
    connection: AsyncConnection,
    authority: WriteAuthority,
    row: Any,
    values: dict[str, Any],
    stamped: tuple[str, ...] = (),
) -> datetime.datetime:
    """Change the row and raise its revision. `stamped`: the time columns of the change. They get
    the time of the change. Return that time."""
    at = await clock(connection)
    statement = risk_issue.update().where(risk_issue.c.id == row.id)
    await connection.execute(
        statement.values(
            **values,
            **dict.fromkeys(stamped, at),
            revision=risk_issue.c.revision + 1,
            updated_at=at,
            updated_by=authority.actor.user_id,
        )
    )
    return at


def _managed_details(row: Any, changed: dict[str, Any]) -> dict[str, Any]:
    """The names and the old and new values of a managed edit: kinds, statuses and user IDs."""
    details: dict[str, Any] = {"fields": list(changed)}
    for name, new in changed.items():
        old = row._mapping[name]
        if name == "responsible_person_id":
            old, new = _id(old), _id(new)
        details[f"from_{name}"], details[f"to_{name}"] = old, new
    return details


async def _value_definitions(
    connection: AsyncConnection, actor: Actor, risk_issue_id: uuid.UUID, keys: list[str]
) -> dict[str, Any]:
    """Packet 168 (DEC-29.4, spec 065 section f): the project FOR SHARE, then the definitions of
    the named keys FOR SHARE, before the risk/issue row. The same order as the CF-10 job, which
    locks the definition before the records. `checked_risk_issue()` then locks the row."""
    if not keys:
        return {}
    named = select(risk_issue.c.project_id).where(risk_issue.c.id == risk_issue_id)
    project_id = await connection.scalar(named)
    if project_id is None:
        raise NotFoundError()
    await lock_projects(connection, actor, {project_id: LockMode.SHARE})
    return await lock_definitions(connection, keys)


async def _write_values(
    connection: AsyncConnection, authority: WriteAuthority, row: Any, plan: ValuePlan
) -> None:
    """Packet 168 (CF-12): the history entry of each changed value."""
    record = (row.project_id, row.id)
    await record_value_history(connection, authority.actor.user_id, RISK_ISSUE_VALUES, record, plan)


async def _managed_edit(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, expected: int, body: RiskIssuePatch
) -> RiskIssueView:
    """AC-11 (Decision 2): the kind, the status, the responsible person or (packet 168) custom
    values, without a reason. LIF-03: not on an archived project (403). The same values: the
    current record, and nothing changes. A risk/issue is never a card: no task and no task count
    changes (DEC-10, AT-12). Packet 168: the managed edit is the next ordinary edit of CF-05."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> RiskIssueView:
        fresh = authority.actor
        action = Action.RISK_ISSUE_WRITE
        requested = body.custom_values or {}
        # The definitions are locked before the row, so before the authority check. The CF-10 job
        # locks the definition, then the rows. Locking the row first would reverse that order and
        # allow a deadlock. The lock is FOR SHARE and reveals nothing: every answer comes later.
        definitions = await _value_definitions(connection, fresh, risk_issue_id, list(requested))
        row = await checked_risk_issue(connection, fresh, risk_issue_id, action, expected)
        wanted = {name: _stored(getattr(body, name)) for name in body.managed_fields}
        changed = {name: value for name, value in wanted.items() if value != row._mapping[name]}
        if "responsible_person_id" in changed:
            await _check_responsible(connection, row.project_id, changed["responsible_person_id"])
        plan = await plan_record_values(
            connection, RISK_ISSUE_VALUES, row.project_id, definitions, requested, row.custom_values
        )
        values = dict(changed)
        if plan.changes:
            values["custom_values"] = values_expression(plan, risk_issue.c.custom_values)
        if values:
            await update_row(connection, authority, row, values)
        if changed:
            details = _managed_details(row, changed)
            await history(connection, authority, row, ActivityAction.RISK_ISSUE_EDITED, details)
        if values:
            await _write_values(connection, authority, row, plan)
            # Packet 168: a change of values alone names their keys, so the hub skips a Portfolio
            # viewer for "Contributors only" fields alone (AC-27 rule 9).
            keys = [] if changed else changed_keys(plan)
            project_changed(authority.events, row.project_id, Change.RISKS_ISSUES, keys)
        return await read_risk_issue(connection, fresh, risk_issue_id)

    timeouts = value_timeouts(body.custom_values)  # packet 168: a value write waits 2 s a lock
    return await run_protected_write(engine, actor.user_id, {}, work, timeouts=timeouts)


async def access_write[T](
    engine: AsyncEngine,
    actor: Actor,
    work: Callable[[AsyncConnection, WriteAuthority], Awaitable[T]],
) -> T:
    """The access-change mode: `disclosure_revision` FOR UPDATE first (AC-25 rule 20)."""
    return await run_protected_write(
        engine, actor.user_id, {}, work, access_change=True, timeouts=ACCESS_TIMEOUTS
    )


async def bump(
    connection: AsyncConnection, authority: WriteAuthority, row: Any, kind: AccessKind
) -> None:
    """AC-25 rule 20: the disclosure revision with the project ID, in the same transaction."""
    change = {"kind": kind.value, "project_id": row.project_id}
    await bump_disclosure_revision(connection, authority.events, change)


async def _correction(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, expected: int, body: RiskIssuePatch
) -> RiskIssueView:
    """PUB-01 (Decision 2): the owner or an administrator corrects the text with a reason, in every
    project state. It sets `edited_at`, appends a `corrected` revision with the new text and the
    reason, and writes a history entry with the field names. The same text: the current record,
    and nothing changes."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> RiskIssueView:
        fresh = authority.actor
        action = Action.RISK_ISSUE_CORRECT
        row = await checked_risk_issue(connection, fresh, risk_issue_id, action, expected)
        wanted = {name: getattr(body, name) for name in body.text_fields}
        changed = {name: value for name, value in wanted.items() if value != row._mapping[name]}
        if changed:
            at = await update_row(connection, authority, row, changed, ("edited_at",))
            text = {**row._mapping, **changed}
            revision = Revision(RevisionKind.CORRECTED, text, fresh.user_id, body.reason)
            await append_revision(connection, row.id, revision, at)
            details = {"fields": list(changed)}
            await history(connection, authority, row, ActivityAction.RISK_ISSUE_CORRECTED, details)
            await bump(connection, authority, row, AccessKind.CORRECTED)
            project_changed(authority.events, row.project_id, Change.RISKS_ISSUES, [])
        return await read_risk_issue(connection, fresh, risk_issue_id)

    return await access_write(engine, actor, work)


async def edit_risk_issue(
    engine: AsyncEngine, actor: Actor, risk_issue_id: uuid.UUID, expected: int, body: RiskIssuePatch
) -> RiskIssueView:
    """`PATCH` with `If-Match`. The route refused a body with both kinds of field."""
    if body.text_fields:
        return await _correction(engine, actor, risk_issue_id, expected, body)
    return await _managed_edit(engine, actor, risk_issue_id, expected, body)
