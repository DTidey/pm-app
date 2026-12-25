"""Increment 3 Gap cases of custom fields -- packet 120 (part A).

AT-71.6, AT-71.8 and AT-71.10 (C, AC-24 rules 1, 3 and 4, AC-04): a restore of a retired project
custom field by a non-owner Contributor, by a former owner who is now a Portfolio viewer and by a
suspended owner is denied. AT-72.5 and AT-72.9 to AT-72.11 (C, AC-24 rules 6 and 7): a field of
the restricted project Private budget stays hidden from a Contributor with no access to it, in
the field list, the team board column page and search. AT-73.1, AT-73.2, AT-73.4 and AT-73.6
(AC-25 rules 1, 11 and 15, AC-08): who sets and reads custom field values. AT-75.4 (C, AC-25 rule
18): a key of another project rejects the whole update. AT-79.1 to AT-79.7 (C, AC-25, AC-17):
the values of an operational task. AT-82.1 to AT-82.4 and AT-82.7 (C, AC-25 rule 23, AC-22): after
a move from Private budget to Research pipeline, a reader of Research pipeline only sees no value
and no label of a field of Private budget.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, get, run, value
from asgi_client import Result
from board_field_support import card, cf
from detail_support import (
    DATA,
    INTRANET,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    activity,
    new_task,
    patch_task,
)
from field_support import act, audit, definitions, key_not_available, list_fields
from identity_support import Browser
from link_support import link
from pm.auth.models import Role
from task_support import FORBIDDEN, NOT_FOUND, post
from team_board_support import team_column
from value_support import field, option, revisions, set_values, shown_values, stored

# ---- AT-71: restore of a retired project custom field ----


async def _retired_field(app: FastAPI, world: World) -> dict[str, Any]:
    """A project custom field of Intranet refresh that its owner created and retired."""
    owner = await world.browser(app, "owner")
    created = await field(owner, "text", project=INTRANET, label="Owned")
    retired = await act(owner, created["id"], "retire")
    assert (retired.status, retired.json()["state"]) == (200, "retired")
    return created


async def _state(world: World) -> list[tuple[str, str, int]]:
    return [(d["label"], d["state"], d["revision"]) for d in await definitions(world.engine)]


# AT-71.6: a non-owner Contributor who reads Intranet refresh sends a restore directly. The
# request is denied with the answer for an unknown field ID: spec 065 (P, 01 section 6.2) shows
# retired definitions only to the defining authority. The field stays retired with the same
# revision. The owner then restores the field (control), so the field could be restored.
async def test_at71_6_non_owner_restore_denied(app: FastAPI, world: World) -> None:
    created = await _retired_field(app, world)
    before = await _state(world)
    contributor = await world.browser(app, "contributor")
    denied = await act(contributor, created["id"], "restore")
    missing = await act(contributor, uuid.uuid7(), "restore")
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    assert await _state(world) == before == [("Owned", "retired", 2)]
    restored = await act(await world.browser(app, "owner"), created["id"], "restore")
    assert (restored.status, restored.json()["state"]) == (200, "active")


# AT-71.8 and AT-71.10: the owner retires the field, then becomes a Portfolio viewer or is
# suspended. The former owner sends a restore directly with a new session. The request is
# denied and the field stays retired. An administrator then restores it (control).
@pytest.mark.parametrize("change", ["viewer", "suspended"], ids=["at71_8", "at71_10"])
async def test_at71_8_10_former_owner_restore_denied(
    app: FastAPI, world: World, change: str
) -> None:
    created = await _retired_field(app, world)
    before = await _state(world)
    if change == "viewer":
        sql, params = (
            'UPDATE "user" SET role = :r WHERE id = :id',
            {"r": Role.PORTFOLIO_VIEWER.value},
        )
    else:
        sql, params = 'UPDATE "user" SET suspended = true WHERE id = :id', {}
    await run(world.engine, sql, id=world.users["owner"], **params)
    # A new session for each request: a 401 clears the cookie of its browser.
    denied = await act(await world.browser(app, "owner"), created["id"], "restore")
    missing = await act(await world.browser(app, "owner"), uuid.uuid7(), "restore")
    assert (denied.status, denied.json()) == (missing.status, missing.json())
    assert denied.status == {"viewer": 404, "suspended": 401}[change], denied.body
    assert await _state(world) == before == [("Owned", "retired", 2)]
    restored = await act(await world.browser(app, "admin"), created["id"], "restore")
    assert (restored.status, restored.json()["state"]) == (200, "active")


# ---- AT-72: a field of the restricted project Private budget ----

LABEL, HELP, OPTION = "Quokka stage", "Numbat help", "Wombat option"


async def _private_field(app: FastAPI, world: World) -> dict[str, Any]:
    """A single-select project custom field of Private budget with help text. The owner of
    Private budget creates it. Three To Do cards of Platform, in this order:

    - "Private card" in Private budget holds a value of the field.
    - "Open card" in Intranet refresh holds no value.
    - "Readable card" in Research pipeline, which the contributor reads through the Platform
      grant, also holds a value of the field. The API never writes this value: AC-25 rule 17
      refuses the key of another project, and CF-17 removes the values on a move. The row is
      written with SQL, so the label, the help text and the option sit on a card that the
      contributor can read. A search, a filter or a card that used them leaks through it.
    """
    owner = await world.browser(app, "owner")
    created: dict[str, Any] = (
        await post_field(
            owner,
            {
                "record_type": "task",
                "label": LABEL,
                "type": "single_select",
                "project_id": str(PRIVATE),
                "help_text": HELP,
                "settings": {"options": [{"label": OPTION, "colour": "red"}]},
            },
        )
    ).json()
    await card(world, "Private card", {created["key"]: option(created, OPTION)}, project=PRIVATE)
    await card(world, "Open card", {}, project=INTRANET)
    await card(world, "Readable card", {created["key"]: option(created, OPTION)}, project=RESEARCH)
    return created


async def post_field(browser: Browser, body: dict[str, Any]) -> Result:
    result = await post(browser, "/api/v1/fields", body)
    assert result.status == 201, result.body
    return result


def _no_leak(text: str) -> None:
    for leak in (LABEL, HELP, OPTION, "Quokka", "Numbat", "Wombat"):
        assert leak not in text, leak


# AT-72.5: a Contributor with no access to Private budget reads the organisation field list that
# the team board offers as filter choices. No field of Private budget appears. A list for
# Private budget gets the answer of an unknown project. The owner sees the field (control).
@pytest.mark.parametrize("name", ["contributor", "stranger"])
async def test_at72_5_field_list_hides_private_budget(
    app: FastAPI, world: World, name: str
) -> None:
    admin = await world.browser(app, "admin")
    await field(admin, "single_select", label="Org choice")
    secret = await _private_field(app, world)
    reader = await world.browser(app, name)
    listed = await list_fields(reader)
    assert listed.status == 200, listed.body
    assert [item["label"] for item in listed.json()["items"]] == ["Org choice"]
    _no_leak(listed.body.decode())
    assert secret["key"] not in listed.body.decode()
    # The plain list holds no project field for any user, so the lists for the readable
    # projects and for Private budget carry the check.
    for readable in (INTRANET, RESEARCH):
        scoped = await list_fields(reader, f"record_type=task&project_id={readable}")
        if name == "stranger" and readable == RESEARCH:
            assert scoped.status == 404  # the stranger does not read Research pipeline
            continue
        assert scoped.status == 200, scoped.body
        assert [item["label"] for item in scoped.json()["items"]] == ["Org choice"]
        _no_leak(scoped.body.decode())
    hidden = await list_fields(reader, f"record_type=task&project_id={PRIVATE}")
    unknown = await list_fields(reader, f"record_type=task&project_id={uuid.uuid7()}")
    assert (hidden.status, hidden.json()) == (unknown.status, unknown.json())
    assert hidden.status == 404
    owner = await world.browser(app, "owner")
    own = (await list_fields(owner, f"record_type=task&project_id={PRIVATE}")).json()
    assert [item["label"] for item in own["items"]] == ["Org choice", LABEL]


def _masked_page(body: dict[str, Any], key: str) -> dict[str, Any]:
    """A column page with the request key replaced. The Done cutoff is the request time, and
    each sealed cursor has its own nonce."""
    found = dict(body)
    if found.get("done_window") is not None:
        found["done_window"] = {**found["done_window"], "cutoff": None}
    found["next_cursor"] = found["next_cursor"] is None
    if found["field_notice"] is not None:
        keys = ["KEY" if k == key else k for k in found["field_notice"]["keys"]]
        found["field_notice"] = {**found["field_notice"], "keys": keys}
    return found


# AT-72.9: the same Contributor reads the To Do column page of the Platform team board with a
# filter and a sort by the key of the Private budget field. The answer equals the answer for an
# unknown key, apart from the echoed key, and holds no label, help text or option.
async def test_at72_9_team_column_page_same_as_unknown_key(app: FastAPI, world: World) -> None:
    secret = await _private_field(app, world)
    contributor = await world.browser(app, "contributor")
    known_key, unknown_key = secret["key"], "f_zzzzzz"
    high = option(secret, OPTION)
    pages = []
    for key in (known_key, unknown_key):
        query = f"{cf(key, high)}&sort=cf.{key}&dir=desc"
        page = await team_column(contributor, PLATFORM, "todo", query)
        assert page.status == 200, page.body
        pages.append(page)
    known, missing = pages
    assert _masked_page(known.json(), known_key) == _masked_page(missing.json(), unknown_key)
    assert known.json()["field_notice"] == {"keys": [known_key], "sort_reset": True}
    # The readable card holds a value of the field, so a filter that worked drops "Open card".
    assert [item["title"] for item in known.json()["items"]] == ["Open card", "Readable card"]
    _no_leak(known.body.decode())


def _masked_text(result: Result, key: str) -> Any:
    return json.loads(result.body.decode().replace(key, "KEY"))


# AT-72.10: the same Contributor sends a search with a filter and a search with a sort by the
# key of the Private budget field. Each answer is the same as for an unknown key.
@pytest.mark.parametrize("form", ["filter", "sort"])
async def test_at72_10_search_same_as_unknown_key(app: FastAPI, world: World, form: str) -> None:
    secret = await _private_field(app, world)
    contributor = await world.browser(app, "contributor")
    answers = []
    for key in (secret["key"], "f_zzzzzz"):
        query = f"q=card&cf.{key}=x" if form == "filter" else f"q=card&sort=cf.{key}"
        answers.append((key, await get(contributor, "/api/v1/search", query)))
    (known_key, known), (unknown_key, missing) = answers
    assert known.status == missing.status == 422
    assert _masked_text(known, known_key) == _masked_text(missing, unknown_key)
    _no_leak(known.body.decode())


# AT-72.11: the same Contributor searches for the label, the help text and the option text of
# the Private budget field. "Readable card" holds a value of the field, so a search that matched
# a label, a help text or an option would find it. No item appears. The detail of that card shows
# no label, help text or option. A search for a title word finds both readable cards (control).
@pytest.mark.parametrize("term", ["Quokka", "Numbat", "Wombat", LABEL, OPTION])
async def test_at72_11_search_shows_no_label_or_option(
    app: FastAPI, world: World, term: str
) -> None:
    await _private_field(app, world)
    contributor = await world.browser(app, "contributor")
    result = await get(contributor, "/api/v1/search", f"q={term}")
    assert result.status == 200, result.body
    assert result.json()["items"] == []
    _no_leak(result.body.decode())
    control = await get(contributor, "/api/v1/search", "q=card")
    assert sorted(item["title"] for item in control.json()["items"]) == [
        "Open card",
        "Readable card",
    ]
    (readable,) = [i for i in control.json()["items"] if i["title"] == "Readable card"]
    detail = await get(contributor, f"/api/v1/tasks/{readable['id']}")
    assert detail.status == 200, detail.body
    _no_leak(detail.body.decode())


# ---- AT-73 and AT-75: values on tasks ----


async def _data_task(app: FastAPI, world: World) -> dict[str, Any]:
    """A task of team Data in Intranet refresh. The contributor is not a member of Data and is
    not assigned."""
    owner = await world.browser(app, "owner")
    created = await new_task(owner, team=DATA, project=INTRANET, title="Data work")
    members = await value(
        world.engine,
        "SELECT count(*) FROM team_membership WHERE team_id = :t AND user_id = :u",
        t=DATA,
        u=world.users["contributor"],
    )
    assigned = await value(
        world.engine, "SELECT count(*) FROM task_assignment WHERE task_id = :t", t=created["id"]
    )
    assert (members, assigned) == (0, 0)
    return created


# AT-73.1 and AT-73.2: the contributor sets an organisation text field value, then a project
# custom field value of Intranet refresh, each with a direct PATCH. Each change succeeds, and
# the stored values and the task read hold both.
async def test_at73_1_2_non_member_sets_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    org = await field(admin, "text", label="Org text")
    project = await field(owner, "text", project=INTRANET, label="Intranet text")
    task = await _data_task(app, world)
    contributor = await world.browser(app, "contributor")
    first = await set_values(contributor, task["id"], {org["key"]: "By contributor"}, 1)
    assert first.status == 200, first.body
    second = await set_values(contributor, task["id"], {project["key"]: "Also mine"}, 2)
    assert second.status == 200, second.body
    expected = {org["key"]: "By contributor", project["key"]: "Also mine"}
    assert await stored(world.engine, task["id"]) == expected
    assert await shown_values(contributor, task["id"]) == expected


# AT-73.4: a Portfolio viewer sends a project custom field value edit of Intranet refresh
# directly. The request gets the missing-task answer, and nothing is stored.
@pytest.mark.parametrize("name", ["viewer", "outsider"])
async def test_at73_4_viewer_project_value_edit_denied(
    app: FastAPI, world: World, name: str
) -> None:
    owner = await world.browser(app, "owner")
    project = await field(owner, "text", project=INTRANET, label="Intranet text")
    task = await new_task(owner)
    viewer = await world.browser(app, name)
    denied = await set_values(viewer, task["id"], {project["key"]: "Viewer"})
    missing = await set_values(viewer, uuid.uuid7(), {project["key"]: "Viewer"})
    assert (denied.status, denied.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    assert await stored(world.engine, task["id"]) == {}
    assert await revisions(world.engine, task["id"]) == (1, 1)


SECRET = "Pre-move secret 7731"


async def _valued_private_task(app: FastAPI, world: World) -> tuple[dict[str, Any], ...]:
    """A Private budget task of Platform with an organisation value and a project custom field
    value of Private budget."""
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    org = await field(admin, "text", label="Org text")
    private = await field(owner, "text", project=PRIVATE, label="Private only")
    task = await new_task(owner, project=PRIVATE, title="Budget task")
    values = {org["key"]: "Org value", private["key"]: SECRET}
    assert (await set_values(owner, task["id"], values)).status == 200
    return task, org, private


# AT-73.6: a Contributor with no access to Private budget reads a task of it that has custom
# field values. The answer is the same as for a missing task, with no value or label.
@pytest.mark.parametrize("name", ["contributor", "stranger"])
async def test_at73_6_restricted_task_with_values_is_missing(
    app: FastAPI, world: World, name: str
) -> None:
    task, _org, _private = await _valued_private_task(app, world)
    reader = await world.browser(app, name)
    known = await get(reader, f"/api/v1/tasks/{task['id']}")
    missing = await get(reader, f"/api/v1/tasks/{uuid.uuid7()}")
    assert (known.status, known.json()) == (missing.status, missing.json()) == (404, NOT_FOUND)
    for leak in (SECRET, "Org value", "Private only", "Org text"):
        assert leak not in known.body.decode()


# AT-75.4: one PATCH with a title change, a valid organisation value and the key of the Private
# budget field "Secret budget line". The title does not change, and nothing else changes. The
# same PATCH without the other key succeeds (control).
async def test_at75_4_other_project_key_keeps_title(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    valid = await field(admin, "text", label="Valid")
    hidden = await field(owner, "text", project=PRIVATE, label="Secret budget line")
    contributor = await world.browser(app, "contributor")
    task = await new_task(contributor, title="Original title")
    values = {valid["key"]: "Fine", hidden["key"]: "x"}
    result = await patch_task(
        contributor, task["id"], {"title": "Changed title", "custom_values": values}
    )
    assert (result.status, result.json()) == (422, key_not_available(hidden["key"]))
    detail = (await get(contributor, f"/api/v1/tasks/{task['id']}")).json()
    assert (detail["title"], detail["detail_revision"]) == ("Original title", 1)
    assert await stored(world.engine, task["id"]) == {}
    assert await revisions(world.engine, task["id"]) == (1, 1)
    del values[hidden["key"]]
    accepted = await patch_task(
        contributor, task["id"], {"title": "Changed title", "custom_values": values}
    )
    assert (accepted.status, accepted.json()["title"]) == (200, "Changed title")


# ---- AT-79: an operational task of Platform ----


async def _operational(app: FastAPI, world: World) -> tuple[dict[str, Any], dict[str, Any]]:
    """An operational task of Platform with an organisation field value."""
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    org = await field(admin, "text", label="Ops text")
    task = await new_task(owner, team=PLATFORM, project=None, title="Ops task")
    assert (await set_values(owner, task["id"], {org["key"]: "Ops value"})).status == 200
    return task, org


# AT-79.1 to AT-79.3: Stranger, a Contributor who is not a member of Platform, reads the task,
# sends a value edit and reads the activity directly. Each answer is the same as for a missing
# task, and the value does not change.
async def test_at79_1_3_non_member_gets_missing_task(app: FastAPI, world: World) -> None:
    task, org = await _operational(app, world)
    stranger = await world.browser(app, "stranger")
    known_id, missing_id = task["id"], uuid.uuid7()
    answers: dict[str, list[Result]] = {"read": [], "edit": [], "activity": []}
    for task_id in (known_id, missing_id):
        answers["read"].append(await get(stranger, f"/api/v1/tasks/{task_id}"))
        answers["edit"].append(await set_values(stranger, task_id, {org["key"]: "X"}, 2))
        answers["activity"].append(await activity(stranger, task_id))
    for case, (known, missing) in answers.items():
        assert (known.status, known.json()) == (missing.status, missing.json()), case
        assert (known.status, known.json()) == (404, NOT_FOUND), case
        assert "Ops value" not in known.body.decode()
    assert await stored(world.engine, task["id"]) == {org["key"]: "Ops value"}


# AT-79.4 to AT-79.7: a member of Platform and a service administrator, who is not a member of
# Platform, each read the task and see the organisation field value. Each then sets the value,
# and the change succeeds.
@pytest.mark.parametrize("name", ["contributor", "admin"], ids=["at79_4_5", "at79_6_7"])
async def test_at79_4_7_member_and_administrator_values(
    app: FastAPI, world: World, name: str
) -> None:
    task, org = await _operational(app, world)
    members = await value(
        world.engine,
        "SELECT count(*) FROM team_membership WHERE team_id = :t AND user_id = :u",
        t=PLATFORM,
        u=world.users[name],
    )
    assert members == (1 if name == "contributor" else 0)
    reader = await world.browser(app, name)
    assert await shown_values(reader, task["id"]) == {org["key"]: "Ops value"}
    changed = await set_values(reader, task["id"], {org["key"]: f"Set by {name}"}, 2)
    assert changed.status == 200, changed.body
    assert await stored(world.engine, task["id"]) == {org["key"]: f"Set by {name}"}
    assert await shown_values(reader, task["id"]) == {org["key"]: f"Set by {name}"}


# ---- AT-82: after a move from Private budget (A) to Research pipeline (B) ----


async def _moved(app: FastAPI, world: World) -> tuple[dict[str, Any], ...]:
    """The owner of both projects moves the valued Private budget task to Research pipeline. The
    contributor reads Research pipeline through the Platform team grant, not Private budget."""
    task, org, private = await _valued_private_task(app, world)
    owner = await world.browser(app, "owner")
    moved = await link(owner, task["id"], RESEARCH, if_match=2)
    assert moved.status == 200, moved.body
    contributor = await world.browser(app, "contributor")
    hidden = await get(contributor, f"/api/v1/projects/{PRIVATE}")
    assert hidden.status == 404
    return task, org, private


# AT-82.1 and AT-82.2: the contributor reads the task directly. The organisation value shows. No
# value, no label and no key of the Private budget field appears.
async def test_at82_1_2_task_read_after_move(app: FastAPI, world: World) -> None:
    task, org, private = await _moved(app, world)
    contributor = await world.browser(app, "contributor")
    result = await get(contributor, f"/api/v1/tasks/{task['id']}")
    assert result.status == 200, result.body
    assert result.json()["project"]["id"] == str(RESEARCH)
    shown = {item["key"]: item["value"] for item in result.json()["custom_fields"]}
    assert shown == {org["key"]: "Org value"}
    labels = [item["label"] for item in result.json()["custom_fields"]]
    assert labels == ["Org text"]
    for leak in (SECRET, "Private only", private["key"]):
        assert leak not in result.body.decode()


# AT-82.3 and AT-82.4: the contributor reads the task activity directly. No value, no label and
# no key of the Private budget field appears in any entry.
async def test_at82_3_4_activity_after_move(app: FastAPI, world: World) -> None:
    task, org, private = await _moved(app, world)
    contributor = await world.browser(app, "contributor")
    result = await activity(contributor, task["id"])
    assert result.status == 200, result.body
    text = result.body.decode()
    for leak in (SECRET, "Private only", private["key"]):
        assert leak not in text, leak
    changes = [
        item["key"]
        for entry in result.json()["items"]
        if entry["action"] == "task.custom_values_changed"
        for item in entry["changes"]
    ]
    assert changes == [org["key"]]
    # Adversarial (AC-22): the removal entry does not name the unreadable source project.
    (removed,) = [e for e in result.json()["items"] if e["action"] == "task.custom_values_removed"]
    assert removed["project"] == {"id": None, "display_id": None, "name": None}
    assert "Private budget" not in text


# AT-82.7: the contributor reads the administrator audit for the task directly. The request is
# denied. The administrator reads the removed value there (control, AT-82.6).
async def test_at82_7_audit_denied_after_move(app: FastAPI, world: World) -> None:
    task, _org, _private = await _moved(app, world)
    contributor = await world.browser(app, "contributor")
    denied = await audit(contributor, f"task_id={task['id']}")
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    assert SECRET not in denied.body.decode()
    admin = await world.browser(app, "admin")
    allowed = await audit(admin, f"task_id={task['id']}")
    assert allowed.status == 200
    assert SECRET in allowed.body.decode()
