"""Every read route reads its actor in its snapshot -- packet 039 AC2 and AC5.

Static part: only `pm.db.engine`, `pm.policy.snapshot` and the early write check `check_team()`
name `read_snapshot`. A function that opens `actor_snapshot()` uses the request actor before it
only as `actor.user_id`. Route part: every `GET /api/v1` route except `/me` opens
`actor_snapshot()` and never `read_snapshot()` directly. A new GET route without an entry fails.
"""

from __future__ import annotations

import ast
import importlib
import pkgutil
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest
from fastapi import APIRouter, FastAPI, Request
from fastapi.routing import APIRoute, iter_route_contexts

import pm
import pm.db.engine as db_engine
import pm.modules
import pm.modules.projects.service as projects_service
from access_support import World, get, run
from comment_support import enable_comments
from detail_support import PLATFORM, RESEARCH
from pm.common.pagination import encode_cursor
from pm.db.engine import read_snapshot
from pm.modules.tasks.link_options import preview_context
from pm.policy import snapshot
from pm.policy.dependencies import InteractiveActor
from search_support import add_task

SOURCE = Path(pm.__file__).parent
# Module path -> functions that can name read_snapshot (None: the whole module).
ALLOWED: dict[str, frozenset[str] | None] = {
    "db/engine.py": None,
    "policy/snapshot.py": None,
    "modules/teams/service.py": frozenset({"check_team"}),  # the early check of 4 write routes
}
LEFT_OUT = {"/api/v1/me"}  # the session only: no actor and no snapshot


