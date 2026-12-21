"""Packet 077 (spec 065 section b, AT-105): the project-link options with the discussion.

A separate module, because `pm.modules.comments.schemas` imports `pm.modules.tasks.schemas`.
"""

from __future__ import annotations

from pm.modules.comments.schemas import CommentView
from pm.modules.tasks.schemas import ProjectLinkOptions


class ProjectLinkPreview(ProjectLinkOptions):
    """The options with the comments that become visible to the destination readers, oldest
    first, at most 200. A hidden comment has no body, also for an administrator, because no
    destination reader reads it. `comment_total` counts every comment of the task."""

    comments: list[CommentView]
    comment_total: int
