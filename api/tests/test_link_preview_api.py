"""The project-link preview and its token -- packet 077 AC6, AC7 and AC8.

Spec 065 section b, "Project-link preview (AT-105)". C (01 section 6.4, 03 section 2.1): the move
confirmation shows the description and the comments that become visible to the destination
readers. P: "If either differs from the preview that the user confirmed, the server rejects the
save." The preview token binds the task, `detail_revision`, `discussion_revision`, the
destination scope and its effective audience. Both write paths check it. Deploy step 1 checks a
token only when sent. Step 2 requires it (428 `preview_token_required`). AT-18 (comments persist
after a link change).
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from asgi_client import Result
from comment_support import comments, edit_comment, enable_comments, moderate, new_comment
from detail_support import INTRANET, PLATFORM, PRIVATE, RESEARCH, new_task, patch_task
from identity_support import Browser
from link_support import options
from task_support import task_row, write_headers

TOKEN = re.compile(r"[0-9a-f]{64}")
Save = Callable[[Browser, str, str | None, dict[str, Any], int], Awaitable[Result]]


async def _post_link(
    browser: Browser, task_id: str, project: str | None, extra: dict[str, Any], if_match: int
) -> Result:
    headers = {**write_headers(browser), "if-match": f'"{if_match}"'}
    body = json.dumps({"project_id": project, **extra}).encode()
    path = f"/api/v1/tasks/{task_id}/project-link"
    return await browser.send("POST", path, headers=headers, body=body)


async def _patch_link(
    browser: Browser, task_id: str, project: str | None, extra: dict[str, Any], if_match: int
) -> Result:
    return await patch_task(browser, task_id, {"project_id": project, **extra}, if_match=if_match)


PATHS: dict[str, Save] = {"link": _post_link, "patch": _patch_link}


def _token(preview: dict[str, Any], project: uuid.UUID | None) -> str:
    if project is None:
        token: str = preview["detach_preview_token"]
        return token
    (found,) = [d for d in preview["destinations"] if d["project"]["id"] == str(project)]
    return str(found["preview_token"])


async def _preview(browser: Browser, task_id: str) -> dict[str, Any]:
    result = await options(browser, task_id)
    assert result.status == 200, result.body
    found: dict[str, Any] = result.json()
    return found


async def _private_task(app: FastAPI, world: World, description: str = "Plan") -> dict[str, Any]:
    """A task of the restricted project Private budget, owned by the owner."""
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Moved")
    if description:
        changed = await patch_task(owner, created["id"], {"description": description}, if_match=1)
        assert changed.status == 200, changed.body
    return created


# AC6 (AT-105, second case): an owner of both projects moves a task from restricted A to
# organisation-visible B. The preview shows the description and the comments, a hidden comment
# without its body (also for an administrator), the detail revision and one token for each choice
@pytest.mark.parametrize("name", ["owner", "admin"])
async def test_at105_preview_content(app: FastAPI, world: World, name: str) -> None:
    enable_comments(app)
    created = await _private_task(app, world, "Budget plan")
    owner = await world.browser(app, "owner")
    await new_comment(owner, created["id"], "Shown words")
    hidden = await new_comment(owner, created["id"], "Hidden words")
    admin = await world.browser(app, "admin")
    assert (await moderate(admin, hidden["id"], "hide")).status == 200
    preview = await _preview(await world.browser(app, name), created["id"])
    assert (preview["description"], preview["detail_revision"]) == ("Budget plan", 2)
    assert [item["body"] for item in preview["comments"]] == ["Shown words", None]
    assert [item["hidden"] for item in preview["comments"]] == [False, True]
    assert [item["moderation"] for item in preview["comments"]] == [None, None]
    assert preview["comment_total"] == 2
    assert b"Hidden words" not in (await options(admin, created["id"])).body
    assert str(INTRANET) in {d["project"]["id"] for d in preview["destinations"]}
    tokens = [d["preview_token"] for d in preview["destinations"]]
    assert all(TOKEN.fullmatch(token) for token in tokens)
    assert len(set(tokens)) == len(tokens)
    assert TOKEN.fullmatch(preview["detach_preview_token"])


# AC6: a task with no project offers no detachment and so no detachment token
async def test_no_detach_token(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_task(admin, project=None, title="Operational")
    preview = await _preview(admin, created["id"])
    assert (preview["detach"], preview["detach_preview_token"]) == (False, None)
    assert (preview["comments"], preview["comment_total"]) == ([], 0)


# AC7 (deploy step 1 and step 2, spec 065 "New test (I3-06)"): a normal project move right after
# each step, through POST .../project-link and through PATCH. Step 1 accepts a save without a
# token. Step 2 refuses it with 428 and accepts the token of the preview
@pytest.mark.parametrize("path", list(PATHS))
async def test_at105_deploy_steps(app: FastAPI, world: World, path: str) -> None:
    owner = await world.browser(app, "owner")
    save = PATHS[path]
    enable_comments(app, False)
    first = await _private_task(app, world)
    assert (await save(owner, first["id"], str(INTRANET), {}, 2)).status == 200
    enable_comments(app)
    second = await _private_task(app, world)
    refused = await save(owner, second["id"], str(INTRANET), {}, 2)
    assert (refused.status, refused.json()["type"]) == (428, "preview_token_required")
    assert (await task_row(world.engine, second["id"]))["project_id"] == str(PRIVATE)
    token = _token(await _preview(owner, second["id"]), INTRANET)
    saved = await save(owner, second["id"], str(INTRANET), {"preview_token": token}, 2)
    assert saved.status == 200, saved.body
    assert saved.json()["project"]["id"] == str(INTRANET)


# AC7 (step 1): a token that the client sends is checked, so a stale preview is refused also
# before step 2
@pytest.mark.parametrize("path", list(PATHS))
async def test_step_one_checks_a_sent_token(app: FastAPI, world: World, path: str) -> None:
    enable_comments(app, False)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    token = _token(await _preview(owner, created["id"]), INTRANET)
    sql = "UPDATE task SET discussion_revision = 2 WHERE id = :id"
    await run(world.engine, sql, id=uuid.UUID(created["id"]))
    result = await PATHS[path](owner, created["id"], str(INTRANET), {"preview_token": token}, 2)
    assert (result.status, result.json()["type"]) == (409, "link_preview_changed")


# Round 3 (AC7, spec 065 deploy step 1): with no comment and the setting false, the new client
# sends the token of a fresh preview. The move saves on both paths. A stale token in the same
# step gets `409 link_preview_changed`, and the task keeps its project
@pytest.mark.parametrize("path", list(PATHS))
async def test_step_one_fresh_and_stale_token(app: FastAPI, world: World, path: str) -> None:
    enable_comments(app, False)
    owner = await world.browser(app, "owner")
    fresh = await _private_task(app, world)
    stale = await _private_task(app, world)
    assert await value(world.engine, "SELECT count(*) FROM task_comment") == 0
    token = {"preview_token": _token(await _preview(owner, fresh["id"]), INTRANET)}
    saved = await PATHS[path](owner, fresh["id"], str(INTRANET), token, 2)
    assert saved.status == 200, saved.body
    assert (await task_row(world.engine, fresh["id"]))["project_id"] == str(INTRANET)
    old = {"preview_token": _token(await _preview(owner, stale["id"]), RESEARCH)}
    await _grant(app, world, stale, {"destination": RESEARCH})  # a new reader of Research
    refused = await PATHS[path](owner, stale["id"], str(RESEARCH), old, 2)
    assert (refused.status, refused.json()["type"]) == (409, "link_preview_changed")
    assert (await task_row(world.engine, stale["id"]))["project_id"] == str(PRIVATE)


async def _add(app: FastAPI, world: World, task: dict[str, Any], state: dict[str, Any]) -> None:
    await new_comment(await world.browser(app, "admin"), task["id"], "Late comment")


async def _edit(app: FastAPI, world: World, task: dict[str, Any], state: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    assert (await edit_comment(owner, state["comment"]["id"], "Edited", if_match=1)).status == 200


async def _unhide(app: FastAPI, world: World, task: dict[str, Any], state: dict[str, Any]) -> None:
    admin = await world.browser(app, "admin")
    assert (await moderate(admin, state["comment"]["id"], "unhide")).status == 200


async def _grant(app: FastAPI, world: World, task: dict[str, Any], state: dict[str, Any]) -> None:
    await run(
        world.engine,
        "INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " VALUES (:id, :p, :u, :u)",
        id=uuid.uuid7(),
        p=state["destination"],
        u=world.users["stranger"],
    )


async def _join(app: FastAPI, world: World, task: dict[str, Any], state: dict[str, Any]) -> None:
    """A Contributor joins Platform: the granted team of Research, the team of the detachment."""
    await run(
        world.engine,
        "INSERT INTO team_membership (team_id, user_id, created_by) VALUES (:t, :u, :u)",
        t=PLATFORM,
        u=world.users["stranger"],
    )


Change = Callable[[FastAPI, World, dict[str, Any], dict[str, Any]], Awaitable[None]]
# (change, destination): None is the detachment to operational work of Platform
STALE: dict[str, tuple[Change, uuid.UUID | None]] = {
    "comment-added": (_add, INTRANET),
    "comment-edited": (_edit, INTRANET),
    "comment-unhidden": (_unhide, INTRANET),
    "grant-added": (_grant, RESEARCH),
    "member-joins-granted-team": (_join, RESEARCH),
    "member-joins-detach-team": (_join, None),
}


# AC8 (spec 065 "New tests (I3-06)"): after the preview, a comment is added, edited or unhidden,
# a grant is added to the destination, a Contributor joins a granted team, or a member joins the
# team of a detachment. Both write paths refuse the save with 409 `link_preview_changed`, and the
# task keeps its project
@pytest.mark.parametrize("path", list(PATHS))
@pytest.mark.parametrize("case", list(STALE))
async def test_at105_stale_preview_refused(
    app: FastAPI, world: World, path: str, case: str
) -> None:
    enable_comments(app)
    change, destination = STALE[case]
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    comment = await new_comment(owner, created["id"], "Before")
    if case == "comment-unhidden":
        await moderate(await world.browser(app, "admin"), comment["id"], "hide")
    preview = await _preview(owner, created["id"])
    token = _token(preview, destination)
    state = {"comment": comment, "destination": destination}
    await change(app, world, created, state)
    target = str(destination) if destination is not None else None
    extra = {"preview_token": token}
    result = await PATHS[path](owner, created["id"], target, extra, preview["detail_revision"])
    assert (result.status, result.json()["type"]) == (409, "link_preview_changed"), case
    row = await task_row(world.engine, created["id"])
    assert row["project_id"] == str(PRIVATE)
    fresh = _token(await _preview(owner, created["id"]), destination)
    retried = await PATHS[path](owner, created["id"], target, {"preview_token": fresh}, 2)
    assert retried.status == 200, retried.body


# AC8: a description change after the preview raises the detail revision. With the previewed
# If-Match the save gets `revision_conflict`. With a fresh If-Match and the old token, it gets
# `link_preview_changed`. The description that the move publishes is always the previewed one
@pytest.mark.parametrize("path", list(PATHS))
async def test_at105_description_change_refused(app: FastAPI, world: World, path: str) -> None:
    enable_comments(app)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world, "Old plan")
    token = _token(await _preview(owner, created["id"]), INTRANET)
    changed = await patch_task(owner, created["id"], {"description": "New plan"}, if_match=2)
    assert changed.status == 200
    extra = {"preview_token": token}
    stale = await PATHS[path](owner, created["id"], str(INTRANET), extra, 2)
    assert (stale.status, stale.json()["type"]) == (409, "revision_conflict")
    fresh_match = await PATHS[path](owner, created["id"], str(INTRANET), extra, 3)
    assert (fresh_match.status, fresh_match.json()["type"]) == (409, "link_preview_changed")
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(PRIVATE)


# AC8 (spec 065 round 3 and round 6): a link PATCH with a new description or another team gets
# 422 `link_with_detail_change`, also with a valid token, and the task is unchanged
@pytest.mark.parametrize(
    "extra",
    [{"description": "Other"}, {"title": "Other"}, {"team_id": str(PLATFORM)}],
    ids=["description", "title", "team"],
)
async def test_link_patch_with_detail(app: FastAPI, world: World, extra: dict[str, Any]) -> None:
    enable_comments(app)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    before = await task_row(world.engine, created["id"])
    token = _token(await _preview(owner, created["id"]), INTRANET)
    body = {"preview_token": token, **extra}
    result = await _patch_link(owner, created["id"], str(INTRANET), body, 2)
    assert (result.status, result.json()["type"]) == (422, "link_with_detail_change")
    assert await task_row(world.engine, created["id"]) == before


# AC8 adversarial: the token of another destination, a token with characters outside ASCII and a
# token over 64 characters never move the task. A token needs `project_id` in a PATCH
@pytest.mark.parametrize("path", list(PATHS))
async def test_forged_tokens(app: FastAPI, world: World, path: str) -> None:
    enable_comments(app)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    preview = await _preview(owner, created["id"])
    save = PATHS[path]
    other = _token(preview, RESEARCH)
    wrong = await save(owner, created["id"], str(INTRANET), {"preview_token": other}, 2)
    assert (wrong.status, wrong.json()["type"]) == (409, "link_preview_changed")
    unicode = await save(owner, created["id"], str(INTRANET), {"preview_token": "é" * 64}, 2)
    assert (unicode.status, unicode.json()["type"]) == (409, "link_preview_changed")
    long = await save(owner, created["id"], str(INTRANET), {"preview_token": "a" * 65}, 2)
    assert long.status == 422
    alone = await patch_task(owner, created["id"], {"preview_token": other}, if_match=2)
    assert alone.status == 422
    assert (await task_row(world.engine, created["id"]))["project_id"] == str(PRIVATE)


# AC8 adversarial: a change outside the destination scope keeps the token valid. A grant on
# another project and a comment on another task do not refuse the save
async def test_unrelated_change_keeps_token(app: FastAPI, world: World) -> None:
    enable_comments(app)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    other = await _private_task(app, world)
    token = _token(await _preview(owner, created["id"]), RESEARCH)
    await _grant(app, world, created, {"destination": INTRANET})
    await new_comment(owner, other["id"], "Elsewhere")
    saved = await _post_link(owner, created["id"], str(RESEARCH), {"preview_token": token}, 2)
    assert saved.status == 200, saved.body


# AC8 (AT-18, AC-15): the comments persist after a link change, and the destination visibility
# applies. A member of the granted team of Research reads them after the move from Private
# budget. A Contributor without access gets the missing-task answer
async def test_at18_comments_persist_after_link(app: FastAPI, world: World) -> None:
    enable_comments(app)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    await new_comment(owner, created["id"], "Kept words")
    contributor = await world.browser(app, "contributor")
    assert (await comments(contributor, created["id"])).status == 404
    token = _token(await _preview(owner, created["id"]), RESEARCH)
    saved = await _post_link(owner, created["id"], str(RESEARCH), {"preview_token": token}, 2)
    assert saved.status == 200, saved.body
    page = (await comments(contributor, created["id"])).json()
    assert [item["body"] for item in page["items"]] == ["Kept words"]
    stranger = await world.browser(app, "stranger")
    assert (await comments(stranger, created["id"])).status == 404


# ---- Round 2 (Codex review of 111efd9) ----


async def _many_comments(world: World, task_id: str, count: int) -> None:
    """`count` comments in the past, oldest first by `created_at`, on the owner role."""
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


async def _page(browser: Browser, task_id: str, cursor: str, query: str = "") -> Result:
    extra = f"&{query}" if query else ""
    path = f"/api/v1/tasks/{task_id}/project-link-comments"
    return await get(browser, path, f"cursor={cursor}{extra}")


# Round 2, finding 3 (AT-105, DEC-37.8): with more than 200 comments, the options hold the first
# 200 and a cursor. The next pages hold the rest, so the client can show every comment that
# becomes visible before the move. Every page has the total and no hidden body
async def test_at105_every_comment_in_paged_preview(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    await _many_comments(world, created["id"], 205)
    preview = await _preview(owner, created["id"])
    assert (len(preview["comments"]), preview["comment_total"]) == (200, 205)
    cursor = preview["comments_next_cursor"]
    assert cursor is not None
    small = (await _page(owner, created["id"], cursor, "limit=3")).json()
    assert [item["body"] for item in small["items"]] == [
        "Comment 201",
        "Comment 202",
        "Comment 203",
    ]
    rest = (await _page(owner, created["id"], cursor)).json()
    assert (rest["total"], rest["next_cursor"]) == (205, None)
    bodies = [item["body"] for item in preview["comments"] + rest["items"]]
    assert bodies == [f"Comment {n}" for n in range(1, 206)]


# Round 2, finding 3: a comment between the pages changes the discussion revision. The next page
# gets `409 link_preview_changed`, so the client reads the preview again. The old token is
# refused and the new preview saves
async def test_at105_comment_between_pages_restarts(app: FastAPI, world: World) -> None:
    enable_comments(app)
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    await _many_comments(world, created["id"], 201)
    preview = await _preview(owner, created["id"])
    await new_comment(owner, created["id"], "Late comment")
    stale = await _page(owner, created["id"], preview["comments_next_cursor"])
    assert (stale.status, stale.json()["type"]) == (409, "link_preview_changed")
    old = {"preview_token": _token(preview, INTRANET)}
    refused = await _post_link(owner, created["id"], str(INTRANET), old, 2)
    assert (refused.status, refused.json()["type"]) == (409, "link_preview_changed")
    fresh = await _preview(owner, created["id"])
    rest = (await _page(owner, created["id"], fresh["comments_next_cursor"])).json()
    assert [item["body"] for item in rest["items"]] == ["Comment 201", "Late comment"]
    token = {"preview_token": _token(fresh, INTRANET)}
    assert (await _post_link(owner, created["id"], str(INTRANET), token, 2)).status == 200


# Round 2, finding 3 adversarial: a forged cursor and the cursor of another task get 400. A
# Contributor who cannot read the task gets the missing-task answer before the cursor is read
async def test_preview_page_cursor_rules(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await _private_task(app, world)
    other = await _private_task(app, world)
    await _many_comments(world, created["id"], 201)
    cursor = (await _preview(owner, created["id"]))["comments_next_cursor"]
    assert (await _page(owner, other["id"], cursor)).status == 400
    assert (await _page(owner, created["id"], "bm90LWEtY3Vyc29y")).status == 400
    stranger = await world.browser(app, "stranger")
    denied = await _page(stranger, created["id"], "bm90LWEtY3Vyc29y")
    assert (denied.status, denied.json()["type"]) == (404, "not_found")


# Round 2, finding 4 (spec 065: comments never exist without the mandatory check): a return to
# step 1 after a comment exists keeps the token required on both paths. With no comment, step 1
# accepts a save without a token
@pytest.mark.parametrize("path", list(PATHS))
async def test_token_required_once_comments_exist(app: FastAPI, world: World, path: str) -> None:
    owner = await world.browser(app, "owner")
    enable_comments(app, False)
    first = await _private_task(app, world)
    assert (await PATHS[path](owner, first["id"], str(INTRANET), {}, 2)).status == 200
    enable_comments(app)
    elsewhere = await _private_task(app, world)
    await new_comment(owner, elsewhere["id"], "Any comment")
    enable_comments(app, False)
    second = await _private_task(app, world)
    refused = await PATHS[path](owner, second["id"], str(INTRANET), {}, 2)
    assert (refused.status, refused.json()["type"]) == (428, "preview_token_required")
    assert (await task_row(world.engine, second["id"]))["project_id"] == str(PRIVATE)
    token = {"preview_token": _token(await _preview(owner, second["id"]), INTRANET)}
    assert (await PATHS[path](owner, second["id"], str(INTRANET), token, 2)).status == 200


# Round 5 (AC13, AT-29, AT-105): a hidden comment after the first 200 is a placeholder on its
# later page, also for an administrator. No page holds its body
@pytest.mark.parametrize("name", ["owner", "admin"])
async def test_at29_hidden_comment_on_a_later_page(app: FastAPI, world: World, name: str) -> None:
    enable_comments(app)
    created = await _private_task(app, world)
    await _many_comments(world, created["id"], 205)
    hidden_id = await value(
        world.engine,
        "SELECT id FROM task_comment WHERE task_id = :t AND body = 'Comment 203'",
        t=uuid.UUID(created["id"]),
    )
    admin = await world.browser(app, "admin")
    assert (await moderate(admin, hidden_id, "hide")).status == 200
    browser = await world.browser(app, name)
    preview = await _preview(browser, created["id"])
    rest = await _page(browser, created["id"], preview["comments_next_cursor"])
    assert rest.status == 200, rest.body
    items = rest.json()["items"]
    assert [item["body"] for item in items] == [
        "Comment 201",
        "Comment 202",
        None,
        "Comment 204",
        "Comment 205",
    ]
    assert (items[2]["hidden"], items[2]["moderation"]) == (True, None)
    assert b"Comment 203" not in rest.body
