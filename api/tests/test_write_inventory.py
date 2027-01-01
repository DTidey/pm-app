"""Every protected write uses the protected-write helper -- packet 018 AC11.

DEC-37.9 (C): in Increment 2, every protected write goes through the protected-write helper, and
an inventory test fails when one does not (ARCHITECTURE.md 4.5). This test lists every unsafe
`/api/v1` route, calls each one as an administrator with a valid request, and checks that the
request ran `run_protected_write()`. A new unsafe route without an entry here fails the test.
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute, iter_route_contexts

import pm.modules
import risk_support
from access_support import World, value
from admin_support import DATA, PLATFORM, send
from archive_support import archive
from archive_support import restore as restore_task
from asgi_client import Result
from bulk_support import BULK, PREVIEW, bulk, team_body
from comment_support import add_comment, edit_comment, enable_comments, moderate
from detail_support import assign, patch_task, unassign
from field_change_support import convert, remove_option
from field_support import act, card_fields, create_field, edit_field, promote
from grant_support import add_grant, put_visibility, remove_grant
from identity_support import Browser
from inbox_support import mark_all_read, mark_read, notify
from link_support import link
from owner_support import put_owner
from pm.operator.access_fixture import project_id
from pm.policy import write
from pm.policy.dependencies import InteractiveActor
from project_archive_support import archive_project, restore_project
from rag_support import put_rag
from task_support import create_task, insert_task, move, post, reorder
from test_project_edit_api import patch_project
from update_support import correct, publish, restore, withdraw

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


async def _remove_grant(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 158: the removal of the Platform team grant to Research pipeline."""
    project = project_id("Research pipeline")
    grant = await value(
        world.engine,
        "SELECT id FROM project_access_grant WHERE project_id = :p AND team_id = :t",
        p=project,
        t=PLATFORM,
    )
    return await remove_grant(browser, project, grant)


Call = Callable[[Browser, World, dict[str, Any]], Awaitable[Result]]


