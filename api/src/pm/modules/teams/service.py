"""Team reads through the policy selectors (POL-01, AC-16) and the team writes of packet 018.

Every enabled role lists teams (`team.list`). Portfolio viewers get the name and status only
(David's decision 2026-12-04, to be recorded as DEC-32). The total comes from the same selector
as the page, before the cursor and the limit, in one snapshot (POL-03).

Packet 018: administrators create, rename and retire teams (`team.manage`). Each write runs in
`run_protected_write()`. Retirement is an access change (DEC-33), so it takes the
`disclosure_revision` row exclusively. Then the team row is locked (step 5 of the lock order).
Packet 026: the increment also writes the internal `access.changed` event (DEC-33, AC-27 rule 17).
"""

from __future__ import annotations

import uuid
from typing import Any

from psycopg.errors import UniqueViolation
from sqlalchemy import ColumnElement, exists, func, or_, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.common.pagination import decode_cursor, encode_cursor, key_parts, text_key, uuid_key
from pm.common.problems import (
    TEAM_HAS_OUTSTANDING_WORK,
    TEAM_NAME_TAKEN,
    TEAM_RETIRED,
    ConflictError,
)
from pm.db.engine import read_snapshot
from pm.modules.projects.models import project
from pm.modules.tasks.enums import WorkflowState
from pm.modules.tasks.models import task
from pm.modules.teams.enums import TEAM_NAME_MAX
from pm.modules.teams.models import team
from pm.modules.teams.schemas import (
    TeamCreate,
    TeamPage,
    TeamUpdate,
    TeamView,
    TeamViewerPage,
    TeamViewerView,
)
from pm.policy.actions import OPEN_LIFECYCLE, Action, TeamRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.selectors import visible_teams
from pm.policy.snapshot import actor_snapshot
from pm.policy.write import WriteAuthority, bump_disclosure_revision, run_protected_write

CURSOR_CONTEXT = "teams"
TEAM_NAME_INDEX = "uq_team_name"  # revision 0005
CREATED = "team.created"
UPDATED = "team.updated"
RETIRED = "team.retired"


def _full_view(row: Any) -> TeamView:
    return TeamView(id=row.id, name=row.name, description=row.description, retired=row.retired)


def _viewer_view(row: Any) -> TeamViewerView:
    return TeamViewerView(id=row.id, name=row.name, retired=row.retired)


def _view(actor: Actor, row: Any) -> TeamView | TeamViewerView:
    """Only an enabled Contributor or administrator gets the full schema. It fails closed."""
    return _full_view(row) if actor.is_contributor else _viewer_view(row)


def _after(cursor: str) -> tuple[str, uuid.UUID]:
    """The (name, ID) key of a teams cursor."""
    name, team_id = key_parts(decode_cursor(cursor, CURSOR_CONTEXT), 2)
    return text_key(name, TEAM_NAME_MAX), uuid_key(team_id)


async def list_teams(
    engine: AsyncEngine, actor: Actor, limit: int, cursor: str | None
) -> TeamPage | TeamViewerPage:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        if not authorize(actor, Action.TEAM_LIST):
            raise ForbiddenError()
        visible = visible_teams(actor)
        page = visible.order_by(team.c.name, team.c.id).limit(limit + 1)
        if cursor is not None:
            page = page.where(tuple_(team.c.name, team.c.id) > tuple_(*_after(cursor)))
        total = await connection.scalar(select(func.count()).select_from(visible.subquery()))
        rows = (await connection.execute(page)).all()
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = encode_cursor(CURSOR_CONTEXT, [last.name, str(last.id)])
    page_rows, count = rows[:limit], int(total or 0)
    if actor.is_contributor:
        items = [_full_view(row) for row in page_rows]
        return TeamPage(items=items, total=count, next_cursor=next_cursor)
    viewer_items = [_viewer_view(row) for row in page_rows]
    return TeamViewerPage(items=viewer_items, total=count, next_cursor=next_cursor)


async def get_team(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID
) -> TeamView | TeamViewerView:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        row = (
            await connection.execute(visible_teams(actor).where(team.c.id == team_id))
        ).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, Action.TEAM_READ, TeamRecord.from_row(row)):
        raise ForbiddenError()
    return _view(actor, row)


# ---- Packet 018: team writes (AC-16) ----


async def check_team(engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, action: str) -> None:
    """The check with the request actor, before the write transaction: 404 for a team that the
    actor cannot see, 403 for a denied action. A non-administrator then never takes a lock."""
    async with read_snapshot(engine) as connection:
        await team_row(connection, actor, team_id, action, lock=None)


async def lock_team(
    connection: AsyncConnection, actor: Actor, team_id: uuid.UUID, action: str, *, share: bool
) -> Any:
    """Lock the team row (step 5 of the lock order) with the fresh actor, then check the action.

    `share`: FOR SHARE when the write only reads the row, else FOR NO KEY UPDATE.
    """
    return await team_row(connection, actor, team_id, action, lock="share" if share else "update")


async def team_row(
    connection: AsyncConnection, actor: Actor, team_id: uuid.UUID, action: str, lock: str | None
) -> Any:
    statement = visible_teams(actor).where(team.c.id == team_id)
    if lock is not None:
        share = lock == "share"
        statement = statement.with_for_update(of=team, read=share, key_share=not share)
    row = (await connection.execute(statement)).one_or_none()
    if row is None:
        raise NotFoundError()
    if not authorize(actor, action, TeamRecord.from_row(row)):
        raise ForbiddenError()
    return row


