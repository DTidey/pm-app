"""One screen for each event and subscription pair of a team board -- packet 107.

Packet 102 follow-up: a card field event (`column.changed` without a task) has four team board
frames on one topic, one for each column. `TeamBoardScreen.prepare()` screened the same
`(event_id, subscription)` pair once for each frame, so the screen query held four copies. Now
it screens each pair once. The result of each pair stays the same (AC-27 rules 2 and 14).

The tests call the screen directly on the access fixture, with a topic index of stand-in
connections. A recorder around `permitted_many()` counts the checks of each screen query.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, cast

import pytest

from access_support import World, make_user
from admin_support import PLATFORM
from pm.auth.models import Role
from pm.live import team_screen
from pm.live.connection import LiveConnection
from pm.live.hub import HubEvent
from pm.live.set_checks import permitted_many
from pm.live.team_screen import TeamBoardScreen, team_frames
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind
from subscription_support import INTRANET, PRIVATE

FIELDS = {"boards": ["project", "team"], "change": "fields"}
BOARD = Topic(TopicKind.TEAM_BOARD, PLATFORM)


@dataclass(eq=False)
class Watcher:
    """A stand-in for a live connection: the screen reads its user only."""

    user_id: uuid.UUID


def field_event(payload: dict[str, Any] = FIELDS) -> HubEvent:
    return HubEvent(uuid.uuid7(), "column.changed", payload)


def task_event(project: uuid.UUID) -> HubEvent:
    payload = {
        "task_id": str(uuid.uuid7()),
        "project_id": str(project),
        "team_id": str(PLATFORM),
        "boards": ["project", "team"],
        "column": "todo",
        "change": "created",
    }
    return HubEvent(uuid.uuid7(), "column.changed", payload)


async def _index(world: World) -> tuple[TopicIndex, dict[str, Subscription]]:
    """Three readers of the Platform team board (the contributor twice, as two tabs) and one user
    who is not a member of Platform."""
    stranger = await make_user(world.engine, "p107-stranger", Role.CONTRIBUTOR)
    users = {
        "t": world.users["contributor"],
        "u": world.users["contributor"],
        "o": world.users["owner"],
        "x": stranger,
    }
    topics = TopicIndex()
    subscriptions = {}
    for sub, user_id in users.items():
        subscriptions[sub] = Subscription(sub, BOARD, 0)
        topics.add(cast(LiveConnection, Watcher(user_id)), subscriptions[sub])
    return topics, subscriptions


@pytest.fixture
def counted(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The number of checks of each screen query."""
    sizes: list[int] = []

    async def recorder(connection: Any, pairs: Sequence[Any], pacer: Any = None) -> list[bool]:
        sizes.append(len(pairs))
        return await permitted_many(connection, pairs, pacer)

    monkeypatch.setattr(team_screen, "permitted_many", recorder)
    return sizes


def _passed(
    screen: TeamBoardScreen, events: list[HubEvent], subscriptions: dict[str, Subscription]
) -> dict[tuple[int, str], bool | None]:
    found = {}
    for n, event in enumerate(events):
        for sub, subscription in subscriptions.items():
            # Packet 110: the result key holds the frame check. Each event here has one check on
            # each topic, so the result of any key of the pair is the one result.
            results = [
                screened.passed
                for (event_id, screened_subscription, _check), screened in screen._results.items()
                if event_id == event.event_id and screened_subscription == subscription
            ]
            assert len(results) <= 1
            found[(n, sub)] = results[0] if results else None
    return found


async def _with_duplicates(
    world: World, topics: TopicIndex, events: list[HubEvent]
) -> TeamBoardScreen:
    """The screen as it was before packet 107: one pair for each frame, duplicates included."""
    screen = TeamBoardScreen(world.engine, topics)
    pairs = [
        (event.event_id, connection.user_id, subscription, item.check)
        for event in events
        for item in team_frames(event.event_type, event.payload, topics.watched)
        for connection, subscription in topics.watchers(item.topic)
    ]
    await screen._screen(pairs)
    return screen


# Packet 102 follow-up: one card field event gives four frames on the Platform team board. Each
# of the four subscriptions is screened once, in one query, not four times
async def test_field_event_screens_each_pair_once(world: World, counted: list[int]) -> None:
    topics, subscriptions = await _index(world)
    events = [field_event()]
    assert len(team_frames("column.changed", FIELDS, topics.watched)) == 4
    screen = TeamBoardScreen(world.engine, topics)
    await screen.prepare(events)
    assert counted == [4]
    assert screen.queries == 1
    found = _passed(screen, events, subscriptions)
    assert found == {(0, "t"): True, (0, "u"): True, (0, "o"): True, (0, "x"): False}


# No change to the result: the screen with duplicate pairs (the code before packet 107) gives the
# same pass or fail for every pair. It ran 16 checks where the new screen runs 4
async def test_result_matches_screen_with_duplicates(world: World, counted: list[int]) -> None:
    topics, subscriptions = await _index(world)
    events = [field_event()]
    old = await _with_duplicates(world, topics, events)
    new = TeamBoardScreen(world.engine, topics)
    await new.prepare(events)
    assert counted == [16, 4]
    assert _passed(new, events, subscriptions) == _passed(old, events, subscriptions)


# Adversarial: two card field events in one outbox read. The pair is per event, so each event
# screens each subscription once: 8 checks, not 32 and not 4
async def test_two_field_events_screen_per_event(world: World, counted: list[int]) -> None:
    topics, subscriptions = await _index(world)
    events = [field_event(), field_event()]
    screen = TeamBoardScreen(world.engine, topics)
    await screen.prepare(events)
    assert counted == [8]
    found = _passed(screen, events, subscriptions)
    assert all(found[(n, sub)] is (sub != "x") for n in range(2) for sub in subscriptions)


# Adversarial: task events in the same read keep their own task check. Their tasks do not exist,
# so they fail for every watcher, also for the members. The card field event passes for the
# members. One task event has one frame, so its pair counts once in both screens
async def test_task_events_keep_their_own_check(world: World, counted: list[int]) -> None:
    topics, subscriptions = await _index(world)
    events = [task_event(INTRANET), field_event(), task_event(PRIVATE)]
    old = await _with_duplicates(world, topics, events)
    new = TeamBoardScreen(world.engine, topics)
    await new.prepare(events)
    assert counted == [24, 12]
    found = _passed(new, events, subscriptions)
    assert found == _passed(old, events, subscriptions)
    assert [found[(1, sub)] for sub in "tuox"] == [True, True, True, False]
    assert not any(found[(n, sub)] for n in (0, 2) for sub in "tuox")


# Adversarial: a card field event of one project board only gives no team board frame. The
# screen runs no query
async def test_project_field_event_screens_nothing(world: World, counted: list[int]) -> None:
    topics, subscriptions = await _index(world)
    payload = {"boards": ["project"], "change": "fields", "project_id": str(INTRANET)}
    events = [field_event(payload)]
    screen = TeamBoardScreen(world.engine, topics)
    await screen.prepare(events)
    assert counted == []
    assert screen.queries == 0
    assert set(_passed(screen, events, subscriptions).values()) == {None}
