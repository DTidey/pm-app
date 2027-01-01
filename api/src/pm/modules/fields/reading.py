"""Read field definitions (packet 084, spec 065 section f).

- C (AC-23 rule 9, AC-24 rules 4 and 6, AC-25 rule 4): Contributors and administrators read the
  task field definitions. A Portfolio viewer never receives one: its list is empty.
- Packet 163 (spec 147 section f): also the definitions on projects and risks/issues. A Portfolio
  viewer reads their active organisation fields that are not "Contributors only" (AC-23 rule 9).
  No project custom field definition (AC-24 rule 4, DEC-62.17).
- C (AC-24 rule 6, AT-72): a project that the actor cannot read gets the answer of a missing
  record, for its definitions and for each of its fields. A known and an unknown ID get one answer.
- P (01 section 6.2): retired definitions only for the defining authority (`state=retired`).

Every read runs in `actor_snapshot()` (packet 039).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import FIELD_NOT_PROMOTABLE, ConflictError
from pm.modules.fields.apply import change_states
from pm.modules.fields.enums import (
    ORGANISATION_FIELDS_MAX,
    ChangeError,
    ChangeKind,
    ChangeState,
    FieldState,
    RecordType,
    Tier,
)
from pm.modules.fields.models import field_definition
from pm.modules.fields.schemas import FieldChangeView, FieldList, FieldView, PromotionPreview
from pm.modules.projects.models import project
from pm.policy.actions import Action, FieldRecord, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

ORDER = (field_definition.c.display_order, field_definition.c.id)
PROMOTION_STATEMENT = (
    "The label, the help text and the options of this field become visible across the"
    " organisation. Stored values stay on their records and keep the visibility of the record."
)


def view_from_row(row: Any) -> FieldView:
    return FieldView(
        id=row.id,
        key=row.key,
        tier=Tier(row.tier),
        record_type=RecordType(row.record_type),
        project_id=row.project_id,
        label=row.label,
        help_text=row.help_text,
        type=row.type,
        settings=row.settings,
        display_order=row.display_order,
        state=FieldState(row.state),
        revision=row.revision,
        required_on_create=row.required_on_create,
        show_on_cards=row.show_on_cards,
        contributors_only=row.contributors_only,
        show_in_summary=row.show_in_summary,
    )


async def with_changes(connection: AsyncConnection, items: list[FieldView]) -> list[FieldView]:
    """Packet 110 (spec 065 sections f and j): each field with its active or failed CF-10
    change, so the screens show "Applying the change", "Waiting for the worker" or the failure."""
    found = await change_states(connection, [item.id for item in items])
    return [
        item
        if item.id not in found
        else item.model_copy(update={"change": _change_view(found[item.id])})
        for item in items
    ]


def _change_view(row: Any) -> FieldChangeView:
    return FieldChangeView(
        id=row.id,
        kind=ChangeKind(row.kind),
        state=ChangeState(row.state),
        error=None if row.error is None else ChangeError(row.error),
    )


def in_set(tier: Tier, record_type: RecordType, project_id: uuid.UUID | None) -> Any:
    """The definitions of one tier, record type and project (the display order set)."""
    return (
        (field_definition.c.tier == tier.value)
        & (field_definition.c.record_type == record_type.value)
        & field_definition.c.project_id.is_not_distinct_from(project_id)
    )


def in_limit_set(tier: Tier, record_type: RecordType, project_id: uuid.UUID | None) -> Any:
    """The CF-11 limit set. Organisation fields: one set for each record type. Packet 163
    (DEC-62.9): the project custom fields of one project on tasks and risks/issues together."""
    if tier is Tier.PROJECT:
        return (field_definition.c.tier == tier.value) & (
            field_definition.c.project_id == project_id
        )
    return in_set(tier, record_type, project_id)


async def visible_project(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> tuple[ProjectRecord, list[str]]:
    """The project and its card field keys, or 404 when the actor cannot read it (AC-24 rule 6)."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return ProjectRecord.from_row(row), list(row.card_field_keys)


def record_of(row: Any, project_record: ProjectRecord | None) -> FieldRecord:
    """The policy record of a definition row with its visible project, or None."""
    return FieldRecord(
        project_record,
        row.state == FieldState.RETIRED.value,
        RecordType(row.record_type),
        row.contributors_only,
    )


async def field_record(
    connection: AsyncConnection, actor: Actor, row: Any
) -> tuple[FieldRecord, list[str]]:
    """The policy record of a definition row. 404 when its project is not visible."""
    if row.project_id is None:
        return record_of(row, None), []
    found, card_keys = await visible_project(connection, actor, row.project_id)
    return record_of(row, found), card_keys