def _parents(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    return {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}


def _function_of(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> str | None:
    while node in parents:
        node = parents[node]
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            return node.name
    return None


SNAPSHOT_NAMES = frozenset({"read_snapshot", "actor_snapshot"})


def _named(node: ast.AST, name: str) -> bool:
    """`name` or `anything.name`."""
    if isinstance(node, ast.Name):
        return node.id == name
    return isinstance(node, ast.Attribute) and node.attr == name


def raw_snapshot_uses(source: str, allowed: frozenset[str] | None = frozenset()) -> list[str]:
    """The functions that name `read_snapshot`, also as `module.read_snapshot`, and are not
    allowed. An import under another name of either snapshot helper is always a finding."""
    tree = ast.parse(source)
    found = [
        f"alias {alias.name}:{node.lineno}"
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
        if alias.name in SNAPSHOT_NAMES and alias.asname not in (None, alias.name)
    ]
    if allowed is None:
        return found
    parents = _parents(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name | ast.Attribute) and _named(node, "read_snapshot"):
            function = _function_of(node, parents) or "<module>"
            if function not in allowed:
                found.append(f"{function}:{node.lineno}")
    return found


def _snapshot_items(node: ast.AsyncWith) -> list[ast.withitem]:
    return [
        item
        for item in node.items
        if isinstance(item.context_expr, ast.Call)
        and _named(item.context_expr.func, "actor_snapshot")
    ]


def _binds_actor(item: ast.withitem) -> bool:
    """The target is exactly `(connection, actor)`: two plain names, the second one `actor`."""
    target = item.optional_vars
    return (
        isinstance(target, ast.Tuple)
        and len(target.elts) == 2
        and all(isinstance(element, ast.Name) for element in target.elts)
        and getattr(target.elts[1], "id", None) == "actor"
    )


def _bound_at(item: ast.withitem) -> tuple[int, int]:
    """Where the snapshot actor replaces the request actor: the `as` target, or the end of the
    call when there is no target. So a use in the call arguments counts as before the block."""
    target = item.optional_vars
    if target is not None:
        return (target.lineno, target.col_offset)
    call = item.context_expr
    return (call.end_lineno or call.lineno, call.end_col_offset or call.col_offset)


def early_actor_uses(source: str) -> list[str]:
    """Breaks of the snapshot actor rule in each function that opens `actor_snapshot()`:
    - every `async with actor_snapshot(...)` binds exactly `(connection, actor)`, so the snapshot
      actor replaces the request actor for the rest of the function
    - before the first block binds its target, also in the `actor_snapshot(...)` arguments, the
      name `actor` is used only as `actor.user_id`."""
    tree = ast.parse(source)
    parents = _parents(tree)
    found = []
    for function in ast.walk(tree):
        if not isinstance(function, ast.AsyncFunctionDef):
            continue
        opens = [n for n in ast.walk(function) if isinstance(n, ast.AsyncWith)]
        blocks = [(n, item) for n in opens for item in _snapshot_items(n)]
        found += [
            f"{function.name}:target:{n.lineno}" for n, item in blocks if not _binds_actor(item)
        ]
        starts = [_bound_at(item) for _n, item in blocks]
        if not starts:
            continue
        for node in ast.walk(function):
            if not (isinstance(node, ast.Name) and node.id == "actor"):
                continue
            parent = parents[node]
            if isinstance(parent, ast.Attribute) and parent.attr == "user_id":
                continue
            if isinstance(node.ctx, ast.Load) and (node.lineno, node.col_offset) < min(starts):
                found.append(f"{function.name}:{node.lineno}")
    return found


def _modules() -> list[tuple[str, str]]:
    return [
        (path.relative_to(SOURCE).as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(SOURCE.rglob("*.py"))
        if "migrations" not in path.parts
    ]


# AC5: only the allowed places name read_snapshot
def test_read_snapshot_only_in_allowed_places() -> None:
    problems = {
        name: found
        for name, source in _modules()
        if (found := raw_snapshot_uses(source, ALLOWED.get(name, frozenset())))
    }
    assert problems == {}


# AC2, AC5: no read service decides with the request actor before its snapshot
def test_no_request_actor_before_snapshot() -> None:
    problems = {name: found for name, source in _modules() if (found := early_actor_uses(source))}
    assert problems == {}
    users = [name for name, source in _modules() if "actor_snapshot(" in source]
    assert len(users) >= 9  # the read services of the route table, not a vacuous pass


# AC5 adversarial: the static checks find a raw snapshot and an early decision
def test_adversarial_static_checks_detect() -> None:
    raw = "async def f(engine):\n    async with read_snapshot(engine) as c:\n        pass\n"
    assert raw_snapshot_uses(raw) == ["f:2"]
    early = (
        "async def f(engine, actor):\n"
        "    statement = visible(actor)\n"
        "    async with actor_snapshot(engine, actor.user_id) as (c, actor):\n"
        "        pass\n"
    )
    assert early_actor_uses(early) == ["f:2"]
    fine = early.replace("visible(actor)", "key(actor.user_id)")
    assert early_actor_uses(fine) == []
    # Round 3 review: the request actor used inside the actor_snapshot() arguments
    in_arguments = (
        "async def f(engine, actor):\n"
        "    async with actor_snapshot(engine, checked_user_id(actor)) as (c, actor):\n"
        "        pass\n"
    )
    assert early_actor_uses(in_arguments) == ["f:2"]
    allowed = in_arguments.replace("checked_user_id(actor)", "actor.user_id")
    assert early_actor_uses(allowed) == []


Paths = Callable[[World, uuid.UUID], str]
PREVIEW_COMMENT = uuid.UUID("019ae4c0-0000-7000-8000-0000000c0077")
INVENTORY_FIELD = uuid.UUID("019ae4c0-0000-7000-8000-0000000f0084")  # packet 084
INVENTORY_PERSON = uuid.UUID("019ae4c0-0000-7000-8000-0000000f0094")  # packet 094
INVENTORY_UPDATE = uuid.UUID("019ae4c0-0000-7000-8000-0000000f0155")  # packet 155
INVENTORY_RISK = uuid.UUID("019ae4c0-0000-7000-8000-0000000f0159")  # packet 159

# Each GET route and a valid request for an administrator.
REQUESTS: dict[str, Paths] = {
    "/api/v1/projects": lambda w, t: "/api/v1/projects",
    "/api/v1/projects/{project_id}": lambda w, t: f"/api/v1/projects/{RESEARCH}",
    "/api/v1/projects/{project_id}/board": lambda w, t: f"/api/v1/projects/{RESEARCH}/board",
    "/api/v1/projects/{project_id}/board/columns/{status}": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/board/columns/todo"
    ),
    "/api/v1/projects/{project_id}/board/people": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/board/people"
    ),
    "/api/v1/my-tasks": lambda w, t: "/api/v1/my-tasks",
    "/api/v1/my-tasks/filter-options": lambda w, t: "/api/v1/my-tasks/filter-options",
    "/api/v1/tasks/{task_id}": lambda w, t: f"/api/v1/tasks/{t}",
    "/api/v1/tasks/{task_id}/assignee-candidates": lambda w, t: (
        f"/api/v1/tasks/{t}/assignee-candidates"
    ),
    "/api/v1/tasks/{task_id}/activity": lambda w, t: f"/api/v1/tasks/{t}/activity",
    # Packet 077 round 2: the next page of the preview comments, after PREVIEW_COMMENT.
    "/api/v1/tasks/{task_id}/project-link-comments": lambda w, t: (
        f"/api/v1/tasks/{t}/project-link-comments?cursor="
        + encode_cursor(preview_context(t), [str(PREVIEW_COMMENT), 1, 1])
    ),
    # Packet 077: the discussion (deploy step 2, `_unguarded()` turns the routes on).
    "/api/v1/tasks/{task_id}/comments": lambda w, t: f"/api/v1/tasks/{t}/comments",
    # Packet 043: the project-link options.
    "/api/v1/tasks/{task_id}/project-link-options": lambda w, t: (
        f"/api/v1/tasks/{t}/project-link-options"
    ),
    "/api/v1/search": lambda w, t: "/api/v1/search?q=zephyr",
    "/api/v1/teams": lambda w, t: "/api/v1/teams",
    "/api/v1/teams/{team_id}": lambda w, t: f"/api/v1/teams/{PLATFORM}",
    "/api/v1/teams/{team_id}/memberships": lambda w, t: f"/api/v1/teams/{PLATFORM}/memberships",
    "/api/v1/users": lambda w, t: "/api/v1/users",
    # Packet 031: the inbox list and the unread count.
    "/api/v1/me/notifications": lambda w, t: "/api/v1/me/notifications",
    "/api/v1/me/notifications/unread-count": lambda w, t: "/api/v1/me/notifications/unread-count",
    # Packet 075: the team board reads.
    "/api/v1/teams/{team_id}/board": lambda w, t: f"/api/v1/teams/{PLATFORM}/board",
    "/api/v1/teams/{team_id}/board/columns/{status}": lambda w, t: (
        f"/api/v1/teams/{PLATFORM}/board/columns/todo"
    ),
    "/api/v1/teams/{team_id}/board/people": lambda w, t: f"/api/v1/teams/{PLATFORM}/board/people",
    "/api/v1/teams/{team_id}/board/projects": lambda w, t: (
        f"/api/v1/teams/{PLATFORM}/board/projects"
    ),
    "/api/v1/team-boards": lambda w, t: "/api/v1/team-boards",
    # Packet 084: the field definitions, the promotion preview and the administrator audit.
    "/api/v1/fields": lambda w, t: f"/api/v1/fields?record_type=task&project_id={RESEARCH}",
    "/api/v1/fields/{field_id}": lambda w, t: f"/api/v1/fields/{INVENTORY_FIELD}",
    "/api/v1/fields/{field_id}/promotion": lambda w, t: (
        f"/api/v1/fields/{INVENTORY_FIELD}/promotion"
    ),
    "/api/v1/admin/audit": lambda w, t: f"/api/v1/admin/audit?task_id={t}",
    # Packet 094: the people search of a person field on the task.
    "/api/v1/people": lambda w, t: f"/api/v1/people?field_id={INVENTORY_PERSON}&task_id={t}",
    # Packet 087: the outstanding tasks of the retirement checklist.
    "/api/v1/teams/{team_id}/outstanding-tasks": lambda w, t: (
        f"/api/v1/teams/{PLATFORM}/outstanding-tasks"
    ),
    # Packet 096 (ON-02, DEC-52.9): the inactive-owner list.
    "/api/v1/admin/inactive-owner-projects": lambda w, t: "/api/v1/admin/inactive-owner-projects",
    # Packet 154 (AC-10 note 6): the project history.
    "/api/v1/projects/{project_id}/history": lambda w, t: f"/api/v1/projects/{RESEARCH}/history",
    # Packet 155: the update list and the revisions of one update.
    "/api/v1/projects/{project_id}/updates": lambda w, t: f"/api/v1/projects/{RESEARCH}/updates",
    "/api/v1/progress-updates/{update_id}/revisions": lambda w, t: (
        f"/api/v1/progress-updates/{INVENTORY_UPDATE}/revisions"
    ),
    # Packet 159: the register, one risk/issue, its revisions and history, and the candidates.
    "/api/v1/projects/{project_id}/risks-issues": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/risks-issues"
    ),
    "/api/v1/risks-issues/{risk_issue_id}": lambda w, t: f"/api/v1/risks-issues/{INVENTORY_RISK}",
    "/api/v1/risks-issues/{risk_issue_id}/revisions": lambda w, t: (
        f"/api/v1/risks-issues/{INVENTORY_RISK}/revisions"
    ),
    "/api/v1/risks-issues/{risk_issue_id}/history": lambda w, t: (
        f"/api/v1/risks-issues/{INVENTORY_RISK}/history"
    ),
    "/api/v1/projects/{project_id}/responsible-candidates": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/responsible-candidates"
    ),
    # Packet 158 (AC-12): the grant list and the grant candidates.
    "/api/v1/projects/{project_id}/grants": lambda w, t: f"/api/v1/projects/{RESEARCH}/grants",
    "/api/v1/projects/{project_id}/grant-candidates": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/grant-candidates?kind=team"
    ),
    # Packet 165 (D-02): the owner candidates.
    "/api/v1/projects/{project_id}/owner-candidates": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/owner-candidates"
    ),
    # Packet 167 (D-06, DEC-62.6): the archived task lists.
    "/api/v1/projects/{project_id}/archived-tasks": lambda w, t: (
        f"/api/v1/projects/{RESEARCH}/archived-tasks"
    ),
    "/api/v1/teams/{team_id}/archived-tasks": lambda w, t: (
        f"/api/v1/teams/{PLATFORM}/archived-tasks"
    ),
}


