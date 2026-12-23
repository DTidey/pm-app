"""Packet 043: the project-link change of a task (AC-15, 03-access-control section 2.1).

`update_task()` in `edit.py` runs it, for the link endpoint and for a general update with
`project_id`, so every write path applies the same authority. A link change is an access change
(AC-25 rule 20): it runs in the restart of packet 036, with `disclosure_revision` FOR UPDATE.

Lock order (DEC-29.4): the source and the destination project rows FOR SHARE in ID order, then
the four columns of the destination project board, then the task row (in `edit.py`).

Every denial raises NotFoundError: "A denied request gets the same response as for a missing
task" (section 2.1, DEC-37.8).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection

from pm.live.enums import Change, EventType
from pm.live.outbox import OutboxEvents, column_changed, task_changed
from pm.modules.activity.enums import ActivityAction
from pm.modules.activity.service import project_details, record_task_activity
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.ranks import Board, Column, bottom_rank, lock_columns
from pm.modules.tasks.schemas import TaskUpdate
from pm.policy.actions import Action, ProjectLinkRecord, ProjectRecord, TaskRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.write import LockMode, lock_projects


@dataclass(frozen=True)
class NewProject:
    """The destination of a project-link change: a project, or None for operational work."""

    project_id: uuid.UUID | None


def new_project(body: TaskUpdate, row: Any) -> NewProject | None:
    """The destination when the body changes the project link, else None."""
    if "project_id" in body.model_fields_set and body.project_id != row.project_id:
        return NewProject(body.project_id)
    return None


async def lock_link_projects(
    connection: AsyncConnection, actor: Actor, seen: Any, link: NewProject | None
) -> dict[uuid.UUID, ProjectRecord]:
    """Step 2: the task's project and the destination FOR SHARE, in ID order. Step 3: the four
    columns of the destination project board, where the card can land (KX-04).

    A destination that the actor cannot see raises NotFoundError, the missing-task answer.
    """
    candidates: tuple[uuid.UUID | None, ...] = (
        seen.project_id,
        link.project_id if link is not None else None,
    )
    ids = {project_id for project_id in candidates if project_id is not None}
    projects = await lock_projects(connection, actor, dict.fromkeys(ids, LockMode.SHARE))
    if link is not None and link.project_id is not None:
        columns = [Column(Board.PROJECT, link.project_id, state) for state in WorkflowState]
        await lock_columns(connection, columns)
    return projects


def check_link(
    actor: Actor, task: TaskRecord, projects: dict[uuid.UUID, ProjectRecord], link: NewProject
) -> None:
    """AC-15, AC-17 and LIF-03 for the locked task. NotFoundError on any denial (DEC-37.8)."""
    destination = projects.get(link.project_id) if link.project_id is not None else None
    record = ProjectLinkRecord(task, task.project, destination)
    if not authorize(actor, Action.TASK_LINK_PROJECT, record):
        raise NotFoundError()


async def link_values(connection: AsyncConnection, locked: Any, link: NewProject) -> dict[str, Any]:
    """The task columns of the change. KX-04: the card enters the destination project board at
    the bottom of its current column. The team board rank stays: the task stays on that board."""
    rank = None
    if link.project_id is not None:
        state = WorkflowState(locked.workflow_state)
        rank = await bottom_rank(connection, Column(Board.PROJECT, link.project_id, state))
    return {"project_id": link.project_id, "project_board_rank": rank}


async def record_link(
    connection: AsyncConnection, actor: Actor, locked: Any, link: NewProject, events: OutboxEvents
) -> None:
    """ACT-01: one entry with the old and the new project. Spec 025 section c: the events."""
    await record_task_activity(
        connection,
        actor_id=actor.user_id,
        action=ActivityAction.TASK_PROJECT_CHANGED,
        task_id=locked.id,
        project_id=link.project_id,
        details=project_details(locked.project_id, link.project_id),
    )
    # ARCHITECTURE.md 6.3: the task left the source project board. Packet 081 (AC-27 rule 12):
    # it also leaves the team board of a watcher who could read it only in its old scope, also
    # an operational task that moves into a project (spec 065 section a)
    left = [Board.TEAM.value]
    if locked.project_id is not None:
        left.insert(0, Board.PROJECT.value)
    source = {"task_id": locked.id, "project_id": locked.project_id, "team_id": locked.team_id}
    events.add(EventType.TASK_LEFT_BOARD, {**source, "boards": left})
    moved = _Linked(locked.id, link.project_id, locked.team_id)
    column_changed(events, moved, locked.workflow_state, Change.SCOPE)
    task_changed(events, moved, Change.SCOPE, ["project_id"])


@dataclass(frozen=True)
class _Linked:
    """The task after a project-link change, for the event payloads."""

    id: uuid.UUID
    project_id: uuid.UUID | None
    team_id: uuid.UUID


def link_change(locked: Any, link: NewProject) -> dict[str, Any]:
    """The `access.changed` payload. `task.left_board` carries the source for the boards.
    Packet 088 (spec 065 section f, round 7): `from_project_id` names the source project too, so
    `undo()` in `pm.live.affected` restores the old scope and finds an inbox that lost the task.
    The payload stays inside the server (AC-27 rule 14)."""
    return {
        "kind": ActivityAction.TASK_PROJECT_CHANGED.value,
        "task_id": locked.id,
        "project_id": link.project_id,
        "from_project_id": locked.project_id,
        "team_id": locked.team_id,
    }
