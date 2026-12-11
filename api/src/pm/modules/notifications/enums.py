"""Notification values shared by the routes, the schemas and the services. No table here
(import-linter)."""

from __future__ import annotations

from enum import StrEnum


class InboxState(StrEnum):
    """NT-03: the unread and all filters of the inbox."""

    UNREAD = "unread"
    ALL = "all"


class NotificationKind(StrEnum):
    """NT-01: the kind of a notification. Packet 019 writes assignment notifications only
    (DEC-42). Status and comment notifications come in Increment 3."""

    ASSIGNMENT = "assignment"