def _get_routes(app: FastAPI) -> set[str]:
    found = set()
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        path = context.path or route.path
        if path.startswith("/api/v1/") and "GET" in (route.methods or ()):
            found.add(path)
    return found


def _spy(monkeypatch: pytest.MonkeyPatch, name: str) -> list[int]:
    """Count each entry into the context of `name`, in `pm.db.engine` and in every `pm.modules`
    module that imports it. A call that is never entered does not count. `pm.policy.snapshot`
    keeps its own `read_snapshot`, so actor_snapshot() is not counted as raw."""
    calls: list[int] = []
    original: Any = snapshot.actor_snapshot if name == "actor_snapshot" else read_snapshot

    @asynccontextmanager
    async def counting(*args: Any, **kwargs: Any) -> AsyncIterator[Any]:
        calls.append(1)  # runs on __aenter__ only
        async with original(*args, **kwargs) as value:
            yield value

    names = [module.name for module in pkgutil.walk_packages(pm.modules.__path__, "pm.modules.")]
    # The canonical actor_snapshot too, for a qualified call. `original` keeps the real function,
    # so a module that imports it directly still counts each entry once.
    canonical = ["pm.policy.snapshot"] if name == "actor_snapshot" else []
    for module_name in ["pm.db.engine", *canonical, *names]:
        loaded = importlib.import_module(module_name)
        if hasattr(loaded, name):
            monkeypatch.setattr(loaded, name, counting)
    return calls


