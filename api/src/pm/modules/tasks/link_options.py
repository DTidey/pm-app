"""Packet 043 (KX-07, AC-15): the project-link choices of the actor on one task.

"Only display project-link controls to an actor who can perform that operation. The server
enforces the same rule." Each choice passes `authorize(actor, "task.link_project", ...)`, the
check of the write. Each destination comes with the people who read the task there, so the web
shows the audience before confirmation (03-access-control section 2.1). Round 2: the audience
uses the read rules inside the same snapshot: only enabled Contributors and administrators read
tasks (`task_reader()`), and a retired team gives no membership access (DEC-32.1).

The actor manages every listed destination, so it can read the grants of that project (AC-12).
The audience lists names only, never email. The route reads its actor in its snapshot (packet
039).

Packet 077 (spec 065 section b, AT-105): the same snapshot gives the preview of what becomes
visible to the destination readers: the description and the comments, with no hidden body. It
also gives one preview token for each choice (`preview.py`). The save sends the token.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.models import Role, user
from pm.common.pagination import (
    MAX_LIMIT,
    bigint_key,
    decode_cursor,
    encode_cursor,
    key_parts,
    uuid_key,
)
from pm.common.problems import LINK_PREVIEW_CHANGED, ConflictError
from pm.modules.comments.enums import PREVIEW_COMMENTS_MAX
from pm.modules.comments.reading import preview_comments
from pm.modules.fields.task_values import source_fields
from pm.modules.projects.enums import DISPLAY_PREFIX as PROJECT_PREFIX
from pm.modules.projects.models import project, project_access_grant
from pm.modules.tasks.preview import audiences, detach_audience, preview_token
from pm.modules.tasks.preview_schemas import (
    PreviewCommentPage,
    ProjectLinkPreview,
    RemovedField,
)
from pm.modules.tasks.schemas import LinkDestination, ProjectRef, TeamRef, UserRef
from pm.modules.tasks.service import _read_row
from pm.modules.teams.models import team
from pm.policy.actions import (
    OPEN_LIFECYCLE,
    Action,
    ProjectLinkRecord,
    ProjectRecord,
    TaskRecord,
    authorize,
)
from pm.policy.actor import Actor
from pm.policy.selectors import task_reader, visible_projects
from pm.policy.snapshot import actor_snapshot


def _candidates(actor: Actor, current: uuid.UUID | None) -> Select[tuple[object, ...]]:
    """Open projects that the actor can see and manage, other than the current one (LIF-03).
    `authorize()` decides each one again."""
    statement = (
        visible_projects(actor)
        .add_columns(user.c.name.label("owner_name"), task_reader().label("owner_reads"))
        .join(user, user.c.id == project.c.owner_id)
        .where(
            project.c.archived.is_(False),
            project.c.lifecycle_status.in_([status.value for status in OPEN_LIFECYCLE]),
        )
        .order_by(project.c.name, project.c.id)
    )
    if current is not None:
        statement = statement.where(project.c.id != current)
    if actor.role is not Role.SERVICE_ADMINISTRATOR:
        statement = statement.where(project.c.owner_id == actor.user_id)
    return statement


async def _grants(
    connection: AsyncConnection, project_ids: list[uuid.UUID]
) -> tuple[dict[uuid.UUID, list[UserRef]], dict[uuid.UUID, list[TeamRef]]]:
    """The grantees who read tasks there: enabled Contributors and administrators (AC-02), and
    teams that are not retired (DEC-32.1). In name order."""
    people: dict[uuid.UUID, list[UserRef]] = defaultdict(list)
    teams: dict[uuid.UUID, list[TeamRef]] = defaultdict(list)
    if not project_ids:
        return people, teams
    grantees = (
        select(project_access_grant.c.project_id, user.c.id, user.c.name)
        .join(user, user.c.id == project_access_grant.c.user_id)
        .where(
            project_access_grant.c.project_id.in_(project_ids),
            task_reader(),
        )
        .order_by(user.c.name, user.c.id)
    )
    for row in (await connection.execute(grantees)).all():
        people[row.project_id].append(UserRef(id=row.id, name=row.name))
    granted = (
        select(project_access_grant.c.project_id, team.c.id, team.c.name)
        .join(team, team.c.id == project_access_grant.c.team_id)
        .where(project_access_grant.c.project_id.in_(project_ids), team.c.retired.is_(False))
        .order_by(team.c.name, team.c.id)
    )
    for row in (await connection.execute(granted)).all():
        teams[row.project_id].append(TeamRef(id=row.id, name=row.name))
    return people, teams


async def _source(connection: AsyncConnection, actor: Actor, row: Any) -> ProjectRecord | None:
    if row.project_id is None:
        return None
    statement = visible_projects(actor).where(project.c.id == row.project_id)
    return ProjectRecord.from_row((await connection.execute(statement)).one())


async def _destinations(connection: AsyncConnection, actor: Actor, record: TaskRecord) -> list[Any]:
    """The candidate rows that pass the check of the write."""
    current = record.project.id if record.project is not None else None
    rows = (await connection.execute(_candidates(actor, current))).all()
    return [
        found
        for found in rows
        if authorize(
            actor,
            Action.TASK_LINK_PROJECT,
            ProjectLinkRecord(record, record.project, ProjectRecord.from_row(found)),
        )
    ]


def _destination(
    found: Any,
    people: dict[uuid.UUID, list[UserRef]],
    teams: dict[uuid.UUID, list[TeamRef]],
    token: str,
) -> LinkDestination:
    reference = ProjectRef(
        id=found.id, display_id=f"{PROJECT_PREFIX}{found.display_number}", name=found.name
    )
    # AC-04: a suspended owner or an owner without the Contributor role reads no task there.
    owner = UserRef(id=found.owner_id, name=found.owner_name) if found.owner_reads else None
    return LinkDestination(
        project=reference,
        visibility=found.visibility,
        owner=owner,
        people=people.get(found.id, []),
        teams=teams.get(found.id, []),
        preview_token=token,
    )


async def _team_readers(connection: AsyncConnection, row: Any) -> TeamRef | None:
    """The team whose Contributor members read the task as operational work (AC-17). None for a
    retired team: its membership gives no access (DEC-32.1), so only administrators read it."""
    retired = await connection.scalar(select(team.c.retired).where(team.c.id == row.team_id))
    return None if retired else TeamRef(id=row.team_id, name=row.team_name)


async def _tokens(
    connection: AsyncConnection, row: Any, shown: list[Any], detach: bool
) -> tuple[dict[uuid.UUID, str], str | None]:
    """Packet 077: the preview token of each shown destination and of the detachment."""
    revisions = (int(row.detail_revision), int(row.discussion_revision))
    found = await audiences(connection, [destination.id for destination in shown])
    tokens = {
        destination.id: preview_token(
            row.id, *revisions, ("project", destination.id), found[destination.id]
        )
        for destination in shown
    }
    if not detach:
        return tokens, None
    team = await detach_audience(connection, row.team_id)
    return tokens, preview_token(row.id, *revisions, ("team", row.team_id), team)


async def project_link_options(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID
) -> ProjectLinkPreview:
    """404 for a task that the actor cannot read (a Portfolio viewer reads none). Otherwise the
    choices that the write allows, at most MAX_LIMIT destinations in name order, the preview and
    the tokens, all from one REPEATABLE READ snapshot."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = await _read_row(connection, actor, task_id)
        source = await _source(connection, actor, row)
        record = TaskRecord(row.id, row.team_id, row.archived, source)
        detach = record.project is not None and authorize(
            actor, Action.TASK_LINK_PROJECT, ProjectLinkRecord(record, record.project, None)
        )
        allowed = await _destinations(connection, actor, record)
        shown = allowed[:MAX_LIMIT]
        people, teams = await _grants(connection, [found.id for found in shown])
        team_readers = await _team_readers(connection, row)
        tokens, detach_token = await _tokens(connection, row, shown, detach)
        comments, comment_total, last = await preview_comments(
            connection, row.id, PREVIEW_COMMENTS_MAX
        )
        removed = await source_fields(connection, row)  # packet 086 (CF-17)
    return ProjectLinkPreview(
        team=team_readers,
        detach=detach,
        destinations=[_destination(found, people, teams, tokens[found.id]) for found in shown],
        total=len(allowed),
        detach_preview_token=detach_token,
        detail_revision=row.detail_revision,
        description=row.description,
        comments=comments,
        comment_total=comment_total,
        comments_next_cursor=_preview_cursor(row, last),
        removed_fields=[RemovedField(key=found.key, label=found.label) for found in removed],
    )


