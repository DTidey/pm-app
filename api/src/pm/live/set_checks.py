"""The access checks of many actors in a few queries (packet 056).

The access examination of the live hub checks the subscriptions of every user in one snapshot.
Each query is a `UNION ALL` of the policy selector of each actor (POL-01): the same SQL filters as
`permitted()`, with a column `n` that names the actor. Each row goes back only to that actor.
"""

from __future__ import annotations

import asyncio
import contextlib
import uuid
from collections.abc import AsyncGenerator, AsyncIterator, Iterable, Mapping, Sequence
from typing import Any

from sqlalchemy import (
    ClauseElement,
    CompoundSelect,
    Integer,
    Row,
    Select,
    literal,
    select,
    union_all,
)
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql import visitors
from sqlalchemy.sql.elements import BindParameter

from pm.live.checks import (
    ID_BATCH,
    SCOPE_BATCH,
    Check,
    Scope,
    _passes,
    batches,
    changes_pass,
    hidden_keys,
    task_teams,
    team_boards_readable,
    team_records,
    viewer_keys,
)
from pm.modules.projects.models import project
from pm.modules.tasks.models import task
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.selectors import scope_visible, visible_projects, visible_tasks

BRANCH_BATCH = 250  # the branches of one UNION ALL. An inbox read has 2 for each user
# P (packet 059): the rows of one fetch of a server-side cursor. A streamed read decodes one part
# at a time and gives the event loop a turn between parts
STREAM_ROWS = 500
# Round 2 (Codex finding 2): the bind parameters of one statement, counted on the real branches.
# A margin under the 32,767 of asyncpg. PostgreSQL itself allows 65,535.
PARAM_BATCH = 30_000

Wanted = Mapping[int, tuple[Actor | None, set[uuid.UUID]]]
# Round 3 (Codex finding 1): the work units between two loop turns. A unit is one small step, for
# example one inbox, one change of an undo or one row. 20,000 units take a few milliseconds.
YIELD_UNITS = 20_000


class Pacer:
    """Gives the event loop a turn after every YIELD_UNITS units of synchronous work. A loop whose
    cost grows with subscriptions times changes or rows then never holds the loop for long, and
    the fail-closed bound fires on time (AC-27 rule 18)."""

    def __init__(self) -> None:
        self._units = 0

    async def step(self, units: int = 1) -> None:
        self._units += units
        if self._units >= YIELD_UNITS:
            self._units = 0
            await asyncio.sleep(0)


def _key(n: int) -> Any:
    return literal(n, Integer).label("n")


def bind_count(element: ClauseElement) -> int:
    """The bind parameters that the statement sends: one for each value of an expanding IN list,
    one for each other bind. The actor's team IDs count too (`selectors.py`)."""
    count = 0
    for item in visitors.iterate(element):
        if isinstance(item, BindParameter):
            count += len(item.value) if item.expanding and item.value is not None else 1
    return count


async def batched[T: ClauseElement](items: Iterable[T], limit: int) -> AsyncIterator[list[T]]:
    """Parts of at most `limit` items and PARAM_BATCH bind parameters. Round 2 (Codex finding 1):
    the caller builds each item only when this loop asks for it, and the loop yields to the event
    loop before each part. So a large set never holds the loop for longer than one part. One item
    over PARAM_BATCH goes alone, as the per-user statement of that actor did before."""
    part: list[T] = []
    size = 0
    for item in items:
        count = bind_count(item)
        if part and (size + count > PARAM_BATCH or len(part) == limit):
            await asyncio.sleep(0)
            yield part
            part, size = [], 0
        part.append(item)
        size += count
    if part:
        await asyncio.sleep(0)
        yield part


async def _unions(
    branches: Iterable[Select[Any]],
) -> AsyncIterator[Select[Any] | CompoundSelect[Any]]:
    """One statement for each part of the branches: the branch alone, or a UNION ALL."""
    async for part in batched(branches, BRANCH_BATCH):
        yield part[0] if len(part) == 1 else union_all(*part)


async def union_rows(
    connection: AsyncConnection, branches: Iterable[Select[Any]]
) -> list[Row[Any]]:
    """The rows of every branch, with few statements. Pass a generator: each branch is built
    only when its part runs."""
    rows: list[Row[Any]] = []
    async for statement in _unions(branches):
        rows.extend(await connection.execute(statement))
    return rows


