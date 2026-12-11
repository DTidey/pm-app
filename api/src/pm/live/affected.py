"""Which inbox an access change affects (AC-29 rule 2, spec 025 section d, packet 028).

C (AC-29 rule 2): a purge control goes only to a connection with an affected view open. The
`user:{id}` view (the inbox) is affected when the user has a notification whose task readability
differs between the state before and the state after the change (spec 025, affected views table).

The state after is the current state of the examination snapshot. The state before comes from the
`access.changed` payload keys of spec 026, "Event types", and the current state:
- `task_id`, `from_team_id`, `to_team_id`: a task scope change. Before: the old scope.
- `user_id`, `from_role`, `to_role`: the user's own role change. Before: the old role.
- `user_id`, `team_id`: the user's own membership change. A member now joined, else left.
- `team_id` only: a team retirement. Before: each member still has the team.
Any other payload affects no inbox: the examination then only closes subscriptions.
"""

from __future__ import annotations

import dataclasses
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.auth.models import Role
from pm.modules.notifications.inbox import own_visible
from pm.modules.notifications.models import notification
from pm.modules.tasks.models import task
from pm.modules.teams.models import team, team_membership
from pm.policy.actor import Actor
from pm.policy.selectors import scope_visible, visible_tasks

Change = Mapping[str, Any]
SCOPE_KEYS = frozenset({"task_id", "from_team_id", "to_team_id"})


def _uuid(value: Any) -> uuid.UUID | None:
    return uuid.UUID(value) if value is not None else None


async def _scope_change_differs(connection: AsyncConnection, actor: Actor, change: Change) -> bool:
    """The user has a notification of the task, and can read it in only one of the two states."""
    task_id = uuid.UUID(change["task_id"])
    own_row = exists().where(
        notification.c.recipient_id == actor.user_id, notification.c.task_id == task_id
    )
    if not await connection.scalar(select(own_row)):
        return False
    old_team = uuid.UUID(change["from_team_id"])
    before = scope_visible(actor, _uuid(change.get("project_id")), old_team)
    now = exists(visible_tasks(actor).with_only_columns(task.c.id).where(task.c.id == task_id))
    row = (await connection.execute(select(before.label("before"), now.label("now")))).one()
    return bool(row.before) != bool(row.now)


async def _membership_before(
    connection: AsyncConnection, actor: Actor, team_id: uuid.UUID
) -> Actor | None:
    """The actor before its own membership change of `team_id`. A retired team gave nothing."""
    if team_id in actor.team_ids:
        return dataclasses.replace(actor, team_ids=actor.team_ids - {team_id})
    retired = await connection.scalar(select(team.c.retired).where(team.c.id == team_id))
    if retired is not False:  # a retired or missing team: no access before either
        return None
    return dataclasses.replace(actor, team_ids=actor.team_ids | {team_id})


async def _retirement_before(
    connection: AsyncConnection, actor: Actor, team_id: uuid.UUID
) -> Actor | None:
    """The actor before the retirement of `team_id`, when the actor is a member of it."""
    member = exists().where(
        team_membership.c.team_id == team_id, team_membership.c.user_id == actor.user_id
    )
    if team_id in actor.team_ids or not await connection.scalar(select(member)):
        return None
    return dataclasses.replace(actor, team_ids=actor.team_ids | {team_id})


async def _own_before(connection: AsyncConnection, actor: Actor, change: Change) -> Actor | None:
    """The actor before a change of its own authority, or None when the change is not one."""
    keys = set(change) - {"kind"}
    if keys == {"team_id"}:
        return await _retirement_before(connection, actor, uuid.UUID(change["team_id"]))
    if _uuid(change.get("user_id")) != actor.user_id:
        return None
    if "from_role" in keys:
        old = change.get("from_role")
        return dataclasses.replace(actor, role=Role(old)) if old is not None else None
    if "team_id" in keys:
        return await _membership_before(connection, actor, uuid.UUID(change["team_id"]))
    return None


async def _own_rows(connection: AsyncConnection, actor: Actor) -> set[Any]:
    """The IDs of the actor's notifications whose task the actor can read (NT-02)."""
    return set((await connection.execute(own_visible(actor))).scalars())


async def inbox_affected(
    connection: AsyncConnection, actor: Actor, changes: Sequence[Change]
) -> bool:
    """True when one of the changes changed the readability of a notification of the actor."""
    for change in changes:
        if SCOPE_KEYS <= set(change):
            if await _scope_change_differs(connection, actor, change):
                return True
            continue
        before = await _own_before(connection, actor, change)
        if before is not None and await _own_rows(connection, before) != await _own_rows(
            connection, actor
        ):
            return True
    return False
