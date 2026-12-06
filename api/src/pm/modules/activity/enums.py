"""Activity values shared by the table and the services. No table here (import-linter)."""

from __future__ import annotations

from enum import StrEnum


class ActivityAction(StrEnum):
    """ACT-01: the task actions that the demo slice records (packet 012)."""

    TASK_CREATED = "task.created"
    TASK_WORKFLOW_CHANGED = "task.workflow_changed"


class Audience(StrEnum):
    """ARCHITECTURE.md 5.1, `activity`: who can read an entry, evaluated at read time."""

    TASK_READERS = "task_readers"
    PROJECT_READERS = "project_readers"
    PROJECT_OWNER_AND_ADMINISTRATORS = "project_owner_and_administrators"
    ADMINISTRATORS_ONLY = "administrators_only"
