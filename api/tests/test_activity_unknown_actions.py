"""The activity reader tolerates actions that it does not know -- packet 043 AC9, round 2.

Migration `0009` keeps the `task.project_changed` rows on a downgrade (NOT VALID), as `0006`
does for its actions. The reader of packet 043 leaves a row with an action that it does not know
out of the page and the total. It never raises and names nothing of the row.

Round 3: these tests prove the tolerant reader only. The reader of a release before packet 043
still raises on a `task.project_changed` row. The spec states this rollback limit.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI

import pm.modules.activity.reading as reading
from access_support import World, run
from detail_support import INTRANET, PRIVATE, activity, new_task
from link_support import link
from pm.modules.activity.enums import RESERVED_ACTIONS, ActivityAction

# Packet 084: the head check also allows the reserved actions of migration 0012.
HEAD_ACTIONS = [*(action.value for action in ActivityAction), *RESERVED_ACTIONS]
KNOWN = "action IN (" + ", ".join(f"'{action}'" for action in HEAD_ACTIONS) + ")"
OLD = (
    "action IN ("
    + ", ".join(
        f"'{action.value}'"
        for action in ActivityAction
        if action is not ActivityAction.TASK_PROJECT_CHANGED
    )
    + ")"
)


@pytest.fixture
async def restore_check(world: World) -> AsyncIterator[None]:
    """Put the head check of `activity` back after the test, whatever the test changed."""
    yield
    await run(
        world.engine,
        "DELETE FROM activity WHERE action <> ALL(CAST(:known AS text[]))",
        known=HEAD_ACTIONS,
    )
    await run(world.engine, "ALTER TABLE activity DROP CONSTRAINT IF EXISTS ck_activity_action")
    await run(
        world.engine, f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({KNOWN})"
    )


# AC9 (round 3): after a committed move and the 0008 check (NOT VALID, the rows stay), the
# tolerant reader set to not know `task.project_changed` leaves the row out: 200, and the total
# counts the shown entries only. It does not prove a rollback to an earlier image.
async def test_reader_leaves_out_an_action_it_does_not_know(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch, restore_check: None
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Secret title")
    assert (await link(owner, created["id"], INTRANET)).status == 200
    await run(world.engine, "ALTER TABLE activity DROP CONSTRAINT ck_activity_action")
    await run(
        world.engine,
        f"ALTER TABLE activity ADD CONSTRAINT ck_activity_action CHECK ({OLD}) NOT VALID",
    )
    old_reader = reading.READABLE_ACTIONS - {ActivityAction.TASK_PROJECT_CHANGED.value}
    monkeypatch.setattr(reading, "READABLE_ACTIONS", old_reader)
    result = await activity(owner, created["id"])
    assert result.status == 200, result.body
    page = result.json()
    assert [entry["action"] for entry in page["items"]] == ["task.created"]
    assert (page["total"], page["next_cursor"]) == (1, None)


# AC9 (round 2, finding 5): a row with an action that no reader knows is left out, with no error
# and no data of the row in the answer
async def test_unknown_action_left_out(app: FastAPI, world: World, restore_check: None) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, title="Known")
    await run(world.engine, "ALTER TABLE activity DROP CONSTRAINT ck_activity_action")
    await run(
        world.engine,
        "INSERT INTO activity (id, actor_id, action, audience, task_id, details)"
        " VALUES (:id, :a, 'task.future_action', 'task_readers', :t, '{\"secret\": \"Hidden\"}')",
        id=uuid.uuid7(),
        a=world.users["owner"],
        t=created["id"],
    )
    result = await activity(owner, created["id"])
    assert result.status == 200, result.body
    assert [entry["action"] for entry in result.json()["items"]] == ["task.created"]
    assert result.json()["total"] == 1
    assert b"Hidden" not in result.body and b"future" not in result.body
