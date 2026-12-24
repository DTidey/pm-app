"""Column cursors for Load more (KX-04 paging guarantees, ARCHITECTURE.md 5.3), packet 017.

A cursor binds the board, the project, the column, the sort, the direction, the Done scope, the
Done cutoff, the actor and, packet 024, a digest of the filter (KX-03). Packet 097: the filter and
the sort that the board applied, after its custom field check (KX-01). Packet 075: the board
kind (project or team) and the scope ID (the project or the team). It holds the ID of the
last card that the client got (the keyset anchor), the number of loaded cards and a fingerprint
of the loaded range. It holds no rank and no sort value, and `CursorSealer` encrypts and
authenticates it.

The same fingerprint means that the loaded range and the total did not change, so the next page
gives every card once. Another fingerprint means that the column changed (409).
"""

from __future__ import annotations

import datetime
import hashlib
import uuid
from dataclasses import dataclass
from typing import Any

from pm.common.field_query import FIELD_PREFIX
from pm.common.pagination import InvalidCursorError
from pm.common.sealing import CursorSealer
from pm.modules.boards.filters import filter_digest
from pm.modules.boards.schemas import BoardFilter, BoardOrder, DoneScope
from pm.modules.tasks.enums import Board, WorkflowState

CURSOR_VERSION = 1


@dataclass(frozen=True)
class ColumnContext:
    """What a page request is bound to (KX-04): the board, the column, the filters and the sort
    that the user sees. `scope_id` is the project of a project board or the team of a team
    board (packet 075)."""

    scope_id: uuid.UUID
    status: WorkflowState
    order: BoardOrder
    done: DoneScope
    actor_id: uuid.UUID
    board_filter: BoardFilter = BoardFilter()
    board: Board = Board.PROJECT

    @property
    def project_id(self) -> uuid.UUID:
        """The scope of a project board (the name before packet 075)."""
        return self.scope_id


@dataclass(frozen=True)
class Position:
    """Where the client is in the column."""

    anchor: uuid.UUID
    loaded: int
    fingerprint: str
    cutoff: datetime.datetime | None


def fingerprint(total: int, ids: list[uuid.UUID]) -> str:
    """SHA-256 over the column total and the loaded card IDs, in order."""
    text = f"{total}:" + ",".join(str(card_id) for card_id in ids)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def sort_name(order: BoardOrder) -> str:
    """Packet 097: `cf.<key>` for a custom field sort, the standard option otherwise."""
    if order.field is not None:
        return f"{FIELD_PREFIX}{order.field.key}"
    return order.sort.value


def _bound(context: ColumnContext) -> dict[str, Any]:
    return {
        "v": CURSOR_VERSION,
        "b": context.board.value,
        "p": str(context.scope_id),
        "c": context.status.value,
        "s": sort_name(context.order),
        "d": context.order.direction.value,
        "w": context.done.value,
        "a": str(context.actor_id),
        "f": filter_digest(context.board_filter),
    }


def seal_cursor(sealer: CursorSealer, context: ColumnContext, position: Position) -> str:
    cutoff = position.cutoff.isoformat() if position.cutoff is not None else None
    payload = {
        **_bound(context),
        "k": str(position.anchor),
        "n": position.loaded,
        "h": position.fingerprint,
        "t": cutoff,
    }
    return sealer.seal(payload)


def open_cursor(sealer: CursorSealer, token: str, context: ColumnContext) -> Position:
    """The position of a cursor that belongs to this context. InvalidCursorError (400) for a
    cursor of another board, project, column, sort, direction, Done scope, actor or filter."""
    payload = sealer.open(token)
    if any(payload.get(name) != value for name, value in _bound(context).items()):
        raise InvalidCursorError()
    try:
        cutoff = payload["t"]
        return Position(
            anchor=uuid.UUID(payload["k"]),
            loaded=int(payload["n"]),
            fingerprint=str(payload["h"]),
            cutoff=datetime.datetime.fromisoformat(cutoff) if cutoff is not None else None,
        )
    except KeyError, TypeError, ValueError:
        raise InvalidCursorError() from None
