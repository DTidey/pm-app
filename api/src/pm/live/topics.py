"""The Increment 2 topics and the open subscriptions of the process (packet 028).

Spec 025 section b, DEC-45.14: `project-board:{project_id}`, `task:{task_id}` and `user:{user_id}`.
Packet 081 (spec 065 section a): `team-board:{team_id}`. Packet 153 (spec 147 section h):
`project:{project_id}`, the project page.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pm.live.connection import LiveConnection


class TopicKind(StrEnum):
    PROJECT_BOARD = "project-board"
    TEAM_BOARD = "team-board"  # packet 081
    TASK = "task"
    USER = "user"
    PROJECT = "project"  # packet 153: the project page


@dataclass(frozen=True)
class Topic:
    kind: TopicKind
    id: uuid.UUID

    def __str__(self) -> str:
        return f"{self.kind.value}:{self.id}"


def parse_topic(text: str) -> Topic | None:
    """The topic of `kind:uuid`, or None. Only the canonical lower-case UUID form passes."""
    kind, separator, rest = text.partition(":")
    if not separator or kind not in TopicKind.__members__.values():
        return None
    try:
        parsed = uuid.UUID(rest)
    except ValueError:
        return None
    if str(parsed) != rest:
        return None
    return Topic(TopicKind(kind), parsed)


@dataclass(eq=False)
class Subscription:
    """One open subscription. Identity, not the `sub` text, ties a queued frame to it, so a `sub`
    used again after an unsubscribe never gets a frame of the old subscription."""

    sub: str
    topic: Topic
    revision: int  # the disclosure revision of the snapshot of its subscribe check
    # Round 2, finding 8: the highest outbox position in that snapshot. An event at or before it
    # is part of the state that the client refetches, so the subscription gets no frame of it.
    cutoff: int = 0
    # Round 2, finding 7: closed for access. Its frames that are already queued still drain,
    # each with its own check, before `subscription.closed`.
    closing: bool = False
    # Round 4 (finding 1): the outbox position up to which the access changes were decided for
    # this inbox. None: its cutoff
    seen: int | None = None
    # Packet 100: the outbox position up to which field retirements and restores were decided for
    # this task page or board. Packet 170: also the mark changes, and for a project page too.
    # None: its cutoff. Separate from `seen`, which the inbox, comment, team board and project
    # page rules own.
    fields_seen: int | None = None

    @property
    def examined_up_to(self) -> int:
        return self.seen if self.seen is not None else self.cutoff

    @property
    def fields_examined_up_to(self) -> int:
        return self.fields_seen if self.fields_seen is not None else self.cutoff


@dataclass
class TopicIndex:
    """The open subscriptions of every connection, by topic, for the fan-out of an event."""

    _watchers: dict[Topic, dict[LiveConnection, list[Subscription]]] = field(
        default_factory=lambda: defaultdict(dict)
    )
    # The access watcher: called with each new subscription (packet 028)
    on_subscribed: Callable[[Subscription], None] | None = None
    # Round 3 (finding 6): True once the hub has its first cursor. The app sets it. A subscribe
    # snapshot before that cursor could miss the events between the two (rule R1).
    ready: Callable[[], bool] = field(default=lambda: True)
    # Round 4 (finding 2): the hub cursor, the position of the last event that the hub gave. The
    # app sets it. None: no cursor applies.
    position: Callable[[], int | None] = field(default=lambda: None)

    def add(self, connection: LiveConnection, subscription: Subscription) -> None:
        self._watchers[subscription.topic].setdefault(connection, []).append(subscription)
        if self.on_subscribed is not None:
            self.on_subscribed(subscription)

    def remove(self, connection: LiveConnection, subscription: Subscription) -> None:
        watchers = self._watchers.get(subscription.topic, {})
        subscriptions = watchers.get(connection, [])
        if subscription in subscriptions:
            subscriptions.remove(subscription)
        if not subscriptions:
            watchers.pop(connection, None)
        if not watchers:
            self._watchers.pop(subscription.topic, None)

    def watched(self, kind: TopicKind) -> list[Topic]:
        """Packet 102: the topics of one kind that have an open subscription now."""
        return [topic for topic in self._watchers if topic.kind is kind]

    def watchers(self, topic: Topic) -> Iterator[tuple[LiveConnection, Subscription]]:
        for connection, subscriptions in list(self._watchers.get(topic, {}).items()):
            for subscription in list(subscriptions):
                yield connection, subscription
