"""The client frames of one hub event (DEC-45.6, spec 025 section b, packet 028).

Board topics carry `column.changed` and `task.left_board`. Only the task topic carries
`task.changed`. `notifications.changed` goes to the recipient's own `user` topic only (AC-27
rule 13). `access.changed` never becomes a frame (AC-27 rule 14).

Each frame holds `type`, `sub` and the identifiers of the table in spec 028. No title, value,
count, rank, `pos` or revision (AC-27 rules 6 and 14). Each frame has its check before send: the
recipient must read the task now or in its old scope (AC-27 rule 12).
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from pm.live.checks import Check, Scope
from pm.live.enums import EventType
from pm.live.outbox import admissible
from pm.live.protocol import frame
from pm.live.topics import Topic, TopicKind

logger = logging.getLogger(__name__)

PROJECT_BOARD = "project"  # the `boards` value of the project board (spec 026)


@dataclass(frozen=True)
class Outgoing:
    """The frames of one event on one topic: `render(sub)` gives the text for a subscription."""

    topic: Topic
    render: Callable[[str], str]
    check: Check


def _id(value: Any) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


def _old_scope(payload: Mapping[str, Any]) -> Scope | None:
    """The task scope before a team change: the same project link and the old team."""
    old_team = _id(payload.get("old_team_id"))
    return Scope(_id(payload.get("project_id")), old_team) if old_team is not None else None


def _board(event_type: str, payload: Mapping[str, Any]) -> list[Outgoing]:
    project_id = _id(payload.get("project_id"))
    if project_id is None or PROJECT_BOARD not in payload.get("boards", []):
        return []  # an operational task, or a team board only: Increment 3
    task_id = uuid.UUID(payload["task_id"])
    check = Check(board=project_id, task=task_id, old_scope=_old_scope(payload))
    if event_type == EventType.COLUMN_CHANGED:
        column, change = payload["column"], payload["change"]

        def column_frame(sub: str) -> str:
            return frame(EventType.COLUMN_CHANGED, sub=sub, column=column, change=change)

        return [Outgoing(Topic(TopicKind.PROJECT_BOARD, project_id), column_frame, check)]

    def left_frame(sub: str) -> str:
        return frame(EventType.TASK_LEFT_BOARD, sub=sub, task_id=str(task_id))

    return [Outgoing(Topic(TopicKind.PROJECT_BOARD, project_id), left_frame, check)]


def _task(payload: Mapping[str, Any]) -> list[Outgoing]:
    task_id = uuid.UUID(payload["task_id"])
    change = payload["change"]

    def task_frame(sub: str) -> str:
        return frame(EventType.TASK_CHANGED, sub=sub, task_id=str(task_id), change=change)

    check = Check(task=task_id, old_scope=_old_scope(payload))
    return [Outgoing(Topic(TopicKind.TASK, task_id), task_frame, check)]


def _inbox(payload: Mapping[str, Any]) -> list[Outgoing]:
    user_id = uuid.UUID(payload["user_id"])

    def inbox_frame(sub: str) -> str:
        return frame(EventType.NOTIFICATIONS_CHANGED, sub=sub)

    check = Check(inbox=user_id, task=_id(payload.get("task_id")))
    return [Outgoing(Topic(TopicKind.USER, user_id), inbox_frame, check)]


def event_frames(event_type: str, payload: Mapping[str, Any]) -> list[Outgoing]:
    """The frames of one admissible hub event. `access.changed` gives none."""
    if event_type in (EventType.COLUMN_CHANGED, EventType.TASK_LEFT_BOARD):
        return _board(event_type, payload)
    if event_type == EventType.TASK_CHANGED:
        return _task(payload)
    if event_type == EventType.NOTIFICATIONS_CHANGED:
        return _inbox(payload)
    return []


def safe_event_frames(event_ref: object, event_type: str, payload: Any) -> list[Outgoing]:
    """The frames of one outbox event, or none (AC6, AC8). The hub fan-out and the late-hub drain
    use this one rule (PM-88 C, review round 4 finding 1). A payload that is not admissible or
    that does not parse gives no frame. The log holds the reference and the type only."""
    if not admissible(event_type, payload):
        logger.error("Live fan-out dropped event %s of type %s", event_ref, event_type)
        return []
    try:
        return event_frames(event_type, payload)
    except ValueError, KeyError, TypeError:
        logger.error("Live fan-out dropped event %s of type %s", event_ref, event_type)
        return []