async def _unguarded(
    app: FastAPI, world: World, requests: dict[str, Paths], monkeypatch: pytest.MonkeyPatch
) -> list[str]:
    """The routes whose valid request did not open actor_snapshot(), or opened read_snapshot()."""
    task_id = await add_task(world, 900391, "Zephyr inventory", PLATFORM, RESEARCH)
    enable_comments(app)  # packet 077: deploy step 2
    await run(  # round 2: the anchor of the preview comment page
        world.engine,
        "INSERT INTO task_comment (id, task_id, body, created_by, updated_by)"
        " VALUES (:id, :t, 'Anchor', :u, :u)",
        id=PREVIEW_COMMENT,
        t=task_id,
        u=world.users["admin"],
    )
    await run(  # packet 084: a project custom field of Research pipeline, for the field reads
        world.engine,
        "INSERT INTO field_definition (id, key, tier, record_type, project_id, label, type,"
        " display_order, created_by, updated_by)"
        " VALUES (:id, 'f_000084', 'project', 'task', :p, 'Inventory', 'text', 0, :u, :u)",
        id=INVENTORY_FIELD,
        p=RESEARCH,
        u=world.users["admin"],
    )
    await run(  # packet 094: an organisation person field, for the people search
        world.engine,
        "INSERT INTO field_definition (id, key, tier, record_type, label, type, settings,"
        " display_order, created_by, updated_by)"
        " VALUES (:id, 'f_000094', 'organisation', 'task', 'People', 'person',"
        ' \'{"cardinality": "multiple"}\', 0, :u, :u)',
        id=INVENTORY_PERSON,
        u=world.users["admin"],
    )
    await run(  # packet 155: a progress update of Research pipeline, for the revisions read
        world.engine,
        "INSERT INTO progress_update (id, project_id, author_id, body, updated_by)"
        " VALUES (:id, :p, :u, 'Inventory', :u)",
        id=INVENTORY_UPDATE,
        p=RESEARCH,
        u=world.users["admin"],
    )
    await run(  # packet 159: a risk/issue of Research pipeline, for the risk/issue reads
        world.engine,
        "INSERT INTO risk_issue (id, project_id, kind, title, created_by, updated_by)"
        " VALUES (:id, :p, 'risk', 'Inventory', :u, :u)",
        id=INVENTORY_RISK,
        p=RESEARCH,
        u=world.users["admin"],
    )
    guarded, raw = _spy(monkeypatch, "actor_snapshot"), _spy(monkeypatch, "read_snapshot")
    browser = await world.browser(app, "admin")
    unguarded = []
    for route, make in requests.items():
        before = (len(guarded), len(raw))
        path, _, query = make(world, task_id).partition("?")
        result = await get(browser, path, query)
        assert result.status == 200, (route, result.body)
        if len(guarded) == before[0] or len(raw) != before[1]:
            unguarded.append(route)
    return unguarded


