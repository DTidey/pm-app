"""Field definitions on projects and risks/issues -- packet 163 AC1 to AC8.

Spec 147 section f (I4-15a), DEC-62.9, DEC-62.17. CF-01, CF-02, CF-04, CF-05, CF-06, CF-09, CF-11,
CF-12, CF-14 (C). AC-23 rules 1 to 9, AC-24 rules 1 to 6 and 10, AC-25 rules 2 to 7 and 20, AC-26
rule 8 (C). AT-54 (definitions), AT-56 (the flag), AT-57 (definitions), AT-58.21, AT-59, AT-60
(definition audit), AT-70, AT-71 (risks) and AT-77 (definitions). The child case IDs are those of
`docs/acceptance/increment-4-catalogue.md` with the owner I4-15a.
"""

from __future__ import annotations

import asyncio
import json
import re
import uuid
from typing import Any

import pytest
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

import pm.modules.fields.service as field_service
from access_support import World, run, value
from admin_support import revision
from asgi_client import Result
from detail_support import INTRANET, OLD_PILOT, RESEARCH
from field_support import (
    FIELD_LIMIT_REACHED,
    KEY_FORM,
    NOT_PROMOTABLE,
    SETTINGS_NOT_VALID,
    act,
    audit,
    card_fields,
    create_field,
    definitions,
    edit_field,
    insert_fields,
    key_not_available,
    list_fields,
    new_field,
    preview,
    promote,
    read_field,
)
from identity_support import Browser
from person_support import people
from pm.auth.models import Role
from pm.modules.fields.enums import RecordType, Tier
from pm.modules.fields.service import set_lock_key
from risk_support import created as new_risk
from risk_support import withdraw
from task_support import FORBIDDEN, NOT_FOUND, write_headers

TYPE_CHANGE_NOT_ALLOWED = {
    "type": "field_type_change_not_allowed",
    "title": "This type change is not allowed. Create a new field for the new type.",
    "status": 422,
}
RECORDS = ["project", "risk_issue"]
HOLD_SECONDS = 10  # the upper bound of each controlled wait
PERSON = {"cardinality": "single"}


def _labels(body: dict[str, Any]) -> list[str]:
    return [item["label"] for item in body["items"]]


async def _org(browser: Browser, record_type: str, label: str = "Org", **extra: Any) -> Any:
    return await new_field(browser, label, record_type=record_type, **extra)


async def _risk_field(browser: Browser, label: str = "Risk own", **extra: Any) -> Any:
    """A project custom field of Intranet refresh on risks/issues."""
    return await new_field(browser, label, project=INTRANET, record_type="risk_issue", **extra)


async def _convert(browser: Browser, field_id: str, new_type: str = "long_text") -> Result:
    path = f"/api/v1/fields/{field_id}/convert"
    body = json.dumps({"type": new_type}).encode()
    return await browser.send("POST", path, headers=write_headers(browser), body=body)


async def _retired(browser: Browser, made: Any) -> Any:
    result = await act(browser, made["id"], "retire")
    assert result.status == 200, result.body
    return result.json()


# ---- AC1: the record types open (AT-54, AT-57, CF-01, CF-02, CF-04, CF-09) ----


