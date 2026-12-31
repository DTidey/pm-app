"""Which open views a field retirement or restore affects (AC-29 rule 2, packet 100).

Spec 065 section f, "Purges after a field or role change". From I3-15 on, the task page and the
board cards hold field data, so the examination of `pm.live.access` sends `view.refetch` to a
view that showed the field, and to no other view:
- a task page shows every active field of its task: every organisation task field, and the
  project custom fields of the task's project
- a board shows a field only where the field is eligible there: on its cards, in its custom field
  filters (CF-13) or in its Sort by (CF-15). Packet 109 (I3-17) adds the filters and Sort by, so
  every type except long text is eligible on every board that offers the field (spec 065, round 7):
  - an organisation field: every project board and every team board, unless it is a long-text
    field with "show on cards" off
  - a project custom field: its project board, unless it is a long-text field whose key
    `project.card_field_keys` does not hold. Never a team board (CF-06, AC-24 rule 7).

The `access.changed` payload of a retirement or a restore names the field and its "show on cards"
flag at the change (`_bump()` in `pm.modules.fields.service`). The tier, the project and the key
never change after a retirement, so they come from this snapshot. A promotion changes no view:
it removes no value, and packet 102 writes its board event. A `contributors_only` change names
no field and affects no view (AC-25 rule 8). Packet 158: a grant or visibility change names
no field either. A task page or a project board stays wholly readable or closes, so it gets no
`view.refetch` from such a change.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.checks import ID_BATCH, batches
from pm.live.topics import Topic, TopicKind
from pm.modules.fields.models import field_definition
from pm.modules.projects.models import project
from pm.modules.tasks.models import task

FIELD_KINDS = frozenset({"field.retired", "field.restored"})
# Packet 109: a long-text field is neither filterable (CF-13) nor sortable (CF-15), so only card
# display makes it eligible on a board. Every other type is filterable, sortable or both.
OFF_BOARD_TYPES = frozenset({"long_text"})

# A view and the index of its first change in the change list that every case shares
Case = tuple[Topic, int]


@dataclass(frozen=True)
class _Field:
    tier: str
    project_id: uuid.UUID | None
    key: str
    type: str


# A retirement or a restore: the field and its "show on cards" flag at the change
Named = tuple[uuid.UUID, bool]


def field_change(payload: Mapping[str, Any]) -> Named | None:
    """The field and its "show on cards" flag of a retirement or a restore, or None."""
    if payload.get("kind") not in FIELD_KINDS:
        return None
    try:
        field_id = uuid.UUID(str(payload["field_id"]))
    except KeyError, ValueError:
        return None
    return field_id, payload.get("show_on_cards") is True


async def _column(
    connection: AsyncConnection, key: Any, columns: list[Any], ids: set[uuid.UUID]
) -> dict[uuid.UUID, Any]:
    """The named columns of the rows with these IDs, by ID."""
    rows: dict[uuid.UUID, Any] = {}
    for part in batches(sorted(ids), ID_BATCH):
        statement = select(key.label("row_id"), *columns).where(key.in_(part))
        rows |= {row.row_id: row for row in await connection.execute(statement)}
    return rows


def _shows(view: Topic, item: _Field, on_cards: bool, scope: Any) -> bool:
    """Whether the view showed the field. `scope` is the project of a task page's task, or the
    card field keys of a project board."""
    offered = item.type not in OFF_BOARD_TYPES  # packet 109: in the filters or Sort by
    if item.tier == "organisation":
        return view.kind is TopicKind.TASK or on_cards or offered
    if view.kind is TopicKind.TASK:
        return bool(scope == item.project_id)
    if view.kind is TopicKind.PROJECT_BOARD:
        return view.id == item.project_id and (offered or item.key in (scope or []))
    return False  # a team board never shows a project field


async def _scopes(
    connection: AsyncConnection, cases: Sequence[Case], fields: Mapping[uuid.UUID, _Field]
) -> dict[uuid.UUID, Any]:
    """The project of each task page's task and the card field keys of each project board. Only
    a project custom field needs them."""
    if all(item.tier == "organisation" for item in fields.values()):
        return {}
    tasks = {view.id for view, _start in cases if view.kind is TopicKind.TASK}
    boards = {view.id for view, _start in cases if view.kind is TopicKind.PROJECT_BOARD}
    found = await _column(connection, task.c.id, [task.c.project_id], tasks)
    scopes = {task_id: row.project_id for task_id, row in found.items()}
    keys = await _column(connection, project.c.id, [project.c.card_field_keys], boards)
    return scopes | {project_id: row.card_field_keys for project_id, row in keys.items()}


async def views_affected(
    connection: AsyncConnection,
    payloads: Sequence[Mapping[str, Any]],
    cases: Sequence[Case],
) -> list[bool]:
    """For each case, whether a retirement or a restore from its index on affects its view."""
    changes = [field_change(payload) for payload in payloads]
    ids = {change[0] for change in changes if change is not None}
    if not ids:
        return [False] * len(cases)
    columns = [
        field_definition.c.tier,
        field_definition.c.project_id,
        field_definition.c.key,
        field_definition.c.type,
    ]
    rows = await _column(connection, field_definition.c.id, columns, ids)
    fields = {fid: _Field(row.tier, row.project_id, row.key, row.type) for fid, row in rows.items()}
    scopes = await _scopes(connection, cases, fields)
    return [
        any(
            change is not None
            and change[0] in fields
            and _shows(view, fields[change[0]], change[1], scopes.get(view.id))
            for change in changes[start:]
        )
        for view, start in cases
    ]