def preview_context(task_id: uuid.UUID) -> str:
    """Round 2: the cursor context of the preview comments of one task."""
    return f"link-preview:{task_id}"


def _preview_cursor(row: Any, last: uuid.UUID | None) -> str | None:
    """The key binds the last comment and the two revisions of the tokens (AT-105)."""
    if last is None:
        return None
    key = [str(last), int(row.detail_revision), int(row.discussion_revision)]
    return encode_cursor(preview_context(row.id), key)


async def preview_comment_page(
    engine: AsyncEngine, actor: Actor, task_id: uuid.UUID, cursor: str, limit: int
) -> PreviewCommentPage:
    """Round 2 (AT-105): the next page of the preview comments. 404 for a task that the actor
    cannot read, before the cursor is read. 409 `link_preview_changed` when the task text or the
    discussion changed since the preview: the pages then come from another state."""
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = await _read_row(connection, actor, task_id)
        after, detail, discussion = key_parts(decode_cursor(cursor, preview_context(row.id)), 3)
        revisions = (bigint_key(detail, 1), bigint_key(discussion, 1))
        if revisions != (int(row.detail_revision), int(row.discussion_revision)):
            raise ConflictError(LINK_PREVIEW_CHANGED)
        items, total, last = await preview_comments(connection, row.id, limit, uuid_key(after))
    return PreviewCommentPage(items=items, total=total, next_cursor=_preview_cursor(row, last))
