"""Request and response schemas of the comments module (packet 077, spec 065 section b).

A comment body is plain text of at most 10,000 characters that is not blank (DEC-52.13). Requests
refuse extra fields, so a caller cannot set the author, the revision or the moderation fields.
"""

from __future__ import annotations

import datetime
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from pm.common.text import StorableText
from pm.modules.comments.enums import COMMENT_BODY_MAX
from pm.modules.tasks.schemas import UserRef, nonblank


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Body = Annotated[
    StorableText, Field(min_length=1, max_length=COMMENT_BODY_MAX), AfterValidator(nonblank)
]


class CommentWrite(_Strict):
    """The body of a new comment (`POST`) or of an edit (`PATCH`, with `If-Match`)."""

    body: Body


class Moderation(_Strict):
    """AT-29: the moderation actor and time of the last hide. Administrators only."""

    hidden_at: datetime.datetime
    hidden_by: UserRef


class CommentView(_Strict):
    """One comment as the reader may see it (AC-09, AC-27 rule 10).

    An ordinary reader gets a placeholder for a hidden comment: the author, the times and
    `hidden: true`, with `body: null`. An administrator gets the retained body and `moderation`.
    `edited_at` is the "Edited" marker (CO-01). `revision` is the `ETag` of the comment.
    """

    id: uuid.UUID
    task_id: uuid.UUID
    author: UserRef
    created_at: datetime.datetime
    edited_at: datetime.datetime | None
    hidden: bool
    body: str | None
    revision: int
    moderation: Moderation | None


class CommentPage(_Strict):
    """Oldest first (DEC-52.4). `total` counts every comment of the task, hidden ones included."""

    items: list[CommentView]
    total: int
    next_cursor: str | None
