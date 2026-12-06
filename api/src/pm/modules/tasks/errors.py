"""The CON-01 conflict outcome of the narrow move (D-05, KX-07)."""

from __future__ import annotations

from pm.modules.tasks.schemas import TaskCard


class RevisionConflictError(Exception):
    """The expected revisions are stale. The answer is 409 with the current card, which the actor
    can see, so the client can show the reload message."""

    def __init__(self, current: TaskCard) -> None:
        super().__init__("revision_conflict")
        self.current = current
