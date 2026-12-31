"""The CF-10 change requests (packet 110, spec 065 sections f and g, step 1).

- `request_conversion()`: `POST /api/v1/fields/{field_id}/convert`
- `request_option_removal()`: `POST /api/v1/fields/{field_id}/options/{option_id}/remove`

Each request runs in `run_protected_write()` with the lock order of the definition writes
(`service.locked_field()`). C (CF-10, CF-07): an organisation field needs an administrator, a
project field its owner or an administrator. C (LIF-03, AC-24 rule 9): not on an archived
project. The transaction writes a `field_change` row in `pending_dispatch` and the outbox event
`field.change_requested`. The relay jobs consumer creates the job. New (admission): one active
change for each field (`uq_field_change_active`). A second request gets 409
`field_change_pending`.

Packet 163 (spec 147 section f): an allowed change of a field on projects or risks/issues gets 422
`record_type_not_available` after the authority and request checks. A change that CF-10 does not
allow still gets `field_type_change_not_allowed` (AT-58.21). CF-10 for these records is I4-15b.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.common.problems import (
    FIELD_CHANGE_PENDING,
    FIELD_SETTINGS_NOT_VALID,
    FIELD_TYPE_CHANGE_NOT_ALLOWED,
    RECORD_TYPE_NOT_AVAILABLE,
    ConflictError,
)
from pm.live.outbox import field_change_requested
from pm.modules.fields.enums import (
    CONVERSIONS,
    SELECT_TYPES,
    Cardinality,
    ChangeKind,
    ChangeState,
    FieldType,
    RecordType,
)
from pm.modules.fields.models import field_change
from pm.modules.fields.schemas import FieldChangeView, FieldConvert, OptionRemoval
from pm.modules.fields.service import locked_field, manage, refuse_when_pending
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.write import WriteAuthority, run_protected_write

ACTIVE_INDEX = "uq_field_change_active"


def conversion(row: Any, body: FieldConvert) -> dict[str, Any]:
    """C (CF-10, CF-16, AT-58, AT-122): the request of an allowed conversion. Every other change
    gets 422 `field_type_change_not_allowed`: a new field is necessary."""
    source = FieldType(row.type)
    pair = (source, body.type)
    if pair not in CONVERSIONS:
        raise ConflictError(FIELD_TYPE_CHANGE_NOT_ALLOWED)
    if source is FieldType.PERSON:
        single = row.settings.get("cardinality") == Cardinality.SINGLE.value
        if not single or body.cardinality is not Cardinality.MULTIPLE:
            raise ConflictError(FIELD_TYPE_CHANGE_NOT_ALLOWED)
    elif body.cardinality is not None:
        raise ConflictError(FIELD_TYPE_CHANGE_NOT_ALLOWED)
    return {"from_type": source.value, "to_type": body.type.value}


def option_removal(row: Any, option_id: str, body: OptionRemoval) -> dict[str, Any]:
    """C (CF-10, AT-58): removing an option needs a target option or empty. An option that the
    field does not have: 404. A target that is the option itself or not an option of the field:
    422 `field_settings_not_valid`."""
    ids = [option["id"] for option in row.settings.get("options", [])]
    if FieldType(row.type) not in SELECT_TYPES or option_id not in ids:
        raise NotFoundError()
    target = body.target_option_id
    if target is not None and (target == option_id or target not in ids):
        raise ConflictError(FIELD_SETTINGS_NOT_VALID)
    return {"option_id": option_id, "target_option_id": target}


async def _insert(
    connection: AsyncConnection, actor: Actor, field_id: uuid.UUID, kind: ChangeKind, request: Any
) -> FieldChangeView:
    change_id = uuid.uuid7()
    try:
        async with connection.begin_nested():
            await connection.execute(
                field_change.insert().values(
                    id=change_id,
                    field_id=field_id,
                    kind=kind.value,
                    request=request,
                    actor_id=actor.user_id,
                )
            )
    except IntegrityError as error:
        diag = getattr(error.orig, "diag", None)
        if getattr(diag, "constraint_name", None) == ACTIVE_INDEX:
            raise ConflictError(FIELD_CHANGE_PENDING) from None
        raise
    return FieldChangeView(id=change_id, kind=kind, state=ChangeState.PENDING_DISPATCH, error=None)


async def _request(
    engine: AsyncEngine,
    actor: Actor,
    field_id: uuid.UUID,
    kind: ChangeKind,
    build: Any,
) -> FieldChangeView:
    async def work(connection: AsyncConnection, authority: WriteAuthority) -> FieldChangeView:
        fresh = authority.actor
        row, record = await locked_field(connection, fresh, field_id)
        manage(fresh, record)
        await refuse_when_pending(connection, field_id)
        request = build(row)
        if row.record_type != RecordType.TASK.value:  # packet 163: CF-10 comes with I4-15b
            raise ConflictError(RECORD_TYPE_NOT_AVAILABLE)
        view = await _insert(connection, fresh, field_id, kind, request)
        field_change_requested(authority.events, view.id)
        return view

    return await run_protected_write(engine, actor.user_id, {}, work)


async def request_conversion(
    engine: AsyncEngine, actor: Actor, field_id: uuid.UUID, body: FieldConvert
) -> FieldChangeView:
    return await _request(
        engine, actor, field_id, ChangeKind.CONVERT, lambda row: conversion(row, body)
    )


async def request_option_removal(
    engine: AsyncEngine, actor: Actor, field_id: uuid.UUID, option_id: str, body: OptionRemoval
) -> FieldChangeView:
    return await _request(
        engine,
        actor,
        field_id,
        ChangeKind.REMOVE_OPTION,
        lambda row: option_removal(row, option_id, body),
    )
