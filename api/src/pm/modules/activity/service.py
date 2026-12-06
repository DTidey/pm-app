"""Write task activity (ACT-01, KX-08, CON-01) inside the caller's transaction.

The caller writes the task change and the event in one transaction, so both commit or neither
does. There is no read API yet (Increment 2).
"""

from __future__ import annotations

import datetime
import uuid
from typing import Any

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.activity.enums import ActivityAction, Audience
from pm.modules.activity.models import activity


async def record_task_activity(
    connection: AsyncConnection,
    *,
    actor_id: uuid.UUID,
    action: ActivityAction,
    task_id: uuid.UUID,
    project_id: uuid.UUID | None,
    details: dict[str, Any],
    occurred_at: datetime.datetime | ColumnElement[datetime.datetime] | None = None,
) -> None:
    """Append one task event for the task readers. `occurred_at` is for the demo fixture only."""
    values: dict[str, Any] = {
        "id": uuid.uuid7(),
        "actor_id": actor_id,
        "action": action.value,
        "audience": Audience.TASK_READERS.value,
        "task_id": task_id,
        "project_id": project_id,
        "details": details,
    }
    if occurred_at is not None:
        values["occurred_at"] = occurred_at
    await connection.execute(activity.insert().values(**values))


def created_details(team_id: uuid.UUID, project_id: uuid.UUID | None) -> dict[str, Any]:
    """The safe identifiers of a new task: its responsible team, project and first state."""
    return {
        "team_id": str(team_id),
        "project_id": str(project_id) if project_id is not None else None,
        "state": "todo",
    }


def workflow_details(before: str, after: str) -> dict[str, Any]:
    return {"from_state": before, "to_state": after}
