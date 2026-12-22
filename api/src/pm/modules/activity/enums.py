"""Activity values shared by the table and the services. No table here (import-linter)."""

from __future__ import annotations

from enum import StrEnum


class ActivityAction(StrEnum):
    """ACT-01: the task actions that the demo slice records (packet 012), and the edit, team and
    assignee events of packet 019, the project-link event of packet 043 and the comment event of
    packet 077. The comment event holds the comment ID only, never text (NT-02)."""

    TASK_CREATED = "task.created"
    TASK_WORKFLOW_CHANGED = "task.workflow_changed"
    TASK_EDITED = "task.edited"
    TASK_TEAM_CHANGED = "task.team_changed"
    TASK_ASSIGNEE_ADDED = "task.assignee_added"
    TASK_ASSIGNEE_REMOVED = "task.assignee_removed"
    TASK_PROJECT_CHANGED = "task.project_changed"
    TASK_COMMENT_ADDED = "task.comment_added"


# Packet 084 (spec 065 sections d and i): migration 0012 allows these actions. Their writers come
# with packet I3-12, so they are not ActivityAction members yet.
RESERVED_ACTIONS = ("task.custom_values_changed", "task.custom_values_removed")


class Audience(StrEnum):
    """ARCHITECTURE.md 5.1, `activity`: who can read an entry, evaluated at read time."""

    TASK_READERS = "task_readers"
    PROJECT_READERS = "project_readers"
    PROJECT_OWNER_AND_ADMINISTRATORS = "project_owner_and_administrators"
    ADMINISTRATORS_ONLY = "administrators_only"
