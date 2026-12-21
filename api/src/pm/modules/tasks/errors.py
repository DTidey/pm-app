"""The conflict outcomes of the narrow move (CON-01, D-05, KX-07), of the reorder (KX-10) and of
the detail edit (packet 019)."""

from __future__ import annotations

from pydantic import BaseModel

from pm.modules.tasks.schemas import TaskCard, TaskDetail


class RevisionConflictError(Exception):
    """The expected revisions are stale. The answer is 409 with the current record, which the
    actor can see, so the client can show the reload message. The move answers with the card,
    the detail edit (packet 019) with the task detail, the comment edit (packet 077) with the
    comment."""

    def __init__(self, current: TaskCard | TaskDetail | BaseModel) -> None:
        super().__init__("revision_conflict")
        self.current = current


class ReorderConflictError(Exception):
    """Packet 017 (KX-10): the task is no longer in the intended column or on that board, or every
    named neighbour left the column. The answer is 409 with the current card, so the client shows
    a reload notice and reloads the column."""

    def __init__(self, current: TaskCard) -> None:
        super().__init__("reorder_conflict")
        self.current = current


class PreconditionRequiredError(Exception):
    """Packet 019 (CON-01): a detail edit without a valid `If-Match`. The answer is 428."""

    def __init__(self) -> None:
        super().__init__("if_match_required")
