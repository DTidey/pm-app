"""The event collector and the commit step of the outbox (ARCHITECTURE.md 6.2, DEC-37.10).

The service code adds events to the collector of its transaction. `publish()` runs just before
the commit: `SET CONSTRAINTS ALL IMMEDIATE`, the outbox advisory lock with a 2-second
`lock_timeout` (P), one INSERT for each event with `pos = nextval('outbox_pos')` in the order
raised, then `NOTIFY outbox`. A transaction with no events takes no lock.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.channels import notify
from pm.live.enums import Change, Channel, EventType
from pm.live.models import outbox, outbox_pos
from pm.live.stats import OUTBOX_LOCK_WAITS

# The pg_advisory_xact_lock key of the outbox order. The board column keys are blake2b hashes of
# "pm.board:..." names (tasks/ranks.py), so a fixed small key cannot collide with them in
# practice.
OUTBOX_LOCK_KEY = 2602_0001
SET_LOCK_TIMEOUT = "SET LOCAL lock_timeout = '2s'"  # ARCHITECTURE.md 6.2 (P)

Payload = dict[str, Any]

# Spec 026, "Event types": the one list of the allowed payload keys of each event type. The
# collector checks every new event against it, and the hub checks every event that it reads.
PAYLOAD_KEYS: dict[str, frozenset[str]] = {
    EventType.COLUMN_CHANGED: frozenset(
        {"task_id", "project_id", "team_id", "boards", "column", "change", "old_team_id"}
    ),
    EventType.TASK_LEFT_BOARD: frozenset({"task_id", "project_id", "team_id", "boards"}),
    EventType.TASK_CHANGED: frozenset(
        {"task_id", "project_id", "team_id", "change", "fields", "old_team_id"}
    ),
    EventType.NOTIFICATIONS_CHANGED: frozenset({"user_id", "task_id"}),
    EventType.ACCESS_CHANGED: frozenset(
        {
            "kind",
            "user_id",
            "from_role",
            "to_role",
            "team_id",
            "task_id",
            "project_id",
            "from_project_id",  # packet 088: the source project of a project-link change
            "from_team_id",
            "to_team_id",
            "tasks",  # packet 087: the scope records of a bulk team change
            # Packet 100: the field of a retirement or a restore. Packet 170: also of the mark
            # change of a project or risk/issue field
            "field_id",
            "show_on_cards",  # packet 100: its "show on cards" flag at the change
            "contributors_only",  # packet 170: the mark of a retired or restored field
            "from_user_id",  # packet 165: the former owner of an owner transfer
            "to_user_id",  # packet 165: the new owner of an owner transfer
        }
    ),
    # Packet 110 (spec 065 section g): the change request for the relay jobs consumer.
    EventType.FIELD_CHANGE_REQUESTED: frozenset({"change_id"}),
    # Packet 110 (DEC-52.14): the changed tasks, grouped by originating scope and board column.
    EventType.FIELD_VALUES_CHANGED: frozenset({"groups"}),
    # Packet 150 (spec 147 section h): `changed_keys` stays in the outbox row. The hub reads it to
    # skip viewers (I4-03). No client frame holds it (AC-27 rule 6).
    EventType.PROJECT_CHANGED: frozenset({"project_id", "change", "changed_keys"}),
    # Packet 166 (spec 147 section h): the project and its new archive flag. The hub expands the
    # row into the frames of the open views. No client frame holds `archived`.
    EventType.PROJECT_ARCHIVE_CHANGED: frozenset({"project_id", "archived"}),
}
POS_KEY = "pos"  # AC-27 rule 14: never in a payload, at any level
# Packet 087 (spec 065 section e, step 8): one scope record for each task of a bulk team change.
TASK_SCOPE_KEYS = frozenset({"task_id", "project_id", "from_team_id", "to_team_id"})
# Packet 110: one group of a `field.values_changed` event. `project_id` and `team_id` are the
# scope of the tasks when the job changed them, `column` their workflow state.
GROUP_KEYS = frozenset({"project_id", "team_id", "column", "tasks"})


def admissible(event_type: str, payload: Any) -> bool:
    """True when the payload is an object with only the keys of its event type and no `pos`."""
    keys = PAYLOAD_KEYS.get(event_type)
    if keys is None or not isinstance(payload, dict):
        return False
    if "tasks" in payload and not _scope_records(payload["tasks"]):
        return False
    if "groups" in payload and not _groups(payload["groups"]):
        return False
    return set(payload) <= keys and not _holds_pos(payload)


def _scope_records(records: Any) -> bool:
    """Packet 087: a list of objects with exactly the keys of one task scope."""
    return isinstance(records, list) and all(
        isinstance(record, dict) and set(record) == TASK_SCOPE_KEYS for record in records
    )


def _groups(groups: Any) -> bool:
    """Packet 110: a list of objects with exactly the keys of one group and a list of tasks."""
    return isinstance(groups, list) and all(
        isinstance(group, dict)
        and set(group) == GROUP_KEYS
        and isinstance(group["tasks"], list)
        and isinstance(group["column"], str)
        for group in groups
    )


def _holds_pos(value: Any) -> bool:
    if isinstance(value, dict):
        return POS_KEY in value or any(_holds_pos(item) for item in value.values())
    if isinstance(value, list):
        return any(_holds_pos(item) for item in value)
    return False


def _json(value: Any) -> Any:
    """UUIDs as strings, also inside lists and objects. Every other value must already be JSON."""
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, list | tuple):
        return [_json(item) for item in value]
    if isinstance(value, dict):  # packet 087: the scope records of a bulk team change
        return {key: _json(item) for key, item in value.items()}
    return value


@dataclass
class OutboxEvents:
    """The events of one transaction, in the order raised (ARCHITECTURE.md 6.2 step 1)."""

    items: list[tuple[EventType, Payload]] = field(default_factory=list)

    def add(self, event_type: EventType, payload: Mapping[str, Any]) -> None:
        """Collect one event. A payload outside PAYLOAD_KEYS is a defect: raise at once."""
        converted = {key: _json(value) for key, value in payload.items()}
        if not admissible(event_type, converted):
            raise ValueError(f"payload keys not allowed for {event_type.value}")
        self.items.append((event_type, converted))


def boards(project_id: uuid.UUID | None) -> list[str]:
    """The boards that show a task: its team board, and its project board for a project task."""
    return ["project", "team"] if project_id is not None else ["team"]


def column_changed(
    events: OutboxEvents,
    row: Any,
    column: str,
    change: Change,
    *,
    on: Iterable[str] | None = None,
    old_team_id: uuid.UUID | None = None,
) -> None:
    """`column.changed`: a column of the task's boards changed (spec 025, section b). `row` has
    `id`, `project_id` and `team_id`. `on` limits the boards, for a reorder of one board."""
    payload: Payload = {
        "task_id": row.id,
        "project_id": row.project_id,
        "team_id": row.team_id,
        "boards": list(on) if on is not None else boards(row.project_id),
        "column": column,
        "change": change.value,
    }
    if old_team_id is not None:
        payload["old_team_id"] = old_team_id
    events.add(EventType.COLUMN_CHANGED, payload)


def card_fields_changed(
    events: OutboxEvents, *, project_id: uuid.UUID | None = None, team_boards: bool = False
) -> None:
    """Packet 102 (spec 065 section f): `column.changed` without a task, for a change of the
    fields shown on cards. `project_id` names the one project board of a `card_field_keys`
    change. Without it, the event reaches every open project board, and every open team board
    when `team_boards` is set: an organisation field with "show on cards". The hub gives each
    board one frame for each column (`pm.live.fanout`)."""
    on = ["project", "team"] if team_boards else ["project"]
    payload: Payload = {"boards": on, "change": Change.FIELDS.value}
    if project_id is not None:
        payload["project_id"] = project_id
    events.add(EventType.COLUMN_CHANGED, payload)


def task_changed(
    events: OutboxEvents,
    row: Any,
    change: Change,
    fields: Iterable[str] = (),
    *,
    old_team_id: uuid.UUID | None = None,
) -> None:
    """`task.changed`: the task page must reload. `fields` are the changed field keys only."""
    payload: Payload = {
        "task_id": row.id,
        "project_id": row.project_id,
        "team_id": row.team_id,
        "change": change.value,
        "fields": list(fields),
    }
    if old_team_id is not None:
        payload["old_team_id"] = old_team_id
    events.add(EventType.TASK_CHANGED, payload)


def project_changed(
    events: OutboxEvents, project_id: uuid.UUID, change: Change, changed_keys: Iterable[str]
) -> None:
    """Packet 150: `project.changed`, the project page must reload. `changed_keys` are the changed
    field keys only, never values."""
    payload: Payload = {
        "project_id": project_id,
        "change": change.value,
        "changed_keys": list(changed_keys),
    }
    events.add(EventType.PROJECT_CHANGED, payload)


def project_archive_changed(events: OutboxEvents, project_id: uuid.UUID, archived: bool) -> None:
    """Packet 166 (Decision 8): one `project.archive_changed` row for a project archive or restore,
    whatever the number of tasks. `archived` is the new project flag."""
    events.add(EventType.PROJECT_ARCHIVE_CHANGED, {"project_id": project_id, "archived": archived})


def field_change_requested(events: OutboxEvents, change_id: uuid.UUID) -> None:
    """Packet 110 (spec 065 section g, step 1): the relay creates the `apply_field_change` job."""
    events.add(EventType.FIELD_CHANGE_REQUESTED, {"change_id": change_id})


def field_values_changed(events: OutboxEvents, rows: Iterable[Any]) -> None:
    """Packet 110 (DEC-52.14, Decision 14 A): one outbox row for the whole CF-10 job. `rows`
    have `id`, `project_id`, `team_id` and `workflow_state`, read when the job changed them. The
    groups keep that originating scope (round 7). No row: no event."""
    grouped: dict[tuple[Any, Any, str], list[uuid.UUID]] = {}
    for row in rows:
        key = (row.project_id, row.team_id, str(row.workflow_state))
        grouped.setdefault(key, []).append(row.id)
    if not grouped:
        return
    groups = [
        {"project_id": project_id, "team_id": team_id, "column": column, "tasks": tasks}
        for (project_id, team_id, column), tasks in grouped.items()
    ]
    events.add(EventType.FIELD_VALUES_CHANGED, {"groups": groups})


async def publish(connection: AsyncConnection, events: OutboxEvents) -> None:
    """Write the collected events just before the commit (DEC-37.10). No events: no lock."""
    if not events.items:
        return
    await connection.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))
    await connection.execute(text(SET_LOCK_TIMEOUT))
    started = time.monotonic()
    await connection.execute(select(func.pg_advisory_xact_lock(OUTBOX_LOCK_KEY)))
    OUTBOX_LOCK_WAITS.record(time.monotonic() - started)  # packet 027: the summary line
    # One INSERT for each event, so nextval() runs in the order raised.
    for event_type, payload in events.items:
        await connection.execute(
            outbox.insert().values(
                id=uuid.uuid7(),
                pos=outbox_pos.next_value(),
                event_type=event_type.value,
                payload=payload,
            )
        )
    await notify(connection, Channel.OUTBOX)