async def streamed(
    connection: AsyncConnection, statement: Select[Any] | CompoundSelect[Any]
) -> AsyncGenerator[Sequence[Row[Any]]]:
    """The rows of `statement` in parts of at most STREAM_ROWS (packet 059).

    `execute()` on the async psycopg cursor fetches and decodes every row before it returns.
    `stream()` uses a server-side cursor instead: one `DECLARE` in the transaction of
    `connection`, so its snapshot, then one `FETCH` for each part. The loop gets a turn after
    each part. A Core select only: SQLAlchemy ignores `yield_per` for a `text()` statement.

    Round 3: the generator owns the cursor. Consume it in `contextlib.aclosing()`, so a cancel
    closes the cursor in the consuming task, before its transaction ends. Else the finalizer of
    the async generator closes it later, in another task. Round 4: the generator closes the
    result itself, because `stream()` does not on `GeneratorExit`."""
    options = {"yield_per": STREAM_ROWS}
    async with connection.stream(statement, execution_options=options) as result:
        # Round 4: `stream()` skips `AsyncResult.close()` on `GeneratorExit` and on any other
        # exception. Close it here, so psycopg sends `CLOSE` for the cursor inside the snapshot
        try:
            async for part in result.partitions():
                yield part
                await asyncio.sleep(0)
        finally:
            await result.close()


async def union_stream(
    connection: AsyncConnection, branches: Iterable[Select[Any]]
) -> AsyncGenerator[Sequence[Row[Any]]]:
    """The rows of every branch in parts, with the statements of `union_rows()` (packet 059).
    Consume it in `contextlib.aclosing()`, as `streamed()`."""
    async for statement in _unions(branches):
        async with contextlib.aclosing(streamed(connection, statement)) as parts:
            async for part in parts:
                yield part


async def readable_tasks(connection: AsyncConnection, wanted: Wanted) -> dict[int, set[uuid.UUID]]:
    """For each key, the task IDs that its actor can read now (`visible_tasks()`)."""
    branches = (
        visible_tasks(actor).with_only_columns(_key(n), task.c.id).where(task.c.id.in_(part))
        for n, (actor, ids) in wanted.items()
        if actor is not None
        for part in batches(sorted(ids), ID_BATCH)
    )
    found: dict[int, set[uuid.UUID]] = {n: set() for n in wanted}
    pacer = Pacer()
    for row in await union_rows(connection, branches):
        await pacer.step()
        found[row.n].add(row.id)
    return found


async def _readable_boards(
    connection: AsyncConnection, wanted: Wanted, action: Action = Action.PROJECT_BOARD_READ
) -> dict[int, set[uuid.UUID]]:
    """For each key, the boards that its actor can read: `visible_projects()` and
    `authorize(project.board.read)`, as `permitted()`. Packet 153: with `project.read`, the
    project pages."""
    columns = (project.c.id, project.c.owner_id, project.c.archived, project.c.lifecycle_status)
    branches = (
        visible_projects(actor).with_only_columns(_key(n), *columns).where(project.c.id.in_(part))
        for n, (actor, ids) in wanted.items()
        if actor is not None
        for part in batches(sorted(ids), ID_BATCH)
    )
    found: dict[int, set[uuid.UUID]] = {n: set() for n in wanted}
    pacer = Pacer()
    for row in await union_rows(connection, branches):
        await pacer.step()
        actor = wanted[row.n][0]
        if authorize(actor, action, ProjectRecord.from_row(row)):
            found[row.n].add(row.id)
    return found


async def scopes_readable(
    connection: AsyncConnection, items: Sequence[tuple[Actor, Scope]]
) -> list[bool]:
    """For each pair, whether the actor can read a task in that scope (`scope_visible()`)."""
    conditions = (scope_visible(actor, scope.project_id, scope.team_id) for actor, scope in items)
    results: list[bool] = []
    async for part in batched(conditions, SCOPE_BATCH):
        labelled = [condition.label(f"s{index}") for index, condition in enumerate(part)]
        row = (await connection.execute(select(*labelled))).one()
        results.extend(bool(value) for value in row)
    return results


