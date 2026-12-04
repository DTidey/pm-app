"""Policy outcomes that the application turns into fixed problem bodies (ARCHITECTURE.md 4.5)."""

from __future__ import annotations


class NotFoundError(Exception):
    """The record does not exist, or the actor cannot see it. Both give the same 404."""

    def __init__(self) -> None:
        super().__init__("not_found")


class ForbiddenError(Exception):
    """The actor can see the record, but the action is denied (403)."""

    def __init__(self) -> None:
        super().__init__("forbidden")


class WriteRetryExhaustedError(Exception):
    """Deadlocks or lock timeouts on every attempt (DEC-29.4). The answer is a retryable 503."""

    def __init__(self) -> None:
        super().__init__("write_conflict_retry")
