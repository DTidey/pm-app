"""The conflict outcomes of the narrow move (CON-01, D-05, KX-07) and of the reorder (KX-10)."""

from __future__ import annotations

from pm.modules.tasks.schemas import TaskCard


class RevisionConflictError(Exception):
    """The expected revisions are stale. The answer is 409 with the current card, which the actor
    can see, so the client can show the reload message."""

    def __init__(self, current: TaskCard) -> None:
        super().__init__("revision_conflict")
        self.current = current


class ReorderConflictError(Exception):
    """Packet 017 (KX-10): the task is no longer in the intended column or on that board, or every
    named neighbour left the column. The answer is 409 with the current card, so the client shows
    a reload notice and reloads the column."""

    def __init__(self, current: TaskCard) -> None:
        super().__init__("reorder_conflict")
        self.current = current
