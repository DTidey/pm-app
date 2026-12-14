"""`POST /api/v1/tasks/{task_id}/reorder` -- packet 017 AC1 to AC6.

KX-04 and KX-10 (C, DEC-23), ARCHITECTURE.md 5.3 (C, DEC-31.4, the 64-character repair length P),
CON-01, ACT-01, AC-08 and its notes 9 to 13, AC-17, AC-18, LIF-01 to LIF-03 (C), DEC-29.4 (C).
AT-95 (project-board parts), AT-96 (without the live bullet). Packet 049 (DEC-47.6) adds the
AT-96 filter bullet (DEC-44.5).
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from fractional_indexing import generate_key_between

from access_support import World, run, value
from detail_support import assign
from identity_support import Browser
from pm.operator.access_fixture import project_id, team_id
from task_support import (
    CARD_KEYS,
    FORBIDDEN,
    INVALID_REFERENCE,
    NOT_FOUND,
    REORDER_CONFLICT_KEYS,
    board,
    board_order,
    create_project,
    create_task,
    insert_task,
    move,
    post,
    reorder,
    task_row,
    titles,
)

PLATFORM, DATA = team_id("Platform"), team_id("Data")
INTRANET, RESEARCH = project_id("Intranet refresh"), project_id("Research pipeline")
PRIVATE = project_id("Private budget")
OVERLAP_TIMEOUT_SECONDS = 10


async def _cards(
    browser: Browser, project: uuid.UUID | str, *names: str, team: uuid.UUID = PLATFORM
) -> dict[str, dict[str, Any]]:
    """Create tasks in To Do, in this order. Returns the cards by title."""
    created = {}
    for name in names:
        result = await create_task(browser, team, project, name)
        assert result.status == 201, result.body
        created[name] = result.json()
    return created


async def _fresh(app: FastAPI, world: World, *names: str) -> tuple[str, dict[str, Any]]:
    """A new organisation project of the owner with the named tasks in To Do."""
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Order"))["id"]
    return project, await _cards(owner, project, *names)


async def _todo(browser: Browser, project: uuid.UUID | str) -> list[str]:
    return titles((await board(browser, project, "limit=200")).json(), "todo")


# AC1 (KX-10): a card dropped between two neighbours lands between them
async def test_between_neighbours(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    contributor = await world.browser(app, "contributor")
    result = await reorder(
        contributor, cards["D"]["id"], before_id=cards["A"]["id"], after_id=cards["B"]["id"]
    )
    assert result.status == 200, result.body
    assert set(result.json()) == CARD_KEYS
    assert result.json()["id"] == cards["D"]["id"]
    assert await _todo(contributor, project) == ["A", "D", "B", "C"]


# AC1: with only `before_id`, the card goes directly after it
async def test_before_only(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["A"]["id"], before_id=cards["C"]["id"])).status == 200
    assert await _todo(owner, project) == ["B", "C", "A", "D"]


# AC1: with only `after_id`, the card goes directly before it
async def test_after_only(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["D"]["id"], after_id=cards["B"]["id"])).status == 200
    assert await _todo(owner, project) == ["A", "D", "B", "C"]


# AC1 (KX-10, AT-96): Move to top and Move to bottom act on the whole column, also on cards that
# are not loaded, archived cards and, on the team board, cards that the actor cannot read
async def test_top_and_bottom_whole_column(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Edges"))["id"]
    cards = await _cards(owner, project, "A", "B", "C")
    first = await value(world.engine, "SELECT min(project_board_rank) FROM task")
    top = generate_key_between(None, first)
    await insert_task(world.engine, PLATFORM, uuid.UUID(project), title="Archived", rank=top,
                      created_by=world.users["owner"])  # fmt: skip
    await run(world.engine, "UPDATE task SET archived = true WHERE title = 'Archived'")
    hidden = await _cards(owner, PRIVATE, "Hidden")  # Platform team board, unreadable for others
    contributor = await world.browser(app, "contributor")
    loaded = (await board(contributor, project, "limit=1")).json()
    assert titles(loaded, "todo") == ["A"]  # C is not loaded
    assert (await reorder(contributor, cards["C"]["id"], to="top")).status == 200
    assert (await board_order(world.engine, "project", project, "todo"))[:2] == ["C", "Archived"]
    assert (await reorder(contributor, cards["A"]["id"], to="bottom")).status == 200
    assert await _todo(contributor, project) == ["C", "B", "A"]
    team_result = await reorder(contributor, cards["B"]["id"], board="team", to="bottom")
    assert team_result.status == 200, team_result.body
    team_order = await board_order(world.engine, "team", PLATFORM, "todo")
    assert team_order[-1] == "B"
    assert team_order.index("Hidden") < team_order.index("B")
    assert hidden["Hidden"]["id"] not in team_result.body.decode()


# AC2 (KX-04, AT-95): each board has its own order. A reorder on one board never changes the
# other board.
async def test_other_board_keeps_order(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    owner = await world.browser(app, "owner")
    team_before = await board_order(world.engine, "team", PLATFORM, "todo")
    assert (await reorder(owner, cards["C"]["id"], to="top")).status == 200
    assert await board_order(world.engine, "project", project, "todo") == ["C", "A", "B"]
    assert await board_order(world.engine, "team", PLATFORM, "todo") == team_before
    assert (await reorder(owner, cards["A"]["id"], board="team", to="top")).status == 200
    assert (await board_order(world.engine, "team", PLATFORM, "todo"))[0] == "A"
    assert await board_order(world.engine, "project", project, "todo") == ["C", "A", "B"]


# AC2 (CON-01, ACT-01, KX-10): a narrow operation. No revision, no updated_at or updated_by
# change, and no activity event. Only the named board's rank changes.
async def test_narrow_operation(app: FastAPI, world: World) -> None:
    _project, cards = await _fresh(app, world, "A", "B")
    before = await task_row(world.engine, cards["B"]["id"])
    events = await value(world.engine, "SELECT count(*) FROM activity")
    result = await reorder(await world.browser(app, "contributor"), cards["B"]["id"], to="top")
    assert result.status == 200
    assert (result.json()["workflow_revision"], result.json()["scope_revision"]) == (1, 1)
    after = await task_row(world.engine, cards["B"]["id"])
    changed = {key for key in before if before[key] != after[key]}
    assert changed == {"project_board_rank"}
    assert await value(world.engine, "SELECT count(*) FROM activity") == events


# AC2 (AT-95): the order stays after a reload, in a new session of another user
async def test_order_survives_reload(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["C"]["id"], after_id=cards["A"]["id"])).status == 200
    assert await _todo(await world.browser(app, "admin"), project) == ["C", "A", "B"]


# AC2 (KX-04, AT-95): a new task goes to the bottom of To Do. Move to puts the card at the bottom
# of the destination column on both boards, also after a reorder.
async def test_new_task_and_move_to_go_to_bottom(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B")
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["B"]["id"], to="top")).status == 200
    await _cards(owner, project, "New")
    assert await _todo(owner, project) == ["B", "A", "New"]
    for name in ("A", "B"):
        card = (await task_row(world.engine, cards[name]["id"]))["workflow_revision"]
        assert (
            await move(owner, {**cards[name], "workflow_revision": card}, "blocked")
        ).status == 200
    assert await board_order(world.engine, "project", project, "blocked") == ["A", "B"]
    assert (await board_order(world.engine, "team", PLATFORM, "blocked"))[-2:] == ["A", "B"]


# AC3 (AC-08, AC-08 note 9): any Contributor who can view the task reorders it, whatever the team.
# The owner, an administrator and a Contributor with a team grant reorder on a restricted project.
@pytest.mark.parametrize(
    ("name", "project"),
    [("admin", PRIVATE), ("owner", PRIVATE), ("contributor", RESEARCH), ("stranger", INTRANET)],
)
async def test_who_reorders(app: FastAPI, world: World, name: str, project: uuid.UUID) -> None:
    cards = await _cards(await world.browser(app, "admin"), project, "X", "Y", team=DATA)
    result = await reorder(await world.browser(app, name), cards["Y"]["id"], to="top")
    assert result.status == 200, result.body


# AC3 (LIF-01, LIF-02, LIF-03 reorder cells, AC-19): no reorder on an archived task, or in a
# Completed, Cancelled or archived project, also for an administrator. 403 and nothing changes.
@pytest.mark.parametrize(
    "change",
    [
        "UPDATE task SET archived = true WHERE id = :task",
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :project",
        "UPDATE project SET lifecycle_status = 'cancelled' WHERE id = :project",
        "UPDATE project SET archived = true WHERE id = :project",
    ],
    ids=["archived-task", "completed", "cancelled", "archived-project"],
)
async def test_reorder_denied(app: FastAPI, world: World, change: str) -> None:
    project, cards = await _fresh(app, world, "A", "B")
    await run(world.engine, change, task=uuid.UUID(cards["B"]["id"]), project=uuid.UUID(project))
    before = await task_row(world.engine, cards["B"]["id"])
    for name in ("owner", "admin"):
        result = await reorder(await world.browser(app, name), cards["B"]["id"], to="top")
        assert (result.status, result.json()) == (403, FORBIDDEN), name
    assert await task_row(world.engine, cards["B"]["id"]) == before


# AC3 (AC-17, POL-01): an operational task of another team and a task in an invisible project
# give the same 404 as a missing task: status, body and headers
async def test_operational_and_invisible(app: FastAPI, world: World) -> None:
    operational = (await create_task(await world.browser(app, "contributor"), PLATFORM)).json()
    private = (await _cards(await world.browser(app, "owner"), PRIVATE, "Secret"))["Secret"]
    stranger = await world.browser(app, "stranger")
    contributor = await world.browser(app, "contributor")
    missing = await reorder(contributor, uuid.uuid7(), to="top")
    for browser, task in ((stranger, operational), (contributor, private)):
        hidden = await reorder(browser, task["id"], to="top")
        assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
        assert hidden.headers == missing.headers
    owner_result = await reorder(await world.browser(app, "owner"), operational["id"], board="team",
                                 to="top")  # fmt: skip
    assert owner_result.status == 200  # a Platform member reorders on the team board


# AC3 (AC-02, AC-08 note 11): a Portfolio viewer cannot read task records, so a reorder gives the
# same 404 as a missing task, also on a project that the viewer can see
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_viewer_reorder_is_not_found(app: FastAPI, world: World, name: str) -> None:
    cards = await _cards(await world.browser(app, "admin"), project_id("Finance review"), "F",
                         team=DATA)  # fmt: skip
    before = await task_row(world.engine, cards["F"]["id"])
    result = await reorder(await world.browser(app, name), cards["F"]["id"], to="top")
    assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await task_row(world.engine, cards["F"]["id"]) == before


# AC3 (AC-08 note 10, AC-18): a team board reorder needs the team board. A Contributor who is not
# a member of the team gets 403 there, and can still reorder on the project board.
async def test_team_board_needs_membership(app: FastAPI, world: World) -> None:
    project = (await create_project(await world.browser(app, "owner"), "Teams"))["id"]
    cards = await _cards(await world.browser(app, "owner"), project, "D1", "D2", team=DATA)
    contributor = await world.browser(app, "contributor")  # a Platform member, not a Data member
    denied = await reorder(contributor, cards["D2"]["id"], board="team", to="top")
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert (await reorder(contributor, cards["D2"]["id"], to="top")).status == 200
    admin = await world.browser(app, "admin")
    assert (await reorder(admin, cards["D2"]["id"], board="team", to="top")).status == 200


# AC4 (KX-10, AT-96): the request names the intended column. A task in another column, and an
# operational task named on a project board, give 409 with the current card. Nothing changes.
async def test_intended_column(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B")
    owner = await world.browser(app, "owner")
    before = await task_row(world.engine, cards["B"]["id"])
    result = await reorder(owner, cards["B"]["id"], column="blocked", to="top")
    assert result.status == 409
    assert set(result.json()) == REORDER_CONFLICT_KEYS
    assert result.json()["type"] == "reorder_conflict"
    assert set(result.json()["current"]) == CARD_KEYS
    assert result.json()["current"]["status"] == "todo"
    assert await task_row(world.engine, cards["B"]["id"]) == before
    operational = (await create_task(owner, PLATFORM)).json()
    on_project = await reorder(owner, operational["id"], to="top")
    assert (on_project.status, on_project.json()["current"]["id"]) == (409, operational["id"])


# AC4 (KX-10): one named neighbour left the column. The card goes next to the other one.
@pytest.mark.parametrize("kept", ["before", "after"])
async def test_one_neighbour_left(app: FastAPI, world: World, kept: str) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    owner = await world.browser(app, "owner")
    assert (await move(owner, cards["B"], "done")).status == 200
    body = {"before_id": cards["A"]["id"], "after_id": cards["B"]["id"]}
    if kept == "after":
        body = {"before_id": cards["B"]["id"], "after_id": cards["C"]["id"]}
    assert (await reorder(owner, cards["D"]["id"], **body)).status == 200
    assert await _todo(owner, project) == ["A", "D", "C"]


# AC4 (KX-10, AT-96): every named neighbour left. 409 with the current card, and nothing changes.
async def test_both_neighbours_left(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    owner = await world.browser(app, "owner")
    for name in ("A", "B"):
        assert (await move(owner, cards[name], "blocked")).status == 200
    before = await task_row(world.engine, cards["C"]["id"])
    result = await reorder(owner, cards["C"]["id"], before_id=cards["A"]["id"],
                           after_id=cards["B"]["id"])  # fmt: skip
    assert (result.status, result.json()["current"]["status"]) == (409, "todo")
    assert await task_row(world.engine, cards["C"]["id"]) == before


# AC4 adversarial (AC-08 note 12, P): a neighbour that the actor cannot read counts as left. The
# answer is the same as for a neighbour that does not exist.
async def test_unreadable_neighbour_counts_as_left(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    project = (await create_project(owner, "Visible"))["id"]
    cards = await _cards(owner, project, "A", "B")
    hidden = (await _cards(owner, PRIVATE, "Hidden"))["Hidden"]
    contributor = await world.browser(app, "contributor")
    alone = await reorder(contributor, cards["A"]["id"], board="team", before_id=hidden["id"])
    missing = await reorder(contributor, cards["A"]["id"], board="team", before_id=uuid.uuid7())
    assert alone.status == missing.status == 409
    assert alone.body == missing.body
    placed = await reorder(contributor, cards["B"]["id"], board="team", before_id=hidden["id"],
                           after_id=cards["A"]["id"])  # fmt: skip
    assert placed.status == 200
    team_order = await board_order(world.engine, "team", PLATFORM, "todo")
    assert team_order.index("B") == team_order.index("A") - 1


# AC4 adversarial: an archived neighbour is not on the board, so it counts as left
async def test_archived_neighbour_counts_as_left(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    await run(world.engine, "UPDATE task SET archived = true WHERE id = :id",
              id=uuid.UUID(cards["A"]["id"]))  # fmt: skip
    owner = await world.browser(app, "owner")
    result = await reorder(owner, cards["C"]["id"], before_id=cards["A"]["id"])
    assert result.status == 409


# AC4 (KX-10, AT-96): neighbours out of order (a stale view) still succeed. The card goes directly
# after `before_id`.
async def test_neighbours_out_of_order(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    owner = await world.browser(app, "owner")
    result = await reorder(owner, cards["A"]["id"], before_id=cards["C"]["id"],
                           after_id=cards["B"]["id"])  # fmt: skip
    assert result.status == 200
    assert await _todo(owner, project) == ["B", "C", "A", "D"]


def _overlap(monkeypatch: pytest.MonkeyPatch, before_lock: Any = None) -> list[str]:
    """Make reorders overlap: each waits at a barrier after its first read, before the column lock.
    `before_lock` runs once before the original lock, for a racing write."""
    barrier = asyncio.Barrier(2) if before_lock is None else None
    arrivals: list[str] = []
    original = __import__("pm.modules.tasks.reorder", fromlist=["lock_columns"]).lock_columns

    async def lock(connection: Any, columns: Any) -> None:
        if barrier is not None:
            async with asyncio.timeout(OVERLAP_TIMEOUT_SECONDS):
                await barrier.wait()
        else:
            await before_lock()
        arrivals.append("passed")
        await original(connection, columns)

    monkeypatch.setattr("pm.modules.tasks.reorder.lock_columns", lock)
    return arrivals


# AC5 (KX-10, AT-96): two reorders in the same column at the same moment both succeed. The last
# write sets the final position, so the two moved cards are at the top in some order.
async def test_concurrent_reorders_both_succeed(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    arrivals = _overlap(monkeypatch)
    owner, contributor = await world.browser(app, "owner"), await world.browser(app, "contributor")
    results = await asyncio.gather(
        reorder(owner, cards["D"]["id"], to="top"),
        reorder(contributor, cards["C"]["id"], to="top"),
    )
    assert [result.status for result in results] == [200, 200]
    assert arrivals == ["passed", "passed"]
    assert await _todo(owner, project) in (["C", "D", "A", "B"], ["D", "C", "A", "B"])


# AC5 (KX-10, AT-96): a move takes the task out of the named column while the reorder waits.
# The reorder gives 409 with the current card and changes no column. The move stays.
async def test_reorder_races_move(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    project, cards = await _fresh(app, world, "A", "B")
    mover = await world.browser(app, "contributor")

    async def move_first() -> None:
        assert (await move(mover, cards["B"], "in_progress")).status == 200

    _overlap(monkeypatch, move_first)
    result = await reorder(await world.browser(app, "owner"), cards["B"]["id"], to="top")
    assert (result.status, result.json()["current"]["status"]) == (409, "in_progress")
    row = await task_row(world.engine, cards["B"]["id"])
    assert (row["workflow_state"], row["workflow_revision"]) == ("in_progress", 2)
    assert await board_order(world.engine, "project", project, "in_progress") == ["B"]
    assert await board_order(world.engine, "project", project, "todo") == ["A"]


# AC5 (DEC-29.4): the project row, then the column lock, then the task rows in ID order, and
# only then the one rank write (review round 2: no row is written before it is locked)
async def test_lock_order(app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    ids = [uuid.UUID(cards[name]["id"]) for name in ("A", "B", "C")]
    await run(
        world.engine, "UPDATE task SET project_board_rank = 'a1' WHERE id = ANY(:ids)", ids=ids
    )
    calls: list[str] = []
    locked: list[list[uuid.UUID]] = []
    module = "pm.modules.tasks.reorder"
    # Packet 044 round 2: the respace is planned in memory and written in one write_ranks() call
    spies = (("lock_projects", "project"), ("lock_columns", "column"),
             ("lock_task_rows", "task rows"), ("write_ranks", "write"))  # fmt: skip
    for name, label in spies:
        original = getattr(__import__(module, fromlist=[name]), name)

        async def spy(*args: Any, _original: Any = original, _label: str = label) -> Any:
            calls.append(_label)
            result = await _original(*args)
            if _label == "task rows":
                locked.append(result)
            return result

        monkeypatch.setattr(f"{module}.{name}", spy)
    owner = await world.browser(app, "owner")
    result = await reorder(owner, cards["D"]["id"], before_id=cards["A"]["id"],
                           after_id=cards["B"]["id"])  # fmt: skip
    assert result.status == 200
    assert calls == ["project", "column", "task rows", "write"]
    column_ids = await value(world.engine, "SELECT json_agg(id ORDER BY id) FROM task"
                             " WHERE project_id = :p AND workflow_state = 'todo'",
                             p=uuid.UUID(project))  # fmt: skip
    assert locked == [[uuid.UUID(each) for each in column_ids]]
    assert locked[0] == sorted(locked[0])


# AC5 (DEC-29.4 step 4, review round 2): the lock statement locks the rows in ID order, in the
# mode of the later UPDATEs (FOR NO KEY UPDATE), so no lock is upgraded
def test_lock_statement_orders_by_id() -> None:
    from sqlalchemy.dialects.postgresql import dialect as postgresql_dialect

    from pm.modules.tasks import ranks
    from pm.modules.tasks.enums import WorkflowState

    captured: list[Any] = []

    class Capture:
        async def scalars(self, statement: Any) -> Any:
            captured.append(statement)

            class Rows:
                def all(self) -> list[uuid.UUID]:
                    return []

            return Rows()

    column = ranks.Column(ranks.Board.TEAM, uuid.uuid7(), WorkflowState.TODO)
    asyncio.run(ranks.lock_task_rows(Capture(), column, uuid.uuid7()))  # type: ignore[arg-type]
    sql = str(captured[0].compile(dialect=postgresql_dialect()))  # type: ignore[no-untyped-call]
    assert sql.rstrip().endswith("ORDER BY task.id FOR NO KEY UPDATE")


# AC5 (DEC-29.4 step 4, review round 2): a project-board reorder and a team-board reorder that
# respace the same two tasks in opposite roles both succeed without a deadlock retry
async def test_cross_board_respace_does_not_deadlock(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    project, cards = await _fresh(app, world, "X", "B", "C")
    ids = [uuid.UUID(cards[name]["id"]) for name in ("X", "B", "C")]
    await run(world.engine, "UPDATE task SET project_board_rank = 'a1', team_board_rank = 'a1'"
              " WHERE id = ANY(:ids)", ids=ids)  # fmt: skip
    barrier = asyncio.Barrier(2)
    module = "pm.modules.tasks.reorder"
    original = __import__(module, fromlist=["lock_task_rows"]).lock_task_rows

    async def lock_after_barrier(*args: Any) -> Any:
        async with asyncio.timeout(OVERLAP_TIMEOUT_SECONDS):
            await barrier.wait()  # both hold their own column lock here
        return await original(*args)

    retries: list[object] = []
    retryable = __import__("pm.policy.write", fromlist=["_retryable"])._retryable

    def counting(error: Any) -> bool:
        retries.append(error)
        return bool(retryable(error))

    monkeypatch.setattr(f"{module}.lock_task_rows", lock_after_barrier)
    monkeypatch.setattr("pm.policy.write._retryable", counting)
    owner = await world.browser(app, "owner")
    results = await asyncio.gather(
        reorder(owner, cards["B"]["id"], before_id=cards["X"]["id"]),  # respaces C
        reorder(owner, cards["C"]["id"], board="team", before_id=cards["X"]["id"]),  # respaces B
    )
    assert [result.status for result in results] == [200, 200]
    assert retries == []
    assert (await board_order(world.engine, "project", project, "todo"))[:2] == ["X", "B"]
    assert (await board_order(world.engine, "team", PLATFORM, "todo"))[:2] == ["X", "C"]


# AC6 (ARCHITECTURE.md 5.3): equal neighbour keys are respaced in the same transaction, and the
# card lands between them
async def test_equal_keys_respaced(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D")
    ids = [uuid.UUID(cards[name]["id"]) for name in ("A", "B", "C")]
    await run(
        world.engine, "UPDATE task SET project_board_rank = 'a1' WHERE id = ANY(:ids)", ids=ids
    )
    owner = await world.browser(app, "owner")
    assert await _todo(owner, project) == ["A", "B", "C", "D"]  # equal keys: id order
    result = await reorder(owner, cards["D"]["id"], before_id=cards["A"]["id"],
                           after_id=cards["B"]["id"])  # fmt: skip
    assert result.status == 200, result.body
    assert await _todo(owner, project) == ["A", "D", "B", "C"]
    distinct = await value(world.engine, "SELECT count(DISTINCT project_board_rank) FROM task"
                           " WHERE project_id = :p", p=uuid.UUID(project))  # fmt: skip
    assert distinct == 4


# AC6 (ARCHITECTURE.md 5.3 "Rank repair", P: 64 characters): a column with keys longer than 64
# characters is rewritten in the same order, inline. The other board does not change.
async def test_long_keys_repaired(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C")
    for length, name in ((70, "A"), (71, "B"), (72, "C")):
        await run(world.engine, "UPDATE task SET project_board_rank = :rank WHERE id = :id",
                  rank="a0" + "V" * length, id=uuid.UUID(cards[name]["id"]))  # fmt: skip
    team_before = await board_order(world.engine, "team", PLATFORM, "todo")
    owner = await world.browser(app, "owner")
    result = await reorder(owner, cards["C"]["id"], before_id=cards["A"]["id"],
                           after_id=cards["B"]["id"])  # fmt: skip
    assert result.status == 200, result.body
    assert await _todo(owner, project) == ["A", "C", "B"]
    longest = await value(world.engine, "SELECT max(char_length(project_board_rank)) FROM task"
                          " WHERE project_id = :p", p=uuid.UUID(project))  # fmt: skip
    assert longest <= 64
    assert await board_order(world.engine, "team", PLATFORM, "todo") == team_before


# AC6 adversarial: a short new key in a column that holds one over-long key repairs too
# Packet 044 round 3 (Codex finding 4): the reordered card holds the only overlong key. Its old key
# still starts the full-column repair, so B is rekeyed too. B starts at "a5", which no repair key
# of a two-card column equals.
async def test_one_long_key_starts_repair(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B")
    await run(world.engine, "UPDATE task SET project_board_rank = :rank WHERE id = :id",
              rank="a0" + "V" * 80, id=uuid.UUID(cards["A"]["id"]))  # fmt: skip
    await run(world.engine, "UPDATE task SET project_board_rank = 'a5' WHERE id = :id",
              id=uuid.UUID(cards["B"]["id"]))  # fmt: skip
    owner = await world.browser(app, "owner")
    assert (await reorder(owner, cards["A"]["id"], to="bottom")).status == 200
    assert await _todo(owner, project) == ["B", "A"]
    longest = await value(world.engine, "SELECT max(char_length(project_board_rank)) FROM task"
                          " WHERE project_id = :p", p=uuid.UUID(project))  # fmt: skip
    assert longest <= 64
    assert (await task_row(world.engine, cards["B"]["id"]))["project_board_rank"] != "a5"


# Packet 044 round 3: a drop has no old key in the destination column. A short destination
# column is not repaired, so its keys stay.
async def test_drop_from_long_key_does_not_repair_destination(app: FastAPI, world: World) -> None:
    project, cards = await _fresh(app, world, "A", "B")
    owner = await world.browser(app, "owner")
    moved = (await move(owner, cards["B"], "blocked")).json()
    before = (await task_row(world.engine, moved["id"]))["project_board_rank"]
    await run(world.engine, "UPDATE task SET project_board_rank = :rank WHERE id = :id",
              rank="a0" + "V" * 80, id=uuid.UUID(cards["A"]["id"]))  # fmt: skip
    body = {"status": "blocked", "expected_workflow_revision": 1, "expected_scope_revision": 1,
            "drop": {"board": "project", "before_id": moved["id"]}}  # fmt: skip
    assert (await post(owner, f"/api/v1/tasks/{cards['A']['id']}/move", body)).status == 200
    assert (await task_row(world.engine, moved["id"]))["project_board_rank"] == before
    assert await board_order(world.engine, "project", project, "blocked") == ["B", "A"]


# Adversarial (AC3, AC4): bodies that are not valid give 422, and nothing changes
@pytest.mark.parametrize(
    "body",
    [
        {"board": "project", "column": "todo"},  # no neighbour and no edge
        {"board": "project", "column": "todo", "to": "top", "before_id": str(uuid.uuid7())},
        {"board": "project", "column": "todo", "to": "middle"},
        {"board": "portfolio", "column": "todo", "to": "top"},
        {"board": "project", "column": "archived", "to": "top"},
        {"board": "project", "column": "todo", "to": "top", "rank": "a0"},
        {"board": "project", "column": "todo", "before_id": "not-a-uuid"},
        {"column": "todo", "to": "top"},
    ],
)
async def test_adversarial_bodies(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    _project, cards = await _fresh(app, world, "A", "B")
    before = await task_row(world.engine, cards["B"]["id"])
    owner = await world.browser(app, "owner")
    result = await post(owner, f"/api/v1/tasks/{cards['B']['id']}/reorder", body)
    assert result.status == 422, body
    assert await task_row(world.engine, cards["B"]["id"]) == before


# Adversarial: the same card twice, and the card as its own neighbour, give 422
async def test_adversarial_self_and_same_neighbours(app: FastAPI, world: World) -> None:
    _project, cards = await _fresh(app, world, "A", "B")
    owner = await world.browser(app, "owner")
    same = await reorder(owner, cards["B"]["id"], before_id=cards["A"]["id"],
                         after_id=cards["A"]["id"])  # fmt: skip
    assert same.status == 422
    itself = await reorder(owner, cards["B"]["id"], before_id=cards["B"]["id"])
    assert (itself.status, itself.json()) == (422, INVALID_REFERENCE)


# Packet 049 AC4 (KX-10, DEC-44.5, AT-96 filter bullet): with "Assigned to me" active, the board
# shows A, C and E. A reorder names the visible neighbours, as the board does. The card lands
# between them in the whole column, and every other card keeps its place.
@pytest.mark.parametrize(
    ("moved", "before", "after", "filtered"),
    [("E", "A", "C", ["A", "E", "C"]), ("A", "C", "E", ["C", "A", "E"])],
    ids=["up", "down"],
)
async def test_filtered_reorder_uses_visible_neighbours(
    app: FastAPI, world: World, moved: str, before: str, after: str, filtered: list[str]
) -> None:
    project, cards = await _fresh(app, world, "A", "B", "C", "D", "E")
    owner = await world.browser(app, "owner")
    for name in ("A", "C", "E"):
        assert (await assign(owner, cards[name]["id"], world.users["owner"])).status == 201
    mine = "assignment=me&limit=200"
    assert titles((await board(owner, project, mine)).json(), "todo") == ["A", "C", "E"]
    whole_before = await _todo(owner, project)
    assert whole_before == ["A", "B", "C", "D", "E"]
    result = await reorder(owner, cards[moved]["id"], before_id=cards[before]["id"],
                           after_id=cards[after]["id"])  # fmt: skip
    assert result.status == 200, result.body
    assert titles((await board(owner, project, mine)).json(), "todo") == filtered
    whole = await _todo(owner, project)
    assert whole.index(before) < whole.index(moved) < whole.index(after)
    # Every other card, hidden or visible, keeps its place in the whole column
    assert [n for n in whole if n != moved] == [n for n in whole_before if n != moved]
