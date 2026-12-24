"""Outbox values shared by the table and the services. No table here (import-linter)."""

from __future__ import annotations

from enum import StrEnum


class EventType(StrEnum):
    """Spec 025, sections b and c (DEC-45.6). `task.left_board` has no Increment 2 writer, but the
    table allows it so that packet 028 needs no migration. `access.changed` never leaves the
    server (AC-27 rule 14)."""

    COLUMN_CHANGED = "column.changed"
    TASK_LEFT_BOARD = "task.left_board"
    TASK_CHANGED = "task.changed"
    NOTIFICATIONS_CHANGED = "notifications.changed"
    ACCESS_CHANGED = "access.changed"


class Change(StrEnum):
    """The coarse change type (ARCHITECTURE.md 6.1, P). Only the values that a write uses now."""

    CREATED = "created"
    DETAIL = "detail"
    WORKFLOW = "workflow"
    SCOPE = "scope"
    ORDER = "order"
    COMMENTS = "comments"  # packet 077: a comment add, edit, hide or unhide (spec 065 section b)
    FIELDS = "fields"  # packet 102: the fields shown on cards changed (spec 065 section f)


class Channel(StrEnum):
    """The PostgreSQL `NOTIFY` channels that the hub listens on (spec 025, sections c and d)."""

    OUTBOX = "outbox"
    DISCLOSURE_CHANGED = "disclosure_changed"
    SESSION_ENDED = "session_ended"
