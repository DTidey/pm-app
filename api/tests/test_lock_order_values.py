"""The DEC-29.4 lock order of the custom field value writes -- packet 086 AC5.

ARCHITECTURE.md 4.5 (P, DEC-52.16) and spec 065 section f: a value write locks the named
`field_definition` rows FOR SHARE after the project rows (step 2) and before the board columns
(step 3) and the task row (step 4). A field edit holds its row FOR NO KEY UPDATE, so a value write
never stores an option that a committed edit removed. No lock is upgraded.
"""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

import test_lock_order_board as board
from access_support import World
from detail_support import INTRANET, PLATFORM, RESEARCH
from lock_support import DEFINITION_SHARE_STEP, LockRecorder, assert_dec_29_4
from pm.common.problems import ConflictError
from pm.modules.fields.enums import FieldType, RecordType
from pm.modules.fields.schemas import FieldCreate, FieldView
from pm.modules.fields.service import create_field
from pm.modules.tasks.edit import update_task
from pm.modules.tasks.schemas import TaskCreate, TaskUpdate
from pm.modules.tasks.service import create_task
from test_lock_order_board import (
    KEY_SHARE,
    NO_KEY_UPDATE,
    OUTBOX,
    SHARE,
    TODO,
    _check,
    _columns,
    _only_write,
    _start,
)

pgrowlocks, runtime, recorder = board.pgrowlocks, board.runtime, board.recorder


async def _fields(runtime: AsyncEngine, world: World) -> list[FieldView]:
    """One organisation field and one Intranet field, in ID order."""
    admin, owner = await world.actor("admin"), await world.actor("owner")
    made = [
        await create_field(
            runtime,
            admin,
            FieldCreate(record_type=RecordType.TASK, label="Org", type=FieldType.TEXT),
        ),
        await create_field(
            runtime,
            owner,
            FieldCreate(
                record_type=RecordType.TASK,
                project_id=INTRANET,
                label="Project",
                type=FieldType.CHECKBOX,
            ),
        ),
    ]
    return sorted(made, key=lambda view: view.id)


def _definitions(fields: list[FieldView]) -> list[tuple[object, ...]]:
    return [(DEFINITION_SHARE_STEP, "field_definition", f.id, SHARE) for f in fields]


def _values(fields: list[FieldView]) -> dict[str, object]:
    return {f.key: ("x" if f.type is FieldType.TEXT else True) for f in fields}


# AC5 (value edit): the revision FOR SHARE, the project, both definitions FOR SHARE in ID order,
# the task row, the actor row of `updated_by`, then the outbox lock
async def test_value_edit(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    fields = await _fields(runtime, world)
    owner = await world.actor("owner")
    created = await create_task(
        runtime, owner, TaskCreate(title="Values", team_id=PLATFORM, project_id=INTRANET)
    )
    recorder.clear()
    body = TaskUpdate(custom_values=_values(fields))
    await update_task(runtime, owner, created.id, 1, body)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        *_definitions(fields),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC5 (create with values, DEC-52.11): the definitions FOR SHARE after the project and before the
# To Do columns of both boards
async def test_value_create(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    fields = await _fields(runtime, world)
    owner = await world.actor("owner")
    recorder.clear()
    body = TaskCreate(
        title="Created", team_id=PLATFORM, project_id=INTRANET, custom_values=_values(fields)
    )
    await create_task(runtime, owner, body)
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        *_definitions(fields),
        *_columns(INTRANET, PLATFORM, TODO),
        (5, "team", PLATFORM, KEY_SHARE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC5 (round 2): a PATCH with `project_id` and `custom_values` ends in `link_with_detail_change`.
# It locks no definition, so it never takes a definition lock after the destination columns.
async def test_combined_link_locks_no_definition(
    world: World, runtime: AsyncEngine, recorder: LockRecorder
) -> None:
    fields = await _fields(runtime, world)
    owner = await world.actor("owner")
    created = await create_task(
        runtime, owner, TaskCreate(title="Linked", team_id=PLATFORM, project_id=INTRANET)
    )
    recorder.clear()
    body = TaskUpdate(project_id=RESEARCH, custom_values=_values(fields))
    with pytest.raises(ConflictError):
        await update_task(runtime, owner, created.id, 1, body)
    writes = recorder.writes()
    assert writes and all(write.end == "rollback" for write in writes)
    for write in writes:
        assert_dec_29_4(write)
        assert all(table != "field_definition" for _step, table, _key, _mode in write.records())
