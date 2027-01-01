"""Request and response schemas of the risks/issues module (packet 159, spec 147 section b).

DEC-10 (C): the kind and a nonblank title are required, the default status is Open. DEC-62.11
(C): title at most 250 characters, description 20,000, action notes 10,000, reason 500. The
server never truncates text. Requests refuse extra fields, so a caller cannot set the project,
the display number, the revision or a withdrawal.

Decision 2 (DEC-62.2): a PATCH with text fields is a PUB-01 correction and needs a reason. A
PATCH with managed fields is a managed edit and takes no reason. A PATCH with both is refused
with `422 correction_with_managed_edit` by the route, after these checks.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.fields.schemas import CustomValueChange, RecordFieldValue
from pm.modules.risks_issues.enums import (
    ACTION_NOTES_MAX,
    DESCRIPTION_MAX,
    MANAGED_FIELDS,
    REASON_MAX,
    TEXT_FIELDS,
    TITLE_MAX,
    Kind,
    RevisionKind,
    Status,
)
from pm.modules.tasks.schemas import CustomValues, UserRef, nonblank


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Title = Annotated[StorableText, Field(min_length=1, max_length=TITLE_MAX), AfterValidator(nonblank)]
Description = Annotated[StorableText, Field(max_length=DESCRIPTION_MAX)]
ActionNotes = Annotated[StorableText, Field(max_length=ACTION_NOTES_MAX)]
Reason = Annotated[
    StorableText, Field(min_length=1, max_length=REASON_MAX), AfterValidator(nonblank)
]


class RiskIssueCreate(_Strict):
    """`POST /api/v1/projects/{project_id}/risks-issues` (DEC-10)."""

    kind: Kind
    title: Title
    description: Description | None = None
    status: Status = Status.OPEN
    responsible_person_id: uuid.UUID | None = None
    action_notes: ActionNotes | None = None
    # Packet 168 (CF-02, CF-05): values of organisation risk/issue fields and of the project
    # custom fields on risks/issues of the project. Each active required field needs a value.
    custom_values: CustomValues | None = None


class RiskIssuePatch(_Strict):
    """`PATCH /api/v1/risks-issues/{risk_issue_id}` with `If-Match`. Only the named fields change.
    Null clears the description, the action notes or the responsible person."""

    kind: Kind | None = None
    status: Status | None = None
    responsible_person_id: uuid.UUID | None = None
    title: Title | None = None
    description: Description | None = None
    action_notes: ActionNotes | None = None
    reason: Reason | None = None
    # Packet 168 (spec 147 section b, Decision 2): custom values are a managed edit. Only the
    # named keys change, and null clears one key.
    custom_values: CustomValues | None = None

    @property
    def text_fields(self) -> list[str]:
        return [name for name in TEXT_FIELDS if name in self.model_fields_set]

    @property
    def managed_fields(self) -> list[str]:
        return [name for name in MANAGED_FIELDS if name in self.model_fields_set]

    @property
    def managed_edit(self) -> bool:
        """Packet 168: managed fields or custom values."""
        return bool(self.managed_fields) or "custom_values" in self.model_fields_set

    @model_validator(mode="after")
    def _shape(self) -> Self:
        """No null for a required field. A correction needs a reason, a managed edit takes none.
        A body with both kinds of field passes here, and the route refuses it."""
        for name in ("kind", "status", "title", "reason", "custom_values"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")
        text, managed = self.text_fields, self.managed_edit
        if text and managed:
            return self
        if not text and not managed:
            raise ValueError("name at least one field")
        if text and self.reason is None:
            raise ValueError("a text correction needs a reason")
        if managed and "reason" in self.model_fields_set:
            raise ValueError("a managed edit takes no reason")
        return self


class RiskIssueReason(_Strict):
    """The reason of a withdrawal (with `If-Match`) or a restoration (PUB-01)."""

    reason: Reason


class ResponsiblePerson(_Strict):
    """DEC-10: the responsible person. `active` is false for a suspended user, shown as "No longer
    active" (spec 147 section b). The user stays stored."""

    id: uuid.UUID
    name: str
    active: bool


