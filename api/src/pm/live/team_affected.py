"""Which team board an access change affects (AC-29 rule 2, packet 081, spec 065 section a).

C (AC-29 rule 2): a user can lose access to one project but keep the team board. The team board
subscription then gets `view.refetch {sub}`, and the client purges the cards of that project. A
purge control goes only to a connection with an affected view open.

A team board view is affected when the user's readability of a place of the team's tasks differs
between the state before and the state after the changes. A place is a project link and the
team, as in `scope_visible()`: each project that holds an unarchived task of the team, and the
operational work of the team. Both states use the same policy inputs as the inbox rule
(`pm.live.affected`): the state before undoes the role, membership and retirement changes.
Packet 158: it also undoes grant and visibility changes. A `{kind, project_id}` visibility
payload is not a whole-state change, so its undo branch decides the cards of that project.

A task move (a team change or a project link) is not undone here. The move sends its own
`task.left_board` and `column.changed` frames on the team boards (AC-27 rule 12). A change that
names no ID (for example `dev-seed`) is a change of the whole access state: it affects every
team board view.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.affected import _starts
from pm.live.checks import ID_BATCH, Scope, batches
from pm.live.set_checks import Pacer, scopes_readable
from pm.modules.tasks.models import task
from pm.policy.actor import Actor

Change = Mapping[str, Any]
# A team board case: the actor, the index of its first change and the team of the board
Case = tuple[Actor, int, uuid.UUID]


def _whole_state(change: Change) -> bool:
    return not set(change) - {"kind"}


async def _team_places(
    connection: AsyncConnection, teams: list[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID | None]]:
    """For each team, the project links of its unarchived tasks. None: operational work."""
    found: dict[uuid.UUID, set[uuid.UUID | None]] = {team_id: set() for team_id in teams}
    for part in batches(teams, ID_BATCH):
        statement = (
            select(task.c.team_id, task.c.project_id)
            .where(task.c.team_id.in_(part), task.c.archived.is_(False))
            .distinct()
        )
        for row in await connection.execute(statement):
            found[row.team_id].add(row.project_id)
    return found


async def team_boards_affected(
    connection: AsyncConnection, changes: Sequence[Change], cases: Sequence[Case]
) -> list[bool]:
    """For each case, True when the changes from its index, undone together, change the
    readability of a place of the team's tasks for its actor. One snapshot gives both states."""
    pacer = Pacer()
    decided = [False] * len(cases)
    live: list[int] = []
    for n, (_actor, start, _team) in enumerate(cases):
        await pacer.step()
        if any(_whole_state(changes[index]) for index in range(start, len(changes))):
            decided[n] = True
        else:
            live.append(n)
    if not live:
        return decided
    befores = await _starts(connection, changes, [(cases[n][0], cases[n][1]) for n in live])
    places = await _team_places(connection, sorted({cases[n][2] for n in live}))
    pairs: list[tuple[Actor, Scope]] = []
    spans: list[tuple[int, int, int, int]] = []  # case, start of the pairs, places, the before
    for n, before in zip(live, befores, strict=True):
        actor, start, team_id = cases[n]
        retired_now = set(before.retired)
        for index in range(len(changes) - 1, start - 1, -1):
            await pacer.step()
            before.undo(actor, changes[index])
        before_actor = before.actor(actor, retired_now)
        scopes = [Scope(project_id, team_id) for project_id in sorted(places[team_id], key=str)]
        spans.append((n, len(pairs), len(scopes), int(before_actor is not None)))
        pairs.extend((actor, scope) for scope in scopes)
        if before_actor is not None:
            pairs.extend((before_actor, scope) for scope in scopes)
    results = await scopes_readable(connection, pairs)
    for n, first, count, has_before in spans:
        await pacer.step(count + 1)
        after = results[first : first + count]
        before_results = results[first + count : first + 2 * count] if has_before else []
        decided[n] = after != (before_results or [False] * count)
    return decided
