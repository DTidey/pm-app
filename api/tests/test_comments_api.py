"""The comment routes -- packet 077 AC2, AC3, AC4 and AC5.

Spec 065 section b. AC-09 and CO-01 (C): a Contributor or administrator who reads the task adds a
comment. The author edits it, with no time limit (DEC-52.3). Administrators hide and unhide.
LIF-03 (C): add and edit in the Open state only, hide in every state. AC-02: a Portfolio viewer
gets the missing-task answer. DEC-52.4: oldest first. DEC-52.13: at most 10,000 characters.
AT-08, AT-15 (comments), AT-28 (regression), AT-29, AT-37 (regression), AT-38 (comments), AT-41
(discussion), AT-87 (hidden comment) and AT-95 bullet 5 (regression).
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from admin_support import audit_rows
from comment_support import (
    COMMENT_KEYS,
    add_comment,
    comments,
    edit_comment,
    enable_comments,
    moderate,
    new_comment,
)
from detail_support import DATA, INTRANET, PLATFORM, RESEARCH, events, new_task, patch_task
from outbox_support import highest_pos, outbox_after
from pm.live.fanout import event_frames
from pm.live.protocol import frame
from task_support import NOT_FOUND, post, task_row

FORBIDDEN_TYPE = "forbidden"


@pytest.fixture(autouse=True)
def _step_two(app: FastAPI) -> None:
    """Deploy step 2: the comment routes are on."""
    enable_comments(app)


async def _task(world: World, app: FastAPI, project: uuid.UUID | None = INTRANET) -> Any:
    owner = await world.browser(app, "owner" if project is not None else "admin")
    return await new_task(owner, project=project, title="Discussed")


# AC2 (deploy step 1): with PM_COMMENTS_ENABLED false, every comment route answers like a missing
# task, also for an administrator, and nothing is written
async def test_routes_off_in_step_one(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    admin = await world.browser(app, "admin")
    comment = await new_comment(admin, created["id"])
    enable_comments(app, False)
    results = [
        await comments(admin, created["id"]),
        await add_comment(admin, created["id"]),
        await edit_comment(admin, comment["id"], "Changed"),
        await moderate(admin, comment["id"], "hide"),
        await moderate(admin, comment["id"], "unhide"),
    ]
    assert [(result.status, result.json()) for result in results] == [(404, NOT_FOUND)] * 5
    found = await _comments_in_db(world)
    assert [(row["body"], row["revision"], row["hidden"]) for row in found] == [("Hello", 1, False)]


async def _comments_in_db(world: World) -> list[dict[str, Any]]:
    rows = await value(
        world.engine,
        "SELECT coalesce(json_agg(c ORDER BY c.created_at, c.id), '[]') FROM task_comment c",
    )
    return list(rows)


# AC2 (AT-08, AC-09): a Contributor who reads the task adds a comment. The answer holds the
# comment and its ETag, the author and no edited marker
async def test_at08_contributor_adds(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    contributor = await world.browser(app, "contributor")
    result = await add_comment(contributor, created["id"], "First thought")
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == COMMENT_KEYS
    assert result.header("etag") == '"1"'
    assert body["author"] == {"id": str(world.users["contributor"]), "name": "Contributor"}
    assert (body["body"], body["hidden"], body["edited_at"], body["moderation"]) == (
        "First thought",
        False,
        None,
        None,
    )
    assert body["task_id"] == created["id"]


# AC2 (AT-38, AT-41, AC-02, spec 065 test guidance I3-06 adversarial): a Portfolio viewer posts a
# comment to a known task ID and reads the discussion. Both get the answer of a missing task
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_at38_at41_viewer_gets_missing_task(app: FastAPI, world: World, name: str) -> None:
    created = await _task(world, app)
    viewer = await world.browser(app, name)
    missing = uuid.uuid7()
    for task_id in (created["id"], missing):
        posted = await add_comment(viewer, task_id, "Denied")
        listed = await comments(viewer, task_id)
        assert (posted.status, posted.json()) == (404, NOT_FOUND)
        assert (listed.status, listed.json()) == (404, NOT_FOUND)
    assert await _comments_in_db(world) == []


# AC2 (AT-15 comments, AC-04): a Contributor who cannot read the restricted project gets the
# missing-task answer for the discussion, the add, the edit and the hide of its comments
async def test_at15_unreadable_task_is_missing(app: FastAPI, world: World) -> None:
    created = await _task(world, app, RESEARCH)
    owner = await world.browser(app, "owner")
    comment = await new_comment(owner, created["id"], "Restricted")
    stranger = await world.browser(app, "stranger")
    results = [
        await comments(stranger, created["id"]),
        await add_comment(stranger, created["id"]),
        await edit_comment(stranger, comment["id"], "Changed"),
        await moderate(stranger, comment["id"], "hide"),
    ]
    assert [(result.status, result.json()) for result in results] == [(404, NOT_FOUND)] * 4


# AC2 (AT-15 comments): removing the last route denies later comment reads and writes, also of
# the author's own comment
async def test_at15_author_loses_access(app: FastAPI, world: World) -> None:
    created = await _task(world, app, RESEARCH)
    contributor = await world.browser(app, "contributor")
    comment = await new_comment(contributor, created["id"], "Mine")
    await run(
        world.engine,
        "DELETE FROM team_membership WHERE team_id = :t AND user_id = :u",
        t=PLATFORM,
        u=world.users["contributor"],
    )
    listed = await comments(contributor, created["id"])
    edited = await edit_comment(contributor, comment["id"], "Changed")
    assert (listed.status, edited.status) == (404, 404)


# Round 2, finding 5 (AT-15, AC-04): the author has a direct grant and team access to Research.
# Removing one route keeps the list, the add and the edit. Removing the final route denies all of
# them with the missing-task answer
@pytest.mark.parametrize("first", ["membership", "grant"])
async def test_at15_one_route_keeps_access(app: FastAPI, world: World, first: str) -> None:
    created = await _task(world, app, RESEARCH)
    contributor = await world.browser(app, "contributor")
    user = world.users["contributor"]
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :u)",
        id=uuid.uuid7(),
        p=RESEARCH,
        u=user,
    )
    comment = await new_comment(contributor, created["id"], "Mine")
    removals = {
        "membership": "DELETE FROM team_membership WHERE team_id = :x AND user_id = :u",
        "grant": "DELETE FROM project_access_grant WHERE project_id = :x AND user_id = :u",
    }
    targets = {"membership": PLATFORM, "grant": RESEARCH}
    order = [first, "grant" if first == "membership" else "membership"]
    await run(world.engine, removals[order[0]], x=targets[order[0]], u=user)
    assert (await comments(contributor, created["id"])).status == 200
    assert (await add_comment(contributor, created["id"], "Still here")).status == 201
    assert (await edit_comment(contributor, comment["id"], "Changed", if_match=1)).status == 200
    await run(world.engine, removals[order[1]], x=targets[order[1]], u=user)
    results = [
        await comments(contributor, created["id"]),
        await add_comment(contributor, created["id"], "Denied"),
        await edit_comment(contributor, comment["id"], "Denied", if_match=2),
    ]
    assert [(result.status, result.json()) for result in results] == [(404, NOT_FOUND)] * 3


# AC2 (DEC-52.13, AT-37 regression): 10,000 characters are stored exactly. 10,001 characters,
# an empty body and a blank body are refused with no change. No silent truncation.
async def test_at37_body_limits(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    stored = await new_comment(owner, created["id"], "é" * 10000)
    assert len(stored["body"]) == 10000
    for body in ["x" * 10001, "", "   \n\t "]:
        assert (await add_comment(owner, created["id"], body)).status == 422
    edited = await edit_comment(owner, stored["id"], "y" * 10001)
    assert edited.status == 422
    assert [len(row["body"]) for row in await _comments_in_db(world)] == [10000]


# Round 3: the API stores a body of the letter v, and refuses a body of vertical tabs
async def test_body_of_letter_v(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    stored = await new_comment(owner, created["id"], "v")
    assert stored["body"] == "v"
    assert (await add_comment(owner, created["id"], "\v\v")).status == 422


# AC2 adversarial: extra fields cannot set the author, the revision or the hidden flag
async def test_extra_fields_refused(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    path = f"/api/v1/tasks/{created['id']}/comments"
    extras: list[dict[str, Any]] = [
        {"hidden": True},
        {"created_by": str(world.users["admin"])},
        {"revision": 9},
    ]
    for extra in extras:
        assert (await post(owner, path, {"body": "Sneaky", **extra})).status == 422
    assert await _comments_in_db(world) == []


# AC2 (LIF-03): no add or edit on an archived task or in a Closed project. Hide and unhide
# (round 6) are allowed in every state
@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE task SET archived = true WHERE id = :t",
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :p",
        "UPDATE project SET archived = true WHERE id = :p",
    ],
    ids=["archived-task", "closed-project", "archived-project"],
)
async def test_lifecycle(app: FastAPI, world: World, statement: str) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    comment = await new_comment(owner, created["id"], "Before")
    await run(world.engine, statement, t=uuid.UUID(created["id"]), p=INTRANET)
    added = await add_comment(owner, created["id"], "After")
    edited = await edit_comment(owner, comment["id"], "Changed")
    assert (added.status, edited.status) == (403, 403)
    admin = await world.browser(app, "admin")
    hidden = await moderate(admin, comment["id"], "hide")
    assert hidden.status == 200, hidden.body
    assert hidden.json()["hidden"] is True
    shown = await moderate(admin, comment["id"], "unhide")
    assert shown.status == 200, shown.body
    assert (shown.json()["hidden"], shown.json()["body"]) == (False, "Before")


# AC2 (DEC-52.4): oldest first, 50 for each page, Load more at the end. The cursor of another
# task and a forged cursor are refused
async def test_oldest_first_paging(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    other = await _task(world, app)
    owner = await world.browser(app, "owner")
    for number in range(53):
        await new_comment(owner, created["id"], f"Comment {number}")
    first = (await comments(owner, created["id"])).json()
    assert first["total"] == 53
    assert [item["body"] for item in first["items"]] == [f"Comment {n}" for n in range(50)]
    cursor = first["next_cursor"]
    second = (await comments(owner, created["id"], f"cursor={cursor}")).json()
    assert [item["body"] for item in second["items"]] == ["Comment 50", "Comment 51", "Comment 52"]
    assert second["next_cursor"] is None
    small = (await comments(owner, created["id"], "limit=2")).json()
    assert [item["body"] for item in small["items"]] == ["Comment 0", "Comment 1"]
    assert (await comments(owner, other["id"], f"cursor={cursor}")).status == 400
    assert (await comments(owner, created["id"], "cursor=bm90LWEtY3Vyc29y")).status == 400
    assert (await comments(owner, created["id"], "limit=201")).status == 422


# AC3 (CO-01, DEC-52.3): the author edits with If-Match. The body is replaced, the revision rises
# and the "Edited" marker appears. Only the latest body is kept. No activity entry
async def test_author_edits(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    contributor = await world.browser(app, "contributor")
    comment = await new_comment(contributor, created["id"], "Draft")
    result = await edit_comment(contributor, comment["id"], "Final", if_match=1)
    assert result.status == 200, result.body
    body = result.json()
    assert (body["body"], body["revision"]) == ("Final", 2)
    assert body["edited_at"] is not None
    assert result.header("etag") == '"2"'
    assert [row["body"] for row in await _comments_in_db(world)] == ["Final"]
    actions = [row["action"] for row in await events(world.engine, created["id"])]
    assert actions == ["task.created", "task.comment_added"]


# AC3 (AC-09): another Contributor, also the task owner, and an administrator cannot edit a
# comment that they did not write. AT-08.6 (packet 120): the stored comment does not change.
@pytest.mark.parametrize("name", ["owner", "admin"])
async def test_only_author_edits(app: FastAPI, world: World, name: str) -> None:
    created = await _task(world, app)
    contributor = await world.browser(app, "contributor")
    comment = await new_comment(contributor, created["id"], "Mine")
    (before,) = await _comments_in_db(world)
    other = await world.browser(app, name)
    result = await edit_comment(other, comment["id"], "Theirs")
    assert (result.status, result.json()["type"]) == (403, FORBIDDEN_TYPE)
    assert await _comments_in_db(world) == [before]
    assert before["body"] == "Mine"


# AC3 (AT-28 regression, CON-01): a stale edit gets 409 with the current comment, and the first
# edit stays. No If-Match gives 428
async def test_at28_stale_edit(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    comment = await new_comment(owner, created["id"], "Draft")
    assert (await edit_comment(owner, comment["id"], "First", if_match=1)).status == 200
    stale = await edit_comment(owner, comment["id"], "Second", if_match=1)
    assert stale.status == 409
    problem = stale.json()
    assert problem["type"] == "revision_conflict"
    assert (problem["current"]["body"], problem["current"]["revision"]) == ("First", 2)
    missing = await edit_comment(owner, comment["id"], "Third", if_match=None)
    assert (missing.status, missing.json()["type"]) == (428, "if_match_required")
    assert [row["body"] for row in await _comments_in_db(world)] == ["First"]


# AC3 (spec 065 section b): the author cannot edit a hidden comment (409 comment_hidden)
async def test_hidden_not_editable(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    comment = await new_comment(owner, created["id"], "Draft")
    admin = await world.browser(app, "admin")
    assert (await moderate(admin, comment["id"], "hide")).status == 200
    result = await edit_comment(owner, comment["id"], "Changed", if_match=2)
    assert (result.status, result.json()["type"]) == (409, "comment_hidden")
    assert [row["body"] for row in await _comments_in_db(world)] == ["Draft"]


# AC4 (AT-29, AC-09, AC-27 rule 10): an ordinary reader gets a placeholder with the author and
# the times. The administrator gets the retained body and the moderation actor and time
async def test_at29_hidden_placeholder(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    contributor = await world.browser(app, "contributor")
    comment = await new_comment(contributor, created["id"], "Secret words")
    admin = await world.browser(app, "admin")
    hidden = await moderate(admin, comment["id"], "hide")
    assert hidden.status == 200
    for name in ["contributor", "owner"]:
        reader = await world.browser(app, name)
        (item,) = (await comments(reader, created["id"])).json()["items"]
        assert item["hidden"] is True
        assert (item["body"], item["moderation"]) == (None, None)
        assert item["author"]["name"] == "Contributor"
        assert item["created_at"] == comment["created_at"]
        assert b"Secret words" not in (await comments(reader, created["id"])).body
    (item,) = (await comments(admin, created["id"])).json()["items"]
    assert (item["body"], item["hidden"]) == ("Secret words", True)
    assert item["moderation"]["hidden_by"] == {"id": str(world.users["admin"]), "name": "Admin"}
    assert item["moderation"]["hidden_at"] is not None


# AC4 (AC-09, DEC-52.3): only administrators hide and unhide. The unhide clears the flag and
# keeps the moderation fields of the last hide. Each change writes one audit row with the comment
# and task IDs. A repeated hide changes nothing and writes nothing
async def test_at29_hide_and_unhide(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    comment = await new_comment(owner, created["id"], "Words")
    for name in ["owner", "contributor"]:
        denied = await moderate(await world.browser(app, name), comment["id"], "hide")
        assert (denied.status, denied.json()["type"]) == (403, FORBIDDEN_TYPE)
    admin = await world.browser(app, "admin")
    first = (await moderate(admin, comment["id"], "hide")).json()
    again = (await moderate(admin, comment["id"], "hide")).json()
    assert first == again
    shown = (await moderate(admin, comment["id"], "unhide")).json()
    assert (shown["hidden"], shown["body"], shown["revision"]) == (False, "Words", 3)
    assert shown["moderation"] == first["moderation"]
    (item,) = (await comments(owner, created["id"])).json()["items"]
    assert (item["hidden"], item["body"]) == (False, "Words")
    details = {"comment_id": comment["id"], "task_id": created["id"]}
    audits = [(row["action"], row["details"]) for row in await audit_rows(world.engine)]
    assert audits == [("comment.hidden", details), ("comment.unhidden", details)]


# AC5 (ACT-01, NT-02): an add writes `task.comment_added` with the comment ID only. The activity
# route shows it with no text. Edit, hide and unhide write no activity entry
async def test_activity(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    comment = await new_comment(owner, created["id"], "Private text")
    await edit_comment(owner, comment["id"], "Other text")
    admin = await world.browser(app, "admin")
    await moderate(admin, comment["id"], "hide")
    await moderate(admin, comment["id"], "unhide")
    rows = await events(world.engine, created["id"])
    assert [row["action"] for row in rows] == ["task.created", "task.comment_added"]
    assert rows[1]["details"] == {"comment_id": comment["id"]}
    assert rows[1]["audience"] == "task_readers"
    page = (await get(owner, f"/api/v1/tasks/{created['id']}/activity")).json()
    entry = page["items"][0]
    assert set(entry) == {"id", "occurred_at", "action", "actor"}
    assert entry["action"] == "task.comment_added"
    assert "text" not in str(page).lower()


# AC5 (DEC-45.9, AT-105): every add, edit, hide and unhide raises change_revision and
# discussion_revision once. detail_revision, the scope and the ranks stay (AT-95 bullet 5, KX-04)
async def test_at95_revisions_and_ranks(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    before = await task_row(world.engine, created["id"])
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    comment = await new_comment(owner, created["id"], "One")
    await edit_comment(owner, comment["id"], "Two")
    await moderate(admin, comment["id"], "hide")
    await moderate(admin, comment["id"], "unhide")
    after = await task_row(world.engine, created["id"])
    assert after["change_revision"] == before["change_revision"] + 4
    assert after["discussion_revision"] == before["discussion_revision"] + 4
    for key in [
        "detail_revision",
        "workflow_revision",
        "scope_revision",
        "project_board_rank",
        "team_board_rank",
        "workflow_state",
    ]:
        assert after[key] == before[key], key
    assert after["updated_by"] == str(world.users["admin"])


# AC5 (spec 065 section b, AT-87, AC-27 rule 10): each change writes `column.changed {comments}`
# on the boards of the task and `task.changed {comments}`. The events and their frames name only
# the task: no body, no comment ID
async def test_at87_live_events(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    start = await highest_pos(world.engine)
    comment = await new_comment(owner, created["id"], "Hidden words")
    await moderate(admin, comment["id"], "hide")
    rows = await outbox_after(world.engine, start)
    common = {"task_id": created["id"], "project_id": str(INTRANET), "team_id": str(PLATFORM)}
    column = {
        **common,
        "boards": ["project", "team"],
        "column": "todo",
        "change": "comments",
    }
    task_event = {**common, "change": "comments", "fields": []}
    expected = [("column.changed", column), ("task.changed", task_event)] * 2
    assert [(row["event_type"], row["payload"]) for row in rows] == expected
    assert "Hidden words" not in str(rows) and comment["id"] not in str(rows)
    rendered = [
        item.render("s") for row in rows for item in event_frames(row["event_type"], row["payload"])
    ]
    # Packet 081: the column frame goes to the project board and to the team board
    assert rendered[:3] == [
        frame("column.changed", sub="s", column="todo", change="comments"),
        frame("column.changed", sub="s", column="todo", change="comments"),
        frame("task.changed", sub="s", task_id=created["id"], change="comments"),
    ]


# AC5 (AT-10 comments): a team change keeps the comments of the task unchanged
async def test_at10_comments_kept_after_team_change(app: FastAPI, world: World) -> None:
    created = await _task(world, app)
    owner = await world.browser(app, "owner")
    await new_comment(owner, created["id"], "Stays")
    before = (await comments(owner, created["id"])).json()
    changed = await patch_task(owner, created["id"], {"team_id": str(DATA)}, if_match=1)
    assert changed.status == 200, changed.body
    assert (await comments(owner, created["id"])).json() == before