class Withdrawal(_Strict):
    """AC-20: the last withdrawal of a withdrawn risk/issue. Administrators only."""

    withdrawn_at: datetime.datetime
    withdrawn_by: UserRef
    reason: str | None


class RiskIssueView(_Strict):
    """One risk/issue as its reader can see it (PUB-01, AC-20). `edited_at` is the "Edited" marker
    of a correction. `revision` is the `ETag`. `withdrawn` and `withdrawal` are true and set only
    for administrators."""

    id: uuid.UUID
    project_id: uuid.UUID
    display_id: str
    kind: Kind
    title: str
    description: str | None
    status: Status
    responsible_person: ResponsiblePerson | None
    action_notes: str | None
    edited_at: datetime.datetime | None
    created_at: datetime.datetime
    created_by: UserRef
    updated_at: datetime.datetime
    revision: int
    withdrawn: bool
    withdrawal: Withdrawal | None
    # Packet 168 (spec 147 section f, AT-76, Decision 17 A): the readable active fields with their
    # values. A "Contributors only" field is absent for a Portfolio viewer (AC-25 rule 10).
    custom_values: list[RecordFieldValue] = []


class RiskIssuePage(_Strict):
    """Newest display number first. `total` counts the listed set."""

    items: list[RiskIssueView]
    total: int
    next_cursor: str | None


class RevisionView(_Strict):
    """One revision of a risk/issue (PUB-01, AC-20): the text after the event. Administrators
    only."""

    id: uuid.UUID
    kind: RevisionKind
    title: str
    description: str | None
    action_notes: str | None
    reason: str | None
    actor: UserRef
    occurred_at: datetime.datetime


class RevisionPage(_Strict):
    """Oldest first."""

    items: list[RevisionView]
    total: int
    next_cursor: str | None


class ValueChange(_Strict):
    """The old and the new kind or status of a managed edit."""

    from_value: str
    to_value: str


class PersonChange(_Strict):
    """The old and the new responsible person of a managed edit. None: no person."""

    from_person: ResponsiblePerson | None
    to_person: ResponsiblePerson | None


class _HistoryEntry(_Strict):
    id: uuid.UUID
    occurred_at: datetime.datetime
    actor: UserRef


class CreatedEntry(_HistoryEntry):
    action: Literal["risk_issue.created"]
    kind: Kind
    status: Status
    responsible_person: ResponsiblePerson | None


class EditedEntry(_HistoryEntry):
    """A managed edit (AC-11): the changed managed fields with their old and new values."""

    action: Literal["risk_issue.edited"]
    fields: list[str]
    kind: ValueChange | None
    status: ValueChange | None
    responsible_person: PersonChange | None


class CorrectedEntry(_HistoryEntry):
    """A PUB-01 correction: the names of the corrected text fields, never the text or the reason.
    Administrators read the text and the reason in the revisions (AC-20)."""

    action: Literal["risk_issue.corrected"]
    fields: list[str]


class CustomValuesChangedEntry(_HistoryEntry):
    """Packet 168 (CF-12): one changed custom value of the risk/issue."""

    action: Literal["risk_issue.custom_values_changed"]
    change: CustomValueChange


class WithdrawnEntry(_HistoryEntry):
    action: Literal["risk_issue.withdrawn"]


class RestoredEntry(_HistoryEntry):
    action: Literal["risk_issue.restored"]


HistoryEntry = Annotated[
    CreatedEntry
    | EditedEntry
    | CorrectedEntry
    | WithdrawnEntry
    | RestoredEntry
    | CustomValuesChangedEntry,
    Field(discriminator="action"),
]


class HistoryPage(_Strict):
    """CF-12, AC-10 note 6: the history of one risk/issue, newest first. Only the current owner
    with the Contributor role and administrators read it."""

    items: list[HistoryEntry]
    total: int
    next_cursor: str | None


class Candidate(_Strict):
    """Spec 147 section b: the user ID and the name only."""

    id: uuid.UUID
    name: str


class CandidatePage(_Strict):
    """Pages of 20 in name order. No total, as the people search (AC-26 rule 2)."""

    items: list[Candidate]
    next_cursor: str | None
