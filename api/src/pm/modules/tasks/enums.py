"""Task values shared by the table, the schemas and the policy. No table here, so the schemas
can import it (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

from enum import StrEnum


class WorkflowState(StrEnum):
    """SC-04 and KB-01: the four columns of every board, in board order. New tasks start in To Do
    (DEC-04)."""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"


DISPLAY_PREFIX = "T-"  # DEC-26
TASK_TITLE_MAX = 250  # 01-work-management, section 12.1 (P)
DESCRIPTION_MAX = 20000  # 01-work-management, section 12.1 (P), projects and tasks
ASSIGNEES_MAX = 100  # packet 045: the assignees of one create request (P, the BK-01 bound)


class Board(StrEnum):
    """ARCHITECTURE.md 5.3: each board has its own manual order (KX-04)."""

    PROJECT = "project"
    TEAM = "team"
