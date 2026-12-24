"""Read field definitions (packet 084, spec 065 section f).

- C (AC-23 rule 9, AC-24 rules 4 and 6, AC-25 rule 4): Contributors and administrators read the
  task field definitions. A Portfolio viewer never receives one: its list is empty.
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

from pm.common.problems import FIELD_NOT_PROMOTABLE, RECORD_TYPE_NOT_AVAILABLE, ConflictError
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


def require_task(record_type: RecordType) -> None:
    """Spec 065 section f: Increment 3 serves custom fields on tasks only."""
    if record_type is not RecordType.TASK:
        raise ConflictError(RECORD_TYPE_NOT_AVAILABLE)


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
    """The definitions of one tier, record type and project (the CF-11 limit set)."""
    return (
        (field_definition.c.tier == tier.value)
        & (field_definition.c.record_type == record_type.value)
        & field_definition.c.project_id.is_not_distinct_from(project_id)
    )


async def visible_project(
    connection: AsyncConnection, actor: Actor, project_id: uuid.UUID
) -> tuple[ProjectRecord, list[str]]:
    """The project and its card field keys, or 404 when the actor cannot read it (AC-24 rule 6)."""
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    return ProjectRecord.from_row(row), list(row.card_field_keys)


async def field_record(
    connection: AsyncConnection, actor: Actor, row: Any
) -> tuple[FieldRecord, list[str]]:
    """The policy record of a definition row. 404 when its project is not visible."""
    if row.project_id is None:
        return FieldRecord(None, row.state == FieldState.RETIRED.value), []
    found, card_keys = await visible_project(connection, actor, row.project_id)
    return FieldRecord(found, row.state == FieldState.RETIRED.value), card_keys


async def readable_row(connection: AsyncConnection, actor: Actor, field_id: uuid.UUID) -> Any:
    """The definition row, or 404 when it is missing or the actor cannot read it (AT-72)."""
    statement = select(field_definition).where(field_definition.c.id == field_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None or row.record_type != RecordType.TASK.value:
        raise NotFoundError()
    record, _ = await field_record(connection, actor, row)
    if not authorize(actor, Action.FIELD_READ, record):
        raise NotFoundError()
    return row


def _rows(state: FieldState, where: Any) -> Select[tuple[object, ...]]:
    return select(field_definition).where(where, field_definition.c.state == state.value)


async def _listed(
    connection: AsyncConnection, actor: Actor, state: FieldState, project_id: uuid.UUID | None
) -> FieldList:
    record = None
    card_keys: list[str] | None = None
    if project_id is not None:
        record, card_keys = await visible_project(connection, actor, project_id)
    if not actor.is_contributor:
        return FieldList(items=[], card_field_keys=None)  # AC-25 rule 4: no task fields
    retired = state is FieldState.RETIRED
    items: list[FieldView] = []
    if authorize(actor, Action.FIELD_READ, FieldRecord(None, retired)):
        statement = _rows(state, in_set(Tier.ORGANISATION, RecordType.TASK, None)).order_by(*ORDER)
        items += [view_from_row(row) for row in await connection.execute(statement)]
    if record is not None and authorize(actor, Action.FIELD_READ, FieldRecord(record, retired)):
        statement = _rows(state, in_set(Tier.PROJECT, RecordType.TASK, record.id)).order_by(*ORDER)
        items += [view_from_row(row) for row in await connection.execute(statement)]
    if card_keys is not None:
        active = set(await active_project_keys(connection, project_id))
        card_keys = [key for key in card_keys if key in active]
    return FieldList(items=await with_changes(connection, items), card_field_keys=card_keys)


async def active_project_keys(
    connection: AsyncConnection, project_id: uuid.UUID | None
) -> list[str]:
    """The keys of the active project custom fields on tasks of one project."""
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
    """CF-06, KX-07: organisation fields first, then the project's custom fields."""
    require_task(record_type)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        return await _listed(connection, actor, state, project_id)


async def read_field(engine: AsyncEngine, actor: Actor, field_id: uuid.UUID) -> FieldView:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        view = view_from_row(await readable_row(connection, actor, field_id))
        (shown,) = await with_changes(connection, [view])
        return shown


async def count_active(
    connection: AsyncConnection, tier: Tier, record_type: RecordType, project_id: uuid.UUID | None
) -> int:
    statement = select(func.count()).where(
        in_set(tier, record_type, project_id), field_definition.c.state == FieldState.ACTIVE.value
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
    """AC-24 rule 10 (C): an administrator reads the preview of a promotion (CF-14)."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = await readable_row(connection, actor, field_id)
        record, _ = await field_record(connection, actor, row)
        check_promotable(actor, record, row)
        count = await count_active(connection, Tier.ORGANISATION, RecordType.TASK, None)
        return PromotionPreview(
            field=view_from_row(row),
            statement=PROMOTION_STATEMENT,
            active_organisation_fields=count,
            limit_reached=count >= ORGANISATION_FIELDS_MAX,
        )
