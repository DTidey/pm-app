"""Packet 077 (spec 065 section b, AT-105): the project-link preview token.

"If either differs from the preview that the user confirmed, the server rejects the save" (P, 01
section 6.4). The token is a SHA-256 digest of the task ID, `detail_revision`,
`discussion_revision`, the destination scope and its effective audience. The scope is the
destination project, or the responsible team for a detachment. The audience is the sorted list of
the users who can read the task in that scope, from the POL-01 selectors, so a reader who joins a
granted team after the preview also changes the token.

The preview reads the token in its REPEATABLE READ snapshot. Each save computes it again inside
its write transaction, which holds `disclosure_revision` FOR UPDATE (an access change) and the
task row. No access change and no comment change can commit between that read and the save.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from collections import defaultdict
from collections.abc import Iterable
from typing import Any

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.common.problems import LINK_PREVIEW_CHANGED, PREVIEW_TOKEN_REQUIRED, ConflictError
from pm.modules.comments.models import task_comment
from pm.policy.selectors import project_audiences, team_audience


def preview_token(
    task_id: uuid.UUID,
    detail_revision: int,
    discussion_revision: int,
    scope: tuple[str, uuid.UUID],
    audience: Iterable[uuid.UUID],
) -> str:
    """The digest of one preview. `scope` is ("project", ID) or ("team", ID)."""
    data = {
        "task": str(task_id),
        "detail_revision": detail_revision,
        "discussion_revision": discussion_revision,
        "scope": [scope[0], str(scope[1])],
        "audience": sorted(str(person) for person in audience),
    }
    text = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def audiences(
    connection: AsyncConnection, project_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[uuid.UUID]]:
    """The effective audience of each destination project, in one query."""
    found: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    if not project_ids:
        return found
    for row in (await connection.execute(project_audiences(project_ids))).all():
        found[row.project_id].append(row.user_id)
    return found


async def detach_audience(connection: AsyncConnection, team_id: uuid.UUID) -> list[uuid.UUID]:
    """The effective audience of operational work of the team (AC-17)."""
    return [row.id for row in (await connection.execute(team_audience(team_id))).all()]


async def scope_token(
    connection: AsyncConnection,
    task_id: uuid.UUID,
    revisions: tuple[int, int],
    project_id: uuid.UUID | None,
    team_id: uuid.UUID,
) -> str:
    """The token of one destination: a project, or operational work of the team (None)."""
    if project_id is not None:
        audience = (await audiences(connection, [project_id]))[project_id]
        return preview_token(task_id, *revisions, ("project", project_id), audience)
    team = await detach_audience(connection, team_id)
    return preview_token(task_id, *revisions, ("team", team_id), team)


async def comments_exist(connection: AsyncConnection) -> bool:
    """Round 2 (spec 065: comments never exist without the mandatory check): a return to step 1
    after comments exist keeps the token required. A plain read, no lock. A comment write holds
    `disclosure_revision` FOR SHARE and a link save holds it FOR UPDATE, so neither commits
    during the other."""
    return bool(await connection.scalar(select(exists().where(task_comment.c.id.is_not(None)))))


async def check_preview(
    connection: AsyncConnection,
    locked: Any,
    project_id: uuid.UUID | None,
    token: str | None,
    *,
    required: bool,
) -> None:
    """The save check of both write paths, in the write transaction. No token: 428 when the
    token is required (deploy step 2, or any comment exists), else no check (step 1). A
    different token: 409 `link_preview_changed`, and nothing changes."""
    if token is None:
        if required or await comments_exist(connection):
            raise ConflictError(PREVIEW_TOKEN_REQUIRED)
        return
    revisions = (int(locked.detail_revision), int(locked.discussion_revision))
    expected = await scope_token(connection, locked.id, revisions, project_id, locked.team_id)
    # Bytes: compare_digest refuses a str with characters outside ASCII.
    if not hmac.compare_digest(expected.encode("utf-8"), token.encode("utf-8")):
        raise ConflictError(LINK_PREVIEW_CHANGED)
