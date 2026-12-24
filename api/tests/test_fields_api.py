"""The field definition routes -- packet 084 AC2 to AC7.

Spec 065 section f. CF-01 to CF-04, CF-06, CF-09, CF-11, CF-12 and CF-14 (C, tasks). AC-23,
AC-24 and AC-25 rules 4, 17 and 20 (C). AT-54 (tasks), AT-57 (definition parts), AT-59, AT-60
(definition audit), AT-70, AT-71, AT-72 (definitions part) and AT-78 (the revision bump only).
"""

from __future__ import annotations

import asyncio
import re
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

import pm.modules.fields.service as field_service
from access_support import World, run, value
from admin_support import audit_rows, revision
from comment_support import enable_comments, moderate, new_comment
from detail_support import INTRANET, OLD_PILOT, RESEARCH, new_task
from field_support import (
    FIELD_KEYS,
    FIELD_LIMIT_REACHED,
    KEY_FORM,
    NOT_PROMOTABLE,
    OPTION_REMOVAL_NOT_ALLOWED,
    RECORD_TYPE_NOT_AVAILABLE,
    SETTINGS_NOT_VALID,
    act,
    audit,
    card_fields,
    card_keys,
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
from outbox_support import highest_pos, types_after
from pm.auth.models import Role
from task_support import FORBIDDEN, NOT_FOUND

OPTIONS = [{"label": "High", "colour": "red"}, {"label": "Low", "colour": "green"}]
SETTINGS = {
    "text": {},
    "long_text": {},
    "number": {"decimal_places": 2, "unit": "kg"},
    "date": {},
    "single_select": {"options": OPTIONS},
    "multi_select": {"options": OPTIONS},
    "person": {"cardinality": "multiple"},
    "checkbox": {},
    "url": {},
}


def _labels(body: dict[str, Any]) -> list[str]:
    return [item["label"] for item in body["items"]]


async def _set_role(world: World, name: str, role: Role) -> None:
    await run(
        world.engine,
        'UPDATE "user" SET role = :r WHERE id = :id',
        r=role.value,
        id=world.users[name],
    )


# ---- AC2: create, list and read (AT-54, CF-01 to CF-04) ----


# AC2 (AT-54, CF-04): an administrator creates an organisation field. The key is generated in the
# form of ARCHITECTURE.md 5.2. The answer holds the ETag and every attribute.
async def test_at54_create_organisation_field(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    result = await create_field(admin, "Priority", "text", help_text="How urgent")
    assert result.status == 201, result.body
    body = result.json()
    assert set(body) == FIELD_KEYS
    assert re.fullmatch(KEY_FORM, body["key"])
    assert result.header("etag") == '"1"'
    assert (body["tier"], body["project_id"], body["state"], body["revision"]) == (
        "organisation",
        None,
        "active",
        1,
    )
    assert (body["display_order"], body["help_text"], body["settings"]) == (0, "How urgent", {})


# AC2 (CF-03): every one of the nine types, with its settings. Select options get stable IDs
@pytest.mark.parametrize("type_", sorted(SETTINGS))
async def test_cf03_nine_types(app: FastAPI, world: World, type_: str) -> None:
    admin = await world.browser(app, "admin")
    body = await new_field(admin, type_, type_, settings=SETTINGS[type_])
    stored = body["settings"]
    if type_.endswith("select"):
        assert [(o["label"], o["colour"], o["order"]) for o in stored["options"]] == [
            ("High", "red", 0),
            ("Low", "green", 1),
        ]
        assert all(re.fullmatch(r"opt_[0-9a-hjkmnp-tv-z]{6}", o["id"]) for o in stored["options"])
    elif type_ == "number":
        assert stored == {"decimal_places": 2, "unit": "kg"}
    else:
        assert stored == SETTINGS[type_]


# AC2 (CF-03, CSP-01): settings that do not fit the type, an option with an ID on create, a free
# CSS colour and a decimal place count over 6 are refused, and nothing is written
@pytest.mark.parametrize(
    ("type_", "settings"),
    [
        ("text", {"options": OPTIONS}),
        ("single_select", {"options": [{"id": "opt_aaaaaa", "label": "A", "colour": "red"}]}),
        ("single_select", {"options": [{"label": "A", "colour": "#ff0000"}]}),
        ("number", {"decimal_places": 7}),
        ("person", {"cardinality": "many"}),
    ],
    ids=["options-on-text", "option-id", "css-colour", "decimals", "cardinality"],
)
async def test_cf03_settings_refused(
    app: FastAPI, world: World, type_: str, settings: dict[str, Any]
) -> None:
    admin = await world.browser(app, "admin")
    result = await create_field(admin, "Bad", type_, settings=settings)
    assert (result.status, result.json()) == (422, SETTINGS_NOT_VALID)
    assert await definitions(world.engine) == []


# AC2 (CF-05, DEC-52.11, CF-06): no task field is required at creation, and a project custom field
# has no "show on cards" flag (the project chooses its card fields)
async def test_cf05_cf06_flags_refused(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    required = await create_field(admin, "Req", required_on_create=True)
    on_cards = await create_field(admin, "Cards", project=INTRANET, show_on_cards=True)
    assert [(r.status, r.json()) for r in (required, on_cards)] == [(422, SETTINGS_NOT_VALID)] * 2
    assert await definitions(world.engine) == []


# AC2 (spec 065 section f, CF-02): another record type gets 422 `record_type_not_available`, for
# the list and for the create. A project custom field on the project record is refused too.
@pytest.mark.parametrize("record_type", ["project", "risk_issue"])
async def test_cf02_record_type_not_available(app: FastAPI, world: World, record_type: str) -> None:
    admin = await world.browser(app, "admin")
    listed = await list_fields(admin, f"record_type={record_type}")
    created = await create_field(admin, "Other", record_type=record_type)
    on_project = await create_field(admin, "Other", project=INTRANET, record_type=record_type)
    assert [(r.status, r.json()) for r in (listed, created, on_project)] == [
        (422, RECORD_TYPE_NOT_AVAILABLE)
    ] * 3
    assert await definitions(world.engine) == []


# AC2 (AT-54, CF-02): the owner's project custom field appears only with its project. The list
# holds the organisation fields first, then the project's fields, each in display order
async def test_at54_project_field_only_in_its_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    await new_field(admin, "Org A")
    await new_field(admin, "Org B")
    project_field = await new_field(owner, "Intranet only", project=INTRANET)
    assert (project_field["tier"], project_field["project_id"]) == ("project", str(INTRANET))
    intranet = (await list_fields(owner, f"record_type=task&project_id={INTRANET}")).json()
    research = (await list_fields(owner, f"record_type=task&project_id={RESEARCH}")).json()
    plain = (await list_fields(owner)).json()
    assert _labels(intranet) == ["Org A", "Org B", "Intranet only"]
    assert _labels(research) == ["Org A", "Org B"]
    assert (_labels(plain), plain["card_field_keys"]) == (["Org A", "Org B"], None)
    assert intranet["card_field_keys"] == []


# AC2 (AT-54, CF-04): the key never changes. A body that names the key, the tier or the type is
# refused, and a label, help text and display order change keeps the key
async def test_at54_key_is_immutable(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    for body in ({"key": "f_aaaaaa"}, {"tier": "project"}, {"type": "long_text"}):
        result = await edit_field(admin, created["id"], body)
        assert result.status == 422, body
    changed = await edit_field(
        admin, created["id"], {"label": "Urgency", "help_text": "New", "display_order": 7}
    )
    assert changed.status == 200, changed.body
    assert (changed.json()["key"], changed.json()["revision"]) == (created["key"], 2)
    assert changed.header("etag") == '"2"'


# AC2 (AC-25 rule 4, AC-23 rule 9): a Portfolio viewer gets no task field definition. The list is
# empty and a field read is the answer of a missing record
async def test_ac25_viewer_gets_no_task_fields(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    viewer = await world.browser(app, "viewer")
    listed = await list_fields(viewer, f"record_type=task&project_id={INTRANET}")
    assert listed.json() == {"items": [], "card_field_keys": None}
    read = await read_field(viewer, created["id"])
    assert (read.status, read.json()) == (404, NOT_FOUND)


# ---- AC3: authority (AT-70, AT-71, AT-72) ----


# AC3 (AT-70, AC-23): a Contributor, a project owner and a Portfolio viewer try every change of an
# organisation field by direct API requests. Every request is denied and nothing changes
@pytest.mark.parametrize("name", ["contributor", "owner", "viewer"])
async def test_at70_organisation_field_denied(app: FastAPI, world: World, name: str) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    project_field = await new_field(admin, "Project", project=INTRANET)
    before = await definitions(world.engine)
    browser = await world.browser(app, name)
    results = [
        await create_field(browser, "Mine"),
        await edit_field(browser, created["id"], {"label": "X"}),
        await edit_field(browser, created["id"], {"contributors_only": True}),
        await act(browser, created["id"], "retire"),
        await act(browser, created["id"], "restore"),
        await promote(browser, project_field["id"]),
    ]
    assert all(result.status in (403, 404) for result in results), [r.body for r in results]
    assert await definitions(world.engine) == before


# AC3 (AT-70, AT-60, AC-23 rule 7): the administrator succeeds, and each change appears in the
# administrator audit, which the audit route returns newest first
async def test_at70_at60_administrator_changes_are_audited(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    field_id = created["id"]
    assert (await edit_field(admin, field_id, {"contributors_only": True})).status == 200
    assert (await act(admin, field_id, "retire")).status == 200
    assert (await act(admin, field_id, "restore")).status == 200
    page = (await audit(admin, f"field_id={field_id}")).json()
    assert [item["action"] for item in page["items"]] == [
        "field.restored",
        "field.retired",
        "field.changed",
        "field.created",
    ]
    change = page["items"][2]["details"]
    assert change["changes"] == {"contributors_only": {"before": False, "after": True}}
    assert change["key"] == created["key"]
    base = {
        "field_id": field_id,
        "key": created["key"],
        "tier": "organisation",
        "record_type": "task",
        "project_id": None,
    }
    assert [item["details"] for item in page["items"][:2]] == [base, base]
    made = page["items"][3]["details"]
    assert (made["field_id"], made["label"], made["type"], made["settings"]) == (
        field_id,
        "Priority",
        "text",
        {},
    )
    assert all(item["operator_account"] == f"api:{world.users['admin']}" for item in page["items"])
    assert page["next_cursor"] is None


# AC3 (AT-71, AC-24): the owner and an administrator create, change, retire and restore a
# project custom field. A non-owner Contributor with project access is denied
async def test_at71_project_field_authority(app: FastAPI, world: World) -> None:
    for name in ("owner", "admin"):
        browser = await world.browser(app, name)
        created = await new_field(browser, f"By {name}", project=INTRANET)
        changed = await edit_field(browser, created["id"], {"label": f"Changed by {name}"})
        assert changed.status == 200, changed.body
        assert (await act(browser, created["id"], "retire")).json()["state"] == "retired"
        assert (await act(browser, created["id"], "restore")).json()["state"] == "active"
    contributor = await world.browser(app, "contributor")
    owner_field = (await definitions(world.engine))[0]
    results = [
        await create_field(contributor, "Denied", project=INTRANET),
        await edit_field(contributor, owner_field["id"], {"label": "X"}, if_match=3),
        await act(contributor, owner_field["id"], "retire"),
    ]
    assert [(r.status, r.json()) for r in results] == [(403, FORBIDDEN)] * 3


# AC3 (AT-71, AC-04, AC-24 rule 3): a former owner who is now a Portfolio viewer is denied, and a
# suspended owner has no session
@pytest.mark.parametrize("change", ["viewer", "suspended"])
async def test_at71_former_owner_denied(app: FastAPI, world: World, change: str) -> None:
    owner = await world.browser(app, "owner")
    created = await new_field(owner, "Owned", project=INTRANET)
    if change == "viewer":
        await _set_role(world, "owner", Role.PORTFOLIO_VIEWER)
    else:
        await run(
            world.engine,
            'UPDATE "user" SET suspended = true WHERE id = :id',
            id=world.users["owner"],
        )
    # A new session for each request: a 401 clears the cookie of its browser.
    results = [
        await create_field(await world.browser(app, "owner"), "Again", project=INTRANET),
        await edit_field(await world.browser(app, "owner"), created["id"], {"label": "X"}),
        await act(await world.browser(app, "owner"), created["id"], "retire"),
    ]
    assert all(r.status in (401, 403, 404) for r in results), [r.body for r in results]
    assert [d["label"] for d in await definitions(world.engine)] == ["Owned"]


# AC3 (AT-72, AC-24 rule 6): an ungranted Contributor gets the answer of a missing record for the
# definitions of a restricted project and for each of its fields. A known and an unknown ID get
# the same answer, and no label, help text or option appears
async def test_at72_hidden_project_definitions(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    secret = await new_field(
        owner,
        "Secret label",
        "single_select",
        project=RESEARCH,
        help_text="Secret help",
        settings={"options": [{"label": "Secret option", "colour": "red"}]},
    )
    stranger = await world.browser(app, "stranger")
    unknown_project, unknown_field = uuid.uuid7(), uuid.uuid7()
    for project, field_id in ((RESEARCH, secret["id"]), (unknown_project, unknown_field)):
        results = [
            await list_fields(stranger, f"record_type=task&project_id={project}"),
            await read_field(stranger, field_id),
            await edit_field(stranger, field_id, {"label": "X"}),
            await act(stranger, field_id, "retire"),
            await preview(stranger, field_id),
            await create_field(stranger, "Mine", project=project),
            await card_fields(stranger, project, [secret["key"]]),
        ]
        assert [(r.status, r.json()) for r in results] == [(404, NOT_FOUND)] * 7
        for result in results:
            assert b"Secret" not in result.body


# AC3 (AC-24 rule 9, LIF-02, LIF-03): an archived project blocks definition changes and card
# fields. A Closed project that is not archived allows them
async def test_ac24_rule9_archived_project(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    blocked = await create_field(admin, "Archived", project=OLD_PILOT)
    assert (blocked.status, blocked.json()) == (403, FORBIDDEN)
    put = await card_fields(admin, OLD_PILOT, [])
    assert (put.status, put.json()) == (403, FORBIDDEN)
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :id",
        id=INTRANET,
    )
    owner = await world.browser(app, "owner")
    assert (await create_field(owner, "Closed", project=INTRANET)).status == 201


# ---- AC4: edits and options (CF-09, CF-10) ----


# AC4 (CON-01): a stale If-Match gets 409 with the current field. No If-Match gets 428
async def test_con01_stale_and_missing_if_match(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    await edit_field(admin, created["id"], {"label": "First"})
    stale = await edit_field(admin, created["id"], {"label": "Second"}, if_match=1)
    assert stale.status == 409
    assert (stale.json()["type"], stale.json()["current"]["label"]) == (
        "revision_conflict",
        "First",
    )
    missing = await edit_field(admin, created["id"], {"label": "Third"}, if_match=None)
    assert missing.status == 428


# AC4 (CF-10, spec 065 section f): an edit adds, renames, recolours and orders options. The IDs
# stay. Leaving out an existing option is refused: removal needs a mapping (I3-19)
async def test_cf10_option_edits(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin, "Stage", "single_select", settings={"options": OPTIONS})
    high, low = created["settings"]["options"]
    options = [
        {"id": low["id"], "label": "Lower", "colour": "blue"},
        {"label": "Middle", "colour": "yellow"},
        {"id": high["id"], "label": "High", "colour": "red"},
    ]
    result = await edit_field(admin, created["id"], {"settings": {"options": options}})
    assert result.status == 200, result.body
    stored = result.json()["settings"]["options"]
    assert [(o["label"], o["colour"], o["order"]) for o in stored] == [
        ("Lower", "blue", 0),
        ("Middle", "yellow", 1),
        ("High", "red", 2),
    ]
    assert (stored[0]["id"], stored[2]["id"]) == (low["id"], high["id"])
    removal = await edit_field(admin, created["id"], {"settings": {"options": options[:2]}}, 2)
    assert (removal.status, removal.json()) == (422, OPTION_REMOVAL_NOT_ALLOWED)
    unknown = [*options, {"id": "opt_zzzzzz", "label": "Ghost", "colour": "red"}]
    forged = await edit_field(admin, created["id"], {"settings": {"options": unknown}}, 2)
    assert (forged.status, forged.json()) == (422, SETTINGS_NOT_VALID)


# AC4 (CF-10, CF-16): a person field keeps its cardinality in an edit. Single to multiple is a
# CF-10 conversion (I3-19). A null label is refused
async def test_cf10_cardinality_and_null_label(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin, "Reviewer", "person", settings={"cardinality": "single"})
    result = await edit_field(admin, created["id"], {"settings": {"cardinality": "multiple"}})
    assert (result.status, result.json()) == (422, SETTINGS_NOT_VALID)
    assert (await edit_field(admin, created["id"], {"label": None})).status == 422
    cleared = await edit_field(admin, created["id"], {"help_text": None})
    assert (cleared.status, cleared.json()["revision"]) == (200, 1)  # nothing changed


# ---- AC5: retire, restore and limits (AT-57, AT-59, CF-09, CF-11) ----


# AC5 (AT-57, CF-09): a retired field leaves the active list and keeps its stored values. Only its
# defining authority lists it with state=retired. A restore shows it again with the same values
async def test_at57_retire_and_restore(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_field(owner, "Phase", project=INTRANET)
    task = await new_task(owner, project=INTRANET)
    sql = (
        "UPDATE task SET custom_values = jsonb_build_object(CAST(:k AS text), 'Alpha')"
        " WHERE id = :id"
    )
    await run(world.engine, sql, k=created["key"], id=task["id"])
    retired = await act(owner, created["id"], "retire")
    assert (retired.status, retired.json()["state"], retired.json()["revision"]) == (
        200,
        "retired",
        2,
    )
    query = f"record_type=task&project_id={INTRANET}"
    assert _labels((await list_fields(owner, query)).json()) == []
    assert _labels((await list_fields(owner, query + "&state=retired")).json()) == ["Phase"]
    contributor = await world.browser(app, "contributor")
    assert _labels((await list_fields(contributor, query + "&state=retired")).json()) == []
    assert (await read_field(contributor, created["id"])).status == 404
    stored = "SELECT custom_values ->> CAST(:k AS text) FROM task WHERE id = :id"
    assert await value(world.engine, stored, k=created["key"], id=task["id"]) == "Alpha"
    restored = await act(owner, created["id"], "restore")
    assert (restored.status, restored.json()["state"]) == (200, "active")
    assert _labels((await list_fields(contributor, query)).json()) == ["Phase"]
    assert await value(world.engine, stored, k=created["key"], id=task["id"]) == "Alpha"
    assert len(await definitions(world.engine)) == 1  # never deleted


# AC5 (AT-59, CF-11): the 51st active organisation field is refused. Retired fields do not count
async def test_at59_organisation_limit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    await insert_fields(world.engine, world.users["admin"], 49)
    await insert_fields(world.engine, world.users["admin"], 5, state="retired", start=100)
    fiftieth = await create_field(admin, "Fiftieth")
    assert fiftieth.status == 201, fiftieth.body
    assert fiftieth.json()["display_order"] == 105  # after every member of the set
    over = await create_field(admin, "Fifty-first")
    assert (over.status, over.json()) == (409, FIELD_LIMIT_REACHED)


# AC5 (AT-59, CF-11): the 31st active project custom field of one project is refused. Another
# project has its own limit
async def test_at59_project_limit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await insert_fields(world.engine, world.users["owner"], 30, project=INTRANET)
    over = await create_field(owner, "Thirty-first", project=INTRANET)
    assert (over.status, over.json()) == (409, FIELD_LIMIT_REACHED)
    assert (await create_field(owner, "Other project", project=RESEARCH)).status == 201


# AC5 (AT-59, CF-11): the 101st option of a select field is refused, at create and in an edit
async def test_at59_option_limit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    options = [{"label": f"O{n}", "colour": "grey"} for n in range(101)]
    over = await create_field(admin, "Many", "multi_select", settings={"options": options})
    assert (over.status, over.json()) == (422, SETTINGS_NOT_VALID)
    created = await new_field(admin, "Many", "multi_select", settings={"options": options[:100]})
    kept = created["settings"]["options"]
    edited = await edit_field(
        admin, created["id"], {"settings": {"options": [*kept, options[100]]}}
    )
    assert (edited.status, edited.json()) == (422, SETTINGS_NOT_VALID)


# AC5 (AT-59, CF-11): a restore at the limit is refused, and the field stays retired
async def test_at59_restore_at_limit(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    await act(admin, created["id"], "retire")
    await insert_fields(world.engine, world.users["admin"], 50)
    result = await act(admin, created["id"], "restore")
    assert (result.status, result.json()) == (409, FIELD_LIMIT_REACHED)
    assert (await read_field(admin, created["id"])).json()["state"] == "retired"


# AC5 adversarial (CF-11, spec 065 section f): two concurrent creates at 49 active organisation
# fields. The advisory lock of the set lets exactly one pass
async def test_at59_concurrent_creates_at_limit(app: FastAPI, world: World) -> None:
    await insert_fields(world.engine, world.users["admin"], 49)
    first, second = await world.browser(app, "admin"), await world.browser(app, "admin")
    results = await asyncio.gather(create_field(first, "A"), create_field(second, "B"))
    assert sorted(r.status for r in results) == [201, 409]
    count = "SELECT count(*) FROM field_definition WHERE state = 'active'"
    assert await value(world.engine, count) == 50


# AC5 adversarial (ARCHITECTURE.md 5.2): a key collision retries the generation
async def test_key_collision_retries(
    app: FastAPI, world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = await world.browser(app, "admin")
    taken = await new_field(admin, "Taken")
    suffixes = iter([taken["key"][2:], "zz0zz0"])
    monkeypatch.setattr(field_service, "new_suffix", lambda: next(suffixes))
    created = await new_field(admin, "Second")
    assert created["key"] == "f_zz0zz0"


# ---- AC6: promotion and card fields (CF-14, CF-06) ----


# AC6 (CF-14, AC-24 rule 10, AT-61 promotion part): the preview states the organisation-wide
# visibility. The promotion keeps the key and the stored values. The key leaves the card fields
# and "show on cards" starts off
async def test_cf14_promotion(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_field(owner, "Shared", project=INTRANET)
    assert (await card_fields(owner, INTRANET, [created["key"]])).status == 200
    task = await new_task(owner, project=INTRANET)
    sql = (
        "UPDATE task SET custom_values = jsonb_build_object(CAST(:k AS text), 'Kept')"
        " WHERE id = :id"
    )
    await run(world.engine, sql, k=created["key"], id=task["id"])
    admin = await world.browser(app, "admin")
    shown = (await preview(admin, created["id"])).json()
    assert "visible across the organisation" in shown["statement"]
    assert (shown["limit_reached"], shown["field"]["revision"]) == (False, 1)
    result = await promote(admin, created["id"], if_match=shown["field"]["revision"])
    assert result.status == 200, result.body
    body = result.json()
    assert (body["tier"], body["project_id"], body["key"], body["show_on_cards"]) == (
        "organisation",
        None,
        created["key"],
        False,
    )
    assert await card_keys(world.engine, INTRANET) == []
    stored = "SELECT custom_values ->> CAST(:k AS text) FROM task WHERE id = :id"
    assert await value(world.engine, stored, k=created["key"], id=task["id"]) == "Kept"
    research = (await list_fields(owner, f"record_type=task&project_id={RESEARCH}")).json()
    assert _labels(research) == ["Shared"]
    # AT-60, CF-12: one `field.promoted` row. It names the field as it was before the promotion.
    rows = [r for r in await audit_rows(world.engine) if r["action"] == "field.promoted"]
    assert [row["details"] for row in rows] == [
        {
            "field_id": created["id"],
            "key": created["key"],
            "tier": "project",
            "record_type": "task",
            "project_id": str(INTRANET),
        }
    ]


# AC6 (CF-14, spec 065 section f): a change after the preview gives 409 `revision_conflict`
# with the current field. An organisation field and a retired field cannot be promoted. The
# owner cannot promote (AC-23 rule 4)
async def test_cf14_promotion_refusals(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_field(owner, "Shared", project=INTRANET)
    await edit_field(owner, created["id"], {"label": "Renamed"})
    stale = await promote(admin, created["id"], if_match=1)
    assert (stale.status, stale.json()["current"]["label"]) == (409, "Renamed")
    denied = await promote(owner, created["id"], if_match=2)
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    shown = await preview(owner, created["id"])
    assert (shown.status, shown.json()) == (403, FORBIDDEN)
    organisation = await new_field(admin, "Org")
    assert (await promote(admin, organisation["id"])).json() == NOT_PROMOTABLE
    assert (await preview(admin, organisation["id"])).json() == NOT_PROMOTABLE
    await act(owner, created["id"], "retire")
    assert (await promote(admin, created["id"], if_match=3)).json() == NOT_PROMOTABLE


# AC6 (CF-11, CF-14): the server refuses a promotion when the organisation fields are at their
# limit. The preview says so
async def test_cf14_promotion_at_limit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_field(owner, "Shared", project=INTRANET)
    await insert_fields(world.engine, world.users["admin"], 50)
    assert (await preview(admin, created["id"])).json()["limit_reached"] is True
    result = await promote(admin, created["id"])
    assert (result.status, result.json()) == (409, FIELD_LIMIT_REACHED)


# AC6 (CF-06, AC-24 rule 2): the owner chooses the card fields in order. The list returns them
async def test_cf06_card_fields(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    first = await new_field(owner, "First", project=INTRANET)
    second = await new_field(owner, "Second", project=INTRANET)
    keys = [second["key"], first["key"]]
    result = await card_fields(owner, INTRANET, keys)
    assert (result.status, result.json()) == (200, {"project_id": str(INTRANET), "keys": keys})
    assert (await card_fields(owner, INTRANET, keys)).status == 200  # no change, no audit row
    listed = (await list_fields(owner, f"record_type=task&project_id={INTRANET}")).json()
    assert listed["card_field_keys"] == keys
    await act(owner, first["id"], "retire")  # CF-09: absent from cards, kept for a restore
    listed = (await list_fields(owner, f"record_type=task&project_id={INTRANET}")).json()
    assert listed["card_field_keys"] == [second["key"]]
    assert await card_keys(world.engine, INTRANET) == keys
    contributor = await world.browser(app, "contributor")
    denied = await card_fields(contributor, INTRANET, [])
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
    # AT-60, CF-12: one `project.card_fields_changed` row with the lists before and after. The
    # repeated request above changed nothing and wrote no row.
    rows = [
        r for r in await audit_rows(world.engine) if r["action"] == "project.card_fields_changed"
    ]
    assert [row["details"] for row in rows] == [
        {"project_id": str(INTRANET), "before": [], "after": keys}
    ]


# AC6 adversarial (AC-25 rule 17): an unknown key, a retired key, an organisation key and a key of
# another project get the same answer, which names only the sent key
async def test_cf06_card_field_keys_not_available(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    retired = await new_field(owner, "Retired", project=INTRANET)
    await act(owner, retired["id"], "retire")
    other = await new_field(owner, "Hidden other", project=RESEARCH)
    organisation = await new_field(admin, "Org")
    for key in ("f_000000", retired["key"], other["key"], organisation["key"]):
        result = await card_fields(owner, INTRANET, [key])
        assert (result.status, result.json()) == (422, key_not_available(key))
    active = await new_field(owner, "Active", project=INTRANET)
    twice = await card_fields(owner, INTRANET, [active["key"], active["key"]])
    assert (twice.status, twice.json()) == (422, SETTINGS_NOT_VALID)
    assert await card_keys(world.engine, INTRANET) == []


# ---- AC7: the disclosure revision and the audit route (AT-78, AT-60, ACT-01) ----


# AC7 (AT-78, AC-25 rule 20): setting and clearing `contributors_only`, a retirement, a
# restoration and a promotion each bump the disclosure revision once, with `access.changed`.
# A label, flag or card field change does not. Packet 102: a card field change writes one
# `column.changed` instead (spec 065 section f).
async def test_at78_revision_bumps(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin, "Org", show_on_cards=True)
    project_field = await new_field(admin, "Project", project=INTRANET)
    steps = [
        (create_field(admin, "No bump"), 0, 0),
        (edit_field(admin, created["id"], {"contributors_only": True}, 1), 1, 0),
        (edit_field(admin, created["id"], {"contributors_only": False}, 2), 1, 0),
        (edit_field(admin, created["id"], {"contributors_only": False}, 3), 0, 0),
        (edit_field(admin, created["id"], {"label": "L", "show_on_cards": False}, 3), 0, 1),
        (act(admin, created["id"], "retire"), 1, 0),
        (act(admin, created["id"], "retire"), 0, 0),
        (act(admin, created["id"], "restore"), 1, 0),
        (card_fields(admin, INTRANET, [project_field["key"]]), 0, 1),
        (promote(admin, project_field["id"], 1), 1, 1),
    ]
    for call, bumps, boards in steps:
        before, pos = await revision(world.engine), await highest_pos(world.engine)
        result = await call
        assert result.status in (200, 201), result.body
        assert await revision(world.engine) == before + bumps
        expected = ["column.changed"] * boards + ["access.changed"] * bumps
        assert await types_after(world.engine, pos) == expected


# AC7 (ACT-01): only an administrator reads the audit. Exactly one filter is required. The
# cursor pages newest first, and a task filter finds the comment hide rows too
async def test_audit_route(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    created = await new_field(admin)
    for revision_before, label in enumerate(("One", "Two", "Three"), start=1):
        await edit_field(admin, created["id"], {"label": label}, revision_before)
    first = (await audit(admin, f"field_id={created['id']}&limit=2")).json()
    assert [i["details"]["changes"]["label"]["after"] for i in first["items"]] == ["Three", "Two"]
    query = f"field_id={created['id']}&limit=2&cursor={first['next_cursor']}"
    second = (await audit(admin, query)).json()
    assert [i["action"] for i in second["items"]] == ["field.changed", "field.created"]
    assert second["next_cursor"] is None
    for name in ("owner", "contributor", "viewer"):
        browser = await world.browser(app, name)
        denied = await audit(browser, f"field_id={created['id']}")
        assert (denied.status, denied.json()) == (403, FORBIDDEN)
    for query in ("", f"field_id={created['id']}&task_id={uuid.uuid7()}"):
        refused = await audit(admin, query)
        assert (refused.status, refused.json()["type"]) == (422, "audit_filter_required")
    other = await audit(admin, f"field_id={uuid.uuid7()}&cursor={first['next_cursor']}")
    assert other.status == 400
    assert len(await audit_rows(world.engine)) == 4


# ---- Round 2: reorder, archived project, retired edit, settings merge, audit by task ----


# AC4 (spec 065 section f, brief item 2): a reorder is a `PATCH` of `display_order`. The list
# follows the new order. The revision rises and the audit row names the change
async def test_reorder_by_display_order(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    first = await new_field(admin, "First")
    await new_field(admin, "Second")
    assert _labels((await list_fields(admin)).json()) == ["First", "Second"]
    moved = await edit_field(admin, first["id"], {"display_order": 5})
    assert (moved.status, moved.json()["display_order"], moved.json()["revision"]) == (200, 5, 2)
    assert _labels((await list_fields(admin)).json()) == ["Second", "First"]
    page = (await audit(admin, f"field_id={first['id']}")).json()
    assert page["items"][0]["details"]["changes"] == {"display_order": {"before": 0, "after": 5}}


# AC3 (AC-24 rule 9, LIF-02): on an archived project, an edit, a retirement, a restoration, a
# promotion and its preview of a project custom field are refused, also for an administrator
# and for the owner. Nothing changes
async def test_ac24_rule9_archived_project_field_changes(app: FastAPI, world: World) -> None:
    sql = (
        "INSERT INTO field_definition (id, key, tier, record_type, project_id, label, type,"
        " display_order, state, created_by, updated_by)"
        " VALUES (:id, :key, 'project', 'task', :p, 'Archived', 'text', 0, :state, :u, :u)"
    )
    active, retired = uuid.uuid7(), uuid.uuid7()
    for field_id, key, state in ((active, "f_0000a1", "active"), (retired, "f_0000a2", "retired")):
        await run(
            world.engine,
            sql,
            id=field_id,
            key=key,
            p=OLD_PILOT,
            state=state,
            u=world.users["admin"],
        )
    before = await definitions(world.engine)
    for name in ("admin", "contributor"):  # "contributor" owns Old pilot
        browser = await world.browser(app, name)
        results = [
            await edit_field(browser, active, {"label": "X"}),
            await act(browser, active, "retire"),
            await act(browser, retired, "restore"),
        ]
        assert [(r.status, r.json()) for r in results] == [(403, FORBIDDEN)] * 3, name
    admin = await world.browser(app, "admin")
    for result in (await promote(admin, active), await preview(admin, active)):
        assert (result.status, result.json()) == (403, FORBIDDEN)
    assert await definitions(world.engine) == before
    # The defining authority still reads the retired field (01 section 6.2, AC-24 rule 9).
    assert (await read_field(admin, retired)).json()["state"] == "retired"
    query = f"record_type=task&project_id={OLD_PILOT}&state=retired"
    assert _labels((await list_fields(admin, query)).json()) == ["Archived"]


# AC4 (CF-09): labels can change at any time, so the defining authority edits a retired field.
# It stays retired. Another Contributor cannot read it, so the edit gets 404 (AC-25 rule 9)
async def test_cf09_retired_field_edit(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_field(owner, "Old name", project=INTRANET)
    await act(owner, created["id"], "retire")
    contributor = await world.browser(app, "contributor")
    hidden = await edit_field(contributor, created["id"], {"label": "X"}, 2)
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    edited = await edit_field(owner, created["id"], {"label": "New name"}, 2)
    assert edited.status == 200, edited.body
    body = edited.json()
    assert (body["label"], body["state"], body["revision"]) == ("New name", "retired", 3)


# AC4 (round 2): an edit of `settings` changes only the named keys. `unit: null` clears the unit
# and keeps the decimal places. The audit row holds the settings before and after
async def test_settings_edit_changes_named_keys(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    settings = {"decimal_places": 2, "unit": "kg"}
    created = await new_field(admin, "Weight", "number", settings=settings)
    unit = await edit_field(admin, created["id"], {"settings": {"unit": "g"}})
    assert unit.json()["settings"] == {"decimal_places": 2, "unit": "g"}
    places = await edit_field(admin, created["id"], {"settings": {"decimal_places": 3}}, 2)
    assert places.json()["settings"] == {"decimal_places": 3, "unit": "g"}
    cleared = await edit_field(admin, created["id"], {"settings": {"unit": None}}, 3)
    assert cleared.json()["settings"] == {"decimal_places": 3, "unit": None}
    unchanged = await edit_field(admin, created["id"], {"settings": {}}, 4)
    assert (unchanged.json()["revision"], unchanged.json()["settings"]) == (
        4,
        cleared.json()["settings"],
    )
    page = (await audit(admin, f"field_id={created['id']}")).json()
    assert page["items"][0]["details"]["changes"] == {
        "settings": {
            "before": {"decimal_places": 3, "unit": "g"},
            "after": {"decimal_places": 3, "unit": None},
        }
    }
    person = await new_field(admin, "Reviewer", "person", settings={"cardinality": "multiple"})
    kept = await edit_field(admin, person["id"], {"settings": {}})
    assert kept.json()["settings"] == {"cardinality": "multiple"}


# AC7 (ACT-01, spec 065 section d): the task filter returns the audit rows of that task only,
# for example the comment hide rows of packet 077
async def test_audit_route_task_filter(app: FastAPI, world: World) -> None:
    enable_comments(app)
    admin = await world.browser(app, "admin")
    first = await new_task(admin, project=INTRANET, title="First")
    second = await new_task(admin, project=INTRANET, title="Second")
    comments = [await new_comment(admin, task["id"]) for task in (first, second)]
    for comment in comments:
        assert (await moderate(admin, comment["id"], "hide")).status == 200
    page = (await audit(admin, f"task_id={first['id']}")).json()
    assert [(i["action"], i["details"]) for i in page["items"]] == [
        ("comment.hidden", {"comment_id": comments[0]["id"], "task_id": first["id"]})
    ]
    assert page["next_cursor"] is None
    contributor = await world.browser(app, "contributor")
    denied = await audit(contributor, f"task_id={first['id']}")
    assert (denied.status, denied.json()) == (403, FORBIDDEN)
