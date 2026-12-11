"""Which inbox an access change affects (AC-29 rule 2, spec 025 section d, packet 028).

C (AC-29 rule 2): a purge control goes only to a connection with an affected view open. The
`user:{id}` view (the inbox) is affected when the user has a notification whose task readability
differs between the state before and the state after the changes (spec 025, affected views table).

Round 2, finding 2: both states use the same policy inputs and the same SQL filters. The state
after is the current state of the examination snapshot. The state before undoes every change of
the examination together, newest first, from the `access.changed` payload keys (spec 026):
- `task_id`, `from_team_id`, `to_team_id`: the task had its old scope (the earliest one wins)
- `user_id`, `from_role`, `to_role`: the user's own role was `from_role`. `null`: no profile
- `user_id`, `team_id`: the user's own membership changes direction: a member now joined, a
  non-member left. The undo runs on the evolving state, so two changes of one team stay right
- `team_id` only: the team was not retired. Its grants count again (`restored_team_ids`)
Any other payload changes nothing here: the examination then only closes subscriptions.
"""

from __future__ import annotations

import dataclasses
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role
from pm.live.checks import Scope
from pm.modules.notifications.models import notification
from pm.modules.tasks.models import task
from pm.modules.teams.models import team, team_membership
from pm.policy.actor import Actor
from pm.policy.selectors import scope_visible, visible_tasks

Change = Mapping[str, Any]
SCOPE_KEYS = frozenset({"task_id", "from_team_id", "to_team_id"})


def _uuid(value: Any) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


@dataclass
class _Before:
    """The user's state before the changes, built by undoing them."""

    role: Role | None  # None: the profile did not exist
    members: set[uuid.UUID]  # memberships, retired teams included
    retired: set[uuid.UUID]
    scopes: dict[uuid.UUID, Scope] = field(default_factory=dict)

    def undo(self, actor: Actor, change: Change) -> None:
        keys = set(change) - {"kind"}
        if SCOPE_KEYS <= keys:
            scope = Scope(_uuid(change.get("project_id")), uuid.UUID(change["from_team_id"]))
            self.scopes[uuid.UUID(change["task_id"])] = scope
        elif keys == {"team_id"}:
            self.retired.discard(uuid.UUID(change["team_id"]))
        elif _uuid(change.get("user_id")) == actor.user_id:
            if "from_role" in keys:
                old = change.get("from_role")
                self.role = Role(old) if old is not None else None
            elif "team_id" in keys:
                self.members ^= {uuid.UUID(change["team_id"])}

    def actor(self, actor: Actor, retired_now: set[uuid.UUID]) -> Actor | None:
        if self.role is None:
            return None
        return dataclasses.replace(
            actor,
            role=self.role,
            team_ids=frozenset(self.members - self.retired),
            restored_team_ids=frozenset(retired_now - self.retired),
        )


async def _start(connection: AsyncConnection, actor: Actor, changes: Sequence[Change]) -> _Before:
    """The current state, with the retired teams among the memberships and the changes."""
    members = set(
        (
            await connection.execute(
                select(team_membership.c.team_id).where(team_membership.c.user_id == actor.user_id)
            )
        ).scalars()
    )
    named = {uuid.UUID(change["team_id"]) for change in changes if change.get("team_id")}
    candidates = sorted(members | named)
    retired = set(
        (
            await connection.execute(
                select(team.c.id).where(team.c.id.in_(candidates), team.c.retired.is_(True))
            )
        ).scalars()
    )
    return _Before(actor.role, members, retired)


async def _readable(
    connection: AsyncConnection, actor: Actor | None, task_ids: set[uuid.UUID]
) -> set[uuid.UUID]:
    if actor is None or not task_ids:
        return set()
    statement = (
        visible_tasks(actor).with_only_columns(task.c.id).where(task.c.id.in_(sorted(task_ids)))
    )
    return set((await connection.execute(statement)).scalars())


async def _readable_in_scopes(
    connection: AsyncConnection, actor: Actor | None, scopes: dict[uuid.UUID, Scope]
) -> set[uuid.UUID]:
    if actor is None or not scopes:
        return set()
    ordered = sorted(scopes)
    conditions = [
        scope_visible(actor, scopes[task_id].project_id, scopes[task_id].team_id).label(f"s{n}")
        for n, task_id in enumerate(ordered)
    ]
    row = (await connection.execute(select(*conditions))).one()
    return {task_id for task_id, readable in zip(ordered, row, strict=True) if readable}


async def inbox_affected(
    connection: AsyncConnection, actor: Actor, changes: Sequence[Change]
) -> bool:
    """True when the changes, undone together, change the readability of a notification of the
    actor. One snapshot gives both states."""
    rows = set(
        (
            await connection.execute(
                select(notification.c.task_id)
                .where(notification.c.recipient_id == actor.user_id)
                .distinct()
            )
        ).scalars()
    )
    if not rows:
        return False
    before = await _start(connection, actor, changes)
    retired_now = set(before.retired)
    for change in reversed(changes):
        before.undo(actor, change)
    before_actor = before.actor(actor, retired_now)
    moved = {task_id: scope for task_id, scope in before.scopes.items() if task_id in rows}
    then = await _readable(connection, before_actor, rows - set(moved))
    then |= await _readable_in_scopes(connection, before_actor, moved)
    return then != await _readable(connection, actor, rows)
