"""The hub resolver of `project.archive_changed` (packet 166, spec 147 section h, Decision 8).

A project archive or restore writes one outbox row with the project ID and the new flag, whatever
the number of tasks (DEC-37.10). The hub finds the open views of the project by query, once for
each outbox read, before the team board screen (`pm.live.team_screen`):
- the project board of the project
- the team boards that show a task of the project
- the task pages of its tasks.

It expands the row into the task events of these views, so each frame keeps the check and the
screen of its own event type:
- archive (C, DEC-29.1, ARCHITECTURE.md 6.3): `task.left_board` for each task with a clear own
  flag on a watched board, and `task.changed {archive}` for each watched task page
- restore (New, spec 147 section h): `column.changed {archive}` in the place of `task.left_board`.
Only tasks whose own flag is clear leave or enter a board (D-04, AT-25, AT-26). Every task page of
the project changes, because its D-06 labels change.

The row itself gives `project.changed {change: archive}` on the project page (`pm.live.fanout`).

AC-27 rule 7: the query reads the tasks without an actor. Each expanded frame then passes the team
board screen and the check before send of its own recipient (DEC-29.3), so a watcher who cannot
read a task gets no frame of it. AC-27 rule 18: a database error of the query takes the reconnect
path of the hub batch hook, and the read after the reconnect gives the same row again. A row
that does not parse expands to nothing, with one log line, and the other rows still resolve.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.live.enums import Change, EventType
from pm.live.hub import HubEvent
from pm.live.outbox import admissible, boards
from pm.live.topics import Topic, TopicIndex, TopicKind
from pm.modules.tasks.models import task

logger = logging.getLogger(__name__)


def _parse(payload: Mapping[str, Any]) -> tuple[uuid.UUID, bool]:
    """The project ID and the new flag of one row. Each field is type-checked before use: the
    row must be admissible, `project_id` a UUID text and `archived` a boolean. Raise ValueError,
    KeyError or TypeError otherwise."""
    if not admissible(EventType.PROJECT_ARCHIVE_CHANGED, payload):
        raise ValueError("not admissible")
    project_id, archived = payload["project_id"], payload["archived"]
    if not isinstance(project_id, str) or not isinstance(archived, bool):
        raise TypeError("project_id must be text and archived a flag")
    return uuid.UUID(project_id), archived


def _ids(topics: list[Topic]) -> set[uuid.UUID]:
    return {topic.id for topic in topics}


class ProjectArchiveResolver:
    """The expanded events of the `project.archive_changed` rows of the current outbox read."""

    def __init__(self, engine: AsyncEngine, topics: TopicIndex) -> None:
        self._engine = engine
        self._topics = topics
        self._expanded: dict[uuid.UUID, list[HubEvent]] = {}
        self.queries = 0  # the resolve queries, for the tests

    async def prepare(self, events: Sequence[HubEvent]) -> None:
        """The hub batch hook: resolve every archive row of the read. A row that does not parse
        expands to nothing, with one log line, and the other rows still resolve. A database error
        takes the reconnect path of the hub."""
        self._expanded = {}
        for event in events:
            if event.event_type != EventType.PROJECT_ARCHIVE_CHANGED:
                continue
            try:
                project_id, archived = _parse(event.payload)
            except ValueError, KeyError, TypeError:
                # The ID and the type only, never a payload value (the log rule of the hub)
                logger.error("Live archive resolver skipped event %s of type %s",
                             event.event_id, event.event_type)  # fmt: skip
                continue
            self._expanded[event.event_id] = await self._resolve(
                event.event_id, project_id, archived
            )

    def expand(self, event: HubEvent) -> list[HubEvent]:
        """The event, then its expanded task events. Another event stays as it is."""
        if event.event_type != EventType.PROJECT_ARCHIVE_CHANGED:
            return [event]
        return [event, *self._expanded.get(event.event_id, [])]

    def expand_all(self, events: Sequence[HubEvent]) -> list[HubEvent]:
        return [item for event in events for item in self.expand(event)]

    def _wanted(self, project_id: uuid.UUID) -> ColumnElement[bool] | None:
        """The tasks of the open views: a watched project board or team board shows the tasks
        whose own flag is clear, and a watched task page shows its task in every state. None:
        no open view can show a task of the project."""
        parts: list[ColumnElement[bool]] = []
        board = Topic(TopicKind.PROJECT_BOARD, project_id)
        teams = _ids(self._topics.watched(TopicKind.TEAM_BOARD))
        if board in self._topics.watched(TopicKind.PROJECT_BOARD):
            parts.append(task.c.archived.is_(False))
        elif teams:
            parts.append(task.c.archived.is_(False) & task.c.team_id.in_(teams))
        pages = _ids(self._topics.watched(TopicKind.TASK))
        if pages:
            parts.append(task.c.id.in_(pages))
        return or_(*parts) if parts else None

    async def _resolve(
        self, event_id: uuid.UUID, project_id: uuid.UUID, archived: bool
    ) -> list[HubEvent]:
        wanted = self._wanted(project_id)
        if wanted is None:
            return []
        columns = (task.c.id, task.c.team_id, task.c.workflow_state, task.c.archived)
        statement = (
            select(*columns).where(task.c.project_id == project_id, wanted).order_by(task.c.id)
        )
        async with self._engine.connect() as connection:
            self.queries += 1
            rows = (await connection.execute(statement)).all()
        pages = _ids(self._topics.watched(TopicKind.TASK))
        return _events(event_id, project_id, archived, rows, pages)


def _events(
    event_id: uuid.UUID,
    project_id: uuid.UUID,
    archived: bool,
    rows: Sequence[Any],
    pages: set[uuid.UUID],
) -> list[HubEvent]:
    expanded: list[HubEvent] = []
    for row in rows:
        scope: Mapping[str, Any] = {
            "task_id": str(row.id),
            "project_id": str(project_id),
            "team_id": str(row.team_id),
        }
        if not row.archived:
            expanded.append(_board_event(event_id, scope, archived, row.workflow_state))
        if row.id in pages:
            payload = {**scope, "change": Change.ARCHIVE.value, "fields": []}
            expanded.append(HubEvent(event_id, EventType.TASK_CHANGED.value, payload))
    return expanded


def _board_event(
    event_id: uuid.UUID, scope: Mapping[str, Any], archived: bool, column: str
) -> HubEvent:
    on = boards(uuid.UUID(scope["project_id"]))
    if archived:
        return HubEvent(event_id, EventType.TASK_LEFT_BOARD.value, {**scope, "boards": on})
    payload = {**scope, "boards": on, "column": column, "change": Change.ARCHIVE.value}
    return HubEvent(event_id, EventType.COLUMN_CHANGED.value, payload)
