"""The bounds and the order of the outbound queue -- packet 028 round 4 (findings 3 and 4).

Finding 3 (AC5): a frame keeps a bounded list of access checks, and the queue counts the retained
checks against its ceiling. At the bound, the frame falls back to `view.refetch` for its topic.
Finding 4 (AC5, AC-27 rule 14): a hidden event never changes the order of two readable frames.
The order that the recipient sees is the order of the first authorised events. No database.
"""

from __future__ import annotations

import uuid

from pm.live import outqueue as outqueue_module
from pm.live.checks import Check, topic_check
from pm.live.outqueue import HARD_FRAMES, Binding, OutQueue, Queued
from pm.live.topics import Subscription, Topic, TopicKind

MAX_CHECKS = getattr(outqueue_module, "MAX_CHECKS_PER_FRAME", 64)


def _subscription(sub: str) -> Subscription:
    return Subscription(sub, Topic(TopicKind.PROJECT_BOARD, uuid.uuid7()), 1)


def _event(subscription: Subscription, text: str, check: Check) -> Queued:
    return Queued(text, len(text), Binding.EVENT, subscription, [check])


# Finding 3 (AC5): many distinct task IDs fold into one refetch of the subscription. Its checks
# stay within the bound, and at the bound it falls back to the check of its topic
def test_retained_checks_are_bounded() -> None:
    queue = OutQueue()
    filler, folded = _subscription("filler"), _subscription("folded")
    for number in range(HARD_FRAMES):
        assert queue.push(_event(filler, f"f{number}", Check(task=uuid.uuid7())))
    for _number in range(MAX_CHECKS * 3):
        assert queue.push(_event(folded, "same", Check(task=uuid.uuid7())))
    (refetch,) = [item for item in queue if item.subscription is folded]
    assert refetch.binding is Binding.SUBSCRIPTION
    assert len(refetch.checks) <= MAX_CHECKS
    assert refetch.checks == [topic_check(folded.topic)]


# Finding 3 (AC5): the retained checks count against the ceiling of pending items
def test_checks_count_toward_ceiling() -> None:
    queue = OutQueue()
    first = _subscription("a")
    item = _event(first, "x", Check(task=uuid.uuid7()))
    queue.push(item)
    before = queue.pending_count
    assert queue.push(_event(first, "x", Check(task=uuid.uuid7())))  # the same text
    assert queue.pending_count > before


def _texts(queue: OutQueue, passes: set[str]) -> list[str]:
    """The frames that leave when only the checks in `passes` pass (the hand-off rule)."""
    sent: list[str] = []
    seen: set[tuple[int, str]] = set()
    for queued in queue:
        if not any(str(check.task) in passes for check in queued.checks):
            continue
        key = (id(queued.subscription), queued.frame)
        if key not in seen:
            seen.add(key)
            sent.append(queued.frame)
    return sent


# Finding 4 (AC5, AC-27 rule 14): a hidden duplicate queued first does not move a readable frame
# ahead of another readable frame
def test_hidden_first_duplicate_keeps_order() -> None:
    board, other = _subscription("b"), _subscription("c")
    hidden, readable, shown = uuid.uuid7(), uuid.uuid7(), uuid.uuid7()
    passes = {str(readable), str(shown)}
    plain = OutQueue()
    plain.push(_event(other, "y", Check(task=shown)))
    plain.push(_event(board, "k", Check(task=readable)))
    mixed = OutQueue()
    mixed.push(_event(board, "k", Check(task=hidden)))
    mixed.push(_event(other, "y", Check(task=shown)))
    mixed.push(_event(board, "k", Check(task=readable)))
    assert _texts(plain, passes) == ["y", "k"]
    assert _texts(mixed, passes) == _texts(plain, passes)