# AC1 (AT-54.12, AT-54.13, AT-54.21, AT-54.28, CF-01, CF-02, CF-04): organisation fields on
# projects and on risks/issues, and a project custom field on risks/issues, each with a generated
# key. Each list holds the fields of its own record type only. No list of these record types has
# card field keys (CF-06)
async def test_at54_definitions_of_each_record_type(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    on_project = await _org(admin, "project", "Budget code")
    on_risk = await _org(admin, "risk_issue", "Impact")
    own = await _risk_field(owner)
    task_field = await new_field(admin, "Task only")
    assert (on_project["record_type"], on_project["tier"]) == ("project", "organisation")
    assert (on_risk["record_type"], on_risk["tier"], on_risk["state"]) == (
        "risk_issue",
        "organisation",
        "active",
    )
    assert (own["tier"], own["record_type"], own["project_id"]) == (
        "project",
        "risk_issue",
        str(INTRANET),
    )
    assert all(re.fullmatch(KEY_FORM, item["key"]) for item in (on_project, on_risk, own))
    projects = (await list_fields(owner, "record_type=project")).json()
    risks = (await list_fields(owner, f"record_type=risk_issue&project_id={INTRANET}")).json()
    tasks = (await list_fields(owner, f"record_type=task&project_id={INTRANET}")).json()
    assert projects == {"items": [on_project], "card_field_keys": None}
    assert (_labels(risks), risks["card_field_keys"]) == (["Impact", "Risk own"], None)
    assert (_labels(tasks), tasks["card_field_keys"]) == (["Task only"], [])
    for item in (on_project, on_risk, own, task_field):
        assert (await read_field(owner, item["id"])).json() == item


# AC1 (AT-54.29, AT-54.30, CF-04): a label, help text and display order change keeps the key of an
# organisation project field. An edit that names the key of a project custom field on risks/issues
# is refused, and nothing changes
async def test_at54_key_never_changes(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, "project")
    body = {"label": "Renamed", "help_text": "Help", "display_order": 7}
    edited = await edit_field(admin, made["id"], body)
    assert (edited.status, edited.json()["key"], edited.json()["label"]) == (
        200,
        made["key"],
        "Renamed",
    )
    own = await _risk_field(admin)
    refused = await edit_field(admin, own["id"], {"key": "f_zzzzzz"})
    assert refused.status == 422
    assert (await read_field(admin, own["id"])).json() == own


# AC1 adversarial (AT-54.26, AT-54.27, CF-02, AC-24 rule 8): a project custom field that targets
# the project record is refused and not created. A project custom field on risks/issues of one
# project is not in the list of another project
async def test_at54_cf02_project_field_rules(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    refused = await create_field(owner, "On project", project=INTRANET, record_type="project")
    assert refused.status == 422
    assert await definitions(world.engine) == []
    await _risk_field(owner)
    other = await list_fields(owner, f"record_type=risk_issue&project_id={RESEARCH}")
    assert other.json() == {"items": [], "card_field_keys": None}


# AC1 (AT-57.14, AT-57.21, AT-57.23, CF-09): a retired organisation project field leaves the active
# list. A delete request for a definition of each new record type changes nothing
async def test_at57_retire_and_no_delete(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    on_project = await _org(admin, "project")
    on_risk = await _org(admin, "risk_issue")
    await _retired(admin, on_project)
    assert (await list_fields(admin, "record_type=project")).json()["items"] == []
    retired = (await list_fields(admin, "record_type=project&state=retired")).json()
    assert _labels(retired) == ["Org"]
    for made in (on_project, on_risk):
        path = f"/api/v1/fields/{made['id']}"
        deleted = await admin.send("DELETE", path, headers=write_headers(admin), body=b"")
        assert deleted.status == 405
    assert len(await definitions(world.engine)) == 2


# ---- AC2: flags (CF-05, CF-06, AC-25 rule 20) ----


# AC2 (AT-56.14, AT-56.15, CF-05, spec 147 section f): "required when created" is accepted on an
# organisation field of a project or a risk/issue, at create and in an edit
@pytest.mark.parametrize("record_type", RECORDS)
async def test_at56_required_on_organisation_records(
    app: FastAPI, world: World, record_type: str
) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, record_type, required_on_create=True)
    assert made["required_on_create"] is True
    other = await _org(admin, record_type, "Later")
    edited = await edit_field(admin, other["id"], {"required_on_create": True})
    assert (edited.status, edited.json()["required_on_create"]) == (200, True)


# AC2 (AT-56.16, CF-05, DEC-52.11): "required when created" stays refused on tasks and on project
# custom fields, at create and in an edit
async def test_at56_required_refused_on_tasks_and_project_fields(
    app: FastAPI, world: World
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    results = [
        await create_field(admin, "Task", required_on_create=True),
        await create_field(
            owner, "Own", project=INTRANET, record_type="risk_issue", required_on_create=True
        ),
    ]
    assert [(r.status, r.json()) for r in results] == [(422, SETTINGS_NOT_VALID)] * 2
    assert await definitions(world.engine) == []
    own = await _risk_field(owner)
    edited = await edit_field(owner, own["id"], {"required_on_create": True})
    assert (edited.status, edited.json()) == (422, SETTINGS_NOT_VALID)


# AC2 (AT-70.22, AT-70.23, CF-06): "show on cards" is refused on an organisation field of a
# project and of a risk/issue, and on a project custom field on risks/issues, at create and in an
# edit
@pytest.mark.parametrize("record_type", RECORDS)
async def test_at70_show_on_cards_refused(app: FastAPI, world: World, record_type: str) -> None:
    admin = await world.browser(app, "admin")
    refused = await create_field(admin, "Cards", record_type=record_type, show_on_cards=True)
    assert (refused.status, refused.json()) == (422, SETTINGS_NOT_VALID)
    made = await _org(admin, record_type)
    edited = await edit_field(admin, made["id"], {"show_on_cards": True})
    assert (edited.status, edited.json()) == (422, SETTINGS_NOT_VALID)
    own = await create_field(
        admin, "Own", project=INTRANET, record_type="risk_issue", show_on_cards=True
    )
    assert (own.status, own.json()) == (422, SETTINGS_NOT_VALID)
    assert [d["show_on_cards"] for d in await definitions(world.engine)] == [False]


# AC2 (AT-70.24, CF-06): a risk/issue key in the card fields of the project board is refused like
# an unknown key. The card fields stay unchanged
async def test_at70_card_fields_refuse_risk_key(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    own = await _risk_field(owner)
    result = await card_fields(owner, INTRANET, [own["key"]])
    assert (result.status, result.json()) == (422, key_not_available(own["key"]))
    stored = "SELECT card_field_keys FROM project WHERE id = :id"
    assert await value(world.engine, stored, id=INTRANET) == []


# AC2 (AC-25 rules 5 and 20): "Contributors only" is accepted on the fields of the new record
# types. A change of the mark bumps the disclosure revision
@pytest.mark.parametrize("record_type", RECORDS)
async def test_contributors_only_mark(app: FastAPI, world: World, record_type: str) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, record_type, contributors_only=True)
    before = await revision(world.engine)
    edited = await edit_field(admin, made["id"], {"contributors_only": False})
    assert (edited.status, edited.json()["contributors_only"]) == (200, False)
    assert await revision(world.engine) == before + 1


# ---- AC3: authority, audit and hidden projects (AT-60, AT-70, AT-71, AT-72) ----


# The exact denials of AT-70.11 to AT-70.15, in the order of the requests: create, relabel, mark
# "Contributors only", retire, restore the retired field, promote the project custom field.
# - 403: the actor reads the definition, or no definition is involved, and lacks the authority.
# - 404: the actor does not read the definition. A retired one is for its defining authority only
#   (01 section 6.2, P). A viewer reads no project custom field definition (DEC-62.17).
CONTRIBUTOR_DENIALS = [403, 403, 403, 403, 404, 403]
VIEWER_DENIALS = [403, 403, 403, 403, 404, 404]


# AC3 (AT-70.11 to AT-70.15, AC-23 rules 1 to 4 and 8): a Contributor, a project owner and a
# Portfolio viewer try every change of an active and a retired organisation field on projects and
# risks/issues, by direct API requests. Each request gets its exact denial, and nothing changes
@pytest.mark.parametrize("record_type", RECORDS)
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("contributor", CONTRIBUTOR_DENIALS),
        ("owner", CONTRIBUTOR_DENIALS),  # owns Intranet refresh, but the fields are not its own
        ("viewer", VIEWER_DENIALS),
    ],
)
async def test_at70_records_organisation_field_denied(
    app: FastAPI, world: World, name: str, expected: list[int], record_type: str
) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, record_type)
    retired = await _retired(admin, await _org(admin, record_type, "Old"))
    own = await _risk_field(admin)
    before = await definitions(world.engine)
    browser = await world.browser(app, name)
    results = [
        await create_field(browser, "Mine", record_type=record_type),
        await edit_field(browser, made["id"], {"label": "X"}),
        await edit_field(browser, made["id"], {"contributors_only": True}),
        await act(browser, made["id"], "retire"),
        await act(browser, retired["id"], "restore"),
        await promote(browser, own["id"]),
    ]
    assert [r.status for r in results] == expected, [r.body for r in results]
    answers = {403: FORBIDDEN, 404: NOT_FOUND}
    assert [r.json() for r in results] == [answers[status] for status in expected]
    assert await definitions(world.engine) == before


