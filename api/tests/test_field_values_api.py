"""Custom field values on tasks -- packet 086 AC1 to AC4.

Spec 065 section f. CF-03, CF-05 (DEC-52.11), CF-06, CF-07, CF-09, CF-11, CF-12 (C, tasks).
AC-25 rules 16 to 18 (C). AT-37 (P, value boundaries), AT-55 (tasks), AT-56 (tasks and display),
AT-60 (values), AT-73, AT-75, AT-79 (task, values and activity) and AT-99 (no notifications).
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World, run, value
from detail_support import (
    INTRANET,
    PLATFORM,
    PRIVATE,
    RESEARCH,
    assign,
    new_task,
    notifications,
    patch_task,
    read_task,
)
from field_support import act, key_not_available
from outbox_support import highest_pos, outbox_after
from task_support import FORBIDDEN, NOT_FOUND, create_task, post
from value_support import (
    VALUE_KEYS,
    field,
    option,
    person_not_available,
    revisions,
    set_values,
    shown_values,
    stored,
    value_entries,
    value_not_valid,
)

LIMIT = 10**15


# ---- AC1: the type registry (CF-03, CF-11, AT-37, AT-55) ----


# AC1 (CF-11, AT-55, AT-37): a value at each limit is stored exactly as sent, with the encoding of
# ARCHITECTURE.md 5.2
@pytest.mark.parametrize(
    ("type_", "sent"),
    [
        ("text", "t" * 500),
        ("long_text", "l" * 10_000),
        ("url", "https://example.org/" + "u" * 1_980),
        ("url", "http://example.org/a?b=c"),
        ("number", LIMIT),
        ("number", -LIMIT),
        ("number", 1.123456),
        ("number", 0),
        ("date", "2027-02-28"),
        ("checkbox", False),
        ("checkbox", True),
    ],
)
async def test_at55_value_at_limit_stored(
    app: FastAPI, world: World, type_: str, sent: Any
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    definition = await field(admin, type_)
    task = await new_task(owner)
    result = await set_values(owner, task["id"], {definition["key"]: sent})
    assert result.status == 200, result.body
    assert await stored(world.engine, task["id"]) == {definition["key"]: sent}
    shown = {item["key"]: item["value"] for item in result.json()["custom_fields"]}
    assert shown[definition["key"]] == sent


# AC1 (CF-11, AT-37 "no silent truncation"): a value over a limit or of a wrong form is refused.
# The answer names the key and the label. Nothing changes: no value, no revision, no activity.
@pytest.mark.parametrize(
    ("type_", "sent"),
    [
        ("text", "t" * 501),
        ("text", ""),
        ("text", 5),
        ("long_text", "l" * 10_001),
        ("url", "https://example.org/" + "u" * 1_981),
        ("url", "ftp://example.org/file"),
        ("url", "javascript:alert(1)"),
        ("url", "https://"),
        ("number", LIMIT + 1),
        ("number", 1.1234567),
        ("number", "5"),
        ("number", True),
        ("date", "2027-02-30"),
        ("date", "27-02-01"),
        ("date", "2027-02-01T00:00:00"),
        ("date", "2027-W05-1"),
        ("date", "20270105"),
        ("date", "2027-1-05"),
        ("url", "https://@"),
        ("url", "https://exa mple.org"),
        ("url", "https://example.org/\tpath"),
        ("url", "https://example.org/\x7f"),
        ("url", "https://example.org/\u0085"),
        ("checkbox", "true"),
        ("checkbox", 1),
        ("single_select", "opt_zzzzzz"),
        ("single_select", ["High"]),
        ("multi_select", []),
        ("multi_select", "opt_zzzzzz"),
    ],
)
async def test_at37_value_refused_without_truncation(
    app: FastAPI, world: World, type_: str, sent: Any
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    definition = await field(admin, type_, label=f"Label {type_}")
    task = await new_task(owner)
    result = await set_values(owner, task["id"], {definition["key"]: sent})
    assert (result.status, result.json()) == (
        422,
        value_not_valid(definition["key"], f"Label {type_}"),
    )
    assert await stored(world.engine, task["id"]) == {}
    assert await revisions(world.engine, task["id"]) == (1, 1)
    assert await value_entries(owner, task["id"]) == []


# AC1 (CF-03, ARCHITECTURE.md 5.2): select values are option IDs. A multi-select keeps the order
# that the request sent. A duplicate option and an option of another field are refused.
async def test_cf03_select_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    single, multi = await field(admin, "single_select"), await field(admin, "multi_select")
    high, low = option(multi, "High"), option(multi, "Low")
    task = await new_task(owner)
    other_field = option(single, "High")
    for refused in ([high, high], [high, other_field]):
        result = await set_values(owner, task["id"], {multi["key"]: refused})
        assert (result.status, result.json()) == (
            422,
            value_not_valid(multi["key"], "multi_select"),
        )
    values = {single["key"]: other_field, multi["key"]: [low, high]}
    result = await set_values(owner, task["id"], values)
    assert result.status == 200, result.body
    assert await stored(world.engine, task["id"]) == values


# AC1 (spec 065 section f, I3-13): every person value is refused with its own answer until the
# person fields packet lands
async def test_person_values_not_available(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    person = await field(admin, "person")
    task = await new_task(owner)
    result = await set_values(owner, task["id"], {person["key"]: [str(world.users["owner"])]})
    assert (result.status, result.json()) == (422, person_not_available(person["key"]))
    assert await stored(world.engine, task["id"]) == {}


# ---- AC2: writing values (D-05, CON-01, AC-25 rules 16 to 18, AT-73, AT-75) ----


# AC2 (D-05, CON-01, DEC-45.9): a value change is a detail change. Both revisions rise by 1 and the
# answer holds the new ETag. A stale If-Match gets 409 with the current task.
async def test_d05_value_edit_raises_revisions(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    text_field = await field(admin, "text")
    task = await new_task(owner)
    result = await set_values(owner, task["id"], {text_field["key"]: "One"})
    assert result.status == 200, result.body
    assert result.header("etag") == '"2"'
    assert await revisions(world.engine, task["id"]) == (2, 2)
    stale = await set_values(owner, task["id"], {text_field["key"]: "Two"}, revision=1)
    assert stale.status == 409
    assert stale.json()["current"]["custom_fields"][0]["value"] == "One"
    assert await stored(world.engine, task["id"]) == {text_field["key"]: "One"}


# AC2 (spec 065 section f, ARCHITECTURE.md 5.2): only the named keys change. A null clears a key
# (an absent key is empty). An unchanged value writes nothing.
async def test_named_keys_only_and_null_clears(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    first, second = await field(admin, "text", label="First"), await field(admin, "checkbox")
    task = await new_task(owner)
    both = {first["key"]: "Kept", second["key"]: True}
    assert (await set_values(owner, task["id"], both)).status == 200
    assert (await set_values(owner, task["id"], {second["key"]: None}, 2)).status == 200
    assert await stored(world.engine, task["id"]) == {first["key"]: "Kept"}
    same = await set_values(owner, task["id"], {first["key"]: "Kept"}, 3)
    assert same.status == 200
    assert await revisions(world.engine, task["id"]) == (3, 3)
    assert len(await value_entries(owner, task["id"])) == 2
    shown = await shown_values(owner, task["id"])
    assert shown == {first["key"]: "Kept", second["key"]: None}


# AC2 (AT-75, AC-25 rules 16 to 18, spec 065 test guidance I3-12): a valid key and a key of
# another project in one PATCH. Nothing changes, and the answer names only the sent key: no label
# and no project of the other field.
async def test_at75_key_of_another_project(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    admin = await world.browser(app, "admin")
    valid = await field(admin, "text")
    hidden = await field(owner, "text", project=PRIVATE, label="Secret budget line")
    task = await new_task(contributor)
    values = {valid["key"]: "Fine", hidden["key"]: "Leak"}
    result = await set_values(contributor, task["id"], values)
    assert (result.status, result.json()) == (422, key_not_available(hidden["key"]))
    assert "Secret" not in result.body.decode()
    assert await stored(world.engine, task["id"]) == {}
    assert await revisions(world.engine, task["id"]) == (1, 1)


# AC2 (AC-25 rule 17, CF-09): an unknown key, a retired field and a key of another readable project
# get the same answer, which names the sent key
async def test_ac25_unknown_retired_and_other_project_keys(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    retired = await field(admin, "text", label="Retired")
    assert (await act(admin, retired["id"], "retire")).status == 200
    research = await field(owner, "text", project=RESEARCH)
    task = await new_task(owner)
    for key in ("f_zzzzzz", retired["key"], research["key"]):
        result = await set_values(owner, task["id"], {key: "x"})
        assert (result.status, result.json()) == (422, key_not_available(key))
    assert await stored(world.engine, task["id"]) == {}


# AC2 (AC-25 rule 18): one invalid value rejects the whole update, also when the other keys are
# valid and come first
async def test_ac25_one_invalid_value_rejects_all(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    good, bad = await field(admin, "text", label="Good"), await field(admin, "number", label="Bad")
    task = await new_task(owner)
    result = await patch_task(
        owner,
        task["id"],
        {"title": "Renamed", "custom_values": {good["key"]: "x", bad["key"]: "y"}},
    )
    assert (result.status, result.json()) == (422, value_not_valid(bad["key"], "Bad"))
    detail = (await read_task(owner, task["id"])).json()
    assert (detail["title"], detail["detail_revision"]) == ("Detail", 1)
    assert await stored(world.engine, task["id"]) == {}


# AC2 (AC-08, AC-25, AT-73): a Contributor who reads the task writes its values. A Portfolio viewer
# and a Contributor who cannot read the task get the missing-task answer. LIF-03: a Completed
# project refuses value edits with 403.
async def test_at73_value_edit_authority(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    text_field = await field(admin, "text")
    task = await new_task(owner)
    contributor = await world.browser(app, "contributor")
    assert (await set_values(contributor, task["id"], {text_field["key"]: "C"})).status == 200
    viewer = await world.browser(app, "viewer")
    denied = await set_values(viewer, task["id"], {text_field["key"]: "V"}, 2)
    assert (denied.status, denied.json()) == (404, NOT_FOUND)
    private = await new_task(owner, project=PRIVATE)
    hidden = await set_values(contributor, private["id"], {text_field["key"]: "H"})
    assert (hidden.status, hidden.json()) == (404, NOT_FOUND)
    await run(
        world.engine,
        "UPDATE project SET lifecycle_status = 'completed' WHERE id = :id",
        id=INTRANET,
    )
    closed = await set_values(owner, task["id"], {text_field["key"]: "L"}, 2)
    assert (closed.status, closed.json()) == (403, FORBIDDEN)
    assert await stored(world.engine, task["id"]) == {text_field["key"]: "C"}


# AC2 adversarial: a malformed key, more keys than a task can hold and a null `custom_values` are
# refused by the body schema. Nothing is written.
@pytest.mark.parametrize(
    "custom_values",
    [
        {"F_ABCDEF": "x"},
        {"f_abcdef; DROP": "x"},
        {f"f_{n:06x}": "x" for n in range(81)},
        {},
        None,
    ],
    ids=["upper-case", "injection", "too-many-keys", "empty", "null"],
)
async def test_body_schema_refuses(
    app: FastAPI, world: World, custom_values: dict[str, Any] | None
) -> None:
    owner = await world.browser(app, "owner")
    task = await new_task(owner)
    result = await patch_task(owner, task["id"], {"custom_values": custom_values})
    assert result.status == 422
    assert "detail" in result.json()
    assert await stored(world.engine, task["id"]) == {}


# AC2 (AT-99, CF-08, RCF-05, DEC-21): a value change notifies nobody, also an assignee
async def test_at99_value_change_notifies_nobody(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    date_field = await field(admin, "date", label="Due")
    task = await new_task(owner)
    assert (await assign(owner, task["id"], world.users["contributor"])).status == 201
    before = await notifications(world.engine, task["id"])
    detail = (await read_task(owner, task["id"])).json()
    result = await set_values(
        owner, task["id"], {date_field["key"]: "2027-01-15"}, detail["detail_revision"]
    )
    assert result.status == 200, result.body
    assert await notifications(world.engine, task["id"]) == before


# ---- AC3: create with values and the task detail (DEC-52.11, AT-56, CF-06) ----


# AC3 (AT-56 named check, DEC-52.11, KX-06): with both field tiers present, a task is still
# created with the KX-06 inputs alone. It has no values.
async def test_at56_create_with_kx06_inputs_only(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    await field(admin, "text")
    await field(owner, "checkbox", project=INTRANET)
    result = await create_task(owner, PLATFORM, INTRANET, "Quick")
    assert result.status == 201, result.body
    assert await stored(world.engine, result.json()["id"]) == {}


# AC3 (DEC-52.11, AT-55): the create accepts optional values of both tiers. They are checked as in
# an update: a key of another project is refused and no task is written.
async def test_dec52_11_create_with_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    org, project = await field(admin, "text"), await field(owner, "checkbox", project=INTRANET)
    body = {
        "title": "With values",
        "team_id": str(PLATFORM),
        "project_id": str(INTRANET),
        "custom_values": {org["key"]: "Org", project["key"]: True},
    }
    result = await post(owner, "/api/v1/tasks", body)
    assert result.status == 201, result.body
    task_id = result.json()["id"]
    assert await stored(world.engine, task_id) == {org["key"]: "Org", project["key"]: True}
    entries = await value_entries(owner, task_id)
    assert [len(entry["changes"]) for entry in entries] == [1, 1]  # one for each key scope
    operational = {**body, "project_id": None, "title": "Refused"}
    refused = await post(owner, "/api/v1/tasks", operational)
    assert (refused.status, refused.json()) == (422, key_not_available(project["key"]))
    assert await value(world.engine, "SELECT count(*) FROM task WHERE title = 'Refused'") == 0


# AC3 (CF-06, KX-07, AT-56 display): the detail lists every active organisation field, then the
# project custom fields of the task's project, each in display order, with display data. A retired
# field and a field of another project are absent. An absent key shows as null.
async def test_at56_detail_fields_in_order(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    project_field = await field(owner, "single_select", project=INTRANET, label="Stage")
    first, second = await field(admin, "text", label="A"), await field(admin, "number", label="B")
    retired = await field(admin, "text", label="Gone")
    await act(admin, retired["id"], "retire")
    await field(owner, "text", project=RESEARCH, label="Elsewhere")
    task = await new_task(owner)
    detail = (await read_task(owner, task["id"])).json()
    items = detail["custom_fields"]
    assert [item["label"] for item in items] == ["A", "B", "Stage"]
    assert all(set(item) == VALUE_KEYS for item in items)
    assert [item["tier"] for item in items] == ["organisation", "organisation", "project"]
    assert items[2]["settings"] == project_field["settings"]
    assert {item["value"] for item in items} == {None}
    assert first["key"] != second["key"]


# AC3 (AC-25 rules 4 and 8): every reader of the task reads its fields. A Contributor who reads
# the task through a team grant reads the project field value.
async def test_ac25_every_task_reader_reads_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    research = await field(owner, "text", project=RESEARCH)
    task = await new_task(owner, project=RESEARCH)
    assert (await set_values(owner, task["id"], {research["key"]: "R"})).status == 200
    contributor = await world.browser(app, "contributor")
    assert await shown_values(contributor, task["id"]) == {research["key"]: "R"}


# ---- AC4: value activity (CF-12, ACT-01, AC-22, AT-79, AT-60) ----


# AC4 (CF-12, AT-79): one entry with before and after values. Select values show the current
# option labels. Long text records an edit without text. Entries name no value of another scope.
async def test_at79_value_activity(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    select_field = await field(admin, "single_select", label="Priority")
    long_field = await field(admin, "long_text", label="Notes")
    task = await new_task(owner)
    high, low = option(select_field, "High"), option(select_field, "Low")
    await set_values(owner, task["id"], {select_field["key"]: high, long_field["key"]: "Secret"})
    await set_values(owner, task["id"], {select_field["key"]: low}, 2)
    newest, oldest = await value_entries(owner, task["id"])
    assert newest["changes"] == [
        {
            "key": select_field["key"],
            "label": "Priority",
            "values_shown": True,
            "before": "High",
            "after": "Low",
        }
    ]
    by_key = {item["key"]: item for item in oldest["changes"]}
    assert by_key[long_field["key"]] == {
        "key": long_field["key"],
        "label": "Notes",
        "values_shown": False,
        "before": None,
        "after": None,
    }
    rows = await run_details(world, task["id"])
    assert "Secret" not in json.dumps(rows)


async def run_details(world: World, task_id: str) -> list[Any]:
    found = await value(
        world.engine,
        "SELECT coalesce(json_agg(details), '[]') FROM activity WHERE task_id = :id",
        id=uuid.UUID(task_id),
    )
    return list(found)


# AC4 (Decision 10 A, DEC-52.10, AC-25 rule 22, AT-60): after a retirement the entry shows the
# label and "changed" without values.
async def test_at60_retired_field_entry_without_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    text_field = await field(admin, "text", label="Code")
    task = await new_task(owner)
    await set_values(owner, task["id"], {text_field["key"]: "ABC"})
    await act(admin, text_field["id"], "retire")
    (entry,) = await value_entries(owner, task["id"])
    assert entry["changes"] == [
        {
            "key": text_field["key"],
            "label": "Code",
            "values_shown": False,
            "before": None,
            "after": None,
        }
    ]
    assert await stored(world.engine, task["id"]) == {text_field["key"]: "ABC"}  # CF-09 kept
    assert text_field["key"] not in await shown_values(owner, task["id"])


# AC4 (spec 065 section d): a PATCH of an organisation and a project key writes one entry for each
# key scope, with the scope recorded at write time
async def test_value_entry_records_key_scope(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    org, project = await field(admin, "text"), await field(owner, "text", project=INTRANET)
    task = await new_task(owner)
    await set_values(owner, task["id"], {org["key"]: "O", project["key"]: "P"})
    scopes = sorted(
        str(detail.get("scope_project_id"))
        for detail in await run_details(world, task["id"])
        if "changes" in detail
    )
    assert scopes == sorted([str(INTRANET), "None"])


# ---- Round 2 ----


# AC2 (spec 065 section f, edge case "an equal value writes nothing"): `1` over a stored `1.0`,
# the same multi-select options in another order and `true` over `true` change nothing. A boolean
# never equals a number.
async def test_equal_value_writes_nothing(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    number, multi = await field(admin, "number"), await field(admin, "multi_select")
    check = await field(admin, "checkbox")
    high, low = option(multi, "High"), option(multi, "Low")
    task = await new_task(owner)
    first = {number["key"]: 1.0, multi["key"]: [high, low], check["key"]: True}
    assert (await set_values(owner, task["id"], first)).status == 200
    same = {number["key"]: 1, multi["key"]: [low, high], check["key"]: True}
    assert (await set_values(owner, task["id"], same, 2)).status == 200
    assert await revisions(world.engine, task["id"]) == (2, 2)
    assert len(await value_entries(owner, task["id"])) == 1
    assert await stored(world.engine, task["id"]) == first


# AC2 (spec 065 section f): one PATCH sets one key and clears another. One entry holds both.
async def test_set_and_clear_in_one_patch(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    kept, cleared = (
        await field(admin, "text", label="Kept"),
        await field(admin, "text", label="Gone"),
    )
    task = await new_task(owner)
    assert (await set_values(owner, task["id"], {cleared["key"]: "Old"})).status == 200
    both = {kept["key"]: "New", cleared["key"]: None}
    assert (await set_values(owner, task["id"], both, 2)).status == 200
    assert await stored(world.engine, task["id"]) == {kept["key"]: "New"}
    newest = (await value_entries(owner, task["id"]))[0]
    assert sorted((i["label"], i["before"], i["after"]) for i in newest["changes"]) == [
        ("Gone", "Old", None),
        ("Kept", None, "New"),
    ]


# AC2 (spec 025 section c, spec 065 section f): a value edit writes `column.changed` and
# `task.changed` with the change `detail` and the field name `custom_values` only, never a value
async def test_value_edit_live_events(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    text_field = await field(admin, "text")
    task = await new_task(owner)
    pos = await highest_pos(world.engine)
    assert (await set_values(owner, task["id"], {text_field["key"]: "Hidden 9911"})).status == 200
    rows = await outbox_after(world.engine, pos)
    assert [row["event_type"] for row in rows] == ["column.changed", "task.changed"]
    column, changed = rows[0]["payload"], rows[1]["payload"]
    assert (column["change"], column["column"]) == ("detail", "todo")
    assert (changed["change"], changed["fields"]) == ("detail", ["custom_values"])
    assert "Hidden 9911" not in json.dumps(rows)


# AC4 (spec 065 section d): a multi-select entry shows the option labels as a list. An option
# that left the settings shows "(removed option)". The settings change directly, because the
# removal with a mapping is I3-19.
async def test_activity_option_labels_and_removed_option(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    multi = await field(admin, "multi_select", label="Tags")
    high, low = option(multi, "High"), option(multi, "Low")
    task = await new_task(owner)
    assert (await set_values(owner, task["id"], {multi["key"]: [high, low]})).status == 200
    (entry,) = await value_entries(owner, task["id"])
    assert (entry["changes"][0]["before"], entry["changes"][0]["after"]) == (None, ["High", "Low"])
    await run(
        world.engine,
        "UPDATE field_definition SET settings = jsonb_set(settings, '{options}',"
        " (settings->'options') - 0) WHERE id = :id",
        id=uuid.UUID(multi["id"]),
    )
    (entry,) = await value_entries(owner, task["id"])
    assert entry["changes"][0]["after"] == ["(removed option)", "Low"]
