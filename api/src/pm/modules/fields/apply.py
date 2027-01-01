"""The CF-10 job body: the claim, the fencing check and `apply_field_change` (packet 110, spec 065
section g, steps 3 to 10).

- The claim is one short transaction. It raises `runs` and stores the execution number of the job
  in `job_attempt`. No row: the execution stops at once.
- The change itself is one transaction through `run_protected_write()` with the job timeouts.
  The locks follow DEC-29.4 and ARCHITECTURE.md 4.5: `disclosure_revision`, the project of a
  project field, the definition row FOR UPDATE, the `field_change` row FOR UPDATE (the fencing
  check), then the affected task rows in ID order.
- C (CF-10, CF-07, AC-23 rule 6, AC-28, LIF-03): the authority of the requesting actor and the
  project state are checked again inside that transaction. A denial rolls it back. A second short
  transaction marks the row `failed`, with the same fence, so a stale execution cannot mark it.
- C (CF-10, CF-12): one transaction changes the definition and every affected value. Each changed
  task gets one `task.custom_values_changed` entry, one `detail_revision` and one
  `change_revision` step. A reader sees all old values or all new values.
- Decision 14 A (DEC-52.14): one `field.values_changed` outbox row for the whole job.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from sqlalchemy import Text, bindparam, case, cast, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID, distinct_on
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.live.outbox import OutboxEvents, field_values_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import record_owner_activities, record_task_activities
from pm.modules.fields import enums
from pm.modules.fields.enums import (
    CHANGE_RUNS_MAX,
    ChangeError,
    ChangeKind,
    ChangeState,
    FieldState,
    FieldType,
    RecordType,
    Tier,
)
from pm.modules.fields.models import field_change, field_definition
from pm.modules.fields.record_apply import (
    adapter_of,
    lock_records,
    record_events,
    update_records,
)
from pm.modules.fields.record_values import RecordAdapter
from pm.modules.tasks.models import task
from pm.policy.actions import Action, FieldRecord, authorize
from pm.policy.errors import NotFoundError
from pm.policy.write import LockMode, Timeouts, WriteAuthority, run_protected_write

# Spec 065 section g, step 4: the job timeouts, set before the first lock.
JOB_TIMEOUTS = Timeouts(lock="2s", statement="120s", idle="5s")


@dataclass(frozen=True)
class Execution:
    """One execution of one Procrastinate job. `run` is `attempts + 1` (spec 065 section g)."""

    change_id: uuid.UUID
    job_id: int
    run: int


class Outcome(StrEnum):
    STOPPED = "stopped"  # the claim found no row: another execution or the budget owns it
    DONE = "done"
    FENCED = "fenced"  # the fencing check failed: nothing was written
    FAILED = "failed"  # denied or not applicable: the row is `failed`


class _Fenced(Exception):
    """The execution does not own the row any more."""


class _Refused(Exception):
    def __init__(self, error: ChangeError) -> None:
        super().__init__(error.value)
        self.error = error


def _owned(execution: Execution, state: ChangeState) -> Any:
    return (
        (field_change.c.id == execution.change_id)
        & (field_change.c.procrastinate_job_id == execution.job_id)
        & (field_change.c.job_attempt == execution.run)
        & (field_change.c.state == state.value)
    )


async def claim(engine: AsyncEngine, execution: Execution) -> bool:
    """Step 3: the claim with job-ID fencing. True when this execution owns the row now."""
    statement = (
        field_change.update()
        .where(
            field_change.c.id == execution.change_id,
            field_change.c.procrastinate_job_id == execution.job_id,
            field_change.c.job_attempt < execution.run,
            field_change.c.runs < CHANGE_RUNS_MAX,
            field_change.c.state.in_([ChangeState.DISPATCHED.value, ChangeState.RUNNING.value]),
        )
        .values(
            state=ChangeState.RUNNING.value,
            runs=field_change.c.runs + 1,
            job_attempt=execution.run,
        )
        .returning(field_change.c.id)
    )
    async with engine.begin() as connection:
        return (await connection.execute(statement)).first() is not None


async def mark_failed(engine: AsyncEngine, execution: Execution, error: ChangeError) -> bool:
    """Step 5: the second short transaction, with the fence of step 6."""
    statement = (
        field_change.update()
        .where(_owned(execution, ChangeState.RUNNING))
        .values(state=ChangeState.FAILED.value, error=error.value, finished_at=func.now())
        .returning(field_change.c.id)
    )
    async with engine.begin() as connection:
        return (await connection.execute(statement)).first() is not None


async def run_execution(engine: AsyncEngine, execution: Execution) -> Outcome:
    """Claim, then apply. A database error other than a refusal reaches the caller, so
    Procrastinate retries the job within its budget."""
    if not await claim(engine, execution):
        return Outcome.STOPPED
    try:
        await apply_field_change(engine, execution)
    except _Fenced:
        return Outcome.FENCED
    except _Refused as refused:
        await mark_failed(engine, execution, refused.error)
        return Outcome.FAILED
    except NotFoundError:  # the actor is disabled, or cannot see the project any more
        await mark_failed(engine, execution, ChangeError.DENIED)
        return Outcome.FAILED
    return Outcome.DONE


async def _request(engine: AsyncEngine, change_id: uuid.UUID) -> tuple[Any, Any]:
    """The change row and its definition, read without a lock to find the actor and the
    project. The transaction locks and reads them again."""
    async with engine.connect() as connection:
        change = (
            await connection.execute(select(field_change).where(field_change.c.id == change_id))
        ).one()
        definition = (
            await connection.execute(
                select(field_definition).where(field_definition.c.id == change.field_id)
            )
        ).one()
    return change, definition


async def apply_field_change(engine: AsyncEngine, execution: Execution) -> None:
    """Steps 4 to 10 in one transaction."""
    change, seen = await _request(engine, execution.change_id)
    projects = {} if seen.project_id is None else {seen.project_id: LockMode.SHARE}

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> None:
        definition = await _lock_definition(connection, change.field_id)
        record = FieldRecord(
            authority.projects.get(definition.project_id),
            definition.state == FieldState.RETIRED.value,
        )
        if definition.project_id != seen.project_id:
            raise _Refused(ChangeError.NOT_APPLICABLE)
        if not authorize(authority.actor, Action.FIELD_MANAGE, record):
            raise _Refused(ChangeError.DENIED)
        await _fence(connection, execution)
        plan = change_plan(change.kind, change.request, definition)
        if plan is None:
            raise _Refused(ChangeError.NOT_APPLICABLE)
        adapter = adapter_of(definition)
        if adapter is None:
            changed = await _apply_values(connection, definition, plan, change.actor_id)
        else:  # packet 168: a project or risk/issue field
            changed = await _apply_record_values(connection, adapter, definition, plan, change)
        await _change_definition(connection, definition, plan, change.actor_id)
        await connection.execute(
            field_change.update()
            .where(field_change.c.id == execution.change_id)
            .values(state=ChangeState.DONE.value, finished_at=func.now(), error=None)
        )
        _events(authority.events, adapter, definition.key, changed)

    await run_protected_write(engine, change.actor_id, projects, work, timeouts=JOB_TIMEOUTS)


def _events(
    events: OutboxEvents, adapter: RecordAdapter | None, key: str, changed: list[Any]
) -> None:
    """Decision 14 A (DEC-52.14): one `field.values_changed` row for a task field. Packet 168: one
    `project.changed` row for each affected project of a project or risk/issue field."""
    if adapter is None:
        field_values_changed(events, changed)
    else:
        record_events(events, adapter, key, changed)


async def _lock_definition(connection: AsyncConnection, field_id: uuid.UUID) -> Any:
    statement = select(field_definition).where(field_definition.c.id == field_id).with_for_update()
    return (await connection.execute(statement)).one()


async def _fence(connection: AsyncConnection, execution: Execution) -> None:
    """Step 6: the row still names this job and execution, and it is `running`."""
    statement = (
        select(field_change.c.id).where(field_change.c.id == execution.change_id).with_for_update()
    )
    if (await connection.execute(statement)).first() is None:
        raise _Fenced()
    owned = select(field_change.c.id).where(_owned(execution, ChangeState.RUNNING))
    if (await connection.execute(owned)).first() is None:
        raise _Fenced()


async def _apply_record_values(
    connection: AsyncConnection,
    adapter: RecordAdapter,
    definition: Any,
    plan: ChangePlan,
    change: Any,
) -> list[Any]:
    """Packet 168 (CF-10, CF-12): the values of a project or risk/issue field. One history entry
    for each changed record, as a value edit writes it."""
    holds = None if plan.holds is None else plan.holds(adapter.column)
    rows = await lock_records(connection, adapter, definition.key, holds)
    if not rows:
        return []
    after = [plan.mapping(row.value, row.value_text) for row in rows]
    await update_records(connection, adapter, definition.key, [row.id for row in rows], after)
    entries = []
    for row, mapped in zip(rows, after, strict=True):
        before = row.value_text if plan.mapping is _as_text else row.value
        risk_issue_id = None if adapter.record_type is RecordType.PROJECT else row.id
        entries.append((row.project_id, risk_issue_id, _item(definition, plan, before, mapped)))
    await record_owner_activities(connection, change.actor_id, adapter.action, entries)
    return rows


# ---- The plan of one change ----


Mapping = Callable[[Any, str | None], Any]


@dataclass(frozen=True)
class ChangePlan:
    """What the job changes: the new type and settings, the mapping of one stored value (None
    clears the key), the tasks to lock and the audit details."""

    type: FieldType
    settings: dict[str, Any]
    mapping: Mapping
    # The extra condition beyond `custom_values ? key` as a function of the `custom_values`
    # column (packet 168: tasks, projects and risks/issues), or None
    holds: Callable[[Any], Any] | None
    audit_action: str
    audit: dict[str, Any]


def _kept(value: Any, _text: str | None) -> Any:
    return value


def _as_text(_value: Any, value_text: str | None) -> Any:
    """Number to text: the exact numeric text that PostgreSQL stores, not a float."""
    return value_text


def _as_list(value: Any, _text: str | None) -> Any:
    return [value]


def change_plan(kind: str, request: dict[str, Any], definition: Any) -> ChangePlan | None:
    """The plan of a request against the locked definition. None: the definition no longer fits
    the request, so the change fails with `not_applicable`."""
    if kind == ChangeKind.CONVERT.value:
        return _convert_plan(request, definition)
    return _removal_plan(request, definition)


def _convert_plan(request: dict[str, Any], definition: Any) -> ChangePlan | None:
    source, target = FieldType(request["from_type"]), FieldType(request["to_type"])
    if definition.type != source.value:
        return None
    settings: dict[str, Any] = {}
    mapping: Mapping = _kept
    if source is FieldType.PERSON:
        if definition.settings.get("cardinality") != enums.Cardinality.SINGLE.value:
            return None
        settings = {**definition.settings, "cardinality": enums.Cardinality.MULTIPLE.value}
    elif source is FieldType.SINGLE_SELECT:
        settings = dict(definition.settings)
        mapping = _as_list
    elif source is FieldType.NUMBER:
        mapping = _as_text
    audit = {"from_type": source.value, "to_type": target.value}
    if source is FieldType.PERSON:
        audit["cardinality"] = enums.Cardinality.MULTIPLE.value
    return ChangePlan(target, settings, mapping, None, enums.CONVERTED_ACTION, audit)


def _removal_plan(request: dict[str, Any], definition: Any) -> ChangePlan | None:
    option_id, target = request["option_id"], request["target_option_id"]
    options = list(definition.settings.get("options", []))
    ids = [option["id"] for option in options]
    if definition.type not in {t.value for t in enums.SELECT_TYPES} or option_id not in ids:
        return None
    if target is not None and (target == option_id or target not in ids):
        return None
    kept = [option for option in options if option["id"] != option_id]
    settings = {"options": [{**option, "order": order} for order, option in enumerate(kept)]}
    key = definition.key
    if definition.type == FieldType.SINGLE_SELECT.value:

        def holds(column: Any) -> Any:
            return column[key].astext == option_id

        def single(value: Any, _text: str | None) -> Any:
            return target

        mapping: Mapping = single
    else:

        def holds(column: Any) -> Any:
            return column[key].has_key(option_id)

        def multiple(value: Any, _text: str | None) -> Any:
            mapped = [item for item in value if item != option_id]
            if target is not None and target not in mapped:
                mapped.append(target)
            return mapped or None  # an absent key is empty

        mapping = multiple
    audit = {"option_id": option_id, "target_option_id": target}
    return ChangePlan(
        FieldType(definition.type), settings, mapping, holds, enums.OPTION_REMOVED_ACTION, audit
    )


# ---- The values ----


async def _apply_values(
    connection: AsyncConnection, definition: Any, plan: ChangePlan, actor_id: uuid.UUID
) -> list[Any]:
    """Steps 7 to 9: lock the affected tasks in ID order, update the key with one UPDATE, raise
    the revisions, and write one activity entry for each changed task. Return the changed rows
    with their scope at the change."""
    key = definition.key
    condition = task.c.custom_values.has_key(key)
    if plan.holds is not None:
        condition = condition & plan.holds(task.c.custom_values)
    statement = (
        select(
            task.c.id,
            task.c.project_id,
            task.c.team_id,
            task.c.workflow_state,
            task.c.custom_values[key].label("value"),
            task.c.custom_values[key].astext.label("value_text"),
        )
        .where(condition)
        .order_by(task.c.id)
        .with_for_update(key_share=True)
    )
    rows = list(await connection.execute(statement))
    if not rows:
        return []
    after = [plan.mapping(row.value, row.value_text) for row in rows]
    await _update_values(connection, key, [row.id for row in rows], after)
    await _record(connection, definition, plan, actor_id, rows, after)
    return rows


async def _update_values(
    connection: AsyncConnection, key: str, ids: list[uuid.UUID], after: list[Any]
) -> None:
    """One UPDATE over `unnest()` of the IDs and the new values. A null value removes the key.
    The values travel as JSON text, so a SQL null stays apart from a JSON null."""
    encoded = [None if value is None else json.dumps(value) for value in after]
    values = select(
        func.unnest(bindparam("ids", ids, type_=ARRAY(UUID(as_uuid=True)))).label("id"),
        func.unnest(bindparam("values", encoded, type_=ARRAY(Text))).label("value"),
    ).subquery("mapped")
    path = literal([key], ARRAY(Text))
    new_values = case(
        (values.c.value.is_(None), task.c.custom_values.op("-")(literal(key, Text))),
        else_=func.jsonb_set(task.c.custom_values, path, cast(values.c.value, JSONB)),
    )
    statement = (
        task.update()
        .where(task.c.id == values.c.id)
        .values(
            custom_values=new_values,
            detail_revision=task.c.detail_revision + 1,
            change_revision=task.c.change_revision + 1,  # DEC-45.9
        )
    )
    await connection.execute(statement)


def _item(definition: Any, plan: ChangePlan, before: Any, after: Any) -> dict[str, Any]:
    """The activity item of one task, as a value edit writes it (packet 086). Long text records
    an edit without the old or new text (CF-12)."""
    item: dict[str, Any] = {"key": definition.key, "field_id": str(definition.id)}
    if plan.type is FieldType.LONG_TEXT:
        item["edited"] = True
    else:
        item.update(before=before, after=after)
    return item


async def _record(
    connection: AsyncConnection,
    definition: Any,
    plan: ChangePlan,
    actor_id: uuid.UUID,
    rows: list[Any],
    after: list[Any],
) -> None:
    scope = None if definition.tier == Tier.ORGANISATION.value else str(definition.project_id)
    entries = []
    for row, mapped in zip(rows, after, strict=True):
        before = row.value_text if plan.mapping is _as_text else row.value
        details = {"scope_project_id": scope, "changes": [_item(definition, plan, before, mapped)]}
        entries.append((row.id, row.project_id, details))
    await record_task_activities(
        connection, actor_id, ActivityAction.TASK_CUSTOM_VALUES_CHANGED, entries
    )


async def _change_definition(
    connection: AsyncConnection, definition: Any, plan: ChangePlan, actor_id: uuid.UUID
) -> None:
    """Step 9: the definition changes in the same transaction. CF-12: one administrator audit
    row, logged without labels (`log_details=False`)."""
    await connection.execute(
        field_definition.update()
        .where(field_definition.c.id == definition.id)
        .values(
            type=plan.type.value,
            settings=plan.settings,
            revision=field_definition.c.revision + 1,
            updated_at=func.now(),
            updated_by=actor_id,
        )
    )
    details = {
        "field_id": str(definition.id),
        "key": definition.key,
        "tier": definition.tier,
        "record_type": definition.record_type,
        "project_id": None if definition.project_id is None else str(definition.project_id),
        **plan.audit,
    }
    account = api_operator_account(actor_id)
    await write_audit(connection, plan.audit_action, account, None, details, log_details=False)


async def change_states(
    connection: AsyncConnection, field_ids: list[uuid.UUID]
) -> dict[uuid.UUID, Any]:
    """Packet 110: the latest change of each field, when it is active or failed."""
    if not field_ids:
        return {}
    latest = (
        select(field_change)
        .where(field_change.c.field_id.in_(field_ids))
        .ext(distinct_on(field_change.c.field_id))
        .order_by(
            field_change.c.field_id, field_change.c.created_at.desc(), field_change.c.id.desc()
        )
        .subquery()
    )
    statement = select(latest).where(latest.c.state != ChangeState.DONE.value)
    return {row.field_id: row for row in await connection.execute(statement)}


async def has_active_change(connection: AsyncConnection, field_id: uuid.UUID) -> bool:
    statement = select(field_change.c.id).where(
        field_change.c.field_id == field_id,
        field_change.c.state.in_([state.value for state in enums.ACTIVE_CHANGE_STATES]),
    )
    return (await connection.execute(statement)).first() is not None