async def _publish(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 155: the progress update that the next three entries change."""
    result = await publish(browser, project_id("Intranet refresh"), "Inventory")
    made["update"] = result.json()["id"]
    return result


async def _create_risk(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 159: the risk/issue that the next three entries change."""
    result = await risk_support.create(browser, project_id("Intranet refresh"))
    made["risk"] = result.json()["id"]
    return result


async def _create_task(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    result = await create_task(browser, PLATFORM, project_id("Intranet refresh"), "Inventory")
    made["card"] = result.json()
    return result


async def _move(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    return await move(browser, made["card"], "blocked")


async def _reorder(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 017: the moved card goes to the top of its column."""
    return await reorder(browser, made["card"]["id"], column="blocked", to="top")


async def _patch_task(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 019: the general update of the created task."""
    return await patch_task(browser, made["card"]["id"], {"title": "Inventory 2"}, if_match=1)


async def _link(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 043: the administrator detaches the task after the general update (revision 2)."""
    return await link(browser, made["card"]["id"], None, if_match=2)


async def _assign(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    return await assign(browser, made["card"]["id"], world.users["owner"])


async def _unassign(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    return await unassign(browser, made["card"]["id"], world.users["owner"])


async def _add_comment(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 077: deploy step 2 turns the comment routes on. It runs after the link, which then
    needs no token."""
    enable_comments(browser.app)
    result = await add_comment(browser, made["card"]["id"], "Inventory")
    made["comment"] = result.json()
    return result


async def _edit_comment(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    return await edit_comment(browser, made["comment"]["id"], "Inventory 2", if_match=1)


async def _create_field(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 084: a project custom field of Intranet refresh."""
    result = await create_field(browser, "Inventory", project=project_id("Intranet refresh"))
    made["field"] = result.json()
    return result


async def _remove_option(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 110: a new select field, then the removal of its first option."""
    created = await create_field(
        browser, "Levels", "single_select", settings={"options": [{"label": "A", "colour": "red"}]}
    )
    option = created.json()["settings"]["options"][0]["id"]
    return await remove_option(browser, created.json()["id"], option, None)


async def _card_fields(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    return await card_fields(browser, project_id("Intranet refresh"), [made["field"]["key"]])


async def _mark_read(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 031: Mark read of a notification of the administrator."""
    notification_id, _ = await notify(world, "admin", "Inventory notification")
    return await mark_read(browser, notification_id)


async def _create_team(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    return await send(browser, "POST", "/api/v1/teams", {"name": "Inventory"})


async def _archive(browser: Browser, world: World, made: dict[str, Any]) -> Result:
    """Packet 157: a new task row of Intranet refresh, written outside the API, then archived."""
    made["archived"] = await insert_task(
        world.engine, PLATFORM, project_id("Intranet refresh"), created_by=world.users["admin"]
    )
    return await archive(browser, made["archived"], 1)


# Each unsafe route and a valid request, in this order (the move needs the created task).
REQUESTS: dict[tuple[str, str], Call] = {
    ("POST", "/api/v1/projects"): lambda b, w, m: post(b, "/api/v1/projects", {"name": "Inv"}),
    ("POST", "/api/v1/tasks"): _create_task,
    ("POST", "/api/v1/tasks/{task_id}/move"): _move,
    ("POST", "/api/v1/tasks/{task_id}/reorder"): _reorder,
    ("PATCH", "/api/v1/tasks/{task_id}"): _patch_task,
    ("POST", "/api/v1/tasks/{task_id}/project-link"): _link,
    ("POST", "/api/v1/tasks/{task_id}/assignees"): _assign,
    ("DELETE", "/api/v1/tasks/{task_id}/assignees/{user_id}"): _unassign,
    # Packet 077: the comment writes, after the link.
    ("POST", "/api/v1/tasks/{task_id}/comments"): _add_comment,
    ("PATCH", "/api/v1/comments/{comment_id}"): _edit_comment,
    ("POST", "/api/v1/comments/{comment_id}/hide"): lambda b, w, m: moderate(
        b, m["comment"]["id"], "hide"
    ),
    ("POST", "/api/v1/comments/{comment_id}/unhide"): lambda b, w, m: moderate(
        b, m["comment"]["id"], "unhide"
    ),
    # Packet 084: the field definition writes. The edit, the retirement and the restoration
    # raise the revision to 4 before the promotion.
    ("POST", "/api/v1/fields"): _create_field,
    ("PATCH", "/api/v1/fields/{field_id}"): lambda b, w, m: edit_field(
        b, m["field"]["id"], {"label": "Inventory 2"}
    ),
    ("PUT", "/api/v1/projects/{project_id}/card-fields"): _card_fields,
    ("POST", "/api/v1/fields/{field_id}/retire"): lambda b, w, m: act(
        b, m["field"]["id"], "retire"
    ),
    ("POST", "/api/v1/fields/{field_id}/restore"): lambda b, w, m: act(
        b, m["field"]["id"], "restore"
    ),
    ("POST", "/api/v1/fields/{field_id}/promote"): lambda b, w, m: promote(b, m["field"]["id"], 4),
    # Packet 110: the CF-10 requests. The promoted text field converts to long text.
    ("POST", "/api/v1/fields/{field_id}/convert"): lambda b, w, m: convert(
        b, m["field"]["id"], "long_text"
    ),
    ("POST", "/api/v1/fields/{field_id}/options/{option_id}/remove"): _remove_option,
    ("PATCH", "/api/v1/users/{user_id}"): lambda b, w, m: send(
        b, "PATCH", f"/api/v1/users/{w.users['viewer']}", {"role": "contributor"}
    ),
    ("POST", "/api/v1/users/{user_id}/suspend"): lambda b, w, m: send(
        b, "POST", f"/api/v1/users/{w.users['stranger']}/suspend"
    ),
    ("POST", "/api/v1/users/{user_id}/reactivate"): lambda b, w, m: send(
        b, "POST", f"/api/v1/users/{w.users['suspended']}/reactivate"
    ),
    ("POST", "/api/v1/teams"): _create_team,
    ("PATCH", "/api/v1/teams/{team_id}"): lambda b, w, m: send(
        b, "PATCH", f"/api/v1/teams/{DATA}", {"description": "Inventory"}
    ),
    ("POST", "/api/v1/teams/{team_id}/memberships"): lambda b, w, m: send(
        b, "POST", f"/api/v1/teams/{DATA}/memberships", {"user_id": str(w.users["owner"])}
    ),
    ("DELETE", "/api/v1/teams/{team_id}/memberships/{user_id}"): lambda b, w, m: send(
        b, "DELETE", f"/api/v1/teams/{DATA}/memberships/{w.users['viewer']}"
    ),
    ("POST", "/api/v1/teams/{team_id}/retire"): lambda b, w, m: send(
        b, "POST", f"/api/v1/teams/{DATA}/retire"
    ),
    # Packet 031: Mark read and Mark all read.
    ("POST", "/api/v1/me/notifications/{notification_id}/read"): _mark_read,
    ("POST", "/api/v1/me/notifications/read-all"): lambda b, w, m: mark_all_read(b),
    # Packet 087: the bulk preview is a read in a snapshot, the bulk write uses the helper.
    ("POST", PREVIEW): lambda b, w, m: post(b, PREVIEW, team_body([m["card"]["id"]], PLATFORM)),
    ("POST", BULK): lambda b, w, m: bulk(b, team_body([m["card"]["id"]], PLATFORM)),
    # Packet 150: the project edit. No earlier entry raises the project revision.
    ("PATCH", "/api/v1/projects/{project_id}"): lambda b, w, m: patch_project(
        b, project_id("Intranet refresh"), {"name": "Inventory"}
    ),
    # Packet 154: the RAG change, in the shared mode (note 8). No earlier entry raises the revision
    # of Board pack.
    ("PUT", "/api/v1/projects/{project_id}/rag"): lambda b, w, m: put_rag(
        b, project_id("Board pack"), "amber"
    ),
    # Packet 155: publish, correct, withdraw and restore one progress update, in this order.
    ("POST", "/api/v1/projects/{project_id}/updates"): _publish,
    ("POST", "/api/v1/progress-updates/{update_id}/correct"): lambda b, w, m: correct(
        b, m["update"], "Inventory 2", "Inventory"
    ),
    ("POST", "/api/v1/progress-updates/{update_id}/withdraw"): lambda b, w, m: withdraw(
        b, m["update"], "Inventory", if_match=2
    ),
    ("POST", "/api/v1/progress-updates/{update_id}/restore"): lambda b, w, m: restore(
        b, m["update"], "Inventory"
    ),
    # Packet 157: the task archive and restore, each one access-change write, on a task row that
    # the test writes outside the API.
    ("POST", "/api/v1/tasks/{task_id}/archive"): _archive,
    ("POST", "/api/v1/tasks/{task_id}/restore"): lambda b, w, m: restore_task(b, m["archived"], 2),
    # Packet 159: create, correct, withdraw and restore one risk/issue, in this order.
    ("POST", "/api/v1/projects/{project_id}/risks-issues"): _create_risk,
    ("PATCH", "/api/v1/risks-issues/{risk_issue_id}"): lambda b, w, m: risk_support.patch(
        b, m["risk"], {"title": "Inventory", "reason": "Inventory"}
    ),
    ("POST", "/api/v1/risks-issues/{risk_issue_id}/withdraw"): lambda b, w, m: (
        risk_support.withdraw(b, m["risk"], "Inventory", if_match=2)
    ),
    ("POST", "/api/v1/risks-issues/{risk_issue_id}/restore"): lambda b, w, m: risk_support.restore(
        b, m["risk"], "Inventory"
    ),
    # Packet 158: the grant add, the grant removal and the visibility change, each an access
    # change through the helper. No earlier entry raises the revision of Private budget.
    ("POST", "/api/v1/projects/{project_id}/grants"): lambda b, w, m: add_grant(
        b, project_id("Private budget"), user=w.users["outsider"]
    ),
    ("DELETE", "/api/v1/projects/{project_id}/grants/{grant_id}"): _remove_grant,
    ("PUT", "/api/v1/projects/{project_id}/visibility"): lambda b, w, m: put_visibility(
        b, project_id("Private budget"), "organisation"
    ),
    # Packet 165: the owner transfer, an access change through the helper. The visibility change
    # above raised the revision of Private budget to 2.
    ("PUT", "/api/v1/projects/{project_id}/owner"): lambda b, w, m: put_owner(
        b, project_id("Private budget"), w.users["contributor"], if_match=2
    ),
    # Packet 166: the project archive and restore, each an access change through the helper. No
    # earlier entry changes Finance review. Old pilot is the archived project of the fixture.
    ("POST", "/api/v1/projects/{project_id}/archive"): lambda b, w, m: archive_project(
        b, project_id("Finance review"), 1
    ),
    ("POST", "/api/v1/projects/{project_id}/restore"): lambda b, w, m: restore_project(
        b, project_id("Old pilot"), 1
    ),
}


# Packet 043: a link change runs the helper twice, the shared attempt and the restart as an
# access change (packet 036, DEC-29.4: no lock upgrade). Packet 087: the bulk preview changes
# nothing and runs it 0 times. Every other valid request runs it once.
# Packet 110: the option removal test creates its select field first, so it runs the helper twice.
HELPER_CALLS = {
    ("POST", "/api/v1/tasks/{task_id}/project-link"): 2,
    ("POST", PREVIEW): 0,
    ("POST", "/api/v1/fields/{field_id}/options/{option_id}/remove"): 2,
}


def _unsafe_routes(app: FastAPI) -> set[tuple[str, str]]:
    found = set()
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        path = context.path or route.path
        if path.startswith("/api/v1/"):
            found |= {(method, path) for method in (route.methods or ()) if method in UNSAFE}
    return found


def _spy_on_helper(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Replace `run_protected_write` in every `pm.modules` module that imports it with a counting
    wrapper. Packet 017 writes from `pm.modules.tasks.reorder`, not only from `service.py`."""
    calls: list[int] = []
    original = write.run_protected_write

    async def counting(*args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        return await original(*args, **kwargs)

    for module in pkgutil.walk_packages(pm.modules.__path__, "pm.modules."):
        loaded = importlib.import_module(module.name)
        if hasattr(loaded, "run_protected_write"):
            monkeypatch.setattr(loaded, "run_protected_write", counting)
    return calls


async def _unguarded(
    app: FastAPI, world: World, requests: dict[tuple[str, str], Call], calls: list[int]
) -> list[str]:
    """The routes whose valid request did not run the helper exactly once (or the number in
    HELPER_CALLS)."""
    browser = await world.browser(app, "admin")
    made: dict[str, Any] = {}
    unguarded = []
    for (method, path), call in requests.items():
        before = len(calls)
        result = await call(browser, world, made)
        assert result.status < 300, (method, path, result.body)
        if len(calls) != before + HELPER_CALLS.get((method, path), 1):
            unguarded.append(f"{method} {path}")
    return unguarded


# AC11 (DEC-37.9): the inventory holds every unsafe route, and each one uses the helper
async def test_every_write_uses_the_helper(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _unsafe_routes(app) == set(REQUESTS)
    calls = _spy_on_helper(monkeypatch)
    assert await _unguarded(app, world, REQUESTS, calls) == []


# AC11 adversarial: a write route that skips the helper is found
async def test_adversarial_write_without_helper_detected(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.post("/unguarded")
    async def unguarded(actor: InteractiveActor) -> dict[str, str]:
        return {}

    app.include_router(router)
    assert ("POST", "/api/v1/unguarded") in _unsafe_routes(app) - set(REQUESTS)
    calls = _spy_on_helper(monkeypatch)

    async def call(browser: Browser, world: World, made: dict[str, Any]) -> Result:
        return await send(browser, "POST", "/api/v1/unguarded", {})

    assert await _unguarded(app, world, {("POST", "/api/v1/unguarded"): call}, calls) == [
        "POST /api/v1/unguarded"
    ]
