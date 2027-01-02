"""Which project page an access change affects (AC-29 rules 1 and 2, packet 165).

Spec 147 section d, "Effects of an access change" (I4-10). C (AC-29 rule 1, AC-10 note 6,
AC-12): the RAG history and the grant list of a project page are protected values for the owner
and administrators. C (AC-29 rule 2): a user who keeps the page but loses these values gets
`view.refetch {sub}`, and the client purges them.

A project page that stays readable is affected when the user's manager status for its project
(`is_manager()`) differs between the state before and the state after the changes. Two changes
can alter it, and `_Before.undo()` of `pm.live.affected` undoes both:
- a role change of the user (`user_id`, `from_role`, `to_role`), for example an owner or an
  administrator downgraded to Portfolio viewer
- an owner transfer of the project (`project.owner_changed` with `from_user_id`): the former
  owner loses the values, and the new owner gains them.
A change that names no ID (for example `dev-seed`) is a change of the whole access state: it
affects every project page. Any other change leaves the manager status as it was. A page that the
user can no longer read closes instead (`topic_check()`, AC-27 rules 17 and 18).

Packet 170 (AC-25 rule 8, AC-29 rule 2): a task field mark change names no ID either, but it is no
whole-state change. It never alters the manager status, so it affects no project page.
`pm.live.field_affected` decides the mark change of a project or risk/issue field.
"""

from __future__ import annotations

import dataclasses
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.affected import OWNER_CHANGED, _Before
from pm.live.checks import ID_BATCH, batches
from pm.live.field_affected import MARK_KIND
from pm.live.set_checks import Pacer
from pm.modules.projects.models import project
from pm.policy.actions import ProjectRecord, is_manager
from pm.policy.actor import Actor

Change = Mapping[str, Any]
# A project page case: the actor, the index of its first change and the project of the page
Case = tuple[Actor, int, uuid.UUID]


def _whole_state(change: Change) -> bool:
    return not set(change) - {"kind"} and change.get("kind") != MARK_KIND


def _relevant(change: Change, actor: Actor, project_id: uuid.UUID) -> bool:
    """A change that can alter the manager status of `actor` for the project."""
    if change.get("kind") == OWNER_CHANGED:
        return str(change.get("project_id")) == str(project_id)
    if _whole_state(change):
        return True
    return "from_role" in change and str(change.get("user_id")) == str(actor.user_id)


async def _records(
    connection: AsyncConnection, project_ids: list[uuid.UUID]
) -> dict[uuid.UUID, ProjectRecord]:
    found: dict[uuid.UUID, ProjectRecord] = {}
    for part in batches(project_ids, ID_BATCH):
        statement = select(
            project.c.id, project.c.owner_id, project.c.archived, project.c.lifecycle_status
        ).where(project.c.id.in_(part))
        rows = await connection.execute(statement)
        found |= {row.id: ProjectRecord.from_row(row) for row in rows}
    return found


async def project_pages_affected(
    connection: AsyncConnection, changes: Sequence[Change], cases: Sequence[Case]
) -> list[bool]:
    """For each case, True when the changes from its index, undone together, change whether its
    actor manages the project of the page. One snapshot gives both states."""
    pacer = Pacer()
    decided = [False] * len(cases)
    live: list[tuple[int, list[Change]]] = []
    for n, (actor, start, project_id) in enumerate(cases):
        relevant: list[Change] = []
        for index in range(start, len(changes)):
            await pacer.step()
            if _relevant(changes[index], actor, project_id):
                relevant.append(changes[index])
        if any(_whole_state(change) for change in relevant):
            decided[n] = True
        elif relevant:
            live.append((n, relevant))
    if not live:
        return decided
    records = await _records(connection, sorted({cases[n][2] for n, _changes in live}, key=str))
    for n, relevant in live:
        actor, _start, project_id = cases[n]
        record = records.get(project_id)
        if record is None:
            continue
        before = _Before(actor.role, set(), set())
        for change in reversed(relevant):  # newest first
            await pacer.step()
            before.undo(actor, change)
        before_actor = before.actor(actor, set())
        owner = before.owners.get(project_id, record.owner_id)
        old = dataclasses.replace(record, owner_id=owner)
        was = before_actor is not None and is_manager(before_actor, old)
        decided[n] = was != is_manager(actor, record)
    return decided