# AC3 (AT-70.16 to AT-70.19, AT-60.25, AT-60.26, AT-60.30, AT-60.31, AC-23 rule 7, CF-12): the
# administrator creates an organisation field of each new record type, changes its label and its
# "Contributors only" mark, retires it and restores it. The audit holds one entry for each change,
# with the record type
@pytest.mark.parametrize("record_type", RECORDS)
async def test_at70_at60_records_audited(app: FastAPI, world: World, record_type: str) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, record_type)
    field_id = made["id"]
    assert (await edit_field(admin, field_id, {"label": "Renamed"})).status == 200
    edited = await edit_field(admin, field_id, {"contributors_only": True}, if_match=2)
    assert edited.status == 200
    assert (await act(admin, field_id, "retire")).status == 200
    assert (await act(admin, field_id, "restore")).status == 200
    page = (await audit(admin, f"field_id={field_id}")).json()
    actions = [item["action"] for item in page["items"]]
    assert actions == [
        "field.restored",
        "field.retired",
        "field.changed",
        "field.changed",
        "field.created",
    ]
    assert {item["details"]["record_type"] for item in page["items"]} == {record_type}
    assert page["items"][3]["details"]["changes"] == {
        "label": {"before": "Org", "after": "Renamed"}
    }


# AC3 (AT-71.11 to AT-71.16, AT-60.27, AT-60.28, AC-24 rules 1 and 4): the owner and an
# administrator create, change, retire and restore a project custom field on risks/issues. Each
# change has an audit entry. A non-owner Contributor with project access reads the fields and
# cannot create, change, retire or restore one
async def test_at71_risk_project_field_authority(app: FastAPI, world: World) -> None:
    for name in ("owner", "admin"):
        browser = await world.browser(app, name)
        made = await _risk_field(browser, f"By {name}")
        assert (await edit_field(browser, made["id"], {"label": f"{name} 2"})).status == 200
        assert (await act(browser, made["id"], "retire")).json()["state"] == "retired"
        assert (await act(browser, made["id"], "restore")).json()["state"] == "active"
    admin = await world.browser(app, "admin")
    for made in await definitions(world.engine):
        page = (await audit(admin, f"field_id={made['id']}")).json()
        assert len(page["items"]) == 4
        assert {i["details"]["record_type"] for i in page["items"]} == {"risk_issue"}
    retired = await _retired(admin, await _risk_field(admin, "Old"))
    before = await definitions(world.engine)
    contributor = await world.browser(app, "contributor")
    listed = await list_fields(contributor, f"record_type=risk_issue&project_id={INTRANET}")
    assert _labels(listed.json()) == ["owner 2", "admin 2"]
    owner_field = listed.json()["items"][0]
    results = [
        await create_field(contributor, "Denied", project=INTRANET, record_type="risk_issue"),
        await edit_field(contributor, owner_field["id"], {"label": "X"}, if_match=4),
        await act(contributor, owner_field["id"], "retire"),
        await act(contributor, retired["id"], "restore"),
    ]
    # 01 section 6.2 (P): a retired definition reads as missing for a non-authority
    assert [(r.status, r.json()) for r in results] == [(403, FORBIDDEN)] * 3 + [(404, NOT_FOUND)]
    assert await definitions(world.engine) == before


