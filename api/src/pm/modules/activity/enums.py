"""Activity values shared by the table and the services. No table here (import-linter)."""

from __future__ import annotations

from enum import StrEnum


class ActivityAction(StrEnum):
    """ACT-01: the task actions that the demo slice records (packet 012), and the edit, team and
    assignee events of packet 019, the project-link event of packet 043 and the comment event of
    packet 077. The comment event holds the comment ID only, never text (NT-02). Packet 087: the
    bulk assignee replacement (spec 065 section e, migration 0013)."""

    TASK_CREATED = "task.created"
    TASK_WORKFLOW_CHANGED = "task.workflow_changed"
    TASK_EDITED = "task.edited"
    TASK_TEAM_CHANGED = "task.team_changed"
    TASK_ASSIGNEE_ADDED = "task.assignee_added"
    TASK_ASSIGNEE_REMOVED = "task.assignee_removed"
    TASK_PROJECT_CHANGED = "task.project_changed"
    TASK_COMMENT_ADDED = "task.comment_added"
    # Packet 086 (spec 065 section d, CF-12, CF-17): migration 0012 allows them (packet 084).
    TASK_CUSTOM_VALUES_CHANGED = "task.custom_values_changed"
    TASK_CUSTOM_VALUES_REMOVED = "task.custom_values_removed"
    TASK_ASSIGNEE_REPLACED = "task.assignee_replaced"  # packet 087, migration 0013
    # Packet 150 (spec 147 sections a and g, DEC-62.12, migration 0016): the project history.
    # Audience `project_owner_and_administrators`. The details hold key names, never text.
    PROJECT_EDITED = "project.edited"
    PROJECT_LIFECYCLE_CHANGED = "project.lifecycle_changed"
    # Packet 154 (PR-05, migration 0017): the rating and its reason. PR-05 keeps the reason in the
    # entry. The audience is the owner and administrators, as above.
    PROJECT_RAG_CHANGED = "project.rag_changed"
    # Packet 157 (ACT-01, spec 147 section e, migration 0019): a task archive and a restore.
    # Audience `task_readers`. The details are empty.
    TASK_ARCHIVED = "task.archived"
    TASK_RESTORED = "task.restored"
    # Packet 159 (spec 147 sections b and g, migration 0021): the risk/issue history. Audience
    # `project_owner_and_administrators`. The details hold names, kinds, statuses and user IDs,
    # never text or a reason.
    RISK_ISSUE_CREATED = "risk_issue.created"
    RISK_ISSUE_EDITED = "risk_issue.edited"  # a managed edit (AC-11)
    RISK_ISSUE_CORRECTED = "risk_issue.corrected"  # a PUB-01 correction
    RISK_ISSUE_WITHDRAWN = "risk_issue.withdrawn"
    RISK_ISSUE_RESTORED = "risk_issue.restored"
    # Packet 158 (spec 147 section d, DEC-62.12, migration 0020): the grant and visibility changes.
    # The details hold IDs and visibility values only. I4-10 writes `project.owner_changed`.
    PROJECT_GRANT_ADDED = "project.grant_added"
    PROJECT_GRANT_REMOVED = "project.grant_removed"
    PROJECT_VISIBILITY_CHANGED = "project.visibility_changed"
    PROJECT_OWNER_CHANGED = "project.owner_changed"
    # Packet 166 (spec 147 section e, DEC-62.12, migration 0022): a project archive and a restore.
    # Audience `project_owner_and_administrators`. The details are empty.
    PROJECT_ARCHIVED = "project.archived"
    PROJECT_RESTORED = "project.restored"
    # Packet 168 (spec 147 section f, CF-12, migration 0023): one entry for each changed custom
    # value of a project or a risk/issue. Long text holds no old or new text.
    PROJECT_CUSTOM_VALUES_CHANGED = "project.custom_values_changed"
    RISK_ISSUE_CUSTOM_VALUES_CHANGED = "risk_issue.custom_values_changed"


class Audience(StrEnum):
    """ARCHITECTURE.md 5.1, `activity`: who can read an entry, evaluated at read time."""

    TASK_READERS = "task_readers"
    PROJECT_READERS = "project_readers"
    PROJECT_OWNER_AND_ADMINISTRATORS = "project_owner_and_administrators"
    ADMINISTRATORS_ONLY = "administrators_only"
