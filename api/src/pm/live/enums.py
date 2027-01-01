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
    # Packet 110 (spec 065 sections g and i): a CF-10 change request for the relay jobs consumer.
    # It never becomes a frame.
    FIELD_CHANGE_REQUESTED = "field.change_requested"
    # Packet 110 (DEC-52.14): the grouped event of one CF-10 job. The hub expands it.
    FIELD_VALUES_CHANGED = "field.values_changed"
    # Packet 150 (spec 147 section h): a project page change. Packet 153: its frame goes to the
    # `project:` topic.
    PROJECT_CHANGED = "project.changed"
    # Packet 166 (spec 147 section h, Decision 8): one row for a project archive or restore. The
    # hub finds the open views of the project by query and expands it (`pm.live.project_archive`)
    PROJECT_ARCHIVE_CHANGED = "project.archive_changed"


class Change(StrEnum):
    """The coarse change type (ARCHITECTURE.md 6.1, P). Only the values that a write uses now."""

    CREATED = "created"
    DETAIL = "detail"
    WORKFLOW = "workflow"
    SCOPE = "scope"
    ORDER = "order"
    COMMENTS = "comments"  # packet 077: a comment add, edit, hide or unhide (spec 065 section b)
    FIELDS = "fields"  # packet 102: the fields shown on cards changed (spec 065 section f)
    # Packet 153 (spec 147 section h): the task counts of a project page changed. No write uses
    # it: the hub maps the project board events to it
    COUNTS = "counts"
    # Packet 155 (spec 147 sections c and h): a progress update was published, corrected or
    # restored. The frame holds no text (AC-27 rule 6)
    UPDATES = "updates"
    # Packet 155 (AC-27 rule 11, AT-87): a progress update was withdrawn. The frame holds no text
    WITHDRAWN = "withdrawn"
    # Packet 157 (spec 147 section h, P ARCHITECTURE.md 6.1): a task archive or restore. Board
    # events of a restore, and the task page event of both.
    ARCHIVE = "archive"
    # Packet 159 (spec 147 sections b and h): a risk/issue was created, edited, corrected or
    # restored. A withdrawal writes `withdrawn`. The frame holds no text (AC-27 rule 6)
    RISKS_ISSUES = "risks_issues"


class Channel(StrEnum):
    """The PostgreSQL `NOTIFY` channels that the hub listens on (spec 025, sections c and d)."""

    OUTBOX = "outbox"
    DISCLOSURE_CHANGED = "disclosure_changed"
    SESSION_ENDED = "session_ended"
