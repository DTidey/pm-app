"""The sealed board cursor -- packet 017 AC9 and AC10. No Docker.

ARCHITECTURE.md 5.3 "Pagination" (C, DEC-31.4): the cursor is opaque to the client, encrypted
and authenticated. Ranks and sort values never leave the server.
"""

from __future__ import annotations

import base64
import datetime
import uuid

import pytest

from pm.common.pagination import InvalidCursorError
from pm.common.sealing import CursorSealer
from pm.modules.boards.paging import ColumnContext, Position, fingerprint, open_cursor, seal_cursor
from pm.modules.boards.schemas import BoardOrder, BoardSort, DoneScope, SortDirection
from pm.modules.tasks.enums import WorkflowState

PAYLOAD = {"marker": "visible-text-a0V", "n": 3}


def _raw(token: str) -> bytes:
    return base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))


def test_round_trip() -> None:
    sealer = CursorSealer.random()
    assert sealer.open(sealer.seal(PAYLOAD)) == PAYLOAD


# AC10: the token does not show the payload, and two seals of one payload differ (random nonce)
def test_payload_is_encrypted() -> None:
    sealer = CursorSealer.random()
    first, second = sealer.seal(PAYLOAD), sealer.seal(PAYLOAD)
    assert first != second
    for token in (first, second):
        assert b"visible-text" not in _raw(token)
        assert b"a0V" not in _raw(token)
        assert "visible" not in token


# AC9 adversarial: every changed byte fails the tag check, also in the version, nonce and tag
def test_every_changed_byte_is_refused() -> None:
    sealer = CursorSealer.random()
    raw = bytearray(_raw(sealer.seal(PAYLOAD)))
    for index in range(len(raw)):
        changed = bytearray(raw)
        changed[index] ^= 0x01
        token = base64.urlsafe_b64encode(bytes(changed)).decode().rstrip("=")
        with pytest.raises(InvalidCursorError):
            sealer.open(token)


# AC9: another key (another process) cannot open the cursor
def test_other_key_is_refused() -> None:
    token = CursorSealer.random().seal(PAYLOAD)
    with pytest.raises(InvalidCursorError):
        CursorSealer.random().open(token)


# AC9 adversarial: malformed tokens give InvalidCursorError (400), never another exception
@pytest.mark.parametrize(
    "token",
    [
        "",
        "a",
        "!!!!",
        "ab=c",
        "é" * 10,
        "A" * 1025,
        "AQ",
        base64.urlsafe_b64encode(b"\x02" * 80).decode(),
    ],
)
def test_malformed_tokens(token: str) -> None:
    with pytest.raises(InvalidCursorError):
        CursorSealer.random().open(token)


def test_key_length() -> None:
    with pytest.raises(ValueError, match="32 bytes"):
        CursorSealer(b"short")


CONTEXT = ColumnContext(
    uuid.uuid7(),
    WorkflowState.DONE,
    BoardOrder(BoardSort.TITLE, SortDirection.DESC),
    DoneScope.RECENT,
    uuid.uuid7(),
)


# AC9: the board cursor binds its context and keeps the position, with the Done cutoff
def test_board_cursor_round_trip() -> None:
    sealer = CursorSealer.random()
    ids = [uuid.uuid7(), uuid.uuid7()]
    cutoff = datetime.datetime(2026, 11, 6, 9, 30, 0, 123456, tzinfo=datetime.UTC)
    position = Position(ids[-1], 2, fingerprint(9, ids), cutoff)
    assert open_cursor(sealer, seal_cursor(sealer, CONTEXT, position), CONTEXT) == position


# AC9: each bound field refuses a cursor of another context
@pytest.mark.parametrize(
    "other",
    [
        ColumnContext(uuid.uuid7(), CONTEXT.status, CONTEXT.order, CONTEXT.done, CONTEXT.actor_id),
        ColumnContext(
            CONTEXT.project_id, WorkflowState.TODO, CONTEXT.order, CONTEXT.done, CONTEXT.actor_id
        ),  # fmt: skip
        ColumnContext(
            CONTEXT.project_id,
            CONTEXT.status,
            BoardOrder(BoardSort.TITLE),
            CONTEXT.done,
            CONTEXT.actor_id,
        ),  # fmt: skip
        ColumnContext(
            CONTEXT.project_id, CONTEXT.status, BoardOrder(), CONTEXT.done, CONTEXT.actor_id
        ),  # fmt: skip
        ColumnContext(
            CONTEXT.project_id, CONTEXT.status, CONTEXT.order, DoneScope.ALL, CONTEXT.actor_id
        ),  # fmt: skip
        ColumnContext(
            CONTEXT.project_id, CONTEXT.status, CONTEXT.order, CONTEXT.done, uuid.uuid7()
        ),  # fmt: skip
    ],
)
def test_board_cursor_binding(other: ColumnContext) -> None:
    sealer = CursorSealer.random()
    token = seal_cursor(sealer, CONTEXT, Position(uuid.uuid7(), 1, fingerprint(3, []), None))
    with pytest.raises(InvalidCursorError):
        open_cursor(sealer, token, other)


# AC10: the fingerprint depends on the total and on the order of the loaded IDs
def test_fingerprint() -> None:
    a, b = uuid.uuid7(), uuid.uuid7()
    assert fingerprint(2, [a, b]) != fingerprint(2, [b, a])
    assert fingerprint(2, [a, b]) != fingerprint(3, [a, b])
    assert fingerprint(2, [a, b]) == fingerprint(2, [a, b])
