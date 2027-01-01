"""Write task activity (ACT-01, KX-08, CON-01) inside the caller's transaction.

The caller writes the task change and the event in one transaction, so both commit or neither
does. Packet 019 adds the read route (`reading.py`).
"""

from __future__ import annotations

import datetime
import json
import uuid
from typing import Any

from sqlalchemy import ColumnElement, Text, bindparam, cast, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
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
) -> uuid.UUID:
    """Append one task event for the task readers and return its ID (packet 019: the event of a
    notification). `occurred_at` is for the demo fixture only."""
    event_id = uuid.uuid7()
    values: dict[str, Any] = {
        "id": event_id,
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
    return event_id


async def record_project_activity(
    connection: AsyncConnection,
    *,
    actor_id: uuid.UUID,
    action: ActivityAction,
    project_id: uuid.UUID,
    details: dict[str, Any],
) -> None:
    """Packet 150 (DEC-62.12): append one project history entry for the owner and administrators.
    The reader checks the audience against the current owner at each request (AC-10 note 6)."""
    await connection.execute(
        activity.insert().values(
            id=uuid.uuid7(),
            actor_id=actor_id,
            action=action.value,
            audience=Audience.PROJECT_OWNER_AND_ADMINISTRATORS.value,
            project_id=project_id,
            details=details,
        )
    )


async def record_risk_issue_activity(
    connection: AsyncConnection,
    *,
    actor_id: uuid.UUID,
    action: ActivityAction,
    risk_issue_id: uuid.UUID,
    project_id: uuid.UUID,
    details: dict[str, Any],
) -> None:
    """Packet 159 (spec 147 sections b and g): append one risk/issue history entry for the owner
    and administrators. The reader checks the audience against the current owner at each request
    (CF-12, AC-10 note 6). The details hold no text and no reason."""
    await connection.execute(
        activity.insert().values(
            id=uuid.uuid7(),
            actor_id=actor_id,
            action=action.value,
            audience=Audience.PROJECT_OWNER_AND_ADMINISTRATORS.value,
            project_id=project_id,
            risk_issue_id=risk_issue_id,
            details=details,
        )
    )


async def record_task_activities(
    connection: AsyncConnection,
    actor_id: uuid.UUID,
    action: ActivityAction,
    entries: list[tuple[uuid.UUID, uuid.UUID | None, dict[str, Any]]],
) -> None:
    """Packet 110 (CF-10, CF-12): one task event for each `(task_id, project_id, details)` entry.
    The CF-10 job writes one event for each changed task.

    Packet 114: one `INSERT ... SELECT` over `unnest()` of the arrays. A list of parameter rows
    ran as one single-row INSERT for each entry (psycopg `executemany`), 50,000 statements at
    FIX-02 size. The details travel as JSON text, as the JSONB type would serialize them."""
    if not entries:
        return
    uuids = ARRAY(UUID(as_uuid=True))
    source = select(
        func.unnest(bindparam("ids", [uuid.uuid7() for _ in entries], type_=uuids)),
        literal(actor_id, UUID(as_uuid=True)),
        literal(action.value, Text),
        literal(Audience.TASK_READERS.value, Text),
        func.unnest(bindparam("task_ids", [entry[0] for entry in entries], type_=uuids)),
        func.unnest(bindparam("project_ids", [entry[1] for entry in entries], type_=uuids)),
        cast(
            func.unnest(
                bindparam("details", [json.dumps(entry[2]) for entry in entries], ARRAY(Text))
            ),
            JSONB,
        ),
    )
    columns = ["id", "actor_id", "action", "audience", "task_id", "project_id", "details"]
    await connection.execute(activity.insert().from_select(columns, source))


def created_details(team_id: uuid.UUID, project_id: uuid.UUID | None) -> dict[str, Any]:
    """The safe identifiers of a new task: its responsible team, project and first state."""
    return {
        "team_id": str(team_id),
        "project_id": str(project_id) if project_id is not None else None,
        "state": "todo",
    }


def workflow_details(before: str, after: str) -> dict[str, Any]:
    return {"from_state": before, "to_state": after}


# Packet 019 (ACT-01): the safe identifiers of the edit, team and assignee events. Never text.


def edited_details(fields: list[str]) -> dict[str, Any]:
    """The names of the changed fields (`title`, `description`), never the old or new text."""
    return {"fields": fields}


def team_details(before: uuid.UUID, after: uuid.UUID) -> dict[str, Any]:
    return {"from_team_id": str(before), "to_team_id": str(after)}


def project_details(before: uuid.UUID | None, after: uuid.UUID | None) -> dict[str, Any]:
    """Packet 043: the old and the new project. None is operational work."""
    return {
        "from_project_id": str(before) if before is not None else None,
        "to_project_id": str(after) if after is not None else None,
    }


def assignee_details(user_id: uuid.UUID) -> dict[str, Any]:
    return {"user_id": str(user_id)}


def replaced_details(removed: uuid.UUID, added: uuid.UUID) -> dict[str, Any]:
    """Packet 087 (spec 065 section e): both sides of one assignee replacement."""
    return {"removed_user_id": str(removed), "added_user_id": str(added)}


async def record_owner_activities(
    connection: AsyncConnection,
    actor_id: uuid.UUID,
    action: ActivityAction,
    entries: list[tuple[uuid.UUID, uuid.UUID | None, dict[str, Any]]],
) -> None:
    """Packet 168 (CF-12, CF-10): one project or risk/issue history entry for each
    `(project_id, risk_issue_id, details)` entry, with the audience of the owner and
    administrators. `risk_issue_id` is None for a project entry. One `INSERT ... SELECT` over
    `unnest()`, as `record_task_activities()`."""
    if not entries:
        return
    uuids = ARRAY(UUID(as_uuid=True))
    source = select(
        func.unnest(bindparam("ids", [uuid.uuid7() for _ in entries], type_=uuids)),
        literal(actor_id, UUID(as_uuid=True)),
        literal(action.value, Text),
        literal(Audience.PROJECT_OWNER_AND_ADMINISTRATORS.value, Text),
        func.unnest(bindparam("project_ids", [entry[0] for entry in entries], type_=uuids)),
        func.unnest(bindparam("risk_issue_ids", [entry[1] for entry in entries], type_=uuids)),
        cast(
            func.unnest(
                bindparam("details", [json.dumps(entry[2]) for entry in entries], ARRAY(Text))
            ),
            JSONB,
        ),
    )
    columns = ["id", "actor_id", "action", "audience", "project_id", "risk_issue_id", "details"]
    await connection.execute(activity.insert().from_select(columns, source))
