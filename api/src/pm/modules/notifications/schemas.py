"""Schemas of the notification inbox (NT-01-NT-03, AC-21), packet 031. No table here
(import-linter)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from pm.modules.notifications.enums import NotificationKind
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.schemas import UserRef


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NotificationTask(_Strict):
    """NT-02: the current label of the task, read through `visible_tasks()`. No copy is stored."""

    id: uuid.UUID
    display_id: str
    title: str


class NotificationItem(_Strict):
    """One inbox row. `actor` is the person who made the change, with the current name.
    Packet 088: `to_state` is the destination workflow state of a `status` row, from its event
    (spec 065 section c). It is null for the other kinds. No row holds comment text (NT-02)."""

    id: uuid.UUID
    kind: NotificationKind
    to_state: WorkflowState | None
    created_at: datetime
    read: bool
    actor: UserRef
    task: NotificationTask


class NotificationPage(_Strict):
    """One page, newest first (NT-03), with the total of the filter before pagination."""

    items: list[NotificationItem]
    total: int
    next_cursor: str | None


class UnreadCount(_Strict):
    """NT-01: the unread count. It counts only rows of tasks that the user can read (NT-02)."""

    unread: int
