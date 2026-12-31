"""Read task activity (packet 019, ACT-01, AC-22): current task readers read the authorised
activity of a task, newest first.

The task must be readable now through `visible_tasks()`, so a Portfolio viewer, a missing task
and an unreadable task get the same 404. Only `task_readers` entries are returned. Team and
project labels are resolved at read time through the selectors, and a reference that the reader
cannot read now is redacted (ACT-01).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import user
from pm.common.pagination import (
    InvalidCursorError,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.modules.activity.enums import ActivityAction, Audience
from pm.modules.activity.models import activity
from pm.modules.activity.schemas import ActivityPage, ProjectLabel, TeamLabel
from pm.modules.activity.values import definitions_of, hidden_entries, last_move, value_items
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project
from pm.modules.tasks.models import task
from pm.modules.tasks.schemas import UserRef
from pm.modules.teams.models import team
from pm.policy.actor import Actor
from pm.policy.errors import NotFoundError
from pm.policy.selectors import visible_projects, visible_tasks, visible_teams
from pm.policy.snapshot import actor_snapshot

# Packet 043 (round 2): the actions that this reader can show. A row with another action, for
# example one that a later revision added and a downgrade kept (NOT VALID), is left out of the
# page and the total. It names no data and never raises.
READABLE_ACTIONS = frozenset(action.value for action in ActivityAction)
NO_DETAILS = frozenset(
    {ActivityAction.TASK_COMMENT_ADDED, ActivityAction.TASK_ARCHIVED, ActivityAction.TASK_RESTORED}
)

HIDDEN_TEAM = TeamLabel(id=None, name=None)
HIDDEN_PROJECT = ProjectLabel(id=None, display_id=None, name=None)


class Labels:
    """The current labels of the people, teams and projects that a page of entries names."""

    def __init__(self) -> None:
        self.fields: dict[str, Any] = {}  # packet 086: the definitions by key
        self.users: dict[str, UserRef] = {}
        self.teams: dict[str, TeamLabel] = {}
        self.projects: dict[str, ProjectLabel] = {}

    def user(self, user_id: str) -> UserRef:
        return self.users.get(user_id, UserRef(id=uuid.UUID(user_id), name=""))

    def team(self, team_id: str) -> TeamLabel:
        return self.teams.get(team_id, HIDDEN_TEAM)

    def project(self, project_id: str | None) -> ProjectLabel | None:
        return None if project_id is None else self.projects.get(project_id, HIDDEN_PROJECT)


def _ids(rows: list[Any], keys: tuple[str, ...]) -> set[uuid.UUID]:
    found = {uuid.UUID(row.details[key]) for row in rows for key in keys if row.details.get(key)}
    return found


async def _labels(connection: AsyncConnection, actor: Actor, rows: list[Any]) -> Labels:
    labels = Labels()
    people = {row.actor_id for row in rows} | _ids(
        rows, ("user_id", "removed_user_id", "added_user_id")
    )
    names = select(user.c.id, user.c.name).where(user.c.id.in_(people))
    for person in (await connection.execute(names)).all():
        labels.users[str(person.id)] = UserRef(id=person.id, name=person.name)
    team_ids = _ids(rows, ("team_id", "from_team_id", "to_team_id"))
    readable_teams = visible_teams(actor).where(team.c.id.in_(team_ids))
    for found_team in (await connection.execute(readable_teams)).all():
        labels.teams[str(found_team.id)] = TeamLabel(id=found_team.id, name=found_team.name)
    project_ids = _ids(rows, ("project_id", "from_project_id", "to_project_id"))
    readable_projects = visible_projects(actor).where(project.c.id.in_(project_ids))
    for found in (await connection.execute(readable_projects)).all():
        display_id = f"{PROJECT_PREFIX}{found.display_number}"
        labels.projects[str(found.id)] = ProjectLabel(
            id=found.id, display_id=display_id, name=found.name
        )
    labels.fields = await definitions_of(connection, rows)
    return labels


def _entry(row: Any, labels: Labels) -> dict[str, Any]:
    """One entry as the schema input. The details hold identifiers only (ACT-01)."""
    details = row.details
    entry: dict[str, Any] = {
        "id": row.id,
        "occurred_at": row.occurred_at,
        "action": row.action,
        "actor": labels.user(str(row.actor_id)),
    }
    action = ActivityAction(row.action)
    if action is ActivityAction.TASK_CREATED:
        entry.update(
            state=details["state"],
            team=labels.team(details["team_id"]),
            project=labels.project(details.get("project_id")),
        )
    elif action is ActivityAction.TASK_WORKFLOW_CHANGED:
        entry.update(from_state=details["from_state"], to_state=details["to_state"])
    elif action is ActivityAction.TASK_EDITED:
        entry.update(fields=details["fields"])
    elif action is ActivityAction.TASK_TEAM_CHANGED:
        entry.update(
            from_team=labels.team(details["from_team_id"]),
            to_team=labels.team(details["to_team_id"]),
        )
    elif action is ActivityAction.TASK_PROJECT_CHANGED:
        entry.update(
            from_project=labels.project(details["from_project_id"]),
            to_project=labels.project(details["to_project_id"]),
        )
    elif action is ActivityAction.TASK_CUSTOM_VALUES_CHANGED:
        entry.update(changes=value_items(details, labels.fields))
    elif action is ActivityAction.TASK_CUSTOM_VALUES_REMOVED:  # CF-17: no key, no value
        entry.update(project=labels.project(details["project_id"]))
    elif action is ActivityAction.TASK_ASSIGNEE_REPLACED:  # packet 087: "replaced X with Y"
        entry.update(
            removed_assignee=labels.user(details["removed_user_id"]),
            added_assignee=labels.user(details["added_user_id"]),
        )
    elif action in NO_DETAILS:  # packet 077: no text, no comment ID. Packet 157: no details
        pass
    else:
        entry.update(assignee=labels.user(details["user_id"]))
    return entry


def cursor_context(task_id: uuid.UUID) -> str:
    """The cursor context of the activity list of one task."""
    return f"activity:{task_id}"


async def task_activity(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, limit: int, cursor: str | None
) -> ActivityPage:
    context = cursor_context(task_id)
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        readable = visible_tasks(actor).where(task.c.id == task_id)
        found = (await connection.execute(readable)).one_or_none()
        if found is None:
            raise NotFoundError()
        moved = await last_move(connection, task_id)
        entries = select(activity).where(
            activity.c.task_id == task_id,
            activity.c.audience == Audience.TASK_READERS.value,
            activity.c.action.in_(sorted(READABLE_ACTIONS)),
            ~hidden_entries(found.project_id, moved),  # packet 086: AC-25 rule 23, CF-17
        )
        page = entries.order_by(activity.c.occurred_at.desc(), activity.c.id.desc()).limit(
            limit + 1
        )
        if cursor is not None:
            (after,) = key_parts(decode_cursor(cursor, context), 1)
            anchor = (
                await connection.execute(
                    entries.with_only_columns(activity.c.occurred_at, activity.c.id).where(
                        activity.c.id == uuid_key(after)
                    )
                )
            ).one_or_none()
            if anchor is None:
                raise InvalidCursorError()
            position = tuple_(activity.c.occurred_at, activity.c.id)
            page = page.where(position < tuple_(anchor.occurred_at, anchor.id))
        total = await connection.scalar(select(func.count()).select_from(entries.subquery()))
        rows = list((await connection.execute(page)).all())
        shown = rows[:limit]
        labels = await _labels(connection, actor, shown)
    next_cursor = encode_cursor(context, [str(shown[-1].id)]) if len(rows) > limit else None
    items = [_entry(row, labels) for row in shown]
    return ActivityPage.model_validate(
        {"items": items, "total": int(total or 0), "next_cursor": next_cursor}
    )