# AC3 (AT-71.17 to AT-71.20, AC-04, AC-24 rule 3): a former owner who is now a Portfolio viewer or
# suspended is denied every change of an active and a retired project custom field on risks/issues.
# The requests: create, relabel, retire, restore the retired field. Each request uses its own
# session, made before the change, so each one is the old session (AT-71.19). A 401 clears the
# cookie of its browser, so one browser cannot send the old session twice.
# - viewer: the create reads Intranet refresh but lacks the authority (403). A viewer reads no
#   project custom field definition, so each field request gets 404 (DEC-62.17).
# - suspended: the old session is no longer valid, so each request gets 401 (AC-04, OPS-02).
@pytest.mark.parametrize(
    ("change", "expected"),
    [("viewer", [403, 404, 404, 404]), ("suspended", [401, 401, 401, 401])],
)
async def test_at71_former_owner_denied_on_risk_field(
    app: FastAPI, world: World, change: str, expected: list[int]
) -> None:
    owner = await world.browser(app, "owner")
    made = await _risk_field(owner)
    retired = await _retired(owner, await _risk_field(owner, "Old"))
    before = await definitions(world.engine)
    sessions = [await world.browser(app, "owner") for _ in range(4)]
    if change == "viewer":
        await run(world.engine, 'UPDATE "user" SET role = :r WHERE id = :id',
                  r=Role.PORTFOLIO_VIEWER.value, id=world.users["owner"])  # fmt: skip
    else:
        await run(world.engine, 'UPDATE "user" SET suspended = true WHERE id = :id',
                  id=world.users["owner"])  # fmt: skip
    results = [
        await create_field(sessions[0], "Again", project=INTRANET, record_type="risk_issue"),
        await edit_field(sessions[1], made["id"], {"label": "X"}),
        await act(sessions[2], made["id"], "retire"),
        await act(sessions[3], retired["id"], "restore"),
    ]
    assert [r.status for r in results] == expected, [r.body for r in results]
    assert await definitions(world.engine) == before


