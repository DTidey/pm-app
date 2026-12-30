"""The frames of the project page topic -- packet 153 AC2 and AC3.

Spec 147 section h. `project.changed {sub, project_id, change}` goes to `project:{project_id}`.
No frame holds `changed_keys`, a field key or value, a sequence, a count or the disclosure
revision (AC-27 rules 6 and 14, AC-25 rule 10). The project board events that change the column
totals map to `project.changed {change: counts}` with no task data (AC-27 rule 9, AT-85). Every
other board change maps to nothing.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any

import pytest

from pm.live.checks import Check, collapsed_check, topic_check
from pm.live.enums import EventType
from pm.live.fanout import Outgoing, event_frames, safe_event_frames
from pm.live.outqueue import (
    HARD_FRAMES,
    MAX_CHECKS_PER_FRAME,
    Binding,
    OutQueue,
    Queued,
    check_bytes,
)
from pm.live.topics import Subscription, Topic, TopicKind
from subscription_support import FORBIDDEN_KEYS

PROJECT = uuid.UUID("018f0000-0000-7000-8000-000000000201")
OTHER = uuid.UUID("018f0000-0000-7000-8000-000000000202")
TASK = uuid.UUID("018f0000-0000-7000-8000-000000000301")
TEAM = uuid.UUID("018f0000-0000-7000-8000-000000000101")
HIDDEN_KEY = "f_0000a1"
PAGE = Topic(TopicKind.PROJECT, PROJECT)


def _column(change: str, **extra: Any) -> dict[str, Any]:
    payload = {
        "task_id": str(TASK),
        "project_id": str(PROJECT),
        "team_id": str(TEAM),
        "boards": ["project", "team"],
        "column": "todo",
        "change": change,
    }
    return {**payload, **extra}


def _left(**extra: Any) -> dict[str, Any]:
    payload = {
        "task_id": str(TASK),
        "project_id": str(PROJECT),
        "team_id": str(TEAM),
        "boards": ["project", "team"],
    }
    return {**payload, **extra}


def _page_items(outgoing: list[Outgoing]) -> list[Outgoing]:
    return [item for item in outgoing if item.topic.kind is TopicKind.PROJECT]


def _rendered(item: Outgoing) -> dict[str, Any]:
    found: dict[str, Any] = json.loads(item.render("p"))
    return found


def _page_frame(change: str, project: uuid.UUID = PROJECT) -> dict[str, Any]:
    return {"type": "project.changed", "sub": "p", "project_id": str(project), "change": change}


# AC1: the subscribe check of the page is the project read alone, also its re-check
def test_topic_check_of_the_page() -> None:
    assert topic_check(PAGE) == Check(project=PROJECT)


# AC2 (AC-27 rules 6 and 14, AC-25 rule 10, AT-62 project page): one frame with the project ID and
# the change type. The changed keys go to the check, never to the frame text
def test_project_changed_frame() -> None:
    payload = {"project_id": str(PROJECT), "change": "detail", "changed_keys": [HIDDEN_KEY, "name"]}
    (item,) = event_frames(EventType.PROJECT_CHANGED, payload)
    assert item.topic == PAGE
    assert _rendered(item) == _page_frame("detail")
    assert item.check == Check(project=PROJECT, keys=(HIDDEN_KEY, "name"))
    text = item.render("p")
    assert HIDDEN_KEY not in text and "changed_keys" not in text and "name" not in text
    assert not FORBIDDEN_KEYS & set(_rendered(item))


# AC3 (AT-85 counts part): each project board event that changes the column totals gives one
# counts frame to the page of its project, with the project read as its check
@pytest.mark.parametrize(
    ("event_type", "payload"),
    [
        (EventType.COLUMN_CHANGED, _column("created")),
        (EventType.COLUMN_CHANGED, _column("workflow")),
        (EventType.COLUMN_CHANGED, _column("scope")),
        (EventType.COLUMN_CHANGED, _column("scope", old_team_id=str(uuid.uuid7()))),
        (EventType.TASK_LEFT_BOARD, _left()),
    ],
)
def test_counts_mapped(event_type: EventType, payload: dict[str, Any]) -> None:
    (item,) = _page_items(event_frames(event_type, payload))
    assert item.topic == PAGE
    assert item.check == Check(project=PROJECT)
    assert _rendered(item) == _page_frame("counts")
    text = item.render("p")
    assert str(TASK) not in text and str(TEAM) not in text and "todo" not in text
    # The board frames of the event are still there
    assert {i.topic.kind for i in event_frames(event_type, payload)} >= {TopicKind.PROJECT_BOARD}


# AC3: the changes that leave the column totals alone map to nothing, and so do the events of a
# task with no project or with no project board
@pytest.mark.parametrize(
    ("event_type", "payload"),
    [
        (EventType.COLUMN_CHANGED, _column("order")),
        (EventType.COLUMN_CHANGED, _column("comments")),
        (EventType.COLUMN_CHANGED, _column("detail")),
        (EventType.COLUMN_CHANGED, {"boards": ["project"], "change": "fields"}),
        (EventType.COLUMN_CHANGED, {"boards": ["project"], "change": "fields",
                                    "project_id": str(PROJECT)}),
        (EventType.COLUMN_CHANGED, _column("created", project_id=None, boards=["team"])),
        (EventType.COLUMN_CHANGED, _column("order", boards=["team"])),
        (EventType.TASK_LEFT_BOARD, _left(boards=["team"])),
        (EventType.TASK_LEFT_BOARD, _left(project_id=None, boards=["team"])),
        (EventType.TASK_CHANGED, {"task_id": str(TASK), "project_id": str(PROJECT),
                                  "team_id": str(TEAM), "change": "workflow", "fields": []}),
    ],
)  # fmt: skip
def test_counts_unmapped(event_type: EventType, payload: dict[str, Any]) -> None:
    watched = lambda kind: [PAGE] if kind is TopicKind.PROJECT else []  # noqa: E731
    assert _page_items(event_frames(event_type, payload, watched)) == []


# AC3: a CF-10 job changes values, not column totals: no counts frame
def test_field_values_unmapped() -> None:
    group = {
        "project_id": str(PROJECT),
        "team_id": str(TEAM),
        "column": "todo",
        "tasks": [str(TASK)],
    }
    assert _page_items(event_frames(EventType.FIELD_VALUES_CHANGED, {"groups": [group]})) == []


# AC3 adversarial: a link move gives counts to the page of the old project and of the new one
def test_link_move_counts_both_pages() -> None:
    left = _page_items(event_frames(EventType.TASK_LEFT_BOARD, _left()))
    arrived = _page_items(
        event_frames(EventType.COLUMN_CHANGED, _column("scope", project_id=str(OTHER)))
    )
    assert [item.topic.id for item in left + arrived] == [PROJECT, OTHER]


# AC2 adversarial: a `project.changed` row with a change type that is not known, or with keys that
# are not a list of strings, is dropped with the error log, not sent
@pytest.mark.parametrize(
    "payload",
    [
        {"project_id": str(PROJECT), "change": "leak:Secret name", "changed_keys": []},
        {"project_id": str(PROJECT), "change": "detail", "changed_keys": "name"},
        {"project_id": str(PROJECT), "change": "detail", "changed_keys": [{"name": "Secret"}]},
        {"project_id": "not-a-uuid", "change": "detail", "changed_keys": []},
        {"project_id": str(PROJECT), "change": "detail", "changed_keys": [], "name": "Secret"},
    ],
)
def test_bad_project_changed_dropped(
    payload: dict[str, Any], caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="pm.live.fanout"):
        assert safe_event_frames(7, EventType.PROJECT_CHANGED, payload) == []
    assert [record.getMessage() for record in caplog.records] == [
        "Live fan-out dropped event 7 of type project.changed"
    ]


def _page_event(subscription: Subscription, keys: tuple[str, ...]) -> Queued:
    text = '{"type":"project.changed","change":"detail"}'
    return Queued(text, len(text), Binding.EVENT, subscription, [Check(project=PROJECT, keys=keys)])


def _hidden(number: int) -> str:
    return f"f_{number:06x}"


# Round 2 (AC2, AC-25 rule 10, AC-27 rule 9): past the bound of 64 checks, a queued project page
# frame keeps the project and the union of its changed keys, not the topic check. A frame of
# hidden keys alone still fails for a viewer. A later readable key still widens it
def test_merge_past_the_bound_keeps_the_keys() -> None:
    page = Subscription("p", PAGE, 1)
    item = _page_event(page, (_hidden(0),))
    for number in range(1, MAX_CHECKS_PER_FRAME + 6):
        item.merge([Check(project=PROJECT, keys=(_hidden(number),))])
    hidden = tuple(_hidden(number) for number in range(MAX_CHECKS_PER_FRAME + 6))
    assert item.collapsed
    assert item.checks == [Check(project=PROJECT, keys=hidden)]
    assert item.checks != [topic_check(PAGE)]
    item.merge([Check(project=PROJECT, keys=("name",))])
    assert item.checks == [Check(project=PROJECT, keys=tuple(sorted({*hidden, "name"})))]
    assert check_bytes(item.checks[0]) > check_bytes(topic_check(PAGE))


# Round 2: a project page check with no keys passes for every reader of the page, so the bound
# gives the topic check, and later checks add nothing
def test_merge_with_a_keyless_check_gives_the_topic_check() -> None:
    page = Subscription("p", PAGE, 1)
    item = _page_event(page, ())
    for number in range(MAX_CHECKS_PER_FRAME + 1):
        item.merge([Check(project=PROJECT, keys=(_hidden(number),))])
    assert item.collapsed
    assert item.checks == [topic_check(PAGE)]
    item.merge([Check(project=PROJECT, keys=("name",))])
    assert item.checks == [topic_check(PAGE)]


# Round 2: over the queue ceiling, the `view.refetch` fold of a project page keeps the union of
# keys too (`_collapse_refetches()`). Other topics still collapse to their topic check
def test_refetch_collapse_keeps_the_keys() -> None:
    queue = OutQueue()
    filler = Subscription("f", Topic(TopicKind.PROJECT_BOARD, OTHER), 1)
    for number in range(HARD_FRAMES):
        assert queue.push(
            Queued(f"x{number}", 2, Binding.EVENT, filler, [Check(task=uuid.uuid7())])
        )
    page = Subscription("p", PAGE, 1)
    for number in range(MAX_CHECKS_PER_FRAME * 3):
        queue.push(_page_event(page, (_hidden(number),)))
    (refetch,) = [item for item in queue if item.subscription is page]
    assert refetch.binding is Binding.SUBSCRIPTION
    (check,) = refetch.checks
    assert check.project == PROJECT and check.keys
    assert all(key.startswith("f_") for key in check.keys)
    assert collapsed_check(filler.topic, [Check(task=uuid.uuid7())]) == topic_check(filler.topic)


# Round 2 adversarial: a check of another form on a project page (for example a counts check)
# gives the topic check, never a wider keyed check
def test_collapsed_check_of_mixed_checks() -> None:
    keyed = Check(project=PROJECT, keys=(HIDDEN_KEY,))
    assert collapsed_check(PAGE, [keyed, Check(project=PROJECT)]) == topic_check(PAGE)
    assert collapsed_check(PAGE, [keyed, Check(project=OTHER, keys=("x",))]) == topic_check(PAGE)
    assert collapsed_check(PAGE, []) == topic_check(PAGE)
    assert collapsed_check(PAGE, [keyed, keyed]) == keyed
