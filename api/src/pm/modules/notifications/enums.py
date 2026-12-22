"""Notification values shared by the routes, the schemas and the services. No table here
(import-linter)."""

from __future__ import annotations

from enum import StrEnum


class InboxState(StrEnum):
    """NT-03: the unread and all filters of the inbox."""

    UNREAD = "unread"
    ALL = "all"


class NotificationKind(StrEnum):
    """NT-01: the kind of a notification. Packet 019 writes assignment notifications. Packet 088
    (DEC-42.3, spec 065 section c) adds the workflow-state change and the new comment."""

    ASSIGNMENT = "assignment"
    STATUS = "status"
    COMMENT = "comment"