def _name_taken(error: IntegrityError) -> bool:
    orig = error.orig
    return isinstance(orig, UniqueViolation) and orig.diag.constraint_name == TEAM_NAME_INDEX


async def _audit(
    connection: AsyncConnection, actor: Actor, action: str, details: dict[str, Any]
) -> None:
    """A team audit row names no user (`target_user_id` null). `details` holds the team ID."""
    await write_audit(connection, action, api_operator_account(actor.user_id), None, details)


async def _current(connection: AsyncConnection, team_id: uuid.UUID) -> TeamView:
    return _full_view((await connection.execute(select(team).where(team.c.id == team_id))).one())


async def create_team(engine: AsyncEngine, actor: Actor, body: TeamCreate) -> TeamView:
    """AC-16: administrators create teams. Names are unique, ignoring case and outer spaces."""
    if not authorize(actor, Action.TEAM_MANAGE):
        raise ForbiddenError()

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TeamView:
        fresh = authority.actor
        if not authorize(fresh, Action.TEAM_MANAGE):
            raise ForbiddenError()
        team_id = uuid.uuid7()
        values = {"name": body.name, "description": body.description}
        try:
            await connection.execute(
                team.insert().values(
                    id=team_id, created_by=fresh.user_id, updated_by=fresh.user_id, **values
                )
            )
        except IntegrityError as error:
            if _name_taken(error):
                raise ConflictError(TEAM_NAME_TAKEN) from None
            raise
        await _audit(connection, fresh, CREATED, {"team_id": str(team_id), **values})
        return await _current(connection, team_id)

    return await run_protected_write(engine, actor.user_id, {}, work)


async def update_team(
    engine: AsyncEngine, actor: Actor, team_id: uuid.UUID, body: TeamUpdate
) -> TeamView:
    """AC-16: administrators rename a team or change its description. Not an access change
    (AC-25 rule 20), so the helper takes `disclosure_revision` FOR SHARE."""
    await check_team(engine, actor, team_id, Action.TEAM_MANAGE)

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TeamView:
        fresh = authority.actor
        row = await lock_team(connection, fresh, team_id, Action.TEAM_MANAGE, share=False)
        wanted = body.model_dump(include=body.model_fields_set)
        changes = {
            field: {"from": getattr(row, field), "to": value}
            for field, value in wanted.items()
            if getattr(row, field) != value
        }
        if changes:
            values = {field: change["to"] for field, change in changes.items()}
            try:
                await connection.execute(
                    team.update()
                    .where(team.c.id == team_id)
                    .values(updated_at=func.now(), updated_by=fresh.user_id, **values)
                )
            except IntegrityError as error:
                if _name_taken(error):
                    raise ConflictError(TEAM_NAME_TAKEN) from None
                raise
            await _audit(connection, fresh, UPDATED, {"team_id": str(team_id), "changes": changes})
        return await _current(connection, team_id)

    return await run_protected_write(engine, actor.user_id, {}, work)


def blocks_retirement(team_id: uuid.UUID) -> tuple[ColumnElement[bool], ...]:
    """A task of the team that is not Done and not archived (00-overview, "Outstanding task").

    Packet 089 (decided by the approver on 2026-12-22): a task of a Closed or archived project
    does not block. LIF-03 refuses its team move for every role, so it keeps the retired team.
    """
    open_ids = select(project.c.id).where(
        project.c.archived.is_(False),
        project.c.lifecycle_status.in_([status.value for status in OPEN_LIFECYCLE]),
    )
    return (
        task.c.team_id == team_id,
        task.c.archived.is_(False),
        task.c.workflow_state != WorkflowState.DONE.value,
        or_(task.c.project_id.is_(None), task.c.project_id.in_(open_ids)),
    )


def _outstanding_work(team_id: uuid.UUID) -> Any:
    return exists().where(*blocks_retirement(team_id))


async def retire_team(engine: AsyncEngine, actor: Actor, team_id: uuid.UUID) -> TeamView:
    """AC-16, DEC-32.1, DEC-33: retiring removes access through the team at the next request.

    01-work-management, section 5.1 (C, BK-02): reassign outstanding work before final
    retirement. A team with outstanding work stays active. Packet 089: a task of a Closed or
    archived project does not count (`blocks_retirement()`).
    """
    await check_team(engine, actor, team_id, Action.TEAM_MANAGE)

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> TeamView:
        fresh = authority.actor
        row = await lock_team(connection, fresh, team_id, Action.TEAM_MANAGE, share=False)
        if row.retired:
            raise ConflictError(TEAM_RETIRED)
        if await connection.scalar(select(_outstanding_work(team_id))):
            raise ConflictError(TEAM_HAS_OUTSTANDING_WORK)
        await connection.execute(
            team.update()
            .where(team.c.id == team_id)
            .values(retired=True, updated_at=func.now(), updated_by=fresh.user_id)
        )
        change = {"kind": RETIRED, "team_id": team_id}
        await bump_disclosure_revision(connection, authority.events, change)
        await _audit(connection, fresh, RETIRED, {"team_id": str(team_id)})
        return await _current(connection, team_id)

    return await run_protected_write(engine, actor.user_id, {}, work, access_change=True)
