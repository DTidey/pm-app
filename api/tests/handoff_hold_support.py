"""A controlled pause of the live hand-off -- packet 164 test helper.

Each hand-off waits before its `disclosure_revision` lock while the hold is armed, until
`release()`. Frames that queue in that pause join the queue behind the held batch, so a test can
fix the order of the frames without a sleep.
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncConnection

import pm.live.handoff as handoff_module
from pm.policy.write import lock_disclosure_revision

WAIT_SECONDS = 10.0


class HeldHandOff:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.armed = False
        self.opened = asyncio.Event()

        async def gated_lock(connection: AsyncConnection, *, exclusive: bool) -> None:
            if self.armed:
                await asyncio.wait_for(self.opened.wait(), WAIT_SECONDS)
            await lock_disclosure_revision(connection, exclusive=exclusive)

        monkeypatch.setattr(handoff_module, "lock_disclosure_revision", gated_lock)

    def release(self) -> None:
        self.opened.set()


def queued_kinds(connection: Any) -> set[str]:
    """The kinds of the queued team board frames of a held connection, in flight or not."""
    kinds: set[str] = set()
    for item in connection._queue:
        if item.revision is not None:
            kinds.add("team fold" if item.entries is not None else "screened")
        elif item.binding.value == "subscription":
            kinds.add("superseding refetch" if item.superseding else "watcher refetch")
    return kinds
