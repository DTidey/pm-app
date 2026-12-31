"""Progress update values shared by the tables, the schemas and the services. No table here, so
the schemas can import it (import-linter, ARCHITECTURE.md 4.5)."""

from __future__ import annotations

from enum import StrEnum

UPDATE_BODY_MAX = 10000  # DEC-62.11 (C): 01-work-management, section 12.1
REASON_MAX = 500  # DEC-62.11 (C): the reason of a PUB-01 correction, withdrawal or restoration


class RevisionKind(StrEnum):
    """Spec 147 section c, "Revisions": one append-only row for each publication, correction,
    withdrawal and restoration (PUB-01). `body` is the text after the event."""

    PUBLISHED = "published"
    CORRECTED = "corrected"
    WITHDRAWN = "withdrawn"
    RESTORED = "restored"


class AccessKind(StrEnum):
    """The `kind` of the `access.changed` event of a PUB-01 change (AC-25 rule 20). The payload
    names the project only (spec 147 section d), so no undo branch of the live checks needs it."""

    CORRECTED = "progress_update.corrected"
    WITHDRAWN = "progress_update.withdrawn"
    RESTORED = "progress_update.restored"
