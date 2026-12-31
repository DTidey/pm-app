"""Project values shared by the table, the schemas and the policy. No table here, so the
schemas can import it (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

from enum import StrEnum


class Visibility(StrEnum):
    """AC-03: organisation-visible by default, or restricted to grants."""

    ORGANISATION = "organisation"
    RESTRICTED = "restricted"


class LifecycleStatus(StrEnum):
    """PR-02 manual project status. The default is Planned (DEC-04)."""

    PLANNED = "planned"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ArchiveScope(StrEnum):
    """D-06 (P): the archive scope of a list. The default is unarchived only."""

    UNARCHIVED_ONLY = "unarchived_only"
    INCLUDE_ARCHIVED = "include_archived"
    ARCHIVED_ONLY = "archived_only"


DISPLAY_PREFIX = "P-"  # DEC-26, DEC-27(7)
PROJECT_NAME_MAX = 200  # 01-work-management, section 12.1


class Priority(StrEnum):
    """PR-02 project priority. The default is Medium (DEC-04)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class RagRating(StrEnum):
    """PR-02, PR-05 (C, DEC-22): the manual RAG rating. `not_rated` is the API value of a null
    `project.rag`. A new project is Not rated (DEC-62.11)."""

    RED = "red"
    AMBER = "amber"
    GREEN = "green"
    NOT_RATED = "not_rated"


RAG_COLOURS = (RagRating.RED, RagRating.AMBER, RagRating.GREEN)  # the stored values
RAG_REASON_MAX = 500  # PR-02 (C, DEC-62.11)


class GranteeKind(StrEnum):
    """Packet 158 (spec 147 section d): the grantee of a grant and the kind of a candidate page."""

    USER = "user"
    TEAM = "team"
