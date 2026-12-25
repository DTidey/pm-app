"""The screen of team board frames before they queue (packet 081, spec 065 section a).

AC-27 rule 14: a team board mixes tasks of many projects, so a burst of events about tasks that a
watcher cannot read must change nothing that the watcher sees. The queue decisions (merge, fold,
collapse and the slow-client closure) are observable. So the hub screens each team board frame
before it queues: one `permitted_many()` set query for the events of one outbox read, in one
snapshot whose actors are its first statement (packet 039). A frame that fails is dropped and
never counts toward a queue decision. A frame that passes queues as screened, with its task
check and the `disclosure_revision` value of the screen snapshot. The value stays in the server.

The check before send of the hand-off still checks every frame again under the row lock
(DEC-29.3), so a revocation after the screen drops the frame.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.live.checks import Check
from pm.live.fanout import Outgoing, Watched, event_frames
from pm.live.hub import HubEvent
from pm.live.outbox import admissible
from pm.live.set_checks import Pacer, permitted_many
from pm.live.topics import Subscription, TopicIndex, TopicKind
from pm.policy.models import disclosure_revision
from pm.policy.snapshot import actors_snapshot

# A subscription that opens during a screen query gets its own screen in the next round. After
# the last round, a frame of a subscription that opened later still queues with its task check
# and passes the check before send, as a project board frame does.
SCREEN_ROUNDS = 3

# One screen pair: the event, the watcher, its subscription and the check of the frame
Pair = tuple[uuid.UUID, uuid.UUID, Subscription, Check]


@dataclass(frozen=True)
class Screened:
    passed: bool
    revision: int  # the disclosure revision of the screen snapshot


def team_frames(event_type: str, payload: Mapping[str, Any], watched: Watched) -> list[Outgoing]:
    """The team board frames of one event. No log: the fan-out logs a bad event once. Packet
    102: `watched` gives the open team boards of a card field change."""
    if not admissible(event_type, payload):
        return []
    try:
        frames = event_frames(event_type, payload, watched)
    except ValueError, KeyError, TypeError:
        return []
    return [item for item in frames if item.topic.kind is TopicKind.TEAM_BOARD]


class TeamBoardScreen:
    """The screen results of the events of the current outbox read."""

    def __init__(self, engine: AsyncEngine, topics: TopicIndex) -> None:
        self._engine = engine
        self._topics = topics
        self._results: dict[tuple[uuid.UUID, Subscription, Check], Screened] = {}
        self.queries = 0  # the screen queries, for the measurement and the tests

    def result(
        self, event_id: uuid.UUID, subscription: Subscription, check: Check
    ) -> Screened | None:
        """Packet 110: the result of one frame check. The frames of one CF-10 event can hold
        different checks on one topic (one for each group)."""
        return self._results.get((event_id, subscription, check))

    async def prepare(self, events: Sequence[HubEvent]) -> None:
        """The hub batch hook: screen every team board frame of the read for every watcher."""
        self._results = {}
        frames = [
            (event.event_id, item)
            for event in events
            for item in team_frames(event.event_type, event.payload, self._topics.watched)
        ]
        if not frames:
            return
        for _round in range(SCREEN_ROUNDS):
            pairs = self._unscreened(frames)
            if not pairs:
                return
            await self._screen(pairs)

    def _unscreened(self, frames: list[tuple[uuid.UUID, Outgoing]]) -> list[Pair]:
        """One pair for each `(event_id, subscription, check)` without a result. Packet 107: a
        card field event has four frames on one topic, one for each column, so a list would hold
        each pair four times. The four share one check. Packet 110: the groups of a CF-10 event
        have their own checks on one topic, so each check gets its own result."""
        pairs: dict[tuple[uuid.UUID, Subscription, Check], Pair] = {}
        for event_id, item in frames:
            for connection, subscription in self._topics.watchers(item.topic):
                if (event_id, subscription, item.check) not in self._results:
                    pairs[(event_id, subscription, item.check)] = (
                        event_id,
                        connection.user_id,
                        subscription,
                        item.check,
                    )
        return list(pairs.values())

    async def _screen(self, pairs: list[Pair]) -> None:
        users = sorted({user_id for _event, user_id, _subscription, _check in pairs})
        pacer = Pacer()
        async with actors_snapshot(self._engine, users) as (connection, actors):
            self.queries += 1
            revision = int(await connection.scalar(select(disclosure_revision.c.value)) or 0)
            checks = [(actors.get(user_id), check) for _event, user_id, _s, check in pairs]
            allowed = await permitted_many(connection, checks, pacer)
        for (event_id, _user, subscription, check), passed in zip(pairs, allowed, strict=True):
            await pacer.step()
            self._results[(event_id, subscription, check)] = Screened(passed, revision)