# AC2, AC5: the inventory holds every GET route, and each one reads in an actor snapshot
async def test_every_read_route_uses_actor_snapshot(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _get_routes(app) == set(REQUESTS) | LEFT_OUT
    assert await _unguarded(app, world, REQUESTS, monkeypatch) == []


# AC5 adversarial: a GET route that opens read_snapshot() with the request actor is found
async def test_adversarial_raw_read_route_detected(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/raw")
    async def raw(request: Request, actor: InteractiveActor) -> dict[str, str]:
        async with db_engine.read_snapshot(request.app.state.engine):
            return {"user": str(actor.user_id)}

    app.include_router(router)
    assert "/api/v1/raw" in _get_routes(app) - set(REQUESTS)
    requests: dict[str, Paths] = {"/api/v1/raw": lambda w, t: "/api/v1/raw"}
    assert await _unguarded(app, world, requests, monkeypatch) == ["/api/v1/raw"]


# AC5 round 2 (Codex F2): a qualified call and an aliased import are found by the static check
@pytest.mark.parametrize(
    "source",
    [
        "async def f(e):\n    async with db_engine.read_snapshot(e) as c:\n        pass\n",
        "from pm.db.engine import read_snapshot as rs\n"
        "async def f(e):\n    async with rs(e) as c:\n        pass\n",
        "from pm.policy.snapshot import actor_snapshot as snap\n"
        "async def f(e, actor):\n    async with snap(e, actor.user_id) as (c, actor):\n"
        "        pass\n",
    ],
)
def test_adversarial_qualified_and_aliased_detected(source: str) -> None:
    assert raw_snapshot_uses(source) != []


# AC5 round 2 (Codex F2): an early decision before a qualified actor_snapshot() is found
def test_adversarial_early_use_before_qualified_snapshot() -> None:
    early = (
        "async def f(engine, actor):\n"
        "    statement = visible(actor)\n"
        "    async with snapshot.actor_snapshot(engine, actor.user_id) as (c, actor):\n"
        "        pass\n"
    )
    assert early_actor_uses(early) == ["f:2"]


# AC5 round 2 (Codex F2): a route that creates actor_snapshot() but never enters it is found
async def test_adversarial_unentered_actor_snapshot_detected(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/unentered")
    async def unentered(request: Request, actor: InteractiveActor) -> dict[str, str]:
        # The reference in a service module, which the spy replaces. Created, never entered.
        vars(projects_service)["actor_snapshot"](request.app.state.engine, actor.user_id)
        return {"user": str(actor.user_id)}

    app.include_router(router)
    requests: dict[str, Paths] = {"/api/v1/unentered": lambda w, t: "/api/v1/unentered"}
    assert await _unguarded(app, world, requests, monkeypatch) == ["/api/v1/unentered"]


# AC2, AC5 round 3 (Codex F1): a block that binds the snapshot actor to another name, then decides
# with the stale request actor inside the block, is found
STALE_INSIDE = (
    "async def f(engine, actor):\n"
    "    async with actor_snapshot(engine, actor.user_id) as (connection, fresh):\n"
    "        return visible(actor)\n"
)


# The rule: every `async with actor_snapshot(...)` binds exactly `(connection, actor)`. Each
# other target form breaks it.
@pytest.mark.parametrize(
    "target",
    [" as (connection, fresh)", " as snap", " as (connection, *rest)", ""],
)
def test_adversarial_stale_actor_inside_block_detected(target: str) -> None:
    source = STALE_INSIDE.replace(" as (connection, fresh)", target)
    assert early_actor_uses(source) != []
    fine = STALE_INSIDE.replace("fresh", "actor")
    assert early_actor_uses(fine) == []


# AC5 round 3 (Codex F2): a route that enters the qualified `snapshot.actor_snapshot()` is guarded
async def test_qualified_actor_snapshot_route_is_guarded(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    router = APIRouter(prefix="/api/v1")

    @router.get("/qualified")
    async def qualified(request: Request, actor: InteractiveActor) -> dict[str, str]:
        engine = request.app.state.engine
        async with snapshot.actor_snapshot(engine, actor.user_id) as (_connection, actor):
            return {"user": str(actor.user_id)}

    app.include_router(router)
    requests: dict[str, Paths] = {"/api/v1/qualified": lambda w, t: "/api/v1/qualified"}
    assert await _unguarded(app, world, requests, monkeypatch) == []
