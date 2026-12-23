"""`GET /api/v1/admin/inactive-owner-projects` (packet 096, ON-02, DEC-52.9, spec 065 section e).

C (DEC-52.9): a read-only administrator list of projects owned by suspended or role-ineligible
people. C (AC-04): an owner must be an enabled Contributor or administrator to use owner powers,
so a suspended owner and an enabled Portfolio viewer are listed. Owner transfer stays in
Increment 4. Administrators only (`user.manage`). Every project is listed, also Closed and
archived ones: the archive scope of ON-03 stays P. One snapshot gives the page and the total
(POL-03). The order is the project ID. The cursor holds the ID of the last project.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncEngine

from pm.auth.models import Role, user
from pm.common.pagination import decode_cursor, encode_cursor, key_parts, uuid_key
from pm.modules.projects.enums import DISPLAY_PREFIX
from pm.modules.projects.models import project
from pm.modules.projects.schemas import InactiveOwnerPage, InactiveOwnerProject, NamedRef
from pm.policy.actions import Action, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError
from pm.policy.selectors import visible_projects
from pm.policy.snapshot import actor_snapshot

CURSOR_CONTEXT = "inactive-owner-projects"
_ELIGIBLE_ROLES = [Role.CONTRIBUTOR.value, Role.SERVICE_ADMINISTRATOR.value]


def _item(row: Any) -> InactiveOwnerProject:
    return InactiveOwnerProject(
        id=row.id,
        display_id=f"{DISPLAY_PREFIX}{row.display_number}",
        name=row.name,
        lifecycle_status=row.lifecycle_status,
        archived=row.archived,
        owner=NamedRef(id=row.owner_id, name=row.owner_name),
        owner_state="suspended" if row.owner_suspended else "not_contributor",
    )


async def inactive_owner_projects(
    engine: AsyncEngine, actor: Actor, limit: int, cursor: str | None
) -> InactiveOwnerPage:
    async with actor_snapshot(engine, actor.user_id) as (connection, actor):
        if not authorize(actor, Action.USER_MANAGE):
            raise ForbiddenError()
        listed = (
            visible_projects(actor)
            .join(user, user.c.id == project.c.owner_id)
            .add_columns(user.c.name.label("owner_name"), user.c.suspended.label("owner_suspended"))
            .where(or_(user.c.suspended.is_(True), user.c.role.not_in(_ELIGIBLE_ROLES)))
        )
        page = listed.order_by(project.c.id).limit(limit + 1)
        if cursor is not None:
            (after,) = key_parts(decode_cursor(cursor, CURSOR_CONTEXT), 1)
            page = page.where(project.c.id > uuid_key(after))
        total = await connection.scalar(select(func.count()).select_from(listed.subquery()))
        rows = (await connection.execute(page)).all()
    shown = rows[:limit]
    next_cursor = encode_cursor(CURSOR_CONTEXT, [str(shown[-1].id)]) if len(rows) > limit else None
    return InactiveOwnerPage(
        items=[_item(row) for row in shown], total=int(total or 0), next_cursor=next_cursor
    )
