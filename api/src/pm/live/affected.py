"""Which inbox an access change affects (AC-29 rule 2, spec 025 section d, packet 028).

C (AC-29 rule 2): a purge control goes only to a connection with an affected view open. The
`user:{id}` view (the inbox) is affected when the user has a notification whose task readability
differs between the state before and the state after the changes (spec 025, affected views table).

Round 2, finding 2: both states use the same policy inputs and the same SQL filters. The state
after is the current state of the examination snapshot. The state before undoes every change of
the examination together, newest first, from the `access.changed` payload keys (spec 026):
- `task_id`, `from_team_id`, `to_team_id`: the task had its old scope (the earliest one wins)
- `tasks` (packet 087, a bulk team change): the same, for each scope record of the list
- `task_id`, `from_project_id`, `team_id` (packet 088, a project-link change): the task had the
  source project, or no project, with the same responsible team
- `user_id`, `from_role`, `to_role`: the user's own role was `from_role`. `null`: no profile
- `user_id`, `team_id`: the user's own membership changes direction: a member now joined, a
  non-member left. The undo runs on the evolving state, so two changes of one team stay right
- `team_id` only: the team was not retired. Its grants count again (`restored_team_ids`)
- packet 158 (spec 147 section d), by `kind`: `project.grant_added` with `project_id` and
  `user_id` or `team_id`: the grant was absent (`hidden_grants`). `project.grant_removed`: the
  grant was present (`restored_grants`). `project.visibility_changed` with `project_id` only: the
  project had the other visibility (`replaced_visibility`). The route writes no payload for an
  unchanged visibility, so each payload swaps the two values, starting from this snapshot
- packet 165 (spec 147 section d), by `kind`: `project.owner_changed` with `project_id`,
  `from_user_id` and `to_user_id`: the project had the former owner (`replaced_owners`). The undo
  runs newest first, so the oldest transfer of one project decides
Any other payload changes nothing here: the examination then only closes subscriptions.

Packet 056: `inboxes_affected()` decides the inboxes of every user of an examination in the same
few queries. Each user keeps its own state before and its own state after.
"""

from __future__ import annotations

import contextlib
import dataclasses
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role
from pm.live.checks import ID_BATCH, Scope, batches
from pm.live.set_checks import Pacer, readable_tasks, scopes_readable, streamed
from pm.modules.activity.enums import ActivityAction
from pm.modules.notifications.models import notification
from pm.modules.projects.enums import Visibility
from pm.modules.projects.models import project
from pm.modules.teams.models import team, team_membership
from pm.policy.actor import Actor, ProjectGrant

Change = Mapping[str, Any]
SCOPE_KEYS = frozenset({"task_id", "from_team_id", "to_team_id"})
LINK_KEYS = frozenset({"task_id", "from_project_id", "team_id"})
# Packet 158: the `kind` values of the grant and visibility changes (spec 147 section d)
GRANT_ADDED = ActivityAction.PROJECT_GRANT_ADDED.value
GRANT_REMOVED = ActivityAction.PROJECT_GRANT_REMOVED.value
VISIBILITY_CHANGED = ActivityAction.PROJECT_VISIBILITY_CHANGED.value
OWNER_CHANGED = ActivityAction.PROJECT_OWNER_CHANGED.value  # packet 165
OTHER_VISIBILITY = {
    Visibility.ORGANISATION: Visibility.RESTRICTED,
    Visibility.RESTRICTED: Visibility.ORGANISATION,
}


def _uuid(value: Any) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


