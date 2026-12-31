"""Risk/issue values shared by the tables, the schemas and the services. No table here, so the
schemas can import it (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

from enum import StrEnum

DISPLAY_PREFIX = "RI-"  # DEC-27(7), AT-98
TITLE_MAX = 250  # DEC-62.11 (C): 01-work-management, section 12.1
DESCRIPTION_MAX = 20000
ACTION_NOTES_MAX = 10000
REASON_MAX = 500  # DEC-62.11 (C): the reason of a PUB-01 correction, withdrawal or restoration
CANDIDATE_PAGE = 20  # spec 147 section j: candidate pages of 20, as `fields.people.PAGE_SIZE`

# Spec 147 section b, Decision 2: the PUB-01 text fields and the AC-11 managed fields.
TEXT_FIELDS = ("title", "description", "action_notes")
MANAGED_FIELDS = ("kind", "status", "responsible_person_id")


class Kind(StrEnum):
    """DEC-10 (C): one common record type with a kind."""

    RISK = "risk"
    ISSUE = "issue"


class Status(StrEnum):
    """DEC-10 (C): the three statuses. The default is Open. No likelihood, impact or score."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    CLOSED = "closed"


# DEC-10, the 02 register default: Open and In Progress are unresolved.
UNRESOLVED = (Status.OPEN, Status.IN_PROGRESS)


class RevisionKind(StrEnum):
    """Spec 147 section c, "Revisions": one append-only row for each creation, correction,
    withdrawal and restoration (PUB-01). The text columns hold the text after the event."""

    CREATED = "created"
    CORRECTED = "corrected"
    WITHDRAWN = "withdrawn"
    RESTORED = "restored"


class AccessKind(StrEnum):
    """The `kind` of the `access.changed` event of a PUB-01 change (AC-25 rule 20). The payload
    names the project only, so no undo branch of the live checks needs it."""

    CORRECTED = "risk_issue.corrected"
    WITHDRAWN = "risk_issue.withdrawn"
    RESTORED = "risk_issue.restored"
