"""Custom values on projects and risks/issues -- packet 168 AC2 to AC8.

Spec 147 section f (I4-15b), DEC-62.9, DEC-62.14, DEC-62.17. CF-02, CF-03, CF-05, CF-08, CF-09,
CF-11, CF-12 (C). AC-10, AC-11, AC-25 rules 5 to 7, 10 and 16 to 18 (C). AT-54 (values), AT-55,
AT-56 (required), AT-57 (values), AT-60 (values), AT-74, AT-76 (API part), AT-77 (values) and
AT-85 (the outbox keys of a value change).
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, get, value
from asgi_client import Result
from detail_support import INTRANET, RESEARCH
from field_support import act, edit_field, key_not_available, new_field
from grant_support import add_grant, put_visibility
from identity_support import Browser
from outbox_support import highest_pos, outbox_after
from project_archive_support import archive_project, restore_project
from rag_support import put_rag, read_history, read_project
from risk_support import create as create_risk
from risk_support import created as new_risk
from risk_support import history as risk_history
from risk_support import patch as patch_risk
from risk_support import read as read_risk
from risk_support import register, restore, withdraw
from task_support import FORBIDDEN, post
from test_project_edit_api import patch_project

OPTIONS = [{"label": "Low", "colour": "green"}, {"label": "High", "colour": "red"}]


def not_valid(field: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "field_value_not_valid",
        "title": "A field value is not valid.",
        "status": 422,
        "key": field["key"],
        "label": field["label"],
    }


async def _field(
    admin: Browser, record_type: str, label: str, type_: str = "text", **extra: Any
) -> Any:
    return await new_field(admin, label, type_, record_type=record_type, **extra)


async def _revision(browser: Browser, project: uuid.UUID) -> int:
    return int((await read_project(browser, project)).json()["revision"])


async def _edit(browser: Browser, project: uuid.UUID, body: dict[str, Any]) -> Result:
    """A PATCH with the current revision, read by the admin."""
    return await patch_project(browser, project, body, await _revision(browser, project))


def _values(body: dict[str, Any]) -> dict[str, Any]:
    return {item["key"]: item["value"] for item in body["custom_values"]}


async def _stored(world: World, table: str, record: Any) -> dict[str, Any]:
    found: dict[str, Any] = await value(
        world.engine, f"SELECT custom_values FROM {table} WHERE id = :id", id=record
    )
    return found


async def _create_project(browser: Browser, **body: Any) -> Result:
    return await post(browser, "/api/v1/projects", {"name": "Values project", **body})


# ---- AC2: values on projects and risks/issues (AT-54, AT-55, CF-02, AC-25 rules 16 to 18) ----


# AC2 (AT-54, CF-02): an organisation project field takes a value on the project PATCH. The value
# reads back on the project and in the list. A task field key and a risk/issue field key are
# refused with the unknown-key answer: no field of another record type on the project record
async def test_at54_project_value_round_trip(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    budget = await _field(admin, "project", "Budget code")
    task_field = await new_field(admin, "Task only")
    risk_field = await _field(admin, "risk_issue", "Impact")
    result = await _edit(owner, INTRANET, {"custom_values": {budget["key"]: "B-17"}})
    assert result.status == 200, result.body
    assert _values(result.json()) == {budget["key"]: "B-17"}
    assert _values((await read_project(owner, INTRANET)).json()) == {budget["key"]: "B-17"}
    listed = (await get(owner, "/api/v1/projects")).json()["items"]
    mine = next(item for item in listed if item["id"] == str(INTRANET))
    assert _values(mine) == {budget["key"]: "B-17"}
    for other in (task_field, risk_field):
        refused = await _edit(owner, INTRANET, {"custom_values": {other["key"]: "x"}})
        assert (refused.status, refused.json()) == (422, key_not_available(other["key"]))
    assert await _stored(world, "project", INTRANET) == {budget["key"]: "B-17"}


# AC2 (AT-54, AT-71, AC-25 rule 17): a risk/issue takes organisation risk/issue values and the
# values of its own project's custom fields on risks/issues. A field of another project is refused
async def test_at54_risk_values_org_and_own_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    impact = await _field(admin, "risk_issue", "Impact", "number")
    own = await new_field(owner, "Supplier", project=INTRANET, record_type="risk_issue")
    foreign = await new_field(owner, "Lab", project=RESEARCH, record_type="risk_issue")
    values = {impact["key"]: 3, own["key"]: "Acme"}
    risk = await new_risk(owner, INTRANET, custom_values=values)
    assert _values(risk) == values
    assert [item["tier"] for item in risk["custom_values"]] == ["organisation", "project"]
    assert _values((await read_risk(owner, risk["id"])).json()) == values
    refused = await create_risk(owner, INTRANET, custom_values={foreign["key"]: "x"})
    assert (refused.status, refused.json()) == (422, key_not_available(foreign["key"]))
    edited = await patch_risk(owner, risk["id"], {"custom_values": {own["key"]: None}})
    assert edited.status == 200, edited.body
    assert _values(edited.json()) == {impact["key"]: 3, own["key"]: None}
    assert await _stored(world, "risk_issue", risk["id"]) == {impact["key"]: 3}


# AC2 (AT-55, CF-11, AC-25 rule 18): the same limits as on tasks. One invalid value refuses the
# whole update: nothing is stored and the revision stays
async def test_at55_limits_and_atomic_update(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    text_field = await _field(admin, "project", "Code")
    link = await _field(admin, "project", "Link", "url")
    accepted = await _edit(owner, INTRANET, {"custom_values": {text_field["key"]: "x" * 500}})
    assert accepted.status == 200, accepted.body
    revision = await _revision(owner, INTRANET)
    body = {"custom_values": {text_field["key"]: "short", link["key"]: "ftp://example.test"}}
    refused = await _edit(owner, INTRANET, body)
    assert (refused.status, refused.json()) == (422, not_valid(link))
    too_long = await _edit(owner, INTRANET, {"custom_values": {text_field["key"]: "x" * 501}})
    assert (too_long.status, too_long.json()) == (422, not_valid(text_field))
    assert await _stored(world, "project", INTRANET) == {text_field["key"]: "x" * 500}
    assert await _revision(owner, INTRANET) == revision


# AC2 (AT-57, CF-09, AC-25 rule 16): a retired key is refused as an unknown key. The stored value
# stays and leaves the reads. A restore shows it again
async def test_at57_retired_key(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    code = await _field(admin, "project", "Code")
    assert (await _edit(owner, INTRANET, {"custom_values": {code["key"]: "A"}})).status == 200
    assert (await act(admin, code["id"], "retire")).status == 200
    refused = await _edit(owner, INTRANET, {"custom_values": {code["key"]: "B"}})
    assert (refused.status, refused.json()) == (422, key_not_available(code["key"]))
    assert _values((await read_project(owner, INTRANET)).json()) == {}
    assert await _stored(world, "project", INTRANET) == {code["key"]: "A"}
    assert (await act(admin, code["id"], "restore")).status == 200
    assert _values((await read_project(owner, INTRANET)).json()) == {code["key"]: "A"}


# ---- AC3: CF-05 "required when created" (AT-56, DEC-62.14) ----


# AC3 (AT-56, CF-05): a project create without a value of a required organisation project field
# is refused with the key. With the value it succeeds and writes one history entry
async def test_at56_required_at_project_create(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    code = await _field(admin, "project", "Cost centre", required_on_create=True)
    missing = await _create_project(owner)
    assert (missing.status, missing.json()) == (422, not_valid(code))
    made = await _create_project(owner, custom_values={code["key"]: "CC-1"})
    assert made.status == 201, made.body
    assert _values(made.json()) == {code["key"]: "CC-1"}
    entries = (await read_history(owner, made.json()["id"])).json()["items"]
    assert [entry["action"] for entry in entries] == ["project.custom_values_changed"]


# AC3 (AT-56, CF-05, Decision 14, spec 147 edge case): a required field added after the project
# exists. The project stays readable. The next PATCH without the value is refused, also one that
# names only the name. Archive, restore, RAG, visibility and a grant are not blocked
async def test_at56_required_after_projects_exist(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    code = await _field(admin, "project", "Cost centre")
    assert (await edit_field(admin, code["id"], {"required_on_create": True})).status == 200
    assert (await read_project(owner, INTRANET)).status == 200
    refused = await _edit(owner, INTRANET, {"name": "Renamed"})
    assert (refused.status, refused.json()) == (422, not_valid(code))
    rated = await put_rag(owner, INTRANET, "amber", if_match=await _revision(owner, INTRANET))
    assert rated.status == 200, rated.body
    shown = await put_visibility(owner, INTRANET, "restricted", await _revision(owner, INTRANET))
    assert shown.status == 200, shown.body
    granted = await add_grant(owner, INTRANET, user=world.users["viewer"])
    assert granted.status == 201, granted.body
    archived = await archive_project(owner, INTRANET, await _revision(owner, INTRANET))
    assert archived.status == 200, archived.body
    restored = await restore_project(owner, INTRANET, await _revision(owner, INTRANET))
    assert restored.status == 200, restored.body
    body = {"name": "Renamed", "custom_values": {code["key"]: "CC-2"}}
    assert (await _edit(owner, INTRANET, body)).status == 200


# AC3 (AT-56, CF-05): the same on risks/issues. A create without the value is refused. A managed
# edit of an existing risk/issue needs it. PUB-01 correction, withdrawal and restoration do not
async def test_at56_required_on_risks_issues(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    risk = await new_risk(owner, INTRANET)
    severity = await _field(admin, "risk_issue", "Severity", required_on_create=True)
    missing = await create_risk(owner, INTRANET)
    assert (missing.status, missing.json()) == (422, not_valid(severity))
    managed = await patch_risk(owner, risk["id"], {"status": "in_progress"})
    assert (managed.status, managed.json()) == (422, not_valid(severity))
    corrected = await patch_risk(owner, risk["id"], {"title": "Fixed", "reason": "Typo"})
    assert corrected.status == 200, corrected.body
    assert (await withdraw(owner, risk["id"], if_match=2)).status == 204
    assert (await restore(admin, risk["id"])).status in {200, 204}
    current = (await read_risk(owner, risk["id"])).json()["revision"]
    body = {"status": "in_progress", "custom_values": {severity["key"]: "High"}}
    assert (await patch_risk(owner, risk["id"], body, current)).status == 200


# ---- AC4: authority (AT-74, AC-10, AC-11) ----


# AC4 (AT-74): a non-owner Contributor and the responsible person are denied a value edit of the
# project and of the risk/issue. The owner and an administrator succeed
async def test_at74_value_edit_authority(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    code = await _field(admin, "project", "Code")
    impact = await _field(admin, "risk_issue", "Impact")
    person = str(world.users["contributor"])
    risk = await new_risk(owner, INTRANET, responsible_person_id=person)
    revision = await _revision(owner, INTRANET)
    body = {"custom_values": {code["key"]: "A"}}
    denied = await patch_project(contributor, INTRANET, body, revision)
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    denied = await patch_risk(contributor, risk["id"], {"custom_values": {impact["key"]: "A"}})
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    for number, browser in enumerate((owner, admin), start=1):
        edited = await _edit(browser, INTRANET, {"custom_values": {code["key"]: f"A{number}"}})
        assert edited.status == 200, edited.body
        body = {"custom_values": {impact["key"]: f"I{number}"}}
        edited = await patch_risk(browser, risk["id"], body, number)
        assert edited.status == 200, edited.body
    assert await _stored(world, "project", INTRANET) == {code["key"]: "A2"}
    assert await _stored(world, "risk_issue", risk["id"]) == {impact["key"]: "I2"}


# AC4 (LIF-03): a value edit on an archived project is refused, as every ordinary edit
async def test_lif03_archived_project_refuses_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    code = await _field(admin, "project", "Code")
    impact = await _field(admin, "risk_issue", "Impact")
    risk = await new_risk(owner, INTRANET)
    assert (await archive_project(owner, INTRANET, await _revision(owner, INTRANET))).status == 200
    denied = await _edit(owner, INTRANET, {"custom_values": {code["key"]: "A"}})
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    denied = await patch_risk(owner, risk["id"], {"custom_values": {impact["key"]: "A"}})
    assert (denied.status, denied.json()) == (403, FORBIDDEN)


# ---- AC5: reads of a Portfolio viewer (AT-76, AT-77, Decision 17 A) ----


async def _viewer_world(app: FastAPI, world: World) -> dict[str, Any]:
    """An open and a "Contributors only" field on projects and on risks/issues, a project custom
    select field on risks/issues, and one value of each on Intranet refresh and one risk/issue."""
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    made = {
        "open": await _field(admin, "project", "Sponsor", help_text="Who pays"),
        "hidden": await _field(admin, "project", "Margin", contributors_only=True),
        "risk_open": await _field(admin, "risk_issue", "Impact"),
        "risk_hidden": await _field(admin, "risk_issue", "Exposure", contributors_only=True),
        "own": await new_field(
            owner, "Area", "single_select", project=INTRANET, record_type="risk_issue",
            settings={"options": OPTIONS},
        ),
    }  # fmt: skip
    values = {made["open"]["key"]: "Finance", made["hidden"]["key"]: "SECRET-MARGIN"}
    assert (await _edit(owner, INTRANET, {"custom_values": values})).status == 200
    option = made["own"]["settings"]["options"][1]["id"]
    risk_values = {
        made["risk_open"]["key"]: "Medium",
        made["risk_hidden"]["key"]: "SECRET-EXPOSURE",
        made["own"]["key"]: option,
    }
    made["risk"] = await new_risk(owner, INTRANET, custom_values=risk_values)
    return made


# AC5 (AT-76, AC-25 rules 5 and 10): the viewer reads the project detail, the project list, the
# risk/issue detail and the register. Readable values appear. No "Contributors only" field and no
# value of one appears anywhere, not even as an empty entry. A Contributor reads every field
async def test_at76_viewer_reads_no_contributors_only_values(app: FastAPI, world: World) -> None:
    made = await _viewer_world(app, world)
    viewer = await world.browser(app, "viewer")
    contributor = await world.browser(app, "contributor")
    detail = await read_project(viewer, INTRANET)
    listed = await get(viewer, "/api/v1/projects")
    risk = await read_risk(viewer, made["risk"]["id"])
    risks = await register(viewer, INTRANET)
    for result in (detail, listed, risk, risks):
        assert result.status == 200
        text = result.body.decode()
        for name in ("hidden", "risk_hidden"):
            assert made[name]["key"] not in text and made[name]["label"] not in text
        assert "SECRET" not in text
    assert _values(detail.json()) == {made["open"]["key"]: "Finance"}
    assert set(_values(risk.json())) == {made["risk_open"]["key"], made["own"]["key"]}
    seen = _values((await read_project(contributor, INTRANET)).json())
    assert seen[made["hidden"]["key"]] == "SECRET-MARGIN"
    seen = _values((await read_risk(contributor, made["risk"]["id"])).json())
    assert seen[made["risk_hidden"]["key"]] == "SECRET-EXPOSURE"


# AC5 (Decision 17 A): the risk/issue value response embeds the label, the type and the option
# labels of a project custom field for the viewer, who reads no definition of it. No help text
async def test_decision17_viewer_gets_embedded_labels(app: FastAPI, world: World) -> None:
    made = await _viewer_world(app, world)
    viewer = await world.browser(app, "viewer")
    items = (await read_risk(viewer, made["risk"]["id"])).json()["custom_values"]
    own = next(item for item in items if item["key"] == made["own"]["key"])
    assert (own["label"], own["type"], own["tier"]) == ("Area", "single_select", "project")
    assert [option["label"] for option in own["settings"]["options"]] == ["Low", "High"]
    assert own["value"] == made["own"]["settings"]["options"][1]["id"]
    assert (await get(viewer, f"/api/v1/fields/{made['own']['id']}")).status == 404
    shown = (await read_project(viewer, INTRANET)).json()["custom_values"]
    assert [item["help_text"] for item in shown] == [None]


# AC5 (AT-77, AC-25 rule 7): a viewer request that names a "Contributors only" key gets the same
# answer as one that names an unknown key. This shows the authority-first order only: both writes
# answer 403 before any key check. No Increment 4 route lets a viewer name a key after authority,
# and no route filters or sorts by a custom field
async def test_at77_viewer_naming_hidden_key(app: FastAPI, world: World) -> None:
    made = await _viewer_world(app, world)
    viewer = await world.browser(app, "viewer")
    hidden = await patch_project(viewer, INTRANET, {"custom_values": {made["hidden"]["key"]: "x"}})
    unknown = await patch_project(viewer, INTRANET, {"custom_values": {"f_zzzzzz": "x"}})
    assert (hidden.status, hidden.json()) == (unknown.status, unknown.json())
    body = {"custom_values": {made["risk_hidden"]["key"]: "x"}}
    hidden = await patch_risk(viewer, made["risk"]["id"], body)
    unknown = await patch_risk(viewer, made["risk"]["id"], {"custom_values": {"f_zzzzzz": "x"}})
    assert (hidden.status, hidden.json()) == (unknown.status, unknown.json())
    field_hidden = await get(viewer, f"/api/v1/fields/{made['hidden']['id']}")
    field_unknown = await get(viewer, f"/api/v1/fields/{uuid.uuid7()}")
    assert (field_hidden.status, field_hidden.json()) == (
        field_unknown.status,
        field_unknown.json(),
    )


# ---- AC6: value history (AT-60, CF-12) ----


# AC6 (AT-60, CF-12): one project history entry for each changed field, with the key, the before
# and after values, the actor and the time. Long text has an edit event without the old text.
# Select values carry their current option labels
async def test_at60_project_value_history(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    notes = await _field(admin, "project", "Notes", "long_text")
    stage = await _field(admin, "project", "Stage", "single_select", settings={"options": OPTIONS})
    low, high = (option["id"] for option in stage["settings"]["options"])
    first = {notes["key"]: "Old secret text", stage["key"]: low}
    assert (await _edit(owner, INTRANET, {"custom_values": first})).status == 200
    second = {notes["key"]: "New text", stage["key"]: high}
    assert (await _edit(owner, INTRANET, {"custom_values": second})).status == 200
    page = (await read_history(owner, INTRANET)).json()
    assert "Old secret text" not in str(page) and "New text" not in str(page)
    latest = {entry["change"]["key"]: entry for entry in page["items"][:2]}
    assert {entry["action"] for entry in latest.values()} == {"project.custom_values_changed"}
    assert latest[notes["key"]]["change"] | {"labels": None} == {
        "field_id": notes["id"], "key": notes["key"], "label": "Notes", "type": "long_text",
        "edited": True, "before": None, "after": None, "labels": None,
    }  # fmt: skip
    change = latest[stage["key"]]["change"]
    assert (change["before"], change["after"], change["edited"]) == (low, high, False)
    assert change["labels"] == {low: "Low", high: "High"}
    assert latest[stage["key"]]["actor"]["id"] == str(world.users["owner"])


# AC6 (AT-60, CF-12): the same in the risk/issue history, one entry for each changed field. An
# unchanged value writes nothing
async def test_at60_risk_value_history(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    impact = await _field(admin, "risk_issue", "Impact", "number")
    flag = await _field(admin, "risk_issue", "Escalated", "checkbox")
    risk = await new_risk(owner, INTRANET, custom_values={impact["key"]: 2})
    body = {"custom_values": {impact["key"]: 2, flag["key"]: True}}
    assert (await patch_risk(owner, risk["id"], body)).status == 200
    entries = (await risk_history(owner, risk["id"])).json()["items"]
    values = [e for e in entries if e["action"] == "risk_issue.custom_values_changed"]
    assert [(e["change"]["key"], e["change"]["before"], e["change"]["after"]) for e in values] == [
        (flag["key"], None, True),
        (impact["key"], None, 2),
    ]


# ---- AC7: live keys (AT-85, AC-27 rule 9) ----


# AC7 (AT-85): a project value change writes one `project.changed` row that names the changed
# field keys, never a value. The hub uses the keys to skip a viewer for a "Contributors only"
# field alone (packet 153)
async def test_at85_outbox_names_keys_only(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    hidden = await _field(admin, "project", "Margin", contributors_only=True)
    pos = await highest_pos(world.engine)
    body = {"custom_values": {hidden["key"]: "SECRET-MARGIN"}}
    assert (await _edit(owner, INTRANET, body)).status == 200
    rows = await outbox_after(world.engine, pos)
    assert [row["event_type"] for row in rows] == ["project.changed"]
    assert rows[0]["payload"]["changed_keys"] == [hidden["key"]]
    assert "SECRET" not in str(rows)


# ---- AC2 adversarial ----


# Adversarial (CF-08): a new person value must name an enabled user. A suspended user gets the
# value answer, and nothing is stored
async def test_adversarial_suspended_person_refused(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    lead = await _field(admin, "risk_issue", "Lead", "person", settings={"cardinality": "single"})
    body = {lead["key"]: [str(world.users["suspended"])]}
    refused = await create_risk(owner, INTRANET, custom_values=body)
    assert (refused.status, refused.json()) == (422, not_valid(lead))


# Adversarial: `custom_values: null` and an empty object are refused by the schema, and a body
# with text fields and values is a mixed correction
async def test_adversarial_malformed_bodies(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    impact = await _field(admin, "risk_issue", "Impact")
    risk = await new_risk(owner, INTRANET)
    assert (await _edit(owner, INTRANET, {"custom_values": None})).status == 422
    assert (await _edit(owner, INTRANET, {"custom_values": {}})).status == 422
    assert (await patch_risk(owner, risk["id"], {"custom_values": None})).status == 422
    mixed = {"title": "New", "reason": "Fix", "custom_values": {impact["key"]: "x"}}
    result = await patch_risk(owner, risk["id"], mixed)
    assert (result.status, result.json()["type"]) == (422, "correction_with_managed_edit")
    assert await _stored(world, "risk_issue", risk["id"]) == {}


# Adversarial (AC-25 rule 17): a project custom field on risks/issues of the same project cannot
# be set on the project record, and a task field of the project cannot be set on a risk/issue
async def test_adversarial_wrong_record_keys(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    own = await new_field(owner, "Supplier", project=INTRANET, record_type="risk_issue")
    task_own = await new_field(owner, "Sprint", project=INTRANET)
    refused = await _edit(owner, INTRANET, {"custom_values": {own["key"]: "x"}})
    assert (refused.status, refused.json()) == (422, key_not_available(own["key"]))
    refused = await create_risk(owner, INTRANET, custom_values={task_own["key"]: "x"})
    assert (refused.status, refused.json()) == (422, key_not_available(task_own["key"]))
