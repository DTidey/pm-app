"""The client message parser, the topic parser and the topic index -- packet 028 AC1 and AC4.

No database. The parser accepts exact keys, string values and a `sub` of 1 to 64 characters of
`A-Z`, `a-z`, `0-9`, `_` and `-`. A topic is an Increment 2 kind and a canonical lower-case UUID.
"""

from __future__ import annotations

import uuid
from typing import Any, cast

import pytest

from pm.live.fanout import event_frames
from pm.live.protocol import Subscribe, Unsubscribe, client_message
from pm.live.topics import Subscription, Topic, TopicIndex, TopicKind, parse_topic

ID = uuid.UUID("019ae4c0-0000-7000-8000-000000000201")


# AC1: valid messages
def test_client_message_valid() -> None:
    assert client_message('{"type":"subscribe","sub":"a-1_B","topic":"x"}') == Subscribe(
        "a-1_B", "x"
    )
    assert client_message('{"sub":"z","type":"unsubscribe"}') == Unsubscribe("z")
    assert client_message('{"type":"subscribe","sub":"' + "s" * 64 + '","topic":""}') is not None


# AC1 adversarial: deep nesting, non-string values and surrogates never raise
@pytest.mark.parametrize(
    "text",
    [
        "[" * 5000,
        '{"type": {"a": 1}, "sub": "a"}',
        '{"type": "subscribe", "sub": "\\ud800", "topic": "x"}',
        '{"type": "subscribe", "sub": "a", "topic": null}',
        '{"type": "unsubscribe", "sub": "a", "topic": "x"}',
        '{"type": null}',
        "",
    ],
)
def test_client_message_refused(text: str) -> None:
    assert client_message(text) is None


# AC2: only the three Increment 2 kinds, the team board (packet 081) and the project page
# (packet 153) with a canonical UUID parse
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"project-board:{ID}", Topic(TopicKind.PROJECT_BOARD, ID)),
        (f"task:{ID}", Topic(TopicKind.TASK, ID)),
        (f"user:{ID}", Topic(TopicKind.USER, ID)),
        (f"team-board:{ID}", Topic(TopicKind.TEAM_BOARD, ID)),  # packet 081
        (f"project:{ID}", Topic(TopicKind.PROJECT, ID)),  # packet 153
        (f"project:{str(ID).upper()}", None),
        (f"task:{str(ID).upper()}", None),
        (f"task:{ID.hex}", None),
        (f"task:{{{ID}}}", None),
        (f"task:{ID}:x", None),
        (f"task:{ID} ", None),
        ("task:", None),
        ("task", None),
        (f":{ID}", None),
    ],
)
def test_parse_topic(text: str, expected: Topic | None) -> None:
    assert parse_topic(text) == expected


# AC4: the index gives each subscription of a topic once, and forgets removed ones
def test_topic_index() -> None:
    index = TopicIndex()
    revisions: list[int] = []
    index.on_subscribed = lambda subscription: revisions.append(subscription.revision)
    topic = Topic(TopicKind.TASK, ID)
    first, second = object(), object()
    one = Subscription("a", topic, 3)
    two = Subscription("b", topic, 4)
    index.add(cast(Any, first), one)
    index.add(cast(Any, first), two)
    index.add(cast(Any, second), Subscription("a", topic, 4))
    assert len(list(index.watchers(topic))) == 3
    index.remove(cast(Any, first), one)
    index.remove(cast(Any, first), one)  # a second remove does nothing
    assert [(c, s.sub) for c, s in index.watchers(topic)] == [(first, "b"), (second, "a")]
    assert revisions == [3, 4, 4]
    assert list(index.watchers(Topic(TopicKind.USER, ID))) == []


# AC4 (AC-27 rule 14): access.changed never becomes a frame, and an operational task has no
# project-board frame. Packet 081: it has a team-board frame only
def test_event_frames_without_topic() -> None:
    access = {"kind": "team.retired", "team_id": str(ID)}
    assert event_frames("access.changed", access) == []
    operational = {
        "task_id": str(ID),
        "project_id": None,
        "team_id": str(ID),
        "boards": ["team"],
        "column": "todo",
        "change": "created",
    }
    frames = event_frames("column.changed", operational)
    assert [item.topic for item in frames] == [Topic(TopicKind.TEAM_BOARD, ID)]
