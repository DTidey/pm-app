"""The DEC-29.4 lock order of the comment writes -- packet 077 AC3.

DEC-29.4 (C): `disclosure_revision`, then project rows, then the task row, then other rows (the
comment row, the `user` rows of the foreign keys), then the outbox lock, and no lock upgrade. A
comment write locks no board column: it changes no rank (KX-04, AT-95 bullet 5).
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncEngine

import test_lock_order_board as board
from access_support import World
from detail_support import INTRANET
from lock_support import LockRecorder
from pm.modules.comments.service import add_comment, edit_comment, set_hidden
from test_lock_order_board import (
    KEY_SHARE,
    NO_KEY_UPDATE,
    OUTBOX,
    SHARE,
    UPDATE,
    _check,
    _new,
    _only_write,
    _start,
)

# The fixtures of the recorder, from the board lock-order tests
pgrowlocks, runtime, recorder = board.pgrowlocks, board.runtime, board.recorder


async def _comment(runtime: AsyncEngine, world: World, task_id: uuid.UUID) -> uuid.UUID:
    created = await add_comment(runtime, await world.actor("owner"), task_id, "First")
    return created.id


# AC3 (comment add): the project FOR SHARE, the task row, then the author row of the foreign keys
async def test_comment_add(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Discussed")
    recorder.clear()
    await add_comment(runtime, await world.actor("owner"), created.id, "Hello")
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "user", world.users["owner"], KEY_SHARE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC3 (comment edit): the task row before the comment row (step 5). The author edits, so no
# foreign key value changes and no `user` row is locked.
async def test_comment_edit(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Edited discussion")
    comment_id = await _comment(runtime, world, created.id)
    recorder.clear()
    await edit_comment(runtime, await world.actor("owner"), comment_id, 1, "Changed")
    expected = [
        *_start(),
        (2, "project", INTRANET, SHARE),
        (4, "task", created.id, NO_KEY_UPDATE),
        (5, "task_comment", comment_id, UPDATE),
        *OUTBOX,
    ]
    _check(_only_write(recorder), expected)


# AC3 (comment hide and unhide): the same order. The hide sets `hidden_by` and `updated_by` to the
# administrator, so the foreign key check takes that `user` row. The unhide by the same
# administrator changes no key value. The audit row names no task or comment row.
async def test_comment_hide(world: World, runtime: AsyncEngine, recorder: LockRecorder) -> None:
    created = await _new(runtime, world, "Moderated")
    comment_id = await _comment(runtime, world, created.id)
    admin = await world.actor("admin")
    for hidden in (True, False):
        recorder.clear()
        await set_hidden(runtime, admin, comment_id, hidden)
        expected = [
            *_start(),
            (2, "project", INTRANET, SHARE),
            (4, "task", created.id, NO_KEY_UPDATE),
            (5, "task_comment", comment_id, UPDATE),
            *([(5, "user", admin.user_id, KEY_SHARE)] if hidden else []),
            *OUTBOX,
        ]
        _check(_only_write(recorder), expected)
