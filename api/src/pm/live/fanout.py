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

Packet 110 (DEC-52.14, spec 065 section g): a `field.values_changed` event of a CF-10 job gives
one `column.changed` for each group on its project board and its team board, and one
`task.changed` for each open task page of a changed task. Each frame checks the originating scope
of the group and current access to its tasks, both (round 8). `field.change_requested` gives no
frame.

Packet 153 (spec 147 section h): `project.changed` gives `project.changed {sub, project_id,
change}` on the `project:` topic. Its `changed_keys` never reach a client: they stay in the check,
so a Portfolio viewer skips a change of "Contributors only" fields alone (AC-27 rule 9). A project
board event that changes the column totals also gives `project.changed {change: counts}` on the
page of its project, with no task data (AT-85). Both check the project page read.

Packet 166 (spec 147 section h): `project.archive_changed` gives `project.changed {change:
archive}` on the page of its project. The hub resolver expands the row into the board and task page
events before the fan-out (`pm.live.project_archive`).
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from pm.live.checks import Check, Scope, TaskIds, topic_check
from pm.live.enums import Change, EventType
from pm.live.outbox import admissible
from pm.live.protocol import frame
from pm.live.topics import Topic, TopicKind
from pm.modules.tasks.enums import WorkflowState

logger = logging.getLogger(__name__)

PROJECT_BOARD = "project"  # the `boards` value of the project board (spec 026)
TEAM_BOARD = "team"  # packet 081: the `boards` value of the team board
# Packet 153 (spec 147 section h): the `column.changed` changes that alter the column totals of a
# project page. `task.left_board` alters them too. Packet 157 (I4-12a): a task restore too
COUNT_CHANGES = frozenset({Change.CREATED, Change.WORKFLOW, Change.SCOPE, Change.ARCHIVE})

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


def _page_frame(project_id: uuid.UUID, change: Change) -> Callable[[str], str]:
    """Packet 153: `project.changed {sub, project_id, change}`. No key, value or count."""
    return lambda sub: frame(
        EventType.PROJECT_CHANGED, sub=sub, project_id=str(project_id), change=change.value
    )


def _counts(event_type: str, payload: Mapping[str, Any]) -> list[Outgoing]:
    """Packet 153 (AT-85): a project board event that changes the column totals gives one counts
    frame to the page of its project. The frame names no task (AC-27 rule 9)."""
    project_id = _id(payload.get("project_id"))
    if project_id is None or PROJECT_BOARD not in payload.get("boards", []):
        return []
    if event_type == EventType.COLUMN_CHANGED and payload["change"] not in COUNT_CHANGES:
        return []
    topic = Topic(TopicKind.PROJECT, project_id)
    return [Outgoing(topic, _page_frame(project_id, Change.COUNTS), topic_check(topic))]


def _project_page(payload: Mapping[str, Any]) -> list[Outgoing]:
    """Packet 153: the frame of a `project.changed` row. The keys go to the check only."""
    project_id = uuid.UUID(payload["project_id"])
    change = Change(payload["change"])
    keys = payload.get("changed_keys", [])
    if not isinstance(keys, list) or not all(isinstance(key, str) for key in keys):
        raise TypeError("changed_keys must be a list of keys")
    check = Check(project=project_id, keys=tuple(keys))
    return [Outgoing(Topic(TopicKind.PROJECT, project_id), _page_frame(project_id, change), check)]


def _archive_page(payload: Mapping[str, Any]) -> list[Outgoing]:
    """Packet 166 (spec 147 section h): `project.changed {change: archive}` on the project page.
    The hub resolver (`pm.live.project_archive`) gives the board and task page events."""
    # Each field is type-checked before use: `uuid.UUID()` of a number raises AttributeError,
    # which `safe_event_frames()` does not catch
    if not isinstance(payload["archived"], bool) or not isinstance(payload["project_id"], str):
        raise TypeError("archived must be a flag and project_id a text")
    project_id = uuid.UUID(payload["project_id"])
    topic = Topic(TopicKind.PROJECT, project_id)
    return [Outgoing(topic, _page_frame(project_id, Change.ARCHIVE), topic_check(topic))]


def _board(event_type: str, payload: Mapping[str, Any], watched: Watched) -> list[Outgoing]:
    if event_type == EventType.COLUMN_CHANGED and "task_id" not in payload:
        return _field_boards(payload, watched)
    return _task_boards(event_type, payload) + _counts(event_type, payload)


def _task_boards(event_type: str, payload: Mapping[str, Any]) -> list[Outgoing]:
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


def _group_scope(group: Mapping[str, Any]) -> Scope:
    return Scope(_id(group["project_id"]), uuid.UUID(group["team_id"]))


def _field_values(payload: Mapping[str, Any], watched: Watched) -> list[Outgoing]:
    """Packet 110: the frames of one CF-10 job. The change of a value is a detail change."""
    change = Change.DETAIL.value
    outgoing: list[Outgoing] = []
    scopes: dict[uuid.UUID, Scope] = {}
    for group in payload["groups"]:
        scope = _group_scope(group)
        tasks = tuple(uuid.UUID(task_id) for task_id in group["tasks"])
        ids = TaskIds.of(tasks)  # packet 116: one compact copy that the board checks share
        column = str(group["column"])
        for task_id in tasks:
            scopes[task_id] = scope

        def column_frame(sub: str, column: str = column) -> str:
            return frame(EventType.COLUMN_CHANGED, sub=sub, column=column, change=change)

        topics = [Topic(TopicKind.TEAM_BOARD, scope.team_id)]
        if scope.project_id is not None:
            topics.insert(0, Topic(TopicKind.PROJECT_BOARD, scope.project_id))
        for topic in topics:
            check = _board_frame_check(topic, ids, scope)
            outgoing.append(Outgoing(topic, column_frame, check))
    for topic in watched(TopicKind.TASK):
        scope_of = scopes.get(topic.id)
        if scope_of is None:
            continue

        def task_frame(sub: str, task_id: uuid.UUID = topic.id) -> str:
            return frame(EventType.TASK_CHANGED, sub=sub, task_id=str(task_id), change=change)

        check = Check(changed=TaskIds.of((topic.id,)), change_scope=scope_of)
        outgoing.append(Outgoing(topic, task_frame, check))
    return outgoing


def _board_frame_check(topic: Topic, tasks: TaskIds, scope: Scope) -> Check:
    if topic.kind is TopicKind.TEAM_BOARD:
        return Check(team_board=topic.id, changed=tasks, change_scope=scope)
    return Check(board=topic.id, changed=tasks, change_scope=scope)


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
    if event_type == EventType.FIELD_VALUES_CHANGED:
        return _field_values(payload, watched)
    if event_type == EventType.PROJECT_CHANGED:
        return _project_page(payload)
    if event_type == EventType.PROJECT_ARCHIVE_CHANGED:
        return _archive_page(payload)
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
