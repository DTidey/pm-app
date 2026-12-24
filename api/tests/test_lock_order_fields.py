"""The DEC-29.4 lock order of the field definition writes -- packet 084 AC8.

DEC-29.4 (C): `disclosure_revision`, then project rows, then the advisory locks, then other rows
(the definition row, the `user` rows of the foreign keys), then the outbox lock, and no lock
upgrade. Spec 065 section f: the create, the restoration and the promotion take the advisory lock
of the definition set before the definition row. A field write locks no task row.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncEngine

import test_lock_order_board as board
from access_support import World
from detail_support import INTRANET
from lock_support import ADVISORY, EXCLUSIVE, LockRecorder
from pm.modules.fields.enums import FieldState, FieldType, RecordType, Tier
from pm.modules.fields.schemas import FieldCreate, FieldEdit
from pm.modules.fields.service import (
    create_field,
    edit_field,
    promote_field,
    set_card_fields,
    set_lock_key,
    set_state,
)
from test_lock_order_board import (
    KEY_SHARE,
    NO_KEY_UPDATE,
    OUTBOX,
    SHARE,
    UPDATE,
    _check,
    _only_write,
    _start,
)

# The fixtures of the recorder, from the board lock-order tests
pgrowlocks, runtime, recorder = board.pgrowlocks, board.runtime, board.recorder
ORGANISATION_SET = (
    3,
    ADVISORY,
    set_lock_key((Tier.ORGANISATION, RecordType.TASK, None)),
    EXCLUSIVE,
)
INTRANET_SET = (3, ADVISORY, set_lock_key((Tier.PROJECT, RecordType.TASK, INTRANET)), EXCLUSIVE)


def _body(project: uuid.UUID | None = None) -> FieldCreate:
    return FieldCreate(
        record_type=RecordType.TASK, project_id=project, label="Locked", type=FieldType.TEXT
    )


async def _project_field(runtime: AsyncEngine, world: World) -> uuid.UUID:
    created = await create_field(runtime, await world.actor("owner"), _body(INTRANET))
    return created.id


# AC8 (create, organisation field): the advisory lock of the set. No project and no outbox lock: a
# create without "show on cards" writes no event. The insert runs in the savepoint of the key
# retry, so the foreign key lock on the creator row (step 5, the last lock) belongs to a
# subtransaction, which pgrowlocks does not map to the backend. The recorder therefore does not
# list it.
async def test_field_create_organisation(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await create_field(runtime, await world.actor("admin"), _body())
    expected = [*_start(), ORGANISATION_SET]
    _check(_only_write(recorder), expected)


# Packet 102: a create with "show on cards" writes `column.changed`, so the outbox lock comes last
async def test_field_create_on_cards(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    body = _body().model_copy(update={"show_on_cards": True})
    await create_field(runtime, await world.actor("admin"), body)
    expected = [*_start(), ORGANISATION_SET, *OUTBOX]
    _check(_only_write(recorder), expected)


# AC8 (create, project custom field): the project FOR SHARE before the advisory lock of its set
async def test_field_create_project(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    await _project_field(runtime, world)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        INTRANET_SET,
    ]
    _check(_only_write(recorder), expected)


# AC8 (edit with a `contributors_only` change): the revision row FOR UPDATE from the start (AC-25
# rule 20, no upgrade), the project, then the definition row, then the outbox lock
async def test_field_edit(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    field_id = await _project_field(runtime, world)
    recorder.clear()
    body = FieldEdit(label="Changed", contributors_only=True)
    await edit_field(runtime, await world.actor("owner"), field_id, 1, body)
    expected = [
        *_start(UPDATE),
        (2, "project", INTRANET, SHARE),
        (5, "field_definition", field_id, NO_KEY_UPDATE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC8 (retire and restore): the restoration also takes the advisory lock of the set, after the
# project and before the definition row (CF-11)
async def test_field_retire_and_restore(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    field_id = await _project_field(runtime, world)
    owner = await world.actor("owner")
    for state, limit in ((FieldState.RETIRED, []), (FieldState.ACTIVE, [INTRANET_SET])):
        recorder.clear()
        await set_state(runtime, owner, field_id, state)
        expected = [
            *_start(UPDATE),
            (2, "project", INTRANET, SHARE),
            *limit,
            (5, "field_definition", field_id, NO_KEY_UPDATE),
            *OUTBOX,
        ]
        _check(_only_write(recorder), expected)


# AC8 (promotion): the project FOR NO KEY UPDATE (its card fields change), the advisory lock of
# the organisation set, the definition row, the administrator row of `updated_by`, the outbox
async def test_field_promote(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    field_id = await _project_field(runtime, world)
    recorder.clear()
    await promote_field(runtime, await world.actor("admin"), field_id, 1)
    expected = [
        *_start(UPDATE),
        (2, "project", INTRANET, NO_KEY_UPDATE),
        ORGANISATION_SET,
        (5, "field_definition", field_id, NO_KEY_UPDATE),
        (5, "user", world.users["admin"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC8 (card fields): the project FOR NO KEY UPDATE. Packet 102: the change writes
# `column.changed` for the project board, so the outbox lock comes last
async def test_field_card_fields(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    field_id = await _project_field(runtime, world)
    owner = await world.actor("owner")
    key = (await edit_field(runtime, owner, field_id, 1, FieldEdit())).key
    recorder.clear()
    await set_card_fields(runtime, owner, INTRANET, [key])
    expected = [*_start(), (2, "project", INTRANET, NO_KEY_UPDATE), *OUTBOX]
    _check(_only_write(recorder), expected)
