"""The board order after a task restore -- packet 157 AC7 (AT-95.14, DEC-50.4).

AT-95 bullet 6 (C, DEC-50.4): a task that re-enters a board goes to the bottom of its column on
that board. P (ARCHITECTURE.md 5.3): "bottom" is computed in the same transaction as the change.
Spec 147 section e: with an unarchived parent, the task returns to its project board and its team
board. With no project, to its team board only. Inside an archived project the flag clears, the
task enters no board and its ranks stay (LIF-02, AT-26). An archive keeps the ranks (D-04).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run
from archive_support import archive, ranks, restore
from detail_support import DATA, INTRANET, PLATFORM, new_task
from task_support import STATES, board, titles
from team_board_support import card_titles, team_board


async def _three(
    app: FastAPI, world: World, project: uuid.UUID | None = INTRANET
) -> list[dict[str, Any]]:
    owner = await world.browser(app, "owner" if project is not None else "admin")
    return [
        await new_task(owner, team=PLATFORM, project=project, title=title)
        for title in ("First", "Second", "Third")
    ]


async def _team_order(app: FastAPI, world: World) -> list[str]:
    body = (await team_board(await world.browser(app, "admin"), PLATFORM)).json()
    return [title for title in card_titles(body) if title in {"First", "Second", "Third"}]


# AC7 (AT-95.14, AT-95.31): the restored task leaves the top of To Do and returns at the bottom on
# the project board and on the team board. The other cards keep their order
async def test_at95_14_31_restore_to_the_bottom_of_both_boards(app: FastAPI, world: World) -> None:
    first, _second, _third = await _three(app, world)
    owner = await world.browser(app, "owner")
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["First", "Second", "Third"]
    kept = await ranks(world, first["id"])
    assert (await archive(owner, first["id"], if_match=1)).status == 200
    assert await ranks(world, first["id"]) == kept  # D-04: an archive keeps the ranks
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["Second", "Third"]
    assert await _team_order(app, world) == ["Second", "Third"]
    assert (await restore(owner, first["id"], if_match=2)).status == 200
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["Second", "Third", "First"]
    assert await _team_order(app, world) == ["Second", "Third", "First"]
    project_rank, team_rank = await ranks(world, first["id"])
    assert project_rank is not None and kept[0] is not None and project_rank > kept[0]
    assert team_rank > kept[1]


# AC7 (AT-95.14): the restored task goes to the bottom of the column of its current state, here
# Blocked, not To Do
async def test_at95_14_restore_in_its_own_column(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    blocked = [
        await new_task(owner, team=PLATFORM, project=INTRANET, title=title)
        for title in ("First", "Second")
    ]
    await run(world.engine, "UPDATE task SET workflow_state = 'blocked' WHERE project_id = :p",
              p=INTRANET)  # fmt: skip
    assert (await archive(owner, blocked[0]["id"], if_match=1)).status == 200
    assert (await restore(owner, blocked[0]["id"], if_match=2)).status == 200
    assert titles((await board(owner, INTRANET)).json(), "blocked") == ["Second", "First"]
    assert titles((await board(owner, INTRANET)).json(), "todo") == []


# AC7 (AT-95.32): an operational task returns to the bottom of its team board only. It keeps no
# project board rank
async def test_at95_32_operational_restore_team_board_only(app: FastAPI, world: World) -> None:
    first, _second, _third = await _three(app, world, project=None)
    admin = await world.browser(app, "admin")
    assert (await archive(admin, first["id"], if_match=1)).status == 200
    assert (await restore(admin, first["id"], if_match=2)).status == 200
    assert await _team_order(app, world) == ["Second", "Third", "First"]
    assert (await ranks(world, first["id"]))[0] is None


# AC7 (LIF-02, AT-26.1 to AT-26.3, AT-95.35): an archived project with task A (own flag clear)
# and task B (own flag set). A Contributor restores B alone: its flag clears, its ranks stay, and
# neither board holds a task (D-06). When the project returns (SQL here, I4-12b builds the route),
# B is at its old place, the top of To Do
async def test_at26_1_3_at95_35_restore_inside_archived_project(app: FastAPI, world: World) -> None:
    task_b, _task_a, _third = await _three(app, world)
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    kept = await ranks(world, task_b["id"])
    assert (await archive(owner, task_b["id"], if_match=1)).status == 200
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :p", p=INTRANET)
    restored = await restore(contributor, task_b["id"], if_match=2)
    assert restored.status == 200, restored.body
    assert restored.json()["archived"] is False  # AT-26.1
    assert restored.json()["archive_labels"] == ["project_archived"]
    assert await ranks(world, task_b["id"]) == kept  # AT-95.35
    project_board = (await board(contributor, INTRANET)).json()
    assert all(titles(project_board, state) == [] for state in STATES)  # AT-26.2
    assert await _team_order(app, world) == []  # AT-26.3
    await run(world.engine, "UPDATE project SET archived = false WHERE id = :p", p=INTRANET)
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["First", "Second", "Third"]


# AC7 adversarial: an archived task of another team in the same project column counts for the
# bottom key of the project board (the whole column counts, ARCHITECTURE.md 5.3), so the restored
# task goes after it and no two keys are equal
async def test_bottom_counts_archived_cards(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first = await new_task(owner, team=PLATFORM, project=INTRANET, title="First")
    other = await new_task(owner, team=DATA, project=INTRANET, title="Other")
    assert (await archive(owner, first["id"], if_match=1)).status == 200
    assert (await archive(owner, other["id"], if_match=1)).status == 200
    other_rank = (await ranks(world, other["id"]))[0]
    assert (await restore(owner, first["id"], if_match=2)).status == 200
    restored_rank = (await ranks(world, first["id"]))[0]
    assert restored_rank is not None and other_rank is not None
    assert restored_rank > other_rank


# AC7 adversarial: two restores in a row of two tasks keep the restore order at the bottom
@pytest.mark.parametrize("order", [("First", "Second"), ("Second", "First")])
async def test_restore_order_kept(app: FastAPI, world: World, order: tuple[str, str]) -> None:
    made = {task["title"]: task for task in await _three(app, world)}
    owner = await world.browser(app, "owner")
    for title in order:
        assert (await archive(owner, made[title]["id"], if_match=1)).status == 200
    for title in order:
        assert (await restore(owner, made[title]["id"], if_match=2)).status == 200
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["Third", *order]