async def permitted_many(
    connection: AsyncConnection,
    pairs: Sequence[tuple[Actor | None, Check | None]],
    pacer: Pacer | None = None,
) -> list[bool]:
    """`permitted()` for many pairs of an actor and a check: one result for each pair.
    Packet 062: each loop over the pairs takes a step of `pacer`, the Pacer of the caller."""
    pacer = pacer if pacer is not None else Pacer()
    keys: dict[Actor, int] = {}
    tasks: dict[int, tuple[Actor | None, set[uuid.UUID]]] = {}
    boards: dict[int, tuple[Actor | None, set[uuid.UUID]]] = {}
    team_ids: set[uuid.UUID] = set()  # packet 081: the team boards of the checks
    departures: set[uuid.UUID] = set()  # packet 081: the tasks of `off_team` checks
    pages: dict[int, tuple[Actor | None, set[uuid.UUID]]] = {}  # packet 153: project pages
    keys_named: set[str] = set()  # packet 153: the changed keys of viewer checks
    for actor, check in pairs:
        await pacer.step()
        if check is None or actor is None or not actor.enabled:
            continue
        n = keys.setdefault(actor, len(keys))
        if check.task is not None:
            tasks.setdefault(n, (actor, set()))[1].add(check.task)
        if check.board is not None:
            boards.setdefault(n, (actor, set()))[1].add(check.board)
        if check.team_board is not None:
            team_ids.add(check.team_board)
        if check.off_team is not None and check.task is not None:
            departures.add(check.task)
        if check.project is not None:
            pages.setdefault(n, (actor, set()))[1].add(check.project)
        keys_named |= viewer_keys(actor, (check,))
    readable = await readable_tasks(connection, tasks)
    projects = await _readable_boards(connection, pages, Action.PROJECT_READ)
    hidden = await hidden_keys(connection, keys_named)
    viewable = await _readable_boards(connection, boards)
    teams = await team_records(connection, team_ids) if team_ids else {}
    team_boards = {actor: team_boards_readable(actor, teams) for actor in keys} if teams else {}
    placed = await task_teams(connection, departures) if departures else {}
    scoped = await _readable_old_scopes(connection, pairs, keys, readable, pacer)
    changed = await _changes(connection, pairs, pacer)
    results: list[bool] = []
    for index, (actor, check) in enumerate(pairs):
        await pacer.step()
        results.append(
            check is None
            or (
                actor is not None
                and actor.enabled
                and changed.get(index, True)
                and _passes(
                    check,
                    actor,
                    readable.get(keys[actor], set()),
                    viewable.get(keys[actor], set()),
                    scoped.get(keys[actor], set()),
                    team_boards.get(actor, set()),
                    placed,
                    projects=projects.get(keys[actor], set()),
                    hidden=hidden,
                )
            )
        )
    return results


async def _changes(
    connection: AsyncConnection,
    pairs: Sequence[tuple[Actor | None, Check | None]],
    pacer: Pacer,
) -> dict[int, bool]:
    """Packet 110: the CF-10 part of each pair whose check names changed tasks. The loop takes a
    step of `pacer` for each pair (packet 062)."""
    wanted: list[tuple[int, Actor, Check]] = []
    for index, (actor, check) in enumerate(pairs):
        await pacer.step()
        if check is not None and check.changed and actor is not None and actor.enabled:
            wanted.append((index, actor, check))
    if not wanted:
        return {}
    results = await changes_pass(connection, [(actor, check) for _i, actor, check in wanted])
    return {index: ok for (index, _a, _c), ok in zip(wanted, results, strict=True)}


async def _readable_old_scopes(
    connection: AsyncConnection,
    pairs: Sequence[tuple[Actor | None, Check | None]],
    keys: Mapping[Actor, int],
    readable: Mapping[int, set[uuid.UUID]],
    pacer: Pacer,
) -> dict[int, set[Scope]]:
    """The old scopes that each actor can read, for the tasks that it cannot read now."""
    unique: set[tuple[int, Scope]] = set()
    for actor, check in pairs:
        await pacer.step()
        if (
            actor is not None
            and actor in keys
            and check is not None
            and check.old_scope is not None
            and check.task not in readable.get(keys[actor], set())
        ):
            unique.add((keys[actor], check.old_scope))
    # One call: a Pacer cannot split the sort (spec 062, "Open risks")
    wanted = sorted(
        unique, key=lambda item: (item[0], str(item[1].project_id), str(item[1].team_id))
    )
    actors: dict[int, Actor] = {}
    for actor, n in keys.items():
        await pacer.step()
        actors[n] = actor
    arguments: list[tuple[Actor, Scope]] = []
    for n, scope in wanted:
        await pacer.step()
        arguments.append((actors[n], scope))
    found: dict[int, set[Scope]] = {}
    results = await scopes_readable(connection, arguments)
    for (n, scope), ok in zip(wanted, results, strict=True):
        await pacer.step()
        if ok:
            found.setdefault(n, set()).add(scope)
    return found
