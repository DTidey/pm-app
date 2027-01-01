"""No route gives a Portfolio viewer team members, memberships, grants or boards -- packet 009 AC7.

AC-02 (C): team boards and operational and team detail reports stay denied, also for direct
requests. The route inventory fails for a route that this file does not know, so a later route
that returns team data gets a review before it ships.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.routing import APIRoute, APIWebSocketRoute, iter_route_contexts

from access_support import World, get
from identity_support import identity_settings
from pm.config import RuntimeSettings
from pm.main import create_app
from pm.operator.access_fixture import PROJECTS, TEAMS

URL = "postgresql+psycopg://u:p@127.0.0.1:1/pm?sslmode=require"

# Each API GET route and the record IDs to request on it. Every fixture record, and a missing one.
API_GET_ROUTES: dict[str, list[str]] = {
    "/api/v1/me": ["/api/v1/me"],
    "/api/v1/projects": ["/api/v1/projects"],
    "/api/v1/projects/{project_id}": [
        f"/api/v1/projects/{record}" for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    # Packet 012: a viewer gets 403 on the board of a visible project and 404 on the others.
    "/api/v1/projects/{project_id}/board": [
        f"/api/v1/projects/{record}/board" for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    # Packet 017: the column page of Load more. A viewer gets 403 or 404, like the board.
    "/api/v1/projects/{project_id}/board/columns/{status}": [
        f"/api/v1/projects/{record}/board/columns/todo"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/teams": ["/api/v1/teams"],
    "/api/v1/teams/{team_id}": [
        f"/api/v1/teams/{record}" for record in [t.id for t in TEAMS] + [uuid.uuid7()]
    ],
    # Packet 018: administrators only. A viewer gets 403 on the user list and on the members of a
    # visible team, and 404 on the members of a retired or missing team.
    "/api/v1/users": ["/api/v1/users"],
    "/api/v1/teams/{team_id}/memberships": [
        f"/api/v1/teams/{record}/memberships" for record in [t.id for t in TEAMS] + [uuid.uuid7()]
    ],
    # Packet 019: a viewer reads no task record (AC-02), so every task read gives 404.
    "/api/v1/tasks/{task_id}": [f"/api/v1/tasks/{uuid.uuid7()}"],
    "/api/v1/tasks/{task_id}/activity": [f"/api/v1/tasks/{uuid.uuid7()}/activity"],
    "/api/v1/tasks/{task_id}/assignee-candidates": [
        f"/api/v1/tasks/{uuid.uuid7()}/assignee-candidates"
    ],
    # Packet 043: the project-link options. A viewer reads no task, so 404.
    "/api/v1/tasks/{task_id}/project-link-options": [
        f"/api/v1/tasks/{uuid.uuid7()}/project-link-options"
    ],
    # Packet 077 round 2: the next page of the preview comments. The task read comes before the
    # cursor, so a viewer gets 404.
    "/api/v1/tasks/{task_id}/project-link-comments": [
        f"/api/v1/tasks/{uuid.uuid7()}/project-link-comments?cursor=x"
    ],
    # Packet 077: the discussion. A viewer reads no task, so 404 (AT-38, AT-41).
    "/api/v1/tasks/{task_id}/comments": [f"/api/v1/tasks/{uuid.uuid7()}/comments"],
    # Packet 024: a viewer gets 403 on the people of a visible board and 404 on the others, and
    # 403 on both My tasks routes (AC-21).
    "/api/v1/projects/{project_id}/board/people": [
        f"/api/v1/projects/{record}/board/people"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/my-tasks": ["/api/v1/my-tasks"],
    "/api/v1/my-tasks/filter-options": ["/api/v1/my-tasks/filter-options"],
    # Packet 031: a viewer gets 403 on both inbox reads (AC-21).
    "/api/v1/me/notifications": ["/api/v1/me/notifications"],
    "/api/v1/me/notifications/unread-count": ["/api/v1/me/notifications/unread-count"],
    # Packet 037: search gives a viewer projects only (AC-02). A term that names the retired team,
    # a readable restricted project with a Legacy grant, and a number alone. `q` is required, so
    # the paths carry a query string.
    "/api/v1/search": [
        "/api/v1/search?q=Legacy",
        "/api/v1/search?q=Finance",
        "/api/v1/search?q=1",
        "/api/v1/search?q=T-1",
    ],
    # Packet 075 (AC-02, AC-18, AT-41): every team board read gives a viewer the answer of a
    # missing record, for every fixture team and a missing one. The team board list is empty.
    **{
        route: [
            route.replace("{team_id}", str(record)).replace("{status}", "todo")
            for record in [t.id for t in TEAMS] + [uuid.uuid7()]
        ]
        for route in (
            "/api/v1/teams/{team_id}/board",
            "/api/v1/teams/{team_id}/board/columns/{status}",
            "/api/v1/teams/{team_id}/board/people",
            "/api/v1/teams/{team_id}/board/projects",
        )
    },
    "/api/v1/team-boards": ["/api/v1/team-boards"],
    # Packet 084 (AC-25 rule 4): a viewer gets an empty field list for a readable project and
    # 404 for the others, 404 on a field and its preview, and 403 on the administrator audit.
    "/api/v1/fields": [
        f"/api/v1/fields?record_type=task&project_id={record}"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ]
    + ["/api/v1/fields?record_type=task"],
    "/api/v1/fields/{field_id}": [f"/api/v1/fields/{uuid.uuid7()}"],
    "/api/v1/fields/{field_id}/promotion": [f"/api/v1/fields/{uuid.uuid7()}/promotion"],
    "/api/v1/admin/audit": [f"/api/v1/admin/audit?task_id={uuid.uuid7()}"],
    # Packet 087 (AC-16): administrators only. A viewer gets 403 or 404.
    "/api/v1/teams/{team_id}/outstanding-tasks": [
        f"/api/v1/teams/{team.id}/outstanding-tasks" for team in TEAMS
    ],
    # Packet 094: the people search. A viewer edits no field, so 404 (AC-26 rule 8).
    "/api/v1/people": [
        f"/api/v1/people?field_id={uuid.uuid7()}&task_id={uuid.uuid7()}",
        *(
            f"/api/v1/people?field_id={uuid.uuid7()}&project_id={p.id}&record_type=task"
            for p in PROJECTS
        ),
    ],
    # Packet 096 (ON-02): administrators only.
    "/api/v1/admin/inactive-owner-projects": ["/api/v1/admin/inactive-owner-projects"],
    # Packet 154 (AC-10 note 6): a viewer gets 403 on a readable project and 404 on the others.
    "/api/v1/projects/{project_id}/history": [
        f"/api/v1/projects/{record}/history" for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    # Packet 155: the update list of each project, and the revisions (administrators only).
    "/api/v1/projects/{project_id}/updates": [
        f"/api/v1/projects/{record}/updates" for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/progress-updates/{update_id}/revisions": [
        f"/api/v1/progress-updates/{uuid.uuid7()}/revisions"
    ],
    # Packet 159: the register of each project, the candidates (managers only), and one missing
    # risk/issue for the record reads.
    "/api/v1/projects/{project_id}/risks-issues": [
        f"/api/v1/projects/{record}/risks-issues"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/projects/{project_id}/responsible-candidates": [
        f"/api/v1/projects/{record}/responsible-candidates"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/risks-issues/{risk_issue_id}": [f"/api/v1/risks-issues/{uuid.uuid7()}"],
    "/api/v1/risks-issues/{risk_issue_id}/revisions": [
        f"/api/v1/risks-issues/{uuid.uuid7()}/revisions"
    ],
    "/api/v1/risks-issues/{risk_issue_id}/history": [
        f"/api/v1/risks-issues/{uuid.uuid7()}/history"
    ],
    # Packet 158 (AC-12): managers only. A viewer gets 403 on a readable project and 404 on the
    # others, also on a project with a grant to the viewer (Finance review).
    "/api/v1/projects/{project_id}/grants": [
        f"/api/v1/projects/{record}/grants" for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/projects/{project_id}/grant-candidates": [
        f"/api/v1/projects/{record}/grant-candidates?kind={kind}"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
        for kind in ("user", "team")
    ],
    # Packet 165 (D-02): managers only, as the grant candidates.
    "/api/v1/projects/{project_id}/owner-candidates": [
        f"/api/v1/projects/{record}/owner-candidates"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    # Packet 167 (AC-02, AC-18): the archived task lists. A viewer gets 403 on a readable project,
    # 404 on the others and 404 on every team.
    "/api/v1/projects/{project_id}/archived-tasks": [
        f"/api/v1/projects/{record}/archived-tasks"
        for record in [p.id for p in PROJECTS] + [uuid.uuid7()]
    ],
    "/api/v1/teams/{team_id}/archived-tasks": [
        f"/api/v1/teams/{team.id}/archived-tasks" for team in TEAMS
    ],
}
# Packet 012 AC14: the API routes without a GET method. `POST /api/v1/projects` shares its path
# with the list. Viewers get 403 or 404 on each of them (test_demo_slice.py, the move tests).
API_WRITE_ROUTES = {
    "/api/v1/tasks",
    "/api/v1/tasks/{task_id}/move",
    "/api/v1/tasks/{task_id}/reorder",  # packet 017
    # Packet 018: the administration writes. Viewers get 403 or 404 (test_admin_denials.py).
    # `POST /api/v1/teams`, `PATCH /api/v1/teams/{team_id}` and the membership add share their
    # paths with GET routes above.
    "/api/v1/users/{user_id}",
    "/api/v1/users/{user_id}/suspend",
    "/api/v1/users/{user_id}/reactivate",
    "/api/v1/teams/{team_id}/retire",
    "/api/v1/teams/{team_id}/memberships/{user_id}",
    # Packet 019: the assignee writes. `PATCH /api/v1/tasks/{task_id}` shares its path with the
    # task read above. Viewers get 404 (test_task_edit_denials.py).
    "/api/v1/tasks/{task_id}/assignees",
    "/api/v1/tasks/{task_id}/assignees/{user_id}",
    # Packet 043: the project-link change. Viewers get 404 (test_project_link_denials.py).
    "/api/v1/tasks/{task_id}/project-link",
    # Packet 031: Mark read and Mark all read. Viewers get 403 (test_inbox_api.py).
    "/api/v1/me/notifications/{notification_id}/read",
    "/api/v1/me/notifications/read-all",
    # Packet 077: the comment writes. Viewers get 404 (test_comments_api.py for the add,
    # test_i3_gap_comments_api.py for the edit, hide and unhide, packet 120). The comment add
    # shares its path with the discussion read above.
    "/api/v1/comments/{comment_id}",
    "/api/v1/comments/{comment_id}/hide",
    "/api/v1/comments/{comment_id}/unhide",
    # Packet 084: the field definition writes. Viewers get 403 or 404 (test_fields_api.py).
    # `POST /api/v1/fields` and `PATCH /api/v1/fields/{field_id}` share their paths with reads.
    "/api/v1/fields/{field_id}/retire",
    "/api/v1/fields/{field_id}/restore",
    "/api/v1/fields/{field_id}/promote",
    # Packet 110: the CF-10 requests. Viewers get 404 (test_field_change_api.py).
    "/api/v1/fields/{field_id}/convert",
    "/api/v1/fields/{field_id}/options/{option_id}/remove",
    "/api/v1/projects/{project_id}/card-fields",
    # Packet 087: the bulk preview and write. Viewers get 403 (test_bulk_api.py).
    "/api/v1/tasks/bulk/preview",
    "/api/v1/tasks/bulk",
    # Packet 154: the RAG change. Viewers get 403 or 404 (test_project_rag_api.py).
    "/api/v1/projects/{project_id}/rag",
    # Packet 155: the update writes. Viewers get 403 or 404 (test_progress_updates_api.py). The
    # publication shares its path with the update list above.
    "/api/v1/progress-updates/{update_id}/correct",
    "/api/v1/progress-updates/{update_id}/withdraw",
    "/api/v1/progress-updates/{update_id}/restore",
    # Packet 157: the task archive and restore. Viewers get 404 (test_task_archive_api.py).
    "/api/v1/tasks/{task_id}/archive",
    "/api/v1/tasks/{task_id}/restore",
    # Packet 159: the risk/issue writes. Viewers get 403 or 404 (test_risks_issues_api.py). The
    # create shares its path with the register, and the PATCH with the record read.
    "/api/v1/risks-issues/{risk_issue_id}/withdraw",
    "/api/v1/risks-issues/{risk_issue_id}/restore",
    # Packet 158: the grant removal and the visibility change. Viewers get 403 or 404
    # (test_project_grants_api.py). The grant add shares its path with the grant list above.
    "/api/v1/projects/{project_id}/grants/{grant_id}",
    "/api/v1/projects/{project_id}/visibility",
    # Packet 165: the owner transfer. Viewers get 403 or 404 (test_project_owner_api.py).
    "/api/v1/projects/{project_id}/owner",
    # Packet 166: the project archive and restore. Viewers get 403 or 404
    # (test_project_archive_api.py).
    "/api/v1/projects/{project_id}/archive",
    "/api/v1/projects/{project_id}/restore",
}
# The routes outside /api/v1. None of them reads a team table.
OTHER_ROUTES = {
    "/healthz",
    "/readyz",
    "/auth/login",
    "/auth/callback",
    "/auth/logout",
    "/auth/signed-out",
}
# Packet 027: the WebSocket routes. The live endpoint sends identifier frames only (DEC-29.1).
WEBSOCKET_ROUTES = {"/api/v1/live"}
# Keys that show members, memberships, grants or team detail. A viewer response holds none.
FORBIDDEN_KEYS = {
    "members",
    "memberships",
    "member_ids",
    "member_count",
    "team_ids",
    "grants",
    "grantee",
    "grantee_type",
    "revision",
    "boards",
    "board",
}


def _keys(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from _keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _keys(child)


# AC7: every route of the application is known here. No Docker.
async def test_route_inventory() -> None:
    app = create_app(RuntimeSettings(database_url=URL), identity_settings())
    try:
        paths = {
            context.path or context.original_route.path
            for context in iter_route_contexts(app.routes)
            if isinstance(context.original_route, APIRoute)
        }
        websockets = {
            context.path or context.original_route.path
            for context in iter_route_contexts(app.routes)
            if isinstance(context.original_route, APIWebSocketRoute)
        }
    finally:
        await app.state.engine.dispose()
    assert paths == set(API_GET_ROUTES) | API_WRITE_ROUTES | OTHER_ROUTES
    assert websockets == WEBSOCKET_ROUTES


# AC7: every API GET route, called by a viewer who is a member of Data and by a viewer with no
# membership, gives no member, membership, grant or board key and never names the retired team
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_viewer_route_walk(app: FastAPI, world: World, name: str) -> None:
    browser = await world.browser(app, name)
    for target in [path for paths in API_GET_ROUTES.values() for path in paths]:
        path, _, query = target.partition("?")
        result = await get(browser, path, query)
        assert result.status in {200, 403, 404}, path
        found = set(_keys(result.json())) & FORBIDDEN_KEYS
        assert not found, (path, found)
        # Legacy is retired. It holds a grant on Finance review, which the viewer can read.
        assert b"Legacy" not in result.body, path


# AC7 (AC-02, AC-18): there is no member or board route. A viewer who guesses one gets 404 or
# 405, never data. Packet 018 added `/memberships` for administrators. The route walk above covers
# it: a viewer gets 403 or 404 and no member key.
@pytest.mark.parametrize("suffix", ["members", "board", "grants", "report"])
async def test_viewer_guessed_team_routes(app: FastAPI, world: World, suffix: str) -> None:
    browser = await world.browser(app, "viewer")
    result = await get(browser, f"/api/v1/teams/{TEAMS[1].id}/{suffix}")
    assert result.status in {404, 405}
    assert b"Data" not in result.body
