"""Increment 3 Gap cases of the comment routes -- packet 120 (part A).

AT-38.14 and AT-38.15 (C, AC-02, AC-09): a Portfolio viewer who knows the ID of a comment sends
a comment edit, a hide and an unhide directly. Each request is denied, and the comment does not
change. AT-41.17 (C, AC-02, AC-15, POL-01): a Portfolio viewer who knows a task ID reads a page
of the project-link preview comments, and gets the answer for a missing task.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from admin_support import audit_rows
from comment_support import edit_comment, enable_comments, moderate, new_comment
from detail_support import INTRANET, PRIVATE, new_task
from link_support import options
from task_support import NOT_FOUND

VIEWERS = ["viewer", "outsider"]


@pytest.fixture(autouse=True)
def _step_two(app: FastAPI) -> None:
    """Deploy step 2: the comment routes are on."""
    enable_comments(app)


async def _stored(world: World) -> list[dict[str, Any]]:
    rows = await value(
        world.engine,
        "SELECT coalesce(json_agg(c ORDER BY c.created_at, c.id), '[]') FROM task_comment c",
    )
    return list(rows)


async def _comment(app: FastAPI, world: World) -> dict[str, Any]:
    """A comment of the contributor on a task of Intranet refresh, which every viewer reads."""
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=INTRANET, title="Discussed")
    found: dict[str, Any] = await new_comment(
        await world.browser(app, "contributor"), created["id"], "Original"
    )
    return found


# AT-38.14: a Portfolio viewer sends a comment edit for a known comment ID. The answer is the
# answer for a missing comment, and the stored comment does not change. "viewer" is a member of
# Data and has a person grant. "outsider" has no relation.
@pytest.mark.parametrize("name", VIEWERS)
async def test_at38_14_viewer_comment_edit_denied(app: FastAPI, world: World, name: str) -> None:
    comment = await _comment(app, world)
    before = await _stored(world)
    viewer = await world.browser(app, name)
    known = await edit_comment(viewer, comment["id"], "Changed by a viewer")
    missing = await edit_comment(viewer, uuid.uuid7(), "Changed by a viewer")
    assert (known.status, known.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    # Adversarial: without If-Match, the known and the unknown ID also get one answer.
    known = await edit_comment(viewer, comment["id"], "Changed by a viewer", None)
    missing = await edit_comment(viewer, uuid.uuid7(), "Changed by a viewer", None)
    assert (known.status, known.json()) == (missing.status, missing.json())
    assert await _stored(world) == before
    assert before[0]["body"] == "Original"


# AT-38.15: a Portfolio viewer sends a hide and an unhide directly. Each request gets the answer
# for a missing comment. The hide leaves the comment visible. The unhide of a comment that an
# administrator hid leaves it hidden. No audit row is added by the viewer.
@pytest.mark.parametrize("name", VIEWERS)
async def test_at38_15_viewer_hide_and_unhide_denied(app: FastAPI, world: World, name: str) -> None:
    comment = await _comment(app, world)
    viewer = await world.browser(app, name)
    for verb in ("hide", "unhide"):
        if verb == "unhide":
            admin = await world.browser(app, "admin")
            assert (await moderate(admin, comment["id"], "hide")).status == 200
        before, audited = await _stored(world), len(await audit_rows(world.engine))
        known = await moderate(viewer, comment["id"], verb)
        missing = await moderate(viewer, uuid.uuid7(), verb)
        assert (known.status, known.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
        assert await _stored(world) == before
        assert len(await audit_rows(world.engine)) == audited
        assert before[0]["hidden"] is (verb == "unhide")


async def _many_comments(world: World, task_id: str, count: int) -> None:
    """`count` comments in the past, oldest first, on the owner role."""
    await run(
        world.engine,
        "INSERT INTO task_comment (id, task_id, body, created_by, updated_by, created_at)"
        " SELECT gen_random_uuid(), :t, 'Comment ' || n, :u, :u,"
        " now() - (:n + 1 - n) * interval '1 second'"
        " FROM generate_series(1, :n) AS n",
        t=uuid.UUID(task_id),
        u=world.users["owner"],
        n=count,
    )


async def _page(browser: Any, task_id: str | uuid.UUID, cursor: str) -> Any:
    return await get(browser, f"/api/v1/tasks/{task_id}/project-link-comments", f"cursor={cursor}")


# AT-41.17: a Portfolio viewer who knows a task ID reads a page of the project-link preview
# comments, with a valid cursor of the owner. The answer equals the answer for a missing task.
# Both an organisation project (Intranet refresh) and a restricted one (Private budget) run.
@pytest.mark.parametrize("name", VIEWERS)
@pytest.mark.parametrize("project", [INTRANET, PRIVATE], ids=["intranet", "private"])
async def test_at41_17_viewer_preview_page_is_missing_task(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=project, title="Preview")
    await _many_comments(world, created["id"], 201)
    preview = await options(owner, created["id"])
    assert preview.status == 200, preview.body
    cursor = preview.json()["comments_next_cursor"]
    control = await _page(owner, created["id"], cursor)
    assert control.status == 200, control.body  # the cursor is valid for a reader
    viewer = await world.browser(app, name)
    known = await _page(viewer, created["id"], cursor)
    missing = await _page(viewer, uuid.uuid7(), cursor)
    assert (known.status, known.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    assert "Comment " not in known.body.decode()
