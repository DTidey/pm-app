"""The client frames of one hub event (DEC-45.6, spec 025 section b, packet 028).

Board topics carry `column.changed` and `task.left_board`. Packet 081: an event goes to each
board of its `boards` list, the project board and the team board (spec 065 section a). Only the
task topic carries `task.changed`. `notifications.changed` goes to the recipient's own `user`
topic only (AC-27 rule 13). `access.changed` never becomes a frame (AC-27 rule 14).

Each frame holds `type`, `sub` and the identifiers of the table in spec 028. No title, value,
count, rank, `pos` or revision (AC-27 rules 6 and 14). Each frame has its check before send: the
recipient must read the task now or in its old scope (AC-27 rule 12).

Packet 102 (spec 065 section f): a `column.changed` without a task is a change of the fields
shown on cards. It goes to the named project board, or to every watched board of its `boards`
list, as one frame for each column. Its check is the board read alone (AC-27 rule 2).
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from pm.live.checks import Check, Scope, topic_check
from pm.live.enums import EventType
from pm.live.outbox import admissible
from pm.live.protocol import frame
from pm.live.topics import Topic, TopicKind
from pm.modules.tasks.enums import WorkflowState

logger = logging.getLogger(__name__)

PROJECT_BOARD = "project"  # the `boards` value of the project board (spec 026)
TEAM_BOARD = "team"  # packet 081: the `boards` value of the team board

# Packet 102: the watched topics of one kind. The registry gives its topic index.
type Watched = Callable[[TopicKind], Iterable[Topic]]


def _nothing_watched(_kind: TopicKind) -> Iterable[Topic]:
    return ()


def only_watched(topic: Topic) -> Watched:
    """One watched topic: the drain of one closing subscription (`pm.live.access`)."""
    return lambda kind: [topic] if topic.kind is kind else []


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


def _left_scope(payload: Mapping[str, Any]) -> Scope:
    """Packet 081 (AC-27 rule 12): a `task.left_board` payload names the place that the task
    left, so its project link and its team are the old scope of the frame."""
    return Scope(_id(payload.get("project_id")), uuid.UUID(payload["team_id"]))


def _board_topics(payload: Mapping[str, Any]) -> list[Topic]:
    """The board topics of the event's `boards` list. Packet 081: the team board too."""
    topics: list[Topic] = []
    boards = payload.get("boards", [])
    project_id = _id(payload.get("project_id"))
    if PROJECT_BOARD in boards and project_id is not None:
        topics.append(Topic(TopicKind.PROJECT_BOARD, project_id))
    if TEAM_BOARD in boards:
        topics.append(Topic(TopicKind.TEAM_BOARD, uuid.UUID(payload["team_id"])))
    return topics


def _board_check(
    topic: Topic, task_id: uuid.UUID, old_scope: Scope | None, *, left: bool = False
) -> Check:
    """A project-board frame checks the project board, a team-board frame the team board
    (spec 065 section a). Both check the task now or in its old scope. A departure from a team
    board also needs that the task is not on that board for the recipient now: after a
    project-link move, a reader of the new project keeps the card, and `column.changed`
    reloads it."""
    if topic.kind is TopicKind.TEAM_BOARD:
        off_team = topic.id if left else None
        return Check(team_board=topic.id, task=task_id, old_scope=old_scope, off_team=off_team)
    return Check(board=topic.id, task=task_id, old_scope=old_scope)


def _field_topics(payload: Mapping[str, Any], watched: Watched) -> list[Topic]:
    """Packet 102 (AC-29 rule 2): the named project board, or every watched board of a kind in
    `boards`."""
    boards = payload["boards"]
    project_id = _id(payload.get("project_id"))
    if project_id is not None:
        return [Topic(TopicKind.PROJECT_BOARD, project_id)] if PROJECT_BOARD in boards else []
    topics: list[Topic] = []
    if PROJECT_BOARD in boards:
        topics += watched(TopicKind.PROJECT_BOARD)
    if TEAM_BOARD in boards:
        topics += watched(TopicKind.TEAM_BOARD)
    return topics


def _field_boards(payload: Mapping[str, Any], watched: Watched) -> list[Outgoing]:
    """Packet 102: one `column.changed` for each column of each board, so the open board
    refetches every column through the board read (DEC-29)."""
    change = payload["change"]

    def column_frame(column: str) -> Callable[[str], str]:
        return lambda sub: frame(EventType.COLUMN_CHANGED, sub=sub, column=column, change=change)

    return [
        Outgoing(topic, column_frame(state.value), topic_check(topic))
        for topic in _field_topics(payload, watched)
        for state in WorkflowState
    ]


def _board(event_type: str, payload: Mapping[str, Any], watched: Watched) -> list[Outgoing]:
    if event_type == EventType.COLUMN_CHANGED and "task_id" not in payload:
        return _field_boards(payload, watched)
    task_id = uuid.UUID(payload["task_id"])
    if event_type == EventType.COLUMN_CHANGED:
        column, change = payload["column"], payload["change"]
        old_scope = _old_scope(payload)

        def column_frame(sub: str) -> str:
            return frame(EventType.COLUMN_CHANGED, sub=sub, column=column, change=change)

        return [
            Outgoing(topic, column_frame, _board_check(topic, task_id, old_scope))
            for topic in _board_topics(payload)
        ]

    def left_frame(sub: str) -> str:
        return frame(EventType.TASK_LEFT_BOARD, sub=sub, task_id=str(task_id))

    left_scope = _left_scope(payload)
    return [
        Outgoing(topic, left_frame, _board_check(topic, task_id, left_scope, left=True))
        for topic in _board_topics(payload)
    ]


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


def event_frames(
    event_type: str, payload: Mapping[str, Any], watched: Watched = _nothing_watched
) -> list[Outgoing]:
    """The frames of one admissible hub event. `access.changed` gives none. `watched` gives the
    open board topics for a card field change (packet 102)."""
    if event_type in (EventType.COLUMN_CHANGED, EventType.TASK_LEFT_BOARD):
        return _board(event_type, payload, watched)
    if event_type == EventType.TASK_CHANGED:
        return _task(payload)
    if event_type == EventType.NOTIFICATIONS_CHANGED:
        return _inbox(payload)
    return []


def safe_event_frames(
    event_ref: object, event_type: str, payload: Any, watched: Watched = _nothing_watched
) -> list[Outgoing]:
    """The frames of one outbox event, or none (AC6, AC8). The hub fan-out and the late-hub drain
    use this one rule (PM-88 C, review round 4 finding 1). A payload that is not admissible or
    that does not parse gives no frame. The log holds the reference and the type only."""
    if not admissible(event_type, payload):
        logger.error("Live fan-out dropped event %s of type %s", event_ref, event_type)
        return []
    try:
        return event_frames(event_type, payload, watched)
    except ValueError, KeyError, TypeError:
        logger.error("Live fan-out dropped event %s of type %s", event_ref, event_type)
        return []
