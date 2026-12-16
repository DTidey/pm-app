"""The access checks of many actors in a few queries (packet 056).

The access examination of the live hub checks the subscriptions of every user in one snapshot.
Each query is a `UNION ALL` of the policy selector of each actor (POL-01): the same SQL filters as
`permitted()`, with a column `n` that names the actor. Each row goes back only to that actor.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Integer, Row, Select, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.checks import ID_BATCH, SCOPE_BATCH, Check, Scope, _batches, _passes
from pm.modules.projects.models import project
from pm.modules.tasks.models import task
from pm.policy.actions import Action, ProjectRecord, authorize
from pm.policy.actor import Actor
from pm.policy.selectors import scope_visible, visible_projects, visible_tasks

BRANCH_BATCH = 250  # the branches of one UNION ALL. An inbox read has 2 for each user

Wanted = Mapping[int, tuple[Actor | None, set[uuid.UUID]]]


def _key(n: int) -> Any:
    return literal(n, Integer).label("n")


def _packed(branches: list[tuple[int, Select[Any]]]) -> list[list[Select[Any]]]:
    """Statements of at most BRANCH_BATCH branches and about ID_BATCH IDs each."""
    parts: list[list[Select[Any]]] = []
    current: list[Select[Any]] = []
    size = 0
    for count, branch in branches:
        if current and (size + count > ID_BATCH or len(current) == BRANCH_BATCH):
            parts.append(current)
            current, size = [], 0
        current.append(branch)
        size += count
    if current:
        parts.append(current)
    return parts


async def union_rows(
    connection: AsyncConnection, branches: list[tuple[int, Select[Any]]]
) -> list[Row[Any]]:
    """The rows of every branch, with few statements. Each branch is (its ID count, its select)."""
    rows: list[Row[Any]] = []
    for part in _packed(branches):
        statement = part[0] if len(part) == 1 else union_all(*part)
        rows.extend(await connection.execute(statement))
    return rows


async def readable_tasks(connection: AsyncConnection, wanted: Wanted) -> dict[int, set[uuid.UUID]]:
    """For each key, the task IDs that its actor can read now (`visible_tasks()`)."""
    branches = [
        (
            len(part),
            visible_tasks(actor).with_only_columns(_key(n), task.c.id).where(task.c.id.in_(part)),
        )
        for n, (actor, ids) in wanted.items()
        if actor is not None
        for part in _batches(sorted(ids), ID_BATCH)
    ]
    found: dict[int, set[uuid.UUID]] = {n: set() for n in wanted}
    for row in await union_rows(connection, branches):
        found[row.n].add(row.id)
    return found


async def _readable_boards(
    connection: AsyncConnection, wanted: Wanted
) -> dict[int, set[uuid.UUID]]:
    """For each key, the boards that its actor can read: `visible_projects()` and
    `authorize(project.board.read)`, as `permitted()`."""
    columns = (project.c.id, project.c.owner_id, project.c.archived, project.c.lifecycle_status)
    branches = [
        (
            len(part),
            visible_projects(actor)
            .with_only_columns(_key(n), *columns)
            .where(project.c.id.in_(part)),
        )
        for n, (actor, ids) in wanted.items()
        if actor is not None
        for part in _batches(sorted(ids), ID_BATCH)
    ]
    found: dict[int, set[uuid.UUID]] = {n: set() for n in wanted}
    for row in await union_rows(connection, branches):
        actor = wanted[row.n][0]
        if authorize(actor, Action.PROJECT_BOARD_READ, ProjectRecord.from_row(row)):
            found[row.n].add(row.id)
    return found


async def scopes_readable(
    connection: AsyncConnection, items: Sequence[tuple[Actor, Scope]]
) -> list[bool]:
    """For each pair, whether the actor can read a task in that scope (`scope_visible()`)."""
    results: list[bool] = []
    for part in _batches(list(items), SCOPE_BATCH):
        conditions = [
            scope_visible(actor, scope.project_id, scope.team_id).label(f"s{index}")
            for index, (actor, scope) in enumerate(part)
        ]
        row = (await connection.execute(select(*conditions))).one()
        results.extend(bool(value) for value in row)
    return results


async def permitted_many(
    connection: AsyncConnection, pairs: Sequence[tuple[Actor | None, Check | None]]
) -> list[bool]:
    """`permitted()` for many pairs of an actor and a check: one result for each pair."""
    keys: dict[Actor, int] = {}
    tasks: dict[int, tuple[Actor | None, set[uuid.UUID]]] = {}
    boards: dict[int, tuple[Actor | None, set[uuid.UUID]]] = {}
    for actor, check in pairs:
        if check is None or actor is None or not actor.enabled:
            continue
        n = keys.setdefault(actor, len(keys))
        if check.task is not None:
            tasks.setdefault(n, (actor, set()))[1].add(check.task)
        if check.board is not None:
            boards.setdefault(n, (actor, set()))[1].add(check.board)
    readable = await readable_tasks(connection, tasks)
    viewable = await _readable_boards(connection, boards)
    scoped = await _readable_old_scopes(connection, pairs, keys, readable)
    return [
        check is None
        or (
            actor is not None
            and actor.enabled
            and _passes(
                check,
                actor,
                readable.get(keys[actor], set()),
                viewable.get(keys[actor], set()),
                scoped.get(keys[actor], set()),
            )
        )
        for actor, check in pairs
    ]


async def _readable_old_scopes(
    connection: AsyncConnection,
    pairs: Sequence[tuple[Actor | None, Check | None]],
    keys: Mapping[Actor, int],
    readable: Mapping[int, set[uuid.UUID]],
) -> dict[int, set[Scope]]:
    """The old scopes that each actor can read, for the tasks that it cannot read now."""
    wanted = sorted(
        {
            (keys[actor], check.old_scope)
            for actor, check in pairs
            if actor is not None
            and actor in keys
            and check is not None
            and check.old_scope is not None
            and check.task not in readable.get(keys[actor], set())
        },
        key=lambda item: (item[0], str(item[1].project_id), str(item[1].team_id)),
    )
    actors = {n: actor for actor, n in keys.items()}
    found: dict[int, set[Scope]] = {}
    results = await scopes_readable(connection, [(actors[n], scope) for n, scope in wanted])
    for (n, scope), ok in zip(wanted, results, strict=True):
        if ok:
            found.setdefault(n, set()).add(scope)
    return found
