"""Comment values shared by the table, the schemas and the services. No table here, so the schemas
can import it (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

COMMENT_BODY_MAX = 10000  # DEC-52.13 (C): 01-work-management, section 12.1
PREVIEW_COMMENTS_MAX = 200  # the comments of one project-link preview, oldest first (MAX_LIMIT)

# Spec 065 section b: hide and unhide write an administrator audit row (`write_audit()`).
HIDDEN_ACTION = "comment.hidden"
UNHIDDEN_ACTION = "comment.unhidden"
