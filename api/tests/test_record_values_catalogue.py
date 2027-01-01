"""The I4-15b child cases of `docs/acceptance/increment-4-catalogue.md` -- packet 168 AC2 to AC7.

Table-driven where the catalogue repeats a case for each type or record: AT-54 (placement of the
fields on the record types), AT-55 (each of the nine types on projects and on risks/issues),
AT-56 (the routes that CF-05 must not block), AT-57 (retire and restore of a project custom field
on risks/issues), AT-58 (conversions, renames and removals), AT-74, AT-76 and AT-85 (live).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from detail_support import INTRANET, RESEARCH, new_task
from field_change_support import convert
from field_support import act, edit_field, key_not_available, new_field
from grant_support import add_grant, grant_id, remove_grant
from identity_support import Browser
from live_support import live_client
from owner_support import put_owner
from rag_support import read_project
from risk_support import create as create_risk
from risk_support import created as new_risk
from risk_support import patch as patch_risk
from risk_support import read as read_risk
from risk_support import withdraw
from subscription_support import next_frame, running, subscribed, token_of
from task_support import FORBIDDEN, post, write_headers
from test_project_edit_api import patch_project
from test_record_values_api import (
    _create_project,
    _edit,
    _field,
    _revision,
    _stored,
    _values,
    not_valid,
)

OPTIONS = [{"label": "Low", "colour": "green"}, {"label": "High", "colour": "red"}]
LONG_URL = "https://example.test/" + "a" * (2000 - len("https://example.test/"))


async def _risk_read(browser: Browser, risk: str) -> dict[str, Any]:
    body: dict[str, Any] = (await read_risk(browser, risk)).json()
    return body


async def _write(browser: Browser, record: str, target: Any, values: dict[str, Any]) -> Any:
    """Set values on the project or the risk/issue with its current revision."""
    if record == "project":
        return await _edit(browser, target, {"custom_values": values})
    revision = (await _risk_read(browser, target))["revision"]
    return await patch_risk(browser, target, {"custom_values": values}, revision)


async def _target(owner: Browser, record: str) -> Any:
    return INTRANET if record == "project" else (await new_risk(owner, INTRANET))["id"]


async def _read_values(browser: Browser, record: str, target: Any) -> dict[str, Any]:
    if record == "project":
        return _values((await read_project(browser, target)).json())
    return _values(await _risk_read(browser, str(target)))


# ---- AT-54: each field on the records of its own type only (CF-02) ----


# AT-54.16 to AT-54.20, AT-54.23 to AT-54.25: an organisation field of each record type appears
# on every record of its type, in P1 and P2, and on no record of another type. A project custom
# field of P1 on risks/issues appears on the risks/issues of P1 only
async def test_at54_fields_on_their_record_types(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    on_project = await _field(admin, "project", "Budget")
    on_risk = await _field(admin, "risk_issue", "Impact")
    on_task = await new_field(admin, "Effort")
    own = await new_field(owner, "Supplier", project=INTRANET, record_type="risk_issue")
    task = await new_task(owner)
    tasks_keys = {
        item["key"]
        for item in (await get(owner, f"/api/v1/tasks/{task['id']}")).json()["custom_fields"]
    }
    for project in (INTRANET, RESEARCH):
        keys = set(await _read_values(owner, "project", project))
        assert keys == {on_project["key"]}
        risk = await new_risk(owner, project)
        risk_keys = {item["key"] for item in risk["custom_values"]}
        expected = {on_risk["key"], own["key"]} if project == INTRANET else {on_risk["key"]}
        assert risk_keys == expected
    assert on_task["key"] in tasks_keys
    assert not tasks_keys & {on_project["key"], on_risk["key"], own["key"]}


# ---- AT-55: the nine types on projects and on risks/issues (CF-03, CF-08, CF-11, CF-16) ----


async def _typed_fields(admin: Browser, record: str) -> dict[str, Any]:
    made = {
        type_: await _field(admin, record, f"{type_} field", type_)
        for type_ in ("text", "long_text", "number", "date", "checkbox", "url")
    }
    for type_ in ("single_select", "multi_select"):
        made[type_] = await _field(
            admin, record, f"{type_} field", type_, settings={"options": OPTIONS}
        )
    made["person"] = await _field(
        admin, record, "person field", "person", settings={"cardinality": "single"}
    )
    return made


def _valid(made: dict[str, Any], world: World) -> dict[str, list[Any]]:
    """The valid values of each type, saved and read back one at a time."""
    low, high = (option["id"] for option in made["single_select"]["settings"]["options"])
    multi = [option["id"] for option in made["multi_select"]["settings"]["options"]]
    return {
        "text": ["x" * 500, "<b>bold</b> & <script>"],
        "long_text": ["y" * 10_000],
        "number": [1.123456, 10**15, -(10**15)],
        "date": ["2027-02-28"],
        "single_select": [high],
        "multi_select": [multi],
        "person": [[str(world.users["contributor"])]],
        "checkbox": [True],
        "url": [LONG_URL, "http://example.test/" + "b" * (2000 - len("http://example.test/"))],
    }


def _invalid(made: dict[str, Any], world: World) -> list[tuple[str, Any]]:
    """The refused values of each type (AT-55 reject rows)."""
    other = made["single_select"]["settings"]["options"][0]["id"]
    both = [option["id"] for option in made["single_select"]["settings"]["options"]]
    return [
        ("text", "x" * 501),
        ("long_text", "y" * 10_001),
        ("url", LONG_URL + "c"),
        ("url", "javascript:alert(1)"),
        ("url", "ftp://example.test/a"),
        ("number", 10**15 + 1),
        ("number", -(10**15) - 1),
        ("number", 1.1234567),
        ("date", "2027-02-30"),
        ("single_select", "opt_retired"),
        ("single_select", both),
        ("multi_select", [other]),
        ("person", [str(world.users["suspended"])]),
        ("checkbox", "yes"),
    ]


# AT-55.45 to AT-55.53, AT-55.76, AT-55.80 to AT-55.88, AT-55.111, AT-55.116, AT-55.117,
# AT-55.125, AT-55.126: each valid value of each type saves and reads back unchanged. A text
# with HTML tags reads back as the same plain text
@pytest.mark.parametrize("record", ["project", "risk_issue"])
async def test_at55_valid_values_read_back(app: FastAPI, world: World, record: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    made = await _typed_fields(admin, record)
    target = await _target(owner, record)
    for type_, values in _valid(made, world).items():
        for saved in values:
            result = await _write(owner, record, target, {made[type_]["key"]: saved})
            assert result.status == 200, (type_, result.body)
            assert (await _read_values(owner, record, target))[made[type_]["key"]] == saved


# AT-55.54 to AT-55.75, AT-55.77, AT-55.89 to AT-55.110, AT-55.112, AT-55.118 to AT-55.123,
# AT-55.127 to AT-55.132: each refused value gets `field_value_not_valid` naming the field, and
# the stored value does not change (nothing is truncated)
@pytest.mark.parametrize("record", ["project", "risk_issue"])
async def test_at55_refused_values_change_nothing(app: FastAPI, world: World, record: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    made = await _typed_fields(admin, record)
    target = await _target(owner, record)
    table = "project" if record == "project" else "risk_issue"
    before = await _stored(world, table, target)
    for type_, refused in _invalid(made, world):
        result = await _write(owner, record, target, {made[type_]["key"]: refused})
        assert (result.status, result.json()) == (422, not_valid(made[type_])), type_
        assert await _stored(world, table, target) == before


# AT-55.78, AT-55.79, AT-55.113, AT-55.114 (CF-16): a person value of a user whom an administrator
# then suspends stays stored and shows the person as inactive
@pytest.mark.parametrize("record", ["project", "risk_issue"])
async def test_at55_suspended_person_stays(app: FastAPI, world: World, record: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    lead = await _field(admin, record, "Lead", "person", settings={"cardinality": "single"})
    target = await _target(owner, record)
    person = str(world.users["contributor"])
    assert (await _write(owner, record, target, {lead["key"]: [person]})).status == 200
    await run(world.engine, 'UPDATE "user" SET suspended = true WHERE id = :id', id=person)
    if record == "project":
        items = (await read_project(owner, target)).json()["custom_values"]
    else:
        items = (await _risk_read(owner, target))["custom_values"]
    (item,) = [item for item in items if item["key"] == lead["key"]]
    assert item["value"] == [person]
    assert item["people"] == [{"id": person, "name": "Contributor", "active": False}]


# ---- AT-56: CF-05 on the create and the routes that it must not block ----


# AT-56.18, AT-56.21, AT-56.23 to AT-56.25: a refused create makes no record. The project list
# still holds an older project. The target date edit needs the value
async def test_at56_refused_creates_and_next_edit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    code = await _field(admin, "project", "Cost centre")
    severity = await _field(admin, "risk_issue", "Severity")
    for made in (code, severity):
        assert (await edit_field(admin, made["id"], {"required_on_create": True})).status == 200
    projects = await value(world.engine, "SELECT count(*) FROM project")
    risks = await value(world.engine, "SELECT count(*) FROM risk_issue")
    assert (await _create_project(owner)).status == 422
    assert (await create_risk(owner, INTRANET)).status == 422
    assert await value(world.engine, "SELECT count(*) FROM project") == projects
    assert await value(world.engine, "SELECT count(*) FROM risk_issue") == risks
    listed = (await get(owner, "/api/v1/projects")).json()["items"]
    assert str(INTRANET) in {item["id"] for item in listed}
    refused = await _edit(owner, INTRANET, {"target_date": "2027-12-31"})
    assert (refused.status, refused.json()) == (422, not_valid(code))
    body = {"target_date": "2027-12-31", "custom_values": {code["key"]: "CC"}}
    assert (await _edit(owner, INTRANET, body)).status == 200


async def _update(browser: Browser, project: Any) -> dict[str, Any]:
    result = await post(browser, f"/api/v1/projects/{project}/updates", {"body": "On track"})
    assert result.status == 201, result.body
    found: dict[str, Any] = result.json()
    return found


# AT-56.28, AT-56.29, AT-56.35, AT-56.37, AT-56.39: an owner transfer, a progress update
# correction and withdrawal, a grant removal and a risk/issue withdrawal succeed without the value
async def test_at56_exempt_routes(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    risk = await new_risk(owner, INTRANET)
    update = await _update(owner, INTRANET)
    assert (await add_grant(owner, INTRANET, user=world.users["viewer"])).status == 201
    for record in ("project", "risk_issue"):
        made = await _field(admin, record, f"Required {record}", required_on_create=True)
        assert made["required_on_create"] is True
    path = f"/api/v1/progress-updates/{update['id']}"
    headers = write_headers(owner) | {"if-match": f'"{update["revision"]}"'}
    body = json.dumps({"body": "Corrected", "reason": "Typo"}).encode()
    corrected = await owner.send("POST", f"{path}/correct", headers=headers, body=body)
    assert corrected.status == 200, corrected.body
    headers["if-match"] = f'"{corrected.json()["revision"]}"'
    body = json.dumps({"reason": "Wrong"}).encode()
    withdrawn = await owner.send("POST", f"{path}/withdraw", headers=headers, body=body)
    assert withdrawn.status in {200, 204}, withdrawn.body
    grant = await grant_id(world, INTRANET, user=world.users["viewer"])
    assert (await remove_grant(owner, INTRANET, grant)).status in {200, 204}
    assert (await withdraw(owner, risk["id"])).status == 204
    moved = await put_owner(owner, INTRANET, world.users["admin"], await _revision(owner, INTRANET))
    assert moved.status in {200, 204}, moved.body


# ---- AT-57: a project custom field on risks/issues (CF-09) ----


# AT-57.18, AT-57.20: the owner retires the field. The stored values stay. A restore shows the
# field again with the same value
async def test_at57_project_field_on_risks(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    own = await new_field(owner, "Supplier", project=INTRANET, record_type="risk_issue")
    risk = await new_risk(owner, INTRANET, custom_values={own["key"]: "Acme"})
    assert (await act(owner, own["id"], "retire")).status == 200
    assert await _stored(world, "risk_issue", risk["id"]) == {own["key"]: "Acme"}
    assert _values(await _risk_read(owner, risk["id"])) == {}
    refused = await _write(owner, "risk_issue", risk["id"], {own["key"]: "B"})
    assert (refused.status, refused.json()) == (422, key_not_available(own["key"]))
    assert (await act(owner, own["id"], "restore")).status == 200
    assert _values(await _risk_read(owner, risk["id"])) == {own["key"]: "Acme"}


# ---- AT-58: renames and refused changes (CF-10) ----


# AT-58.22, AT-58.23, AT-58.35, AT-58.36: an option rename shows the new label, and the stored
# values do not change
@pytest.mark.parametrize("record", ["project", "risk_issue"])
async def test_at58_option_rename(app: FastAPI, world: World, record: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await _field(admin, record, "Stage", "single_select", settings={"options": OPTIONS})
    low, high = stage["settings"]["options"]
    target = await _target(owner, record)
    assert (await _write(owner, record, target, {stage["key"]: low["id"]})).status == 200
    renamed = [{**low, "label": "Minor"}, high]
    options = [{key: option[key] for key in ("id", "label", "colour")} for option in renamed]
    assert (await edit_field(admin, stage["id"], {"settings": {"options": options}})).status == 200
    items = (
        (await read_project(owner, target)).json()["custom_values"]
        if record == "project"
        else (await _risk_read(owner, target))["custom_values"]
    )
    (item,) = [item for item in items if item["key"] == stage["key"]]
    assert item["value"] == low["id"]
    assert item["settings"]["options"][0]["label"] == "Minor"


# AT-58.24, AT-58.34, AT-58.37: a removal without a mapping and a date to number change are
# refused. No change row is written
@pytest.mark.parametrize("record", ["project", "risk_issue"])
async def test_at58_refused_changes(app: FastAPI, world: World, record: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await _field(admin, record, "Stage", "single_select", settings={"options": OPTIONS})
    low = stage["settings"]["options"][0]["id"]
    target = await _target(owner, record)
    assert (await _write(owner, record, target, {stage["key"]: low})).status == 200
    kept = [option for option in stage["settings"]["options"] if option["id"] != low]
    options = [{key: option[key] for key in ("id", "label", "colour")} for option in kept]
    removed = await edit_field(admin, stage["id"], {"settings": {"options": options}})
    assert removed.status == 422
    due = await _field(admin, record, "Due", "date")
    refused = await convert(admin, due["id"], "number")
    assert (refused.status, refused.json()["type"]) == (422, "field_type_change_not_allowed")
    assert await value(world.engine, "SELECT count(*) FROM field_change") == 0


# ---- AT-74 and AT-76 ----


# AT-74.12, AT-74.13: the responsible person of a risk/issue, not the owner, cannot edit the
# project value
async def test_at74_responsible_person_project_value(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    code = await _field(admin, "project", "Code")
    await new_risk(owner, INTRANET, responsible_person_id=str(world.users["contributor"]))
    body = {"custom_values": {code["key"]: "X"}}
    denied = await patch_project(contributor, INTRANET, body, await _revision(owner, INTRANET))
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert await _stored(world, "project", INTRANET) == {}


# AT-38.61 to AT-38.64: a Portfolio viewer cannot set a value on the project or the risk/issue
async def test_at38_viewer_cannot_set_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    viewer = await world.browser(app, "viewer")
    code = await _field(admin, "project", "Code")
    impact = await _field(admin, "risk_issue", "Impact")
    risk = await new_risk(owner, INTRANET)
    body = {"custom_values": {code["key"]: "X"}}
    denied = await patch_project(viewer, INTRANET, body, await _revision(owner, INTRANET))
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    denied = await patch_risk(viewer, risk["id"], {"custom_values": {impact["key"]: "X"}})
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert await _stored(world, "project", INTRANET) == {}
    assert await _stored(world, "risk_issue", risk["id"]) == {}


# AT-76.3, AT-76.14, AT-76.15: a task custom field value on a task of the project appears in
# neither the project detail, the project list nor the risk/issue
async def test_at76_no_task_field(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    viewer = await world.browser(app, "viewer")
    effort = await new_field(admin, "Effort")
    task = await new_task(owner)
    revision = (await get(owner, f"/api/v1/tasks/{task['id']}")).json()["detail_revision"]
    headers = write_headers(owner) | {"if-match": f'"{revision}"'}
    body = json.dumps({"custom_values": {effort["key"]: "TASK-SECRET"}}).encode()
    assert (
        await owner.send("PATCH", f"/api/v1/tasks/{task['id']}", headers=headers, body=body)
    ).status == 200
    risk = await new_risk(owner, INTRANET)
    for result in (
        await read_project(viewer, INTRANET),
        await get(viewer, "/api/v1/projects"),
        await read_risk(viewer, risk["id"]),
    ):
        assert (
            effort["key"] not in result.body.decode() and "TASK-SECRET" not in result.body.decode()
        )


# ---- AT-85: live (AC-27 rule 9) ----


@pytest.fixture
async def url(app: FastAPI) -> AsyncIterator[str]:
    async with running(app) as found:
        yield found


# AT-85.5, AT-85.7: a viewer with the project page open gets an event for a readable value change
# and none for a change of a "Contributors only" value alone. No frame holds a key or a value
async def test_at85_viewer_events(app: FastAPI, world: World, url: str) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    hidden = await _field(admin, "project", "Margin", contributors_only=True)
    shown = await _field(admin, "project", "Sponsor")
    async with live_client(url, await token_of(world, app, "viewer")) as viewer:
        await subscribed(viewer, "v", f"project:{INTRANET}")
        assert (
            await _edit(owner, INTRANET, {"custom_values": {hidden["key"]: "SECRET"}})
        ).status == 200
        assert (
            await _edit(owner, INTRANET, {"custom_values": {shown["key"]: "Finance"}})
        ).status == 200
        frame = await next_frame(viewer)
    assert frame == {
        "type": "project.changed",
        "sub": "v",
        "project_id": str(INTRANET),
        "change": "detail",
    }
    assert hidden["key"] not in json.dumps(frame)
