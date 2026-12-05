"""Point 11 entitlement (packet 014): the real `pm` board read check, called read-only.

This is the only spike module that imports `pm` (tests/test_spike_isolation.py). It uses the
packet 008 actor, selector and action check, so the writer checks the same committed access state
as a REST read (POL-01, AC-27 rule 2). It never writes.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.projects.models import project
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import load_actor
from pm.policy.selectors import visible_projects

# The board topic of ARCHITECTURE.md 6.1 needs the project board read rule (AC-02, AC-04, AC-18).
BOARD_READ = Action.PROJECT_BOARD_READ


async def can_read_board(
    connection: AsyncConnection, user_id: uuid.UUID, project_id: uuid.UUID
) -> bool:
    """True when the user can read the project board now, in the caller's transaction."""
    actor = await load_actor(connection, user_id)
    if actor is None or not actor.enabled:
        return False
    statement = visible_projects(actor).where(project.c.id == project_id)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        return False
    return authorize(actor, BOARD_READ, ProjectRecord.from_row(row))