@dataclass
class _Before:
    """The user's state before the changes, built by undoing them."""

    role: Role | None  # None: the profile did not exist
    members: set[uuid.UUID]  # memberships, retired teams included
    retired: set[uuid.UUID]
    scopes: dict[uuid.UUID, Scope] = field(default_factory=dict)
    # Packet 158: the grants that the undone changes name. True: the grant was present
    grants: dict[ProjectGrant, bool] = field(default_factory=dict)
    # Packet 158: the visibility of each project that a change names, from the snapshot on
    visibility: dict[uuid.UUID, Visibility] = field(default_factory=dict)
    # Packet 165: the owner of each project before the transfers that the undone changes name
    owners: dict[uuid.UUID, uuid.UUID] = field(default_factory=dict)

    def undo(self, actor: Actor, change: Change) -> None:
        kind = change.get("kind")
        if kind == OWNER_CHANGED:
            self.owners[uuid.UUID(change["project_id"])] = uuid.UUID(change["from_user_id"])
            return
        if kind in (GRANT_ADDED, GRANT_REMOVED):
            self._old_grant(change, present=kind == GRANT_REMOVED)
            return
        if kind == VISIBILITY_CHANGED:
            self._old_visibility(change)
            return
        keys = set(change) - {"kind"}
        if SCOPE_KEYS <= keys:
            self._old_scope(change)
        elif LINK_KEYS <= keys:
            scope = Scope(_uuid(change["from_project_id"]), uuid.UUID(change["team_id"]))
            self.scopes[uuid.UUID(change["task_id"])] = scope
        elif keys == {"tasks"}:
            for record in change["tasks"]:
                self._old_scope(record)
        elif keys == {"team_id"}:
            self.retired.discard(uuid.UUID(change["team_id"]))
        elif _uuid(change.get("user_id")) == actor.user_id:
            if "from_role" in keys:
                old = change.get("from_role")
                self.role = Role(old) if old is not None else None
            elif "team_id" in keys:
                self.members ^= {uuid.UUID(change["team_id"])}

    def _old_scope(self, change: Change) -> None:
        scope = Scope(_uuid(change.get("project_id")), uuid.UUID(change["from_team_id"]))
        self.scopes[uuid.UUID(change["task_id"])] = scope

    def _old_grant(self, change: Change, *, present: bool) -> None:
        """Packet 158: before an addition the grant was absent, before a removal present. The
        undo runs newest first, so the oldest change of one grant decides."""
        grant = ProjectGrant(
            uuid.UUID(change["project_id"]),
            _uuid(change.get("user_id")),
            _uuid(change.get("team_id")),
        )
        if (grant.user_id is None) != (grant.team_id is None):
            self.grants[grant] = present

    def _old_visibility(self, change: Change) -> None:
        """Packet 158: before the change the project had the other visibility."""
        project_id = uuid.UUID(change["project_id"])
        if project_id in self.visibility:
            self.visibility[project_id] = OTHER_VISIBILITY[self.visibility[project_id]]

    def actor(self, actor: Actor, retired_now: set[uuid.UUID]) -> Actor | None:
        if self.role is None:
            return None
        return dataclasses.replace(
            actor,
            role=self.role,
            team_ids=frozenset(self.members - self.retired),
            restored_team_ids=frozenset(retired_now - self.retired),
            restored_grants=frozenset(grant for grant, present in self.grants.items() if present),
            hidden_grants=frozenset(grant for grant, present in self.grants.items() if not present),
            replaced_visibility=frozenset(self.visibility.items()),
            replaced_owners=frozenset(self.owners.items()),
        )


# Round 4 (Codex R3 finding 2): an actor and the index of its first change in the one change list
# that every case shares. A case holds no copy of its changes.
Case = tuple[Actor, int]


