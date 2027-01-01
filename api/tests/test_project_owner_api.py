"""The owner transfer route and its candidates -- packet 165 AC1 to AC5.

Spec 147 section d (I4-10). C (AC-12, LIF-03): `project.manage_access` for the owner with the
Contributor role and administrators, in every project state. C (D-02, AT-19, DEC-62.3): the new
owner is an enabled Contributor or administrator, and the former owner gets no grant. C (AC-25
rule 20): one bump and one `access.changed`. C (OPS-03, DEC-28.5): one audit row. DEC-62.12: one
project history entry. C (AC-10 note 6, AT-103): the RAG history follows the current owner.

Fixture: the owner owns Intranet refresh (organisation), Research pipeline (restricted, a
Platform team grant) and Private budget (restricted, no grant). The contributor is a Platform
member and owns Old pilot (archived). The viewer is a Portfolio viewer, the outsider a Portfolio
viewer with no relation, the stranger a Contributor with no relation.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text

from access_support import World, make_user, run
from admin_support import audit_rows, revision, state
from detail_support import INTRANET, OLD_PILOT, PRIVATE, RESEARCH
from grant_support import candidates
from outbox_support import highest_pos, outbox_after
from owner_support import (
    OWNER_UNCHANGED,
    owner_candidates,
    owner_entries,
    project_state,
    put_owner,
    put_owner_body,
)
from pm.auth.models import Role
from rag_support import put_rag, rate, read_history, read_project
from task_support import FORBIDDEN, INVALID_REFERENCE, NOT_FOUND
from test_task_team_access import REVISION_FOR_UPDATE, _record_statements

DOWNGRADE = "UPDATE \"user\" SET role = 'portfolio_viewer' WHERE id = :u"


# AT-19, AT-143 (owner transfer part), AC-25 rule 20, OPS-03, DEC-62.12: the owner transfers an
# organisation project to a Contributor. 204 with the new revision. One bump, the payload with
# both owners, `project.changed {detail}` with the owner key, one audit row, one history entry.
# The new owner reads the manager view. The former owner reads the project without the grants,
# and has no grant (DEC-62.3, Decision 3 A)
async def test_at19_1_8_18_19_owner_transfer(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    new_owner = world.users["contributor"]
    start, pos = await revision(world.engine), await highest_pos(world.engine)
    result = await put_owner(owner, INTRANET, new_owner)
    assert result.status == 204, result.body
    assert dict(result.headers)["etag"] == '"2"'
    stored = await project_state(world, INTRANET)
    assert (stored["owner_id"], stored["revision"], stored["grants"]) == (str(new_owner), 2, [])
    assert await revision(world.engine) == start + 1
    old = str(world.users["owner"])
    rows = await outbox_after(world.engine, pos)
    assert [(row["event_type"], row["payload"]) for row in rows] == [
        (
            "access.changed",
            {
                "kind": "project.owner_changed",
                "project_id": str(INTRANET),
                "from_user_id": old,
                "to_user_id": str(new_owner),
            },
        ),
        (
            "project.changed",
            {"project_id": str(INTRANET), "change": "detail", "changed_keys": ["owner"]},
        ),
    ]
    details = {"from_user_id": old, "to_user_id": str(new_owner)}
    (audit,) = await audit_rows(world.engine)
    assert (audit["action"], audit["operator_account"], audit["target_user_id"]) == (
        "project.owner_changed",
        f"api:{old}",
        str(new_owner),
    )
    assert audit["details"] == {"project_id": str(INTRANET), **details}
    assert await owner_entries(world, INTRANET) == [
        {"actor_id": old, "audience": "project_owner_and_administrators", "details": details}
    ]
    managed = (await read_project(await world.browser(app, "contributor"), INTRANET)).json()
    assert managed["owner"]["id"] == str(new_owner) and "grants" in managed
    former = await read_project(owner, INTRANET)
    assert former.status == 200 and "grants" not in former.json()


# AT-19, ON-02 (DEC-52.9): an administrator transfers a project whose owner is role-ineligible.
# The role-ineligible owner keeps no owner power and cannot transfer (AC-04)
async def test_at19_9_admin_transfers_inactive_owner(app: FastAPI, world: World) -> None:
    await run(world.engine, DOWNGRADE, u=world.users["owner"])
    owner = await world.browser(app, "owner")
    denied = await put_owner(owner, INTRANET, world.users["stranger"])
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    admin = await world.browser(app, "admin")
    result = await put_owner(admin, INTRANET, world.users["stranger"])
    assert result.status == 204, result.body
    assert (await project_state(world, INTRANET))["owner_id"] == str(world.users["stranger"])
    (audit,) = await audit_rows(world.engine)
    assert audit["operator_account"] == f"api:{world.users['admin']}"


# AT-19 (DEC-62.3, Decision 3 A), spec 147 edge case: the owner transfers a restricted project
# with no other route of its own. No grant is added, so the next read of the former owner is 404
async def test_at19_6_restricted_former_owner_loses_access(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    assert (await read_project(owner, PRIVATE)).status == 200
    result = await put_owner(owner, PRIVATE, world.users["contributor"])
    assert result.status == 204, result.body
    assert (await project_state(world, PRIVATE))["grants"] == []
    former = await read_project(owner, PRIVATE)
    assert (former.status, former.json()) == (404, NOT_FOUND)
    assert (await read_project(await world.browser(app, "contributor"), PRIVATE)).status == 200


async def _refused(world: World, result: Any, problem: Any, before: Any, stored: Any) -> None:
    assert (result.status, result.json()) == (problem["status"], problem), result.body
    assert await state(world.engine) == before
    assert await project_state(world, INTRANET) == stored
    assert await audit_rows(world.engine) == []


# D-02, AT-19, spec 147 section d and adversarial: a suspended Contributor, a missing ID, a
# Portfolio viewer with a project relation and one without get 422 invalid_reference. Nothing
# changes: no owner, no revision, no bump, no audit, no entry
@pytest.mark.parametrize("target", ["suspended", "missing", "viewer", "outsider"])
async def test_at19_10_13_target_refusals(app: FastAPI, world: World, target: str) -> None:
    admin = await world.browser(app, "admin")
    user = world.users[target] if target != "missing" else uuid.uuid7()
    before, stored = await state(world.engine), await project_state(world, INTRANET)
    pos = await highest_pos(world.engine)
    result = await put_owner(admin, INTRANET, user)
    await _refused(world, result, INVALID_REFERENCE, before, stored)
    assert await outbox_after(world.engine, pos) == []


# Spec 147 section d (new): a transfer to the current owner gets 422 owner_unchanged. Nothing
# changes, and the revision is not bumped
async def test_at19_16_17_owner_unchanged(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    before, stored = await state(world.engine), await project_state(world, INTRANET)
    pos = await highest_pos(world.engine)
    result = await put_owner(admin, INTRANET, world.users["owner"])
    await _refused(world, result, OWNER_UNCHANGED, before, stored)
    assert await outbox_after(world.engine, pos) == []


# Adversarial: an owner who became role-ineligible is still the stored owner. A transfer to that
# owner is owner_unchanged, not invalid_reference, so the answer names the real cause
async def test_owner_unchanged_for_ineligible_owner(app: FastAPI, world: World) -> None:
    await run(world.engine, DOWNGRADE, u=world.users["owner"])
    admin = await world.browser(app, "admin")
    result = await put_owner(admin, INTRANET, world.users["owner"])
    assert (result.status, result.json()) == (422, OWNER_UNCHANGED)


# CON-01: no If-Match gets 428, a stale one 409 with the current project. The revision check
# comes before the target checks, so a stale request with a bad target is 409
async def test_owner_revision_rules(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    stored = await project_state(world, INTRANET)
    target = world.users["contributor"]
    assert (await put_owner(owner, INTRANET, target, if_match=None)).status == 428
    stale = await put_owner(owner, INTRANET, target, if_match=5)
    assert stale.status == 409 and stale.json()["current"]["revision"] == 1
    bad = await put_owner(owner, INTRANET, uuid.uuid7(), if_match=5)
    assert bad.status == 409
    assert await project_state(world, INTRANET) == stored


# Adversarial: a body with no user, a bad ID or an extra key gets 422, and nothing changes. The
# body takes no grant for the former owner (DEC-62.3)
@pytest.mark.parametrize(
    "body",
    [{}, {"user_id": "x"}, {"user_id": None}, {"user_id": "{u}", "keep_grant": True}],
    ids=["empty", "bad-id", "null", "extra-key"],
)
async def test_owner_body_refused(app: FastAPI, world: World, body: dict[str, Any]) -> None:
    owner = await world.browser(app, "owner")
    stored = await project_state(world, INTRANET)
    if body.get("user_id") == "{u}":
        body = {**body, "user_id": str(world.users["contributor"])}
    result = await put_owner_body(owner, INTRANET, body)
    assert result.status == 422, result.body
    assert await project_state(world, INTRANET) == stored


# AC-12, AT-19 negative access: a reader who does not manage the project gets 403 on the transfer
# and on the candidates, before any target check. A Contributor reader of an organisation
# project, a grantee of a restricted project and a Portfolio viewer
@pytest.mark.parametrize(
    ("name", "project"),
    [("contributor", INTRANET), ("contributor", RESEARCH), ("viewer", INTRANET)],
    ids=["org-contributor", "grantee", "viewer"],
)
async def test_at19_14_15_38_44_45_owner_non_manager_forbidden(
    app: FastAPI, world: World, name: str, project: uuid.UUID
) -> None:
    browser = await world.browser(app, name)
    stored = await project_state(world, project)
    for target in (world.users[name], world.users["suspended"], uuid.uuid7()):
        result = await put_owner(browser, project, target)
        assert (result.status, result.json()) == (403, FORBIDDEN)
    listed = await owner_candidates(browser, project)
    assert (listed.status, listed.json()) == (403, FORBIDDEN)
    assert await project_state(world, project) == stored
    assert await audit_rows(world.engine) == []


# AC-03, AC-12: a user who cannot read the project gets 404, the same answer as for a missing
# project. Nothing changes
@pytest.mark.parametrize("project", [PRIVATE, uuid.UUID(int=7)], ids=["unreadable", "missing"])
async def test_owner_unreadable_not_found(app: FastAPI, world: World, project: uuid.UUID) -> None:
    browser = await world.browser(app, "contributor")
    before = await state(world.engine)
    result = await put_owner(browser, project, world.users["contributor"])
    assert (result.status, result.json()) == (404, NOT_FOUND)
    listed = await owner_candidates(browser, project)
    assert (listed.status, listed.json()) == (404, NOT_FOUND)
    assert await state(world.engine) == before


# LIF-03, AC-12: an owner transfer works on an archived project. The contributor owns Old pilot
async def test_archived_project_accepts_transfer(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "contributor")
    result = await put_owner(owner, OLD_PILOT, world.users["stranger"])
    assert result.status == 204, result.body
    assert (await project_state(world, OLD_PILOT))["owner_id"] == str(world.users["stranger"])


# AC-28 rules 1 to 5, DEC-29.4, DEC-62.15: the transfer sets the timeouts, then takes the
# `disclosure_revision` row FOR UPDATE first, the project row FOR NO KEY UPDATE (step 2) and the
# target user row FOR SHARE (step 5)
async def test_owner_access_change_mode(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    statements = _record_statements(app)
    result = await put_owner(owner, INTRANET, world.users["contributor"])
    assert result.status == 204, result.body
    first = statements.index(REVISION_FOR_UPDATE)
    assert statements[first - 2 : first] == [
        "SET LOCAL lock_timeout = '2s'",
        "SET LOCAL statement_timeout = '10s'",
    ]
    assert not any(s.endswith("FOR SHARE") and "disclosure_revision" in s for s in statements)
    locks = [s for s in statements[first:] if " FOR " in s]
    assert locks[0] == REVISION_FOR_UPDATE
    assert locks[1].endswith("FOR NO KEY UPDATE OF project")
    assert 'FROM "user"' in locks[-1] and locks[-1].endswith("FOR SHARE")


# AT-103 (transfer), AT-39 (P part, historical references), AC-10 note 6: after a transfer the new
# owner reads the full RAG history, with the owner entry and both current names. The former owner
# gets 403 on the history and the RAG change, and still reads the current rating
async def test_at103_13_15_rag_history_follows_owner(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    current = await rate(owner, INTRANET, "green", "red")
    result = await put_owner(owner, INTRANET, world.users["contributor"], if_match=current)
    assert result.status == 204, result.body
    new_owner = await world.browser(app, "contributor")
    page = await read_history(new_owner, INTRANET)
    assert page.status == 200, page.body
    items = page.json()["items"]
    assert [item["action"] for item in items] == [
        "project.owner_changed",
        "project.rag_changed",
        "project.rag_changed",
    ]
    assert items[0]["from_owner"] == {"id": str(world.users["owner"]), "name": "Owner"}
    assert items[0]["to_owner"] == {"id": str(world.users["contributor"]), "name": "Contributor"}
    assert (await read_history(owner, INTRANET)).status == 403
    denied = await put_rag(owner, INTRANET, "amber", "No", if_match=current + 1)
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert (await read_project(owner, INTRANET)).json()["rag"]["rating"] == "red"


# D-02, spec 147 section d: the owner candidates are enabled Contributors and administrators by
# name, without the current owner. No Portfolio viewer and no suspended user. A text filters
async def test_owner_candidates(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    page = await owner_candidates(owner, INTRANET)
    assert page.status == 200, page.body
    body = page.json()
    assert set(body) == {"items", "next_cursor"} and body["next_cursor"] is None
    assert [item["name"] for item in body["items"]] == ["Admin", "Contributor", "Stranger"]
    assert all(set(item) == {"id", "name"} for item in body["items"])
    found = (await owner_candidates(owner, INTRANET, "q=STRAN")).json()["items"]
    assert [item["name"] for item in found] == ["Stranger"]
    assert (await owner_candidates(owner, INTRANET, "q=%25")).json()["items"] == []


# Spec 147 section j: 20 candidates for each page. A cursor of another project or of the grant
# candidates gets 400
async def test_owner_candidate_pages(app: FastAPI, world: World) -> None:
    for number in range(22):
        await make_user(world.engine, f"pager{number:02d}", Role.CONTRIBUTOR)
    await make_user(world.engine, "pagerviewer", Role.PORTFOLIO_VIEWER)
    admin = await world.browser(app, "admin")
    first = (await owner_candidates(admin, INTRANET, "q=pager")).json()
    assert len(first["items"]) == 20 and first["next_cursor"]
    cursor = first["next_cursor"]
    second = (await owner_candidates(admin, INTRANET, f"q=pager&cursor={cursor}")).json()
    assert len(second["items"]) == 2 and second["next_cursor"] is None
    names = [item["name"] for item in first["items"] + second["items"]]
    assert "Pagerviewer" not in names and len(set(names)) == 22
    assert (await owner_candidates(admin, RESEARCH, f"q=pager&cursor={cursor}")).status == 400
    grant_cursor = (await candidates(admin, INTRANET, "kind=user&q=pager")).json()["next_cursor"]
    assert (await owner_candidates(admin, INTRANET, f"cursor={grant_cursor}")).status == 400


# DEC-62.15 (spec 147 section j, "Failure modes"): a transfer behind a holder of the
# `disclosure_revision` row gets 4 lock timeouts of 2 seconds, then a retryable 503. It fails
# safe: no owner, revision, bump, audit row or history entry changes
async def test_blocked_transfer_gives_retryable_503(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    stored, start = await project_state(world, INTRANET), await revision(world.engine)
    statements = _record_statements(app)
    async with world.engine.begin() as holder:
        await holder.execute(text("SELECT value FROM disclosure_revision FOR UPDATE"))
        result = await put_owner(owner, INTRANET, world.users["contributor"])
    assert (result.status, result.json()["type"]) == (503, "write_conflict_retry")
    assert statements.count("SET LOCAL lock_timeout = '2s'") == 4  # 1 + MAX_RETRIES
    assert await project_state(world, INTRANET) == stored
    assert await revision(world.engine) == start
    assert await audit_rows(world.engine) == []
