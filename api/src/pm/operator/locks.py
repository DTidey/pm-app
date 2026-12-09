"""Explicit row locks of the operator commands (DEC-29.4, packet 038).

A fixture insert checks its foreign keys, and each check takes FOR KEY SHARE on the referenced
row. The operator command locks those existing rows itself first, at their own step of the lock
order, so the later checks find them already held.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import Table, select
from sqlalchemy.ext.asyncio import AsyncConnection


async def lock_existing_rows(
    connection: AsyncConnection, table: Table, ids: Sequence[uuid.UUID]
) -> list[uuid.UUID]:
    """Lock the existing rows of `table` with these IDs FOR KEY SHARE, in ID order, in one
    statement. Return the IDs that exist. A missing ID is a row that the command inserts later,
    a new row that needs no lock.

    FOR KEY SHARE is enough: the operator commands never update or delete these rows, so there
    is no lock upgrade later.
    """
    statement = (
        select(table.c.id)
        .where(table.c.id.in_(ids))
        .order_by(table.c.id)
        .with_for_update(read=True, key_share=True)
    )
    return list((await connection.scalars(statement)).all())
