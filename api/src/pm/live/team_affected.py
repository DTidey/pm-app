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

Packet 164 (AC-29 rule 2, AT-107): the places also hold each project link that a
`task.left_board` event on the team board names after the subscribe cutoff of the board (an
archive or a move). The hub can drop that departure when an access loss commits before its
screen, and then no frame tells the board. A departure at or before the cutoff never counts: the
board did not show that card. A board can then get an extra refetch, which carries no data.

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
from pm.live.enums import EventType
from pm.live.fanout import TEAM_BOARD
from pm.live.models import outbox
from pm.live.set_checks import Pacer, scopes_readable
from pm.modules.tasks.models import task
from pm.policy.actor import Actor

Change = Mapping[str, Any]
# A team board case: the actor, the index of its first change, the team of the board and the
# subscribe cutoff of the board (packet 164)
Case = tuple[Actor, int, uuid.UUID, int]
Place = uuid.UUID | None  # a project link of the team's tasks. None: operational work


def _whole_state(change: Change) -> bool:
    return not set(change) - {"kind"}


async def _team_places(
    connection: AsyncConnection, teams: list[uuid.UUID]
) -> dict[uuid.UUID, set[Place]]:
    """For each team, the project links of its unarchived tasks. None: operational work."""
    found: dict[uuid.UUID, set[Place]] = {team_id: set() for team_id in teams}
    for part in batches(teams, ID_BATCH):
        statement = (
            select(task.c.team_id, task.c.project_id)
            .where(task.c.team_id.in_(part), task.c.archived.is_(False))
            .distinct()
        )
        for row in await connection.execute(statement):
            found[row.team_id].add(row.project_id)
    return found


async def _departed_places(
    connection: AsyncConnection, teams: list[uuid.UUID], low: int, pacer: Pacer
) -> dict[uuid.UUID, dict[Place, int]]:
    """Packet 164: for each team, the project links that a team board departure after `low`
    names, each with its latest outbox position."""
    found: dict[uuid.UUID, dict[Place, int]] = {team_id: {} for team_id in teams}
    for part in batches(teams, ID_BATCH):
        statement = select(outbox.c.pos, outbox.c.payload).where(
            outbox.c.event_type == EventType.TASK_LEFT_BOARD.value,
            outbox.c.pos > low,
            outbox.c.payload["team_id"].astext.in_([str(team_id) for team_id in part]),
        )
        for row in await connection.execute(statement):
            await pacer.step()
            payload = row.payload
            if TEAM_BOARD not in payload.get("boards", []):
                continue
            project = payload.get("project_id")
            place = uuid.UUID(str(project)) if project is not None else None
            places = found[uuid.UUID(str(payload["team_id"]))]
            places[place] = max(places.get(place, 0), int(row.pos))
    return found


async def team_boards_affected(
    connection: AsyncConnection, changes: Sequence[Change], cases: Sequence[Case]
) -> list[bool]:
    """For each case, True when the changes from its index, undone together, change the
    readability of a place of the team's tasks for its actor. One snapshot gives both states."""
    pacer = Pacer()
    decided = [False] * len(cases)
    live: list[int] = []
    for n, (_actor, start, _team, _cutoff) in enumerate(cases):
        await pacer.step()
        if any(_whole_state(changes[index]) for index in range(start, len(changes))):
            decided[n] = True
        else:
            live.append(n)
    if not live:
        return decided
    befores = await _starts(connection, changes, [(cases[n][0], cases[n][1]) for n in live])
    teams = sorted({cases[n][2] for n in live})
    places = await _team_places(connection, teams)
    departed = await _departed_places(connection, teams, min(cases[n][3] for n in live), pacer)
    pairs: list[tuple[Actor, Scope]] = []
    spans: list[tuple[int, int, int, int]] = []  # case, start of the pairs, places, the before
    for n, before in zip(live, befores, strict=True):
        actor, start, team_id, cutoff = cases[n]
        retired_now = set(before.retired)
        for index in range(len(changes) - 1, start - 1, -1):
            await pacer.step()
            before.undo(actor, changes[index])
        before_actor = before.actor(actor, retired_now)
        shown = places[team_id] | {p for p, pos in departed[team_id].items() if pos > cutoff}
        scopes = [Scope(project_id, team_id) for project_id in sorted(shown, key=str)]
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
