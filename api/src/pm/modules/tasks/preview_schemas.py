"""Packet 077 (spec 065 section b, AT-105): the project-link options with the discussion.

A separate module, because `pm.modules.comments.schemas` imports `pm.modules.tasks.schemas`.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from pm.modules.comments.schemas import CommentView
from pm.modules.tasks.schemas import ProjectLinkOptions


class RemovedField(BaseModel):
    """Packet 086: a field whose value a move removes, by key and label. No value."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    key: str
    label: str


class ProjectLinkPreview(ProjectLinkOptions):
    """The options with the comments that become visible to the destination readers, oldest
    first, the first page of at most 200. A hidden comment has no body, also for an
    administrator, because no destination reader reads it. `comment_total` counts every comment
    of the task.

    Round 2 (AT-105): `comments_next_cursor` is null when the page holds every comment. Otherwise
    the client reads the next pages (`PreviewCommentPage`) before it allows the move. The cursor
    binds the revisions of the tokens."""

    comments: list[CommentView]
    comment_total: int
    comments_next_cursor: str | None
    # Packet 086 (CF-17, C): the custom fields of the current project that hold a value on the
    # task. Every move to another project or to operational work removes these values.
    removed_fields: list[RemovedField]


class PreviewCommentPage(BaseModel):
    """Round 2: a next page of the preview comments. `409 link_preview_changed` when the detail or
    discussion revision differs from the cursor: the client then reads the preview again."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[CommentView]
    total: int
    next_cursor: str | None
