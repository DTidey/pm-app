"""The board order after a project restore -- packet 166 AC6 (AT-25, AT-26, AT-95 bullet 6).

AT-95 bullet 6 (C, DEC-50.4): a task that re-enters a board goes to the bottom of its column on
that board. P (ARCHITECTURE.md 5.3): "bottom" is computed in the same transaction as the change.
Spec 147 section e (Decision 13 A): a project restore moves each returning task to the bottom of
its column on the project board and on its team board, in the old relative order, in the one
transaction that clears the flag. D-04, LIF-02 (C), AT-26: only the tasks whose own flag is clear
return. A task restored alone inside the archived project returns with the project.
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, run, value
from archive_support import ranks, restore, set_archived
from detail_support import INTRANET, PLATFORM
from outbox_support import highest_pos
from project_archive_support import archive_project, outbox_types, restore_project
from task_support import board, insert_task, titles
from team_board_support import card_titles, team_board

# Spec 147 test guidance: a large restore sized for CI, at the 5,000 tasks of Decision 16. I4-17
# measures the hold time under load
LARGE = 5000


async def _placed(world: World, title: str, project: Any, rank: str, state: str = "todo") -> str:
    """A Platform task with the same key on both boards, written outside the API."""
    by = world.users["admin"]
    task_id = await insert_task(
        world.engine, PLATFORM, project, title=title, rank=rank, state=state, created_by=by
    )
    return str(task_id)


async def _team_titles(app: FastAPI, world: World, state: str = "todo") -> list[str]:
    body = (await team_board(await world.browser(app, "admin"), PLATFORM)).json()
    return card_titles(body, state)


# AC6 (AT-95 bullet 6, Decision 13 A): the old relative order is B, A, C on both boards. While
# the project is archived, two operational tasks join the team board. The restore puts B, A, C
# after them on the team board, in the old order, and keeps B, A, C on the project board with
# keys after the last key of the column
async def test_at95_restore_keeps_the_old_relative_order(app: FastAPI, world: World) -> None:
    for title, rank in (("A", "a2"), ("B", "a1"), ("C", "a3")):
        await _placed(world, title, INTRANET, rank)
    await _placed(world, "D", None, "a4")
    owner = await world.browser(app, "owner")
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["B", "A", "C"]
    assert await _team_titles(app, world) == ["B", "A", "C", "D"]
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert await _team_titles(app, world) == ["D"]
    await _placed(world, "E", None, "a5")
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["B", "A", "C"]
    assert await _team_titles(app, world) == ["D", "E", "B", "A", "C"]
    keys = await value(
        world.engine,
        "SELECT json_agg(project_board_rank ORDER BY project_board_rank) FROM task"
        " WHERE project_id = :p",
        p=INTRANET,
    )
    assert all(key > "a3" for key in keys)


# AC6 (AT-26, D-04, LIF-02): an individually archived task stays archived and keeps its ranks. It
# stays off both boards. A task restored alone inside the archived project stays off the boards
# until the project restore, then returns at the bottom with the others
async def test_at26_only_tasks_with_a_clear_flag_return(app: FastAPI, world: World) -> None:
    first = await _placed(world, "First", INTRANET, "a1")
    flagged = await _placed(world, "Flagged", INTRANET, "a2")
    alone = await _placed(world, "Alone", INTRANET, "a3")
    await set_archived(world, flagged)
    await set_archived(world, alone)
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert (await restore(owner, alone, if_match=1)).status == 200
    assert titles((await board(owner, INTRANET)).json(), "todo") == []
    flagged_ranks = await ranks(world, flagged)
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    assert titles((await board(owner, INTRANET)).json(), "todo") == ["First", "Alone"]
    assert await _team_titles(app, world) == ["First", "Alone"]
    assert await ranks(world, flagged) == flagged_ranks
    flag = "SELECT archived FROM task WHERE id = :id"
    assert await value(world.engine, flag, id=uuid.UUID(flagged)) is True
    assert (await ranks(world, first))[0] != "a1"


# AC6 (AT-95 bullet 6): each task returns to the column of its own state. Other columns of the
# team board keep their tasks in place
async def test_at95_restore_in_each_own_column(app: FastAPI, world: World) -> None:
    await _placed(world, "Todo", INTRANET, "a1")
    await _placed(world, "Blocked", INTRANET, "a1", state="blocked")
    await _placed(world, "Other blocked", None, "a2", state="blocked")
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    project = (await board(owner, INTRANET)).json()
    assert (titles(project, "todo"), titles(project, "blocked")) == (["Todo"], ["Blocked"])
    assert await _team_titles(app, world, "blocked") == ["Other blocked", "Blocked"]


# AC6 adversarial: a restore of a project with no task changes no task and still clears the flag
async def test_adversarial_restore_of_an_empty_project(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    result = await restore_project(owner, INTRANET, 2)
    assert (result.status, result.json()["archived"]) == (200, False)


# AC6 adversarial: tasks with equal old keys keep their ID order. The new keys are all distinct
async def test_adversarial_equal_old_keys(app: FastAPI, world: World) -> None:
    made = [await _placed(world, f"Same {n}", INTRANET, "a1") for n in range(4)]
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    assert (await restore_project(owner, INTRANET, 2)).status == 200
    shown = titles((await board(owner, INTRANET)).json(), "todo")
    expected = [f"Same {n}" for n, _ in sorted(enumerate(made), key=lambda pair: pair[1])]
    assert shown == expected
    keys = [await ranks(world, task_id) for task_id in made]
    assert len({key[0] for key in keys}) == len({key[1] for key in keys}) == 4


async def _many(world: World, count: int) -> None:
    """`count` To Do tasks of Intranet in one statement, with keys in reverse ID order."""
    await run(
        world.engine,
        "INSERT INTO task (id, title, team_id, project_id, workflow_state, project_board_rank,"
        " team_board_rank, created_by, updated_by)"
        " SELECT gen_random_uuid(), 'Bulk ' || n, :team, :project, 'todo',"
        " 'a' || lpad((:count - n)::text, 5, '0'), 'a' || lpad((:count - n)::text, 5, '0'),"
        " :by, :by FROM generate_series(1, :count) AS n",
        team=PLATFORM,
        project=INTRANET,
        count=count,
        by=world.users["admin"],
    )


async def _order(world: World, column: str) -> list[str]:
    rows: list[str] = await value(
        world.engine,
        f"SELECT json_agg(title ORDER BY {column}, id) FROM task WHERE project_id = :p",
        p=INTRANET,
    )
    return rows


# AC6 (Decision 13 A, spec 147 test guidance): a large restore in one transaction. Every task
# returns, the old order holds on both boards, every new key is after the old last key, and the
# write gives one `project.archive_changed` row. The time goes to the log only: I4-17 measures
# the hold time against the Decision 16 target
async def test_large_restore_in_one_transaction(app: FastAPI, world: World) -> None:
    await _many(world, LARGE)
    before = (await _order(world, "project_board_rank"), await _order(world, "team_board_rank"))
    owner = await world.browser(app, "owner")
    assert (await archive_project(owner, INTRANET, 1)).status == 200
    pos = await highest_pos(world.engine)
    started = time.monotonic()
    result = await restore_project(owner, INTRANET, 2)
    elapsed = time.monotonic() - started
    assert result.status == 200, result.body
    print(f"restore of {LARGE} tasks: {elapsed:.2f} s")  # noqa: T201
    after = (await _order(world, "project_board_rank"), await _order(world, "team_board_rank"))
    assert after == before
    lowest = await value(
        world.engine,
        "SELECT min(least(project_board_rank, team_board_rank)) FROM task WHERE project_id = :p",
        p=INTRANET,
    )
    assert lowest > f"a{LARGE - 1:05d}"
    assert await outbox_types(world, pos) == ["access.changed", "project.archive_changed"]