async def readable_row(connection: AsyncConnection, actor: Actor, field_id: uuid.UUID) -> Any:
    """The definition row, or 404 when it is missing or the actor cannot read it (AT-72). Packet
    163: every record type. AT-77: a hidden "Contributors only" field reads as an unknown one."""
    statement = select(field_definition).where(field_definition.c.id == field_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    record, _ = await field_record(connection, actor, row)
    if not authorize(actor, Action.FIELD_READ, record):
        raise NotFoundError()
    return row


def _rows(state: FieldState, where: Any) -> Select[tuple[object, ...]]:
    return select(field_definition).where(where, field_definition.c.state == state.value)


async def _readable(
    connection: AsyncConnection,
    actor: Actor,
    state: FieldState,
    where: Any,
    project_record: ProjectRecord | None,
) -> list[FieldView]:
    """The definitions of one set that the actor reads, each checked with `field.read`. A
    Portfolio viewer gets no task field (AC-25 rule 4) and no "Contributors only" field (AC-23
    rule 9, AC-25 rule 10: absent, never empty)."""
    rows = await connection.execute(_rows(state, where).order_by(*ORDER))
    return [
        view_from_row(row)
        for row in rows
        if authorize(actor, Action.FIELD_READ, record_of(row, project_record))
    ]


async def _listed(
    connection: AsyncConnection,
    actor: Actor,
    record_type: RecordType,
    state: FieldState,
    project_id: uuid.UUID | None,
) -> FieldList:
    """Packet 163: the sets of the requested record type. `card_field_keys` only for tasks, and
    only for a Contributor or an administrator (CF-06, AC-25 rule 4)."""
    record = None
    card_keys: list[str] | None = None
    if project_id is not None:
        record, card_keys = await visible_project(connection, actor, project_id)
    organisation = in_set(Tier.ORGANISATION, record_type, None)
    items = await _readable(connection, actor, state, organisation, None)
    if record is not None:
        own = in_set(Tier.PROJECT, record_type, record.id)
        items += await _readable(connection, actor, state, own, record)
    if record_type is not RecordType.TASK or not actor.is_contributor:
        card_keys = None
    elif card_keys is not None:
        active = set(await active_project_keys(connection, project_id))
        card_keys = [key for key in card_keys if key in active]
    return FieldList(items=await with_changes(connection, items), card_field_keys=card_keys)


async def active_project_keys(
    connection: AsyncConnection, project_id: uuid.UUID | None
) -> list[str]:
    """The keys of the active project custom fields on tasks of one project. Packet 163: stays
    task-only, because only task fields go on cards (CF-06)."""
    statement = select(field_definition.c.key).where(
        in_set(Tier.PROJECT, RecordType.TASK, project_id),
        field_definition.c.state == FieldState.ACTIVE.value,
    )
    return list(await connection.scalars(statement))


async def list_fields(
    engine: AsyncEngine,
    actor: Actor,
    record_type: RecordType,
    project_id: uuid.UUID | None,
    state: FieldState,
) -> FieldList:
    """CF-06, KX-07: organisation fields first, then the project's custom fields. Packet 163: every
    record type of CF-02 (spec 147 section f)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        return await _listed(connection, actor, record_type, state, project_id)


async def read_field(engine: AsyncEngine, actor: Actor, field_id: uuid.UUID) -> FieldView:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        view = view_from_row(await readable_row(connection, actor, field_id))
        (shown,) = await with_changes(connection, [view])
        return shown


async def count_active(
    connection: AsyncConnection, tier: Tier, record_type: RecordType, project_id: uuid.UUID | None
) -> int:
    """CF-11 (C): the active fields of the limit set (`in_limit_set()`)."""
    statement = select(func.count()).where(
        in_limit_set(tier, record_type, project_id),
        field_definition.c.state == FieldState.ACTIVE.value,
    )
    return int(await connection.scalar(statement) or 0)


def check_promotable(actor: Actor, record: FieldRecord, row: Any) -> None:
    """CF-14, AC-23 rule 4: 403 for a non-administrator. 409 `field_not_promotable` for an
    organisation field or a retired field. 403 on an archived project (AC-24 rule 9)."""
    if not actor.is_administrator:
        raise ForbiddenError()
    if row.tier != Tier.PROJECT.value or row.state != FieldState.ACTIVE.value:
        raise ConflictError(FIELD_NOT_PROMOTABLE)
    if not authorize(actor, Action.FIELD_PROMOTE, record):
        raise ForbiddenError()


async def promotion_preview(
    engine: AsyncEngine, actor: Actor, field_id: uuid.UUID
) -> PromotionPreview:
    """AC-24 rule 10 (C): an administrator reads the preview of a promotion (CF-14). Packet 163
    (CF-11, CF-14): the count is the organisation set of the field's own record type."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = await readable_row(connection, actor, field_id)
        record, _ = await field_record(connection, actor, row)
        check_promotable(actor, record, row)
        record_type = RecordType(row.record_type)
        count = await count_active(connection, Tier.ORGANISATION, record_type, None)
        return PromotionPreview(
            field=view_from_row(row),
            statement=PROMOTION_STATEMENT,
            active_organisation_fields=count,
            limit_reached=count >= ORGANISATION_FIELDS_MAX,
        )


async def readable_fields(
    connection: AsyncConnection,
    actor: Actor,
    record_type: RecordType,
    project_id: uuid.UUID | None = None,
) -> list[Any]:
    """Packet 168 (spec 147 section f, ARCHITECTURE.md 4.5): the active fields of a project or a
    risk/issue whose values the actor reads. Organisation fields first, then the project custom
    fields of `project_id` (risks/issues only, CF-02), each in display order. The caller checked
    that the actor reads the record.

    C (AC-25 rules 5 to 7 and 10): a Portfolio viewer gets no "Contributors only" field. The field
    is absent, never empty. Decision 17 A: a viewer gets the values of project custom fields on
    risks/issues, with the label, the type and the option labels, but no definition read."""
    own = field_definition.c.tier == Tier.ORGANISATION.value
    if project_id is not None and record_type is RecordType.RISK_ISSUE:
        own = own | (field_definition.c.project_id == project_id)
    statement = (
        select(field_definition)
        .where(
            field_definition.c.record_type == record_type.value,
            field_definition.c.state == FieldState.ACTIVE.value,
            own,
        )
        .order_by(field_definition.c.tier != Tier.ORGANISATION.value, *ORDER)
    )
    rows = list(await connection.execute(statement))
    if actor.is_contributor:
        return rows
    return [row for row in rows if not row.contributors_only]