# AC3 (AT-72, AC-24 rule 6, spec 147 section f): an ungranted Contributor gets the answer of a
# missing record for the risk/issue definitions of a restricted project and for its field. A known
# and an unknown ID get the same answer, and no label appears
async def test_hidden_project_risk_definitions(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    secret = await new_field(owner, "Secret label", project=RESEARCH, record_type="risk_issue")
    stranger = await world.browser(app, "stranger")
    for project, field_id in ((RESEARCH, secret["id"]), (uuid.uuid7(), uuid.uuid7())):
        results = [
            await list_fields(stranger, f"record_type=risk_issue&project_id={project}"),
            await read_field(stranger, field_id),
            await edit_field(stranger, field_id, {"label": "X"}),
            await act(stranger, field_id, "retire"),
            await preview(stranger, field_id),
            await create_field(stranger, "Mine", project=project, record_type="risk_issue"),
        ]
        assert [(r.status, r.json()) for r in results] == [(404, NOT_FOUND)] * 6
        assert all(b"Secret" not in r.body for r in results)


# AC3 adversarial (AC-24 rule 9, LIF-02): on an archived project, nobody creates a project custom
# field on risks/issues. The administrator reads the archived project, so the answer is 403
async def test_archived_project_blocks_risk_field(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    result = await create_field(admin, "Late", project=OLD_PILOT, record_type="risk_issue")
    assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await definitions(world.engine) == []


# ---- AC4: viewer definition reads (AC-23 rule 9, DEC-62.17, AT-77) ----


# AC4 (AT-77.3, AT-77.4, AC-23 rule 9, AC-25 rules 2, 3 and 10, DEC-62.17): a Portfolio viewer
# lists the organisation fields of a readable project and of its risks/issues. No "Contributors
# only" field, no project custom field and no task field. No card field keys
async def test_at77_viewer_reads_organisation_definitions(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    shown_project = await _org(admin, "project", "Budget code")
    await _org(admin, "project", "Hidden mark", contributors_only=True)
    shown_risk = await _org(admin, "risk_issue", "Impact")
    await _org(admin, "risk_issue", "Hidden risk mark", contributors_only=True)
    await _risk_field(admin)
    await new_field(admin, "Task only")
    viewer = await world.browser(app, "viewer")
    projects = await list_fields(viewer, f"record_type=project&project_id={INTRANET}")
    risks = await list_fields(viewer, f"record_type=risk_issue&project_id={INTRANET}")
    tasks = await list_fields(viewer, f"record_type=task&project_id={INTRANET}")
    assert projects.json() == {"items": [shown_project], "card_field_keys": None}
    assert risks.json() == {"items": [shown_risk], "card_field_keys": None}
    assert tasks.json() == {"items": [], "card_field_keys": None}
    for body in (projects.body, risks.body, tasks.body):
        assert b"Hidden" not in body and b"Risk own" not in body


# AC4 (AT-77.1, AT-77.2, AC-25 rule 7, DEC-62.17): a viewer read of a "Contributors only" project
# and risk/issue field, of a project custom field on risks/issues and of a retired field gets the
# answer of an unknown field. A Contributor reads the first three
async def test_at77_viewer_hidden_definition_reads_as_unknown(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    marked = [
        await _org(admin, record_type, "Hidden mark", contributors_only=True)
        for record_type in RECORDS
    ]
    own = await _risk_field(admin)
    retired = await _retired(admin, await _org(admin, "project", "Old"))
    viewer = await world.browser(app, "viewer")
    hidden = [await read_field(viewer, item["id"]) for item in (*marked, own, retired)]
    unknown = await read_field(viewer, uuid.uuid7())
    assert unknown.status == 404
    assert [(r.status, r.body) for r in hidden] == [(unknown.status, unknown.body)] * 4
    listed = await list_fields(viewer, "record_type=project&state=retired")
    assert listed.json() == {"items": [], "card_field_keys": None}
    contributor = await world.browser(app, "contributor")
    reads = [(await read_field(contributor, i["id"])).status for i in (*marked, own)]
    assert reads == [200] * 3


# AC4 adversarial (AC-24 rule 6): a viewer who cannot read the project gets the answer of a missing
# record for its definitions of each record type, not an empty list
@pytest.mark.parametrize("record_type", ["task", *RECORDS])
async def test_viewer_hidden_project_is_missing(
    app: FastAPI, world: World, record_type: str
) -> None:
    viewer = await world.browser(app, "viewer")
    result = await list_fields(viewer, f"record_type={record_type}&project_id={RESEARCH}")
    assert (result.status, result.json()) == (404, NOT_FOUND)


# AC4 (AT-77.3, AC-23 rule 9, spec edge case 1): a viewer reads each visible organisation project
# and risk/issue field by its ID, with the body that an administrator reads. A list without a
# project holds the active visible organisation fields of the record type. Task lists and retired
# lists are empty for the viewer
async def test_at77_viewer_single_reads_and_lists_without_project(
    app: FastAPI, world: World
) -> None:
    admin = await world.browser(app, "admin")
    visible = {record_type: await _org(admin, record_type, "Shown") for record_type in RECORDS}
    for record_type in RECORDS:
        await _org(admin, record_type, "Hidden mark", contributors_only=True)
        await _retired(admin, await _org(admin, record_type, "Old"))
    await new_field(admin, "Task only")
    viewer = await world.browser(app, "viewer")
    for record_type, made in visible.items():
        read = await read_field(viewer, made["id"])
        assert (read.status, read.json()) == (200, made)
        listed = await list_fields(viewer, f"record_type={record_type}")
        assert listed.json() == {"items": [made], "card_field_keys": None}
        retired = await list_fields(viewer, f"record_type={record_type}&state=retired")
        assert retired.json() == {"items": [], "card_field_keys": None}
        with_project = f"record_type={record_type}&project_id={INTRANET}&state=retired"
        assert (await list_fields(viewer, with_project)).json()["items"] == []
    for query in ("record_type=task", "record_type=task&state=retired"):
        assert (await list_fields(viewer, query)).json() == {"items": [], "card_field_keys": None}


# ---- AC5: the limit sets (AT-59, CF-11, DEC-62.9) ----


# AC5 (AT-59.11, AT-59.12, AT-59.13, DEC-62.9): 30 active project custom fields for each project,
# tasks and risks/issues together. Retired fields do not count. Another project has its own limit
@pytest.mark.parametrize("record_type", ["task", "risk_issue"])
async def test_at59_project_set_spans_record_types(
    app: FastAPI, world: World, record_type: str
) -> None:
    owner = await world.browser(app, "owner")
    creator = world.users["owner"]
    await insert_fields(world.engine, creator, 20, project=INTRANET)
    await insert_fields(world.engine, creator, 9, project=INTRANET, start=100,
                        record_type="risk_issue")  # fmt: skip
    await insert_fields(world.engine, creator, 1, project=INTRANET, start=200,
                        record_type="risk_issue", state="retired")  # fmt: skip
    last = await create_field(owner, "Thirtieth", project=INTRANET, record_type=record_type)
    assert last.status == 201, last.body
    for kind in ("task", "risk_issue"):
        over = await create_field(owner, "Over", project=INTRANET, record_type=kind)
        assert (over.status, over.json()) == (409, FIELD_LIMIT_REACHED)
    other = await create_field(owner, "Other", project=RESEARCH, record_type=record_type)
    assert other.status == 201


# AC5 (AT-59, DEC-62.9): a restore of a project custom field on risks/issues is refused when the
# task fields of the project fill the limit
async def test_at59_restore_counts_both_record_types(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    own = await _retired(owner, await _risk_field(owner))
    await insert_fields(world.engine, world.users["owner"], 30, project=INTRANET)
    result = await act(owner, own["id"], "restore")
    assert (result.status, result.json()) == (409, FIELD_LIMIT_REACHED)
    assert (await read_field(owner, own["id"])).json()["state"] == "retired"


# AC5 (AT-59.8, AT-59.9, AT-59.10, AT-59.14, CF-11, DEC-62.9): 50 active organisation fields for
# each record type. A full task set does not block a project field. With 49 active and one retired
# risk/issue field, the 50th is created and the 51st refused. The 51st project field is refused
async def test_at59_organisation_set_per_record_type(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    creator = world.users["admin"]
    await insert_fields(world.engine, creator, 50)
    assert (await create_field(admin, "Project", record_type="project")).status == 201
    await insert_fields(world.engine, creator, 49, start=100, record_type="risk_issue")
    await insert_fields(world.engine, creator, 1, start=200, record_type="risk_issue",
                        state="retired")  # fmt: skip
    assert (await create_field(admin, "Fiftieth", record_type="risk_issue")).status == 201
    over = await create_field(admin, "Fifty-first", record_type="risk_issue")
    assert (over.status, over.json()) == (409, FIELD_LIMIT_REACHED)
    await insert_fields(world.engine, creator, 49, start=300, record_type="project")
    over = await create_field(admin, "Fifty-first", record_type="project")
    assert (over.status, over.json()) == (409, FIELD_LIMIT_REACHED)


# AC5 (AT-59.15, CF-11): with 50 active organisation project fields, a restore of a retired one is
# refused, and the field stays retired
async def test_at59_restore_at_project_organisation_limit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    made = await _retired(admin, await _org(admin, "project"))
    await insert_fields(world.engine, world.users["admin"], 50, record_type="project")
    result = await act(admin, made["id"], "restore")
    assert (result.status, result.json()) == (409, FIELD_LIMIT_REACHED)
    assert (await read_field(admin, made["id"])).json()["state"] == "retired"


# AC5 (AT-59.16, CF-11): the 101st option of a risk/issue single-select field is refused
async def test_at59_risk_option_limit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    options = [{"label": f"O{n}", "colour": "grey"} for n in range(101)]
    made = await _org(
        admin, "risk_issue", "Many", type="single_select", settings={"options": options[:100]}
    )
    kept = made["settings"]["options"]
    edited = await edit_field(admin, made["id"], {"settings": {"options": [*kept, options[100]]}})
    assert (edited.status, edited.json()) == (422, SETTINGS_NOT_VALID)


# AC5 (DEC-62.9, spec 065 section f): the advisory lock key of the project set is one key for tasks
# and risks/issues of one project, and another project has another key
def test_at59_project_set_lock_key() -> None:
    task_key = set_lock_key((Tier.PROJECT, RecordType.TASK, INTRANET))
    risk_key = set_lock_key((Tier.PROJECT, RecordType.RISK_ISSUE, INTRANET))
    assert task_key == risk_key
    assert set_lock_key((Tier.PROJECT, RecordType.RISK_ISSUE, RESEARCH)) != task_key
    organisation = {set_lock_key((Tier.ORGANISATION, kind, None)) for kind in RecordType}
    assert len(organisation) == 3 and task_key not in organisation


class _LimitHold:
    """Holds the first `_check_limit()` call inside the transaction, after its writer has the
    advisory lock of the set. Later calls run at once."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.pid: int | None = None
        self.arrived, self.release = asyncio.Event(), asyncio.Event()
        original = field_service._check_limit

        async def held(connection: AsyncConnection, limit_set: Any) -> None:
            if self.pid is None:
                self.pid = await connection.scalar(text("SELECT pg_backend_pid()"))
                self.arrived.set()
                async with asyncio.timeout(HOLD_SECONDS):
                    await self.release.wait()
            await original(connection, limit_set)

        monkeypatch.setattr(field_service, "_check_limit", held)


async def _set_waiter(world: World, key: int) -> tuple[int, list[int]]:
    """The backend that waits for the advisory lock `key`, and the PIDs that block it. The loop
    waits for this condition, at most `HOLD_SECONDS`."""
    unsigned = key & 0xFFFFFFFFFFFFFFFF
    query = text(
        "SELECT pid, pg_blocking_pids(pid) FROM pg_locks"
        " WHERE locktype = 'advisory' AND NOT granted AND objsubid = 1"
        " AND classid::bigint = :high AND objid::bigint = :low"
        " AND database = (SELECT oid FROM pg_database WHERE datname = current_database())"
    )
    params = {"high": unsigned >> 32, "low": unsigned & 0xFFFFFFFF}
    async with asyncio.timeout(HOLD_SECONDS):
        while True:
            async with world.engine.connect() as connection:
                rows = (await connection.execute(query, params)).all()
            if rows:
                ((pid, blockers),) = rows
                return pid, list(blockers)
            await asyncio.sleep(0.05)


# AC5 adversarial (CF-11, DEC-62.9): at 29 project custom fields, the task field create holds
# inside the advisory lock of the project set. The risk/issue field create of the same project
# waits for that lock, blocked by exactly the first writer. After the release, the first create
# commits the 30th field, and the second one counts it and gets 409
async def test_at59_concurrent_creates_across_record_types(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    await insert_fields(world.engine, world.users["owner"], 29, project=INTRANET)
    first, second = await world.browser(app, "owner"), await world.browser(app, "owner")
    hold = _LimitHold(monkeypatch)
    task_create = asyncio.create_task(create_field(first, "Task", project=INTRANET))
    async with asyncio.timeout(HOLD_SECONDS):
        await hold.arrived.wait()
    risk_create = asyncio.create_task(
        create_field(second, "Risk", project=INTRANET, record_type="risk_issue")
    )
    key = set_lock_key((Tier.PROJECT, RecordType.RISK_ISSUE, INTRANET))
    _waiter, blockers = await _set_waiter(world, key)
    assert blockers == [hold.pid]
    assert not risk_create.done()
    hold.release.set()
    task_result, risk_result = await task_create, await risk_create
    assert task_result.status == 201, task_result.body
    assert (risk_result.status, risk_result.json()) == (409, FIELD_LIMIT_REACHED)
    count = "SELECT count(*) FROM field_definition WHERE project_id = :p AND state = 'active'"
    assert await value(world.engine, count, p=INTRANET) == 30


# ---- AC6: promotion and CF-10 (CF-14, CF-11, CF-10) ----


# AC6 (AT-70.20, AT-70.21, AT-60.29, CF-14, CF-11): a project custom field on risks/issues becomes
# an organisation field on risks/issues, with a promotion audit entry. The preview counts the
# organisation set of risks/issues only
async def test_at70_promotion_of_risk_field(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    own = await _risk_field(admin)
    await insert_fields(world.engine, world.users["admin"], 50)  # a full task set
    shown = (await preview(admin, own["id"])).json()
    assert (shown["active_organisation_fields"], shown["limit_reached"]) == (0, False)
    promoted = await promote(admin, own["id"])
    assert promoted.status == 200, promoted.body
    body = promoted.json()
    assert (body["tier"], body["record_type"], body["project_id"], body["key"]) == (
        "organisation",
        "risk_issue",
        None,
        own["key"],
    )
    page = (await audit(admin, f"field_id={own['id']}")).json()
    assert page["items"][0]["action"] == "field.promoted"
    assert page["items"][0]["details"]["record_type"] == "risk_issue"
    again = await promote(admin, own["id"], if_match=2)
    assert (again.status, again.json()) == (409, NOT_PROMOTABLE)


# AC6 (CF-11, CF-14): a promotion is refused when the organisation set of risks/issues is full
async def test_cf14_promotion_at_risk_limit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    own = await _risk_field(admin)
    await insert_fields(world.engine, world.users["admin"], 50, record_type="risk_issue")
    shown = (await preview(admin, own["id"])).json()
    assert (shown["active_organisation_fields"], shown["limit_reached"]) == (50, True)
    result = await promote(admin, own["id"])
    assert (result.status, result.json()) == (409, FIELD_LIMIT_REACHED)


# AC6 (AT-58.21, CF-10): a date to number change of an organisation project field is refused with
# the answer that a new field is necessary
async def test_at58_project_date_to_number_refused(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, "project", "Due", type="date")
    result = await _convert(admin, made["id"], "number")
    assert (result.status, result.json()) == (422, TYPE_CHANGE_NOT_ALLOWED)


# AC6 adversarial (spec 147 section f). Packet 168 (I4-15b): an allowed CF-10 change of a field on
# projects or risks/issues is accepted now that the values exist. A Contributor still gets the
# authority answer first, with no change row
async def test_cf10_refused_for_new_record_types(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    made = await _org(admin, "project")
    contributor = await world.browser(app, "contributor")
    assert (await _convert(contributor, made["id"])).status == 403
    assert await value(world.engine, "SELECT count(*) FROM field_change") == 0
    for field in (made, await _risk_field(admin)):
        result = await _convert(admin, field["id"])
        assert result.status == 202, result.body
    assert await value(world.engine, "SELECT count(*) FROM field_change") == 2


# ---- AC7: the person picker (AC-26 rule 8) ----


async def _person_fields(admin: Browser) -> dict[str, Any]:
    return {
        "project": await _org(admin, "project", "Sponsor", type="person", settings=PERSON),
        "risk": await _org(admin, "risk_issue", "Reviewer", type="person", settings=PERSON),
        "own": await _risk_field(admin, "Own reviewer", type="person", settings=PERSON),
        "task": await new_field(admin, "Task person", "person", settings=PERSON),
    }


# AC7 (AC-26 rule 8, AC-25 rules 12 and 13): the project owner and an administrator search people
# for the person fields of the project, of a risk/issue and of a new risk/issue. A new project
# needs the create authority only. A non-owner Contributor and a viewer get 404
async def test_picker_for_project_and_risk_records(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    fields = await _person_fields(admin)
    owner = await world.browser(app, "owner")
    risk = await new_risk(owner, INTRANET)
    queries = [
        f"field_id={fields['project']['id']}&project_id={INTRANET}",
        f"field_id={fields['project']['id']}&record_type=project",
        f"field_id={fields['risk']['id']}&risk_issue_id={risk['id']}",
        f"field_id={fields['own']['id']}&risk_issue_id={risk['id']}",
        f"field_id={fields['own']['id']}&record_type=risk_issue&project_id={INTRANET}",
    ]
    for browser in (owner, admin):
        for query in queries:
            assert (await people(browser, query)).status == 200, query
    contributor = await world.browser(app, "contributor")
    assert (await people(contributor, queries[1])).status == 200  # can create a project
    for query in queries[:1] + queries[2:]:
        result = await people(contributor, query)
        assert (result.status, result.json()) == (404, NOT_FOUND), query
    viewer = await world.browser(app, "viewer")
    for query in queries:
        assert (await people(viewer, query)).status == 404, query


# AC7 adversarial (AC-26 rule 8, AC-24 rule 8): a field of another record type, a project custom
# field of another project, a withdrawn risk/issue and a hidden project each get 404
async def test_picker_refusals(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    fields = await _person_fields(admin)
    owner = await world.browser(app, "owner")
    risk = await new_risk(owner, INTRANET)
    withdrawn = await new_risk(owner, INTRANET, title="Gone")
    assert (await withdraw(owner, withdrawn["id"])).status == 204
    hidden = await new_risk(owner, RESEARCH)
    other = await new_field(admin, "Elsewhere", "person", project=RESEARCH,
                            record_type="risk_issue", settings=PERSON)  # fmt: skip
    queries = [
        f"field_id={fields['task']['id']}&project_id={INTRANET}",
        f"field_id={fields['risk']['id']}&project_id={INTRANET}",
        f"field_id={fields['project']['id']}&risk_issue_id={risk['id']}",
        f"field_id={other['id']}&risk_issue_id={risk['id']}",
        f"field_id={fields['risk']['id']}&risk_issue_id={withdrawn['id']}",
    ]
    for query in queries:
        result = await people(admin, query)
        assert (result.status, result.json()) == (404, NOT_FOUND), query
    stranger = await world.browser(app, "stranger")
    field_query = f"field_id={fields['risk']['id']}&risk_issue_id="
    known = await people(stranger, f"{field_query}{hidden['id']}")
    unknown = await people(stranger, f"{field_query}{uuid.uuid7()}")
    assert (known.status, known.json()) == (unknown.status, unknown.json()) == (404, NOT_FOUND)


# AC7 adversarial (AC-26 rule 8, AC-25 rules 12 to 14, LIF-02): the owner and an administrator
# search people for the project, a risk/issue and a new risk/issue. After the project is archived,
# the same queries get 404. `visible_projects()` keeps archived projects, so the archive check of
# the picker rule decides
async def test_picker_refused_on_archived_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    fields = await _person_fields(admin)
    owner = await world.browser(app, "owner")
    risk = await new_risk(owner, INTRANET)
    queries = [
        f"field_id={fields['project']['id']}&project_id={INTRANET}",
        f"field_id={fields['risk']['id']}&risk_issue_id={risk['id']}",
        f"field_id={fields['own']['id']}&record_type=risk_issue&project_id={INTRANET}",
    ]
    for browser in (owner, admin):
        assert [(await people(browser, query)).status for query in queries] == [200] * 3
    await run(world.engine, "UPDATE project SET archived = true WHERE id = :id", id=INTRANET)
    for browser in (owner, admin):
        for query in queries:
            result = await people(browser, query)
            assert (result.status, result.json()) == (404, NOT_FOUND), query
