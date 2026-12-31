"""The grant routes, the visibility change and the access reads -- packet 158 AC2 to AC6.

Spec 147 section d (I4-09b). C (AC-12, LIF-03): `project.manage_access` for the owner with the
Contributor role and administrators, in every project state. C (AC-01): a grant never confers a
role. C (DEC-32.1): no new grant to a retired team. C (AC-25 rule 20): each change bumps the
disclosure revision once and writes `access.changed`. C (OPS-03, DEC-28.5): one audit row.
DEC-62.12: one project history entry. AT-14 (grant management), AT-24 (grant change).

Fixture: the owner owns Intranet refresh (organisation), Research pipeline (restricted, a
Platform team grant) and Private budget (restricted, no grant). The contributor is a Platform
member. Old pilot is archived and owned by the contributor. Legacy is retired.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, make_user, run, value
from admin_support import DATA, LEGACY, PLATFORM, audit_rows, revision, send, state
from detail_support import (
    FINANCE,
    INTRANET,
    OLD_PILOT,
    PRIVATE,
    RESEARCH,
    new_task,
    patch_task,
    read_task,
)
from grant_support import (
    add_grant,
    candidates,
    grant_id,
    list_grants,
    project_entries,
    put_visibility,
    remove_grant,
    visibility_of,
)
from outbox_support import highest_pos, outbox_after
from pm.auth.models import Role
from pm.modules.projects.router import CANDIDATE_TEXT_MAX
from rag_support import read_history, read_project
from task_support import FORBIDDEN, INVALID_REFERENCE, NOT_FOUND, create_task, task_row
from test_task_team_access import REVISION_FOR_UPDATE, _record_statements

GRANT_EXISTS = {
    "type": "grant_exists",
    "title": "The project already has a grant to this user or team.",
    "status": 409,
}
TEAM_RETIRED = {"type": "team_retired", "title": "The team is retired.", "status": 409}


def _payloads(rows: list[dict[str, Any]], event_type: str) -> list[dict[str, Any]]:
    return [row["payload"] for row in rows if row["event_type"] == event_type]


# AT-14, AT-24 (AC-12, AC-25 rule 20, OPS-03, DEC-62.12): the owner grants a Contributor read
# access to a restricted project. One bump, one `access.changed` with the project and the user,
# one audit row, one history entry. The grantee reads the project, and the grant list holds it
async def test_at14_24_user_grant_added(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    stranger = await world.browser(app, "stranger")
    assert (await read_project(stranger, PRIVATE)).status == 404
    start, pos = await revision(world.engine), await highest_pos(world.engine)
    result = await add_grant(owner, PRIVATE, user=world.users["stranger"])
    assert result.status == 201, result.body
    body = result.json()
    user = world.users["stranger"]
    assert body["grantee"] == {"id": str(user), "name": "Stranger"}
    assert body["grantee_type"] == "user"
    assert await grant_id(world, PRIVATE, user=user) == uuid.UUID(body["id"])
    assert await revision(world.engine) == start + 1
    rows = await outbox_after(world.engine, pos)
    change = {"kind": "project.grant_added", "project_id": str(PRIVATE), "user_id": str(user)}
    assert _payloads(rows, "access.changed") == [change]
    assert [row["event_type"] for row in rows] == ["access.changed"]
    (audit,) = await audit_rows(world.engine)
    assert (audit["action"], audit["operator_account"], audit["target_user_id"]) == (
        "project.grant_added",
        f"api:{world.users['owner']}",
        str(user),
    )
    details = {"grant_id": body["id"], "grantee_type": "user", "grantee_id": str(user)}
    assert audit["details"] == {"project_id": str(PRIVATE), **details}
    (entry,) = await project_entries(world, PRIVATE)
    assert entry == {
        "action": "project.grant_added",
        "actor_id": str(world.users["owner"]),
        "audience": "project_owner_and_administrators",
        "details": details,
    }
    assert (await read_project(stranger, PRIVATE)).status == 200
    listed = await list_grants(owner, PRIVATE)
    assert listed.status == 200 and listed.json() == {"items": [body]}


# AT-14 (AC-03, DEC-32.1): an administrator grants a team. The payload names the team, the audit
# row has no target user, and a member of the team reads the project
async def test_at14_team_grant_added(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    pos = await highest_pos(world.engine)
    result = await add_grant(admin, PRIVATE, team=DATA)
    assert result.status == 201, result.body
    assert result.json()["grantee"] == {"id": str(DATA), "name": "Data"}
    change = {"kind": "project.grant_added", "project_id": str(PRIVATE), "team_id": str(DATA)}
    assert _payloads(await outbox_after(world.engine, pos), "access.changed") == [change]
    (audit,) = await audit_rows(world.engine)
    assert audit["target_user_id"] is None and audit["details"]["grantee_id"] == str(DATA)
    viewer = await world.browser(app, "viewer")  # a Data member
    assert (await read_project(viewer, PRIVATE)).status == 200


# AT-14 (C, AC-01): a grant to a Portfolio viewer gives read access and nothing more. The role
# stays. The viewer reads no task of the project, edits none and creates none. Each denial is
# the one answer of the policy: the missing-task answer for the task, 403 for the create
async def test_at14_viewer_grant_confers_no_role(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_task(owner, project=PRIVATE, title="Private work")
    assert (await add_grant(owner, PRIVATE, user=world.users["outsider"])).status == 201
    outsider = await world.browser(app, "outsider")
    read = await read_project(outsider, PRIVATE)
    assert read.status == 200 and "grants" not in read.json()
    role = await value(
        world.engine, 'SELECT role FROM "user" WHERE id = :u', u=world.users["outsider"]
    )
    assert role == Role.PORTFOLIO_VIEWER.value
    task_read = await read_task(outsider, created["id"])
    assert (task_read.status, task_read.json()) == (404, NOT_FOUND)
    edited = await patch_task(outsider, created["id"], {"title": "No"}, if_match=1)
    assert (edited.status, edited.json()) == (404, NOT_FOUND)
    made = await create_task(outsider, PLATFORM, PRIVATE, "No")
    assert (made.status, made.json()) == (403, FORBIDDEN), made.body
    tasks = await value(world.engine, "SELECT count(*) FROM task WHERE project_id = :p", p=PRIVATE)
    assert tasks == 1
    assert (await task_row(world.engine, created["id"]))["title"] == "Private work"


async def _refused(app: FastAPI, world: World, result: Any, problem: Any, before: Any) -> None:
    assert (result.status, result.json()) == (problem["status"], problem), result.body
    assert await state(world.engine) == before
    assert await audit_rows(world.engine) == []


# Spec 147 test guidance (I4-09b) and adversarial: a suspended user, a missing user and a missing
# team get 422, a retired team 409, a duplicate 409. Nothing changes: no grant, no bump, no audit
@pytest.mark.parametrize(
    ("grantee", "problem"),
    [
        ({"user": "suspended"}, INVALID_REFERENCE),
        ({"user": None}, INVALID_REFERENCE),
        ({"team": None}, INVALID_REFERENCE),
        ({"team": LEGACY}, TEAM_RETIRED),
        ({"team": PLATFORM}, GRANT_EXISTS),
    ],
    ids=["suspended-user", "missing-user", "missing-team", "retired-team", "duplicate"],
)
async def test_add_refusals(
    app: FastAPI, world: World, grantee: dict[str, Any], problem: dict[str, Any]
) -> None:
    admin = await world.browser(app, "admin")
    kind, named = next(iter(grantee.items()))
    if kind == "user":
        target = world.users[named] if named is not None else uuid.uuid7()
    else:
        target = named if named is not None else uuid.uuid7()
    grants = "SELECT count(*) FROM project_access_grant"
    count = await value(world.engine, grants)
    before = await state(world.engine)
    result = await add_grant(admin, RESEARCH, **{kind: target})
    await _refused(app, world, result, problem, before)
    assert await value(world.engine, grants) == count


# Adversarial: a body with no grantee, with both grantees or with an extra key gets 422
@pytest.mark.parametrize(
    "body",
    [{}, {"user_id": "x"}, {"team_id": None}, {"user_id": None, "team_id": None}],
    ids=["empty", "bad-id", "null-team", "both-null"],
)
async def test_add_body_refused(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    admin = await world.browser(app, "admin")
    before = await state(world.engine)
    result = await send(admin, "POST", f"/api/v1/projects/{RESEARCH}/grants", body)
    assert result.status == 422, result.body
    assert await state(world.engine) == before


# AC-01 adversarial: a valid grantee with an unknown key, for example a role, gets 422. A grant
# never confers a role, so the body takes no role. No grant row is added, and the role stays
async def test_add_unknown_key_refused(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    user = world.users["stranger"]
    before = await state(world.engine)
    body = {"user_id": str(user), "role": "service_administrator"}
    result = await send(admin, "POST", f"/api/v1/projects/{PRIVATE}/grants", body)
    assert result.status == 422, result.body
    assert await state(world.engine) == before
    assert await grant_id(world, PRIVATE, user=user) is None
    role = await value(world.engine, 'SELECT role FROM "user" WHERE id = :u', u=user)
    assert role == Role.CONTRIBUTOR.value


async def test_add_both_grantees_refused(app: FastAPI, world: World) -> None:
    """Adversarial: a body that names a user and a team gets 422, and nothing changes."""
    admin = await world.browser(app, "admin")
    before = await state(world.engine)
    result = await add_grant(admin, PRIVATE, user=world.users["stranger"], team=DATA)
    assert result.status == 422, result.body
    assert await state(world.engine) == before


def _requests(world: World, project: uuid.UUID) -> list[tuple[str, Any]]:
    """One call of each access route on `project`, with a valid body."""
    stranger = world.users["stranger"]
    return [
        ("add", lambda b: add_grant(b, project, user=stranger)),
        ("remove", lambda b: remove_grant(b, project, uuid.uuid7())),
        ("visibility", lambda b: put_visibility(b, project, "restricted")),
        ("list", lambda b: list_grants(b, project)),
        ("candidates", lambda b: candidates(b, project, "kind=user")),
    ]


# AC-12, AT-14 negative access: a reader who does not manage the project gets 403 on every route.
# A Contributor reader, a non-owner on a granted project and a Portfolio viewer
@pytest.mark.parametrize(
    ("name", "project"),
    [("contributor", RESEARCH), ("contributor", INTRANET), ("viewer", INTRANET)],
    ids=["grantee", "org-contributor", "viewer"],
)
async def test_non_manager_forbidden(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    browser = await world.browser(app, name)
    before = await state(world.engine)
    for label, call in _requests(world, project):
        result = await call(browser)
        assert (result.status, result.json()) == (403, FORBIDDEN), label
    assert await state(world.engine) == before


# AC-12 adversarial: a non-manager reader sends a grantee that the manager path refuses with 422
# or 409. The authority check comes first, so each answer is 403, and nothing changes
@pytest.mark.parametrize(
    ("name", "project"),
    [("contributor", RESEARCH), ("viewer", INTRANET)],
    ids=["grantee-contributor", "viewer"],
)
@pytest.mark.parametrize("grantee", ["missing-user", "suspended-user", "retired-team"])
async def test_non_manager_forbidden_before_grantee_checks(
    app: FastAPI, world: World, name: str, project: uuid.UUID, grantee: str
) -> None:
    targets = {
        "missing-user": {"user": uuid.uuid7()},
        "suspended-user": {"user": world.users["suspended"]},
        "retired-team": {"team": LEGACY},
    }
    browser = await world.browser(app, name)
    before = await state(world.engine)
    result = await add_grant(browser, project, **targets[grantee])
    assert (result.status, result.json()) == (403, FORBIDDEN), result.body
    assert await state(world.engine) == before
    assert await audit_rows(world.engine) == []


# AC-03, AC-12: a user who cannot read the project gets 404 on every route, the same answer as
# for a missing project. A suspended owner of a former project is covered by the session rules
@pytest.mark.parametrize("project", [PRIVATE, uuid.UUID(int=7)], ids=["unreadable", "missing"])
async def test_unreadable_not_found(app: FastAPI, world: World, project: uuid.UUID) -> None:
    browser = await world.browser(app, "contributor")
    before = await state(world.engine)
    for label, call in _requests(world, project):
        result = await call(browser)
        assert (result.status, result.json()) == (404, NOT_FOUND), label
    assert await state(world.engine) == before


# LIF-03, AC-12: access management works on an archived project. The contributor owns Old pilot
async def test_archived_project_accepts_access_changes(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "contributor")
    added = await add_grant(owner, OLD_PILOT, user=world.users["stranger"])
    assert added.status == 201, added.body
    changed = await put_visibility(owner, OLD_PILOT, "restricted")
    assert changed.status == 200, changed.body
    assert changed.json()["visibility"] == "restricted"
    assert (await remove_grant(owner, OLD_PILOT, added.json()["id"])).status == 204


# AT-24 (AC-12, AC-25 rule 20): the removal deletes the row, bumps once and writes the payload,
# the audit row and the history entry. The grantee loses the project
async def test_at24_grant_removed(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    grant = await grant_id(world, RESEARCH, team=PLATFORM)
    start, pos = await revision(world.engine), await highest_pos(world.engine)
    assert (await remove_grant(owner, RESEARCH, grant)).status == 204
    assert await grant_id(world, RESEARCH, team=PLATFORM) is None
    assert await revision(world.engine) == start + 1
    change = {
        "kind": "project.grant_removed",
        "project_id": str(RESEARCH),
        "team_id": str(PLATFORM),
    }
    assert _payloads(await outbox_after(world.engine, pos), "access.changed") == [change]
    (audit,) = await audit_rows(world.engine)
    assert audit["action"] == "project.grant_removed" and audit["target_user_id"] is None
    details = {"grant_id": str(grant), "grantee_type": "team", "grantee_id": str(PLATFORM)}
    assert audit["details"] == {"project_id": str(RESEARCH), **details}
    assert [entry["details"] for entry in await project_entries(world, RESEARCH)] == [details]
    contributor = await world.browser(app, "contributor")
    assert (await read_project(contributor, RESEARCH)).status == 404


# Adversarial: an unknown grant ID and the grant of another project get 404, and nothing changes
async def test_remove_other_grant_not_found(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    other = await grant_id(world, FINANCE, user=world.users["viewer"])
    before = await state(world.engine)
    for grant in (other, uuid.uuid7()):
        result = await remove_grant(admin, RESEARCH, grant)
        assert (result.status, result.json()) == (404, NOT_FOUND)
    assert await state(world.engine) == before
    assert await grant_id(world, FINANCE, user=world.users["viewer"]) == other


# AC-03, AC-25 rule 20 (DEC-62.4): the visibility change. One bump, the payload with the project
# only, `project.changed {detail}` with the visibility key, the history entry and the audit row.
# The revision rises, and the organisation readers without a route lose the project
async def test_visibility_changed(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    start, pos = await revision(world.engine), await highest_pos(world.engine)
    result = await put_visibility(owner, INTRANET, "restricted")
    assert result.status == 200, result.body
    assert (result.json()["visibility"], result.json()["revision"]) == ("restricted", 2)
    assert dict(result.headers)["etag"] == '"2"'
    assert await revision(world.engine) == start + 1
    rows = await outbox_after(world.engine, pos)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        (
            "access.changed",
            {"kind": "project.visibility_changed", "project_id": str(INTRANET)},
        ),
        (
            "project.changed",
            {"project_id": str(INTRANET), "change": "detail", "changed_keys": ["visibility"]},
        ),
    ]
    details = {"from_visibility": "organisation", "to_visibility": "restricted"}
    assert [entry["details"] for entry in await project_entries(world, INTRANET)] == [details]
    (audit,) = await audit_rows(world.engine)
    assert audit["details"] == {"project_id": str(INTRANET), **details}
    for name in ("contributor", "viewer", "stranger"):
        assert (await read_project(await world.browser(app, name), INTRANET)).status == 404, name
    back = await put_visibility(owner, INTRANET, "organisation", if_match=2)
    assert back.status == 200, back.body
    assert (await read_project(await world.browser(app, "viewer"), INTRANET)).status == 200


# CON-01: no If-Match gets 428, a stale one 409 with the current project. The current visibility
# changes nothing: no revision, no bump, no entry and no event
async def test_visibility_revision_rules(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    before = await state(world.engine)
    pos = await highest_pos(world.engine)
    assert (await put_visibility(owner, INTRANET, "restricted", if_match=None)).status == 428
    stale = await put_visibility(owner, INTRANET, "restricted", if_match=5)
    assert stale.status == 409 and stale.json()["current"]["revision"] == 1
    same = await put_visibility(owner, INTRANET, "organisation")
    assert same.status == 200 and same.json()["revision"] == 1
    assert await state(world.engine) == before
    assert await outbox_after(world.engine, pos) == []
    assert await visibility_of(world, INTRANET) == ("organisation", 1)
    assert await project_entries(world, INTRANET) == []


# Adversarial: a visibility outside the two values gets 422
async def test_visibility_value_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await put_visibility(owner, INTRANET, "public")).status == 422
    assert await visibility_of(world, INTRANET) == ("organisation", 1)


# AC-28 rules 1 to 5, DEC-29.4, DEC-62.15: each access write sets the timeouts, then takes the
# `disclosure_revision` row FOR UPDATE as its first lock, and never FOR SHARE
@pytest.mark.parametrize("route", ["add", "remove", "visibility"])
async def test_access_change_mode(app: FastAPI, world: World, route: str) -> None:
    owner = await world.browser(app, "owner")
    grant = await grant_id(world, RESEARCH, team=PLATFORM)
    statements = _record_statements(app)
    if route == "add":
        result = await add_grant(owner, PRIVATE, user=world.users["stranger"])
    elif route == "remove":
        result = await remove_grant(owner, RESEARCH, grant)
    else:
        result = await put_visibility(owner, INTRANET, "restricted")
    assert result.status == {"add": 201, "remove": 204, "visibility": 200}[route], result.body
    first = statements.index(REVISION_FOR_UPDATE)
    assert statements[first - 2 : first] == [
        "SET LOCAL lock_timeout = '2s'",
        "SET LOCAL statement_timeout = '10s'",
    ]
    assert not any(s.endswith("FOR SHARE") and "disclosure_revision" in s for s in statements)
    locks = [s for s in statements[first:] if " FOR " in s]
    assert locks[0] == REVISION_FOR_UPDATE
    project_mode = (
        "FOR NO KEY UPDATE OF project" if route == "visibility" else "FOR SHARE OF project"
    )
    assert locks[1].endswith(project_mode)


# DEC-62.12, AC-10 note 6: the history route shows the grant and visibility entries to managers,
# with the current grantee name, and stays 403 for other readers
async def test_history_entries(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    added = await add_grant(owner, INTRANET, team=DATA)
    assert added.status == 201
    assert (await put_visibility(owner, INTRANET, "restricted")).status == 200
    assert (await remove_grant(owner, INTRANET, added.json()["id"])).status == 204
    page = await read_history(owner, INTRANET)
    assert page.status == 200, page.body
    items = page.json()["items"]
    assert [item["action"] for item in items] == [
        "project.grant_removed",
        "project.visibility_changed",
        "project.grant_added",
    ]
    assert items[0]["grantee"] == {"id": str(DATA), "name": "Data"}
    assert items[0]["grantee_type"] == "team"
    assert (items[1]["from_visibility"], items[1]["to_visibility"]) == (
        "organisation",
        "restricted",
    )
    assert (await read_history(await world.browser(app, "contributor"), RESEARCH)).status == 403


# Spec 147 section d: candidates are enabled users or teams that are not retired, by name, with
# the ID and the name only. A name text filters. The suspended user and Legacy are left out
async def test_candidates(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    users = await candidates(owner, RESEARCH, "kind=user")
    assert users.status == 200, users.body
    body = users.json()
    names = [item["name"] for item in body["items"]]
    assert names == sorted(names) and "Suspended" not in names and "Stranger" in names
    assert all(set(item) == {"id", "name"} for item in body["items"])
    assert set(body) == {"kind", "items", "next_cursor"} and body["next_cursor"] is None
    teams = (await candidates(owner, RESEARCH, "kind=team")).json()
    assert [item["name"] for item in teams["items"]] == ["Data", "Platform"]
    found = (await candidates(owner, RESEARCH, "kind=user&q=STRAN")).json()["items"]
    assert [item["name"] for item in found] == ["Stranger"]
    escaped = (await candidates(owner, RESEARCH, "kind=user&q=%25")).json()["items"]
    assert escaped == []


# Spec 147 section j: 20 candidates for each page. The cursor of one kind is refused for the
# other kind and for another project (400)
async def test_candidate_pages(app: FastAPI, world: World) -> None:
    for number in range(25):
        await make_user(world.engine, f"pager{number:02d}", Role.CONTRIBUTOR)
    admin = await world.browser(app, "admin")
    first = (await candidates(admin, RESEARCH, "kind=user&q=pager")).json()
    assert len(first["items"]) == 20 and first["next_cursor"]
    cursor = first["next_cursor"]
    second = (await candidates(admin, RESEARCH, f"kind=user&q=pager&cursor={cursor}")).json()
    assert len(second["items"]) == 5 and second["next_cursor"] is None
    names = [item["name"] for item in first["items"] + second["items"]]
    assert names == sorted(names) and len(set(names)) == 25
    for query in (f"kind=team&cursor={cursor}",):
        assert (await candidates(admin, RESEARCH, query)).status == 400
    assert (await candidates(admin, INTRANET, f"kind=user&q=pager&cursor={cursor}")).status == 400
    assert (await candidates(admin, RESEARCH, "kind=project")).status == 422
    assert (await get(admin, f"/api/v1/projects/{RESEARCH}/grant-candidates")).status == 422


# AT-37.34 (DEC-62.11): no limit on the grants of a project. With 200 user grants, one more is
# added
async def test_at37_34_no_grant_limit(app: FastAPI, world: World) -> None:
    await run(
        world.engine,
        'WITH u AS (INSERT INTO "user" (id, okta_issuer, okta_subject, name, role)'
        " SELECT gen_random_uuid(), 'i', 'many-' || n, 'Many ' || n, 'contributor'"
        " FROM generate_series(1, 200) n RETURNING id)"
        " INSERT INTO project_access_grant (id, project_id, user_id, created_by)"
        " SELECT gen_random_uuid(), :p, u.id, :a FROM u",
        p=PRIVATE,
        a=world.users["admin"],
    )
    owner = await world.browser(app, "owner")
    added = await add_grant(owner, PRIVATE, user=world.users["stranger"])
    assert added.status == 201, added.body
    assert len((await list_grants(owner, PRIVATE)).json()["items"]) == 201


# AT-38.56, AT-38.57 (AC-02, AC-12): a Portfolio viewer who reads Finance review through its own
# user grant removes that grant directly. The request is denied, and the grant remains
async def test_at38_56_57_viewer_cannot_remove_own_grant(app: FastAPI, world: World) -> None:
    viewer = await world.browser(app, "viewer")
    grant = await grant_id(world, FINANCE, user=world.users["viewer"])
    assert (await read_project(viewer, FINANCE)).status == 200
    before = await state(world.engine)
    result = await remove_grant(viewer, FINANCE, grant)
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await state(world.engine) == before
    assert await grant_id(world, FINANCE, user=world.users["viewer"]) == grant


# Spec 147 section j, packet 158: the candidate name text has at most 200 characters. A text of
# 201 characters gets 422. A text of 200 characters is read, and matches no name here
async def test_candidate_text_limit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    longest = await candidates(owner, RESEARCH, "kind=user&q=" + "a" * CANDIDATE_TEXT_MAX)
    assert longest.status == 200, longest.body
    assert longest.json()["items"] == []
    too_long = await candidates(owner, RESEARCH, "kind=user&q=" + "a" * (CANDIDATE_TEXT_MAX + 1))
    assert too_long.status == 422, too_long.body
