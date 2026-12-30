"""Request and response schemas of the progress updates module (packet 155, spec 147 section c).

A body is plain text of at most 10,000 characters that is not blank. A reason is plain text of at
most 500 characters that is not blank (DEC-62.11). The server never truncates text. Requests
refuse extra fields, so a caller cannot set the author, the publication time or the revision
(PUB-02: no backdating).
"""

from __future__ import annotations

import datetime
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from pm.common.text import StorableText
from pm.modules.progress_updates.enums import REASON_MAX, UPDATE_BODY_MAX, RevisionKind
from pm.modules.tasks.schemas import UserRef, nonblank


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Body = Annotated[
    StorableText, Field(min_length=1, max_length=UPDATE_BODY_MAX), AfterValidator(nonblank)
]
Reason = Annotated[
    StorableText, Field(min_length=1, max_length=REASON_MAX), AfterValidator(nonblank)
]


class UpdatePublish(_Strict):
    """`POST /api/v1/projects/{project_id}/updates`: a new update."""

    body: Body


class UpdateCorrection(_Strict):
    """`POST /api/v1/progress-updates/{update_id}/correct`, with `If-Match` (PUB-01)."""

    body: Body
    reason: Reason


class UpdateReason(_Strict):
    """The reason of a withdrawal (with `If-Match`) or a restoration (PUB-01)."""

    reason: Reason


class Withdrawal(_Strict):
    """AC-20: the last withdrawal of a withdrawn update. Administrators only."""

    withdrawn_at: datetime.datetime
    withdrawn_by: UserRef
    reason: str | None


class UpdateView(_Strict):
    """One update as the reader may see it (PUB-01, AC-20).

    An ordinary reader gets published updates only. `edited_at` is the "Edited" marker of a
    correction. `progress_published_at` is the progress date (PUB-02). `revision` is the `ETag`.
    `withdrawn` and `withdrawal` are true and set only in the administrator list."""

    id: uuid.UUID
    project_id: uuid.UUID
    author: UserRef
    progress_published_at: datetime.datetime
    edited_at: datetime.datetime | None
    body: str
    revision: int
    withdrawn: bool
    withdrawal: Withdrawal | None


class UpdatePage(_Strict):
    """Newest `progress_published_at` first, then the newest ID. `total` counts the listed set:
    published updates only, or every update in the administrator list."""

    items: list[UpdateView]
    total: int
    next_cursor: str | None


class RevisionView(_Strict):
    """One revision of an update (PUB-01, AC-20). Administrators only."""

    id: uuid.UUID
    kind: RevisionKind
    body: str
    reason: str | None
    actor: UserRef
    occurred_at: datetime.datetime


class RevisionPage(_Strict):
    """Oldest first."""

    items: list[RevisionView]
    total: int
    next_cursor: str | None