async def _notified(
    connection: AsyncConnection, users: list[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """The task IDs of the notifications of each user, ID_BATCH users for each statement.
    Packet 059: the rows stream in parts."""
    found: dict[uuid.UUID, set[uuid.UUID]] = {}
    pacer = Pacer()
    for part in batches(users, ID_BATCH):
        statement = (
            select(notification.c.recipient_id, notification.c.task_id)
            .where(notification.c.recipient_id.in_(part))
            .distinct()
        )
        async with contextlib.aclosing(streamed(connection, statement)) as parts:
            async for rows in parts:  # round 3: the cursor closes in this task
                for row in rows:
                    await pacer.step()
                    found.setdefault(row.recipient_id, set()).add(row.task_id)
    return found


async def _starts(
    connection: AsyncConnection, changes: Sequence[Change], cases: Sequence[Case]
) -> list[_Before]:
    """The current state of each case, with the retired teams among the user's memberships and
    the teams that its changes name. Packet 059: the memberships stream in parts."""
    users = sorted({actor.user_id for actor, _start in cases})
    members: dict[uuid.UUID, set[uuid.UUID]] = {user_id: set() for user_id in users}
    pacer = Pacer()
    for part in batches(users, ID_BATCH):
        statement = select(team_membership.c.user_id, team_membership.c.team_id).where(
            team_membership.c.user_id.in_(part)
        )
        async with contextlib.aclosing(streamed(connection, statement)) as parts:
            async for rows in parts:  # round 3: the cursor closes in this task
                for row in rows:
                    await pacer.step()
                    members[row.user_id].add(row.team_id)
    candidates: list[set[uuid.UUID]] = []
    every: set[uuid.UUID] = set()
    for actor, start in cases:  # cases times (teams and changes): it yields as it goes
        await pacer.step(len(members[actor.user_id]))
        teams = set(members[actor.user_id])
        for index in range(start, len(changes)):
            await pacer.step()
            if changes[index].get("team_id"):
                teams.add(uuid.UUID(changes[index]["team_id"]))
        candidates.append(teams)
        every |= teams
    named = sorted(every)
    retired: set[uuid.UUID] = set()
    for part in batches(named, ID_BATCH):
        statement = select(team.c.id).where(team.c.id.in_(part), team.c.retired.is_(True))
        retired |= set((await connection.execute(statement)).scalars())
    visibility = await _visibility(connection, changes, pacer)
    befores: list[_Before] = []
    for (actor, _start), teams in zip(cases, candidates, strict=True):
        await pacer.step(len(teams) + len(visibility))
        before = _Before(actor.role, set(members[actor.user_id]), retired & teams)
        before.visibility = dict(visibility)
        befores.append(before)
    return befores


async def _visibility(
    connection: AsyncConnection, changes: Sequence[Change], pacer: Pacer
) -> dict[uuid.UUID, Visibility]:
    """Packet 158: the visibility in this snapshot of each project of a visibility change. One
    paced pass over the changes, shared by every case."""
    found_ids: set[uuid.UUID] = set()
    for change in changes:
        await pacer.step()
        if change.get("kind") == VISIBILITY_CHANGED:
            found_ids.add(uuid.UUID(change["project_id"]))
    named = sorted(found_ids)
    found: dict[uuid.UUID, Visibility] = {}
    for part in batches(named, ID_BATCH):
        statement = select(project.c.id, project.c.visibility).where(project.c.id.in_(part))
        found |= {row.id: Visibility(row.visibility) for row in await connection.execute(statement)}
    return found


async def inboxes_affected(
    connection: AsyncConnection, changes: Sequence[Change], cases: Sequence[Case]
) -> list[bool]:
    """Packet 056: for each pair of an actor and the index of its first change, True when the
    changes from that index, undone together, change the readability of a notification of the
    actor. One snapshot gives both states. Every case shares the same few queries and the same
    change list."""
    notified = await _notified(connection, sorted({actor.user_id for actor, _s in cases}))
    live = [n for n, (actor, _start) in enumerate(cases) if notified.get(actor.user_id)]
    if not live:
        return [False] * len(cases)
    befores = await _starts(connection, changes, [cases[n] for n in live])
    wanted: dict[int, tuple[Actor | None, set[uuid.UUID]]] = {}
    moved_scopes: list[tuple[int, Actor, uuid.UUID, Scope]] = []
    pacer = Pacer()
    for n, before in zip(live, befores, strict=True):
        actor, start = cases[n]
        rows = notified[actor.user_id]
        await pacer.step(len(rows))  # cases times rows
        retired_now = set(before.retired)
        for index in range(len(changes) - 1, start - 1, -1):  # newest first, it yields inside
            await pacer.step()
            before.undo(actor, changes[index])
        before_actor = before.actor(actor, retired_now)
        moved = {task_id: scope for task_id, scope in before.scopes.items() if task_id in rows}
        wanted[2 * n] = (before_actor, rows - set(moved))
        wanted[2 * n + 1] = (actor, rows)
        if before_actor is not None:
            moved_scopes.extend((n, before_actor, task_id, moved[task_id]) for task_id in moved)
    readable = await readable_tasks(connection, wanted)
    in_scopes = await scopes_readable(connection, [(a, scope) for _n, a, _t, scope in moved_scopes])
    for (n, _actor, task_id, _scope), ok in zip(moved_scopes, in_scopes, strict=True):
        if ok:
            readable[2 * n].add(task_id)
    decided = [False] * len(cases)
    for n in live:
        await pacer.step(len(readable[2 * n + 1]) + 1)
        decided[n] = readable[2 * n] != readable[2 * n + 1]
    return decided
