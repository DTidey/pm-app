"""Increment 3 gap tests, part B: field values and definitions -- packet 121.

The cases of group B in `docs/reviews/increment-3-acceptance.md`, section 8, that need no job
worker: AT-55.23, AT-55.35, AT-57.10, AT-58.7, AT-58.8, AT-59.5, AT-59.7, AT-60.4, AT-60.16 to
AT-60.18, AT-61.22, AT-99.17 and AT-99.18. Fixture ACC: the owner owns Intranet refresh, the
contributor is a member of Platform, and each test writes its own rows.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import FastAPI

from access_support import World, get, value
from board_field_support import cf, project_read, team_read, todo
from detail_support import INTRANET, PLATFORM, RESEARCH, assign, new_task, notifications, read_task
from field_support import (
    FIELD_LIMIT_REACHED,
    act,
    audit,
    create_field,
    edit_field,
    insert_fields,
    list_fields,
    new_field,
    preview,
    promote,
    read_field,
)
from identity_support import Browser
from inbox_support import inbox
from task_support import post
from value_support import (
    field,
    option,
    revisions,
    set_values,
    shown_values,
    stored,
    value_entries,
    value_not_valid,
)

LIMIT = 10**15
HTML = '<script>alert("x")</script><b>bold</b> &amp; <img src=x onerror=alert(1)> &lt;i&gt;'


def _item(detail: dict[str, Any], key: str) -> dict[str, Any]:
    (found,) = [item for item in detail["custom_fields"] if item["key"] == key]
    return dict(found)


def _labels(options: list[dict[str, Any]]) -> dict[str, str]:
    return {item["id"]: item["label"] for item in options}


async def _detail(browser: Browser, task_id: str) -> dict[str, Any]:
    result = await read_task(browser, task_id)
    assert result.status == 200, result.body
    found: dict[str, Any] = result.json()
    return found


async def _activity_rows(world: World, task_id: str) -> str:
    """Every stored activity row of the task as JSON text, read on the owner role."""
    rows = await value(
        world.engine,
        "SELECT coalesce(json_agg(row_to_json(a)), '[]') FROM activity a WHERE task_id = :id",
        id=uuid.UUID(task_id),
    )
    return json.dumps(rows)


# ---- AT-55: value limits and plain text (CF-11) ----


# AT-55.23 (CF-11): a number value of -10^15 - 1 is refused on an update and on a create. Nothing
# is written. Adversarial: -1e16 as a JSON float is refused too, and -10^15 itself is stored, so
# the refusal is the lower limit and not a refusal of every negative value.
async def test_at55_23_number_below_lower_limit_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    number = await field(admin, "number", label="Budget")
    task = await new_task(owner)
    for sent in (-LIMIT - 1, -1e16):
        result = await set_values(owner, task["id"], {number["key"]: sent})
        assert (result.status, result.json()) == (422, value_not_valid(number["key"], "Budget"))
    assert await stored(world.engine, task["id"]) == {}
    assert await revisions(world.engine, task["id"]) == (1, 1)
    assert await value_entries(owner, task["id"]) == []
    body = {
        "title": "Below the limit",
        "team_id": str(PLATFORM),
        "project_id": str(INTRANET),
        "custom_values": {number["key"]: -LIMIT - 1},
    }
    created = await post(owner, "/api/v1/tasks", body)
    assert (created.status, created.json()) == (422, value_not_valid(number["key"], "Budget"))
    count = "SELECT count(*) FROM task WHERE title = 'Below the limit'"
    assert await value(world.engine, count) == 0
    at_limit = await set_values(owner, task["id"], {number["key"]: -LIMIT})
    assert at_limit.status == 200, at_limit.body
    assert await stored(world.engine, task["id"]) == {number["key"]: -LIMIT}


# AT-55.35 (CF-11): a text value with HTML is stored as plain text, unchanged. The task read gives
# it back unchanged in JSON, and the activity entry holds the same text. Adversarial: a long text
# value with the same HTML is stored unchanged too.
async def test_at55_35_html_text_stored_unchanged(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    text_field = await field(admin, "text", label="Supplier")
    long_field = await field(admin, "long_text", label="Notes")
    task = await new_task(owner)
    values = {text_field["key"]: HTML, long_field["key"]: HTML + "\nSecond line"}
    result = await set_values(owner, task["id"], values)
    assert result.status == 200, result.body
    assert await stored(world.engine, task["id"]) == values
    read = await read_task(owner, task["id"])
    assert read.header("content-type") == "application/json"
    assert await shown_values(owner, task["id"]) == values
    (entry,) = await value_entries(owner, task["id"])
    by_key = {item["key"]: item for item in entry["changes"]}
    assert (by_key[text_field["key"]]["before"], by_key[text_field["key"]]["after"]) == (None, HTML)


# ---- AT-57: a restore shows the stored value again (CF-09) ----


# AT-57.10 (CF-09): a retired field with a stored value on a task. After the restore, the task read
# shows the same value as before the retirement. Control: while retired, the task read does not
# show the field, and the stored value stays.
async def test_at57_10_restore_shows_same_value_on_task(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    created = await new_field(owner, "Phase", project=INTRANET)
    task = await new_task(owner)
    assert (await set_values(owner, task["id"], {created["key"]: "Alpha"})).status == 200
    before = _item(await _detail(owner, task["id"]), created["key"])
    assert before["value"] == "Alpha"
    assert (await act(owner, created["id"], "retire")).status == 200
    assert created["key"] not in await shown_values(owner, task["id"])
    assert await stored(world.engine, task["id"]) == {created["key"]: "Alpha"}
    assert (await act(owner, created["id"], "restore")).status == 200
    after = _item(await _detail(owner, task["id"]), created["key"])
    assert (after["value"], after["label"], after["tier"]) == ("Alpha", "Phase", "project")
    contributor = await world.browser(app, "contributor")
    assert (await shown_values(contributor, task["id"]))[created["key"]] == "Alpha"


# ---- AT-58: an option rename (CF-10) ----


async def _renamed_option(app: FastAPI, world: World) -> tuple[Browser, dict[str, Any], str, str]:
    """An organisation single-select field "Stage" on cards, with the option High on a task of
    Intranet refresh (Platform). High is then renamed to Critical. Return the owner, the field,
    the option ID and the task ID."""
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    options = [{"label": "High", "colour": "red"}, {"label": "Low", "colour": "green"}]
    stage = await new_field(
        admin, "Stage", "single_select", settings={"options": options}, show_on_cards=True
    )
    high, low = option(stage, "High"), option(stage, "Low")
    task = await new_task(owner, title="Renamed card")
    assert (await set_values(owner, task["id"], {stage["key"]: high})).status == 200
    renamed = [
        {"id": high, "label": "Critical", "colour": "red"},
        {"id": low, "label": "Low", "colour": "green"},
    ]
    result = await edit_field(admin, stage["id"], {"settings": {"options": renamed}})
    assert result.status == 200, result.body
    return owner, stage, high, task["id"]


def _card(board: dict[str, Any], task_id: str) -> dict[str, Any]:
    cards = [item for column in board["columns"] for item in column["items"]]
    (found,) = [item for item in cards if item["id"] == task_id]
    return dict(found)


def _card_field(board: dict[str, Any], key: str) -> dict[str, Any]:
    (found,) = [item for item in board["card_fields"] if item["key"] == key]
    return dict(found)


# AT-58.7 (CF-10): after an option rename, every place that uses the option shows the new label:
# the task read, the card on the project board and on the team board, the board filter with its
# field list, and the activity entry. No answer holds the old label.
async def test_at58_7_option_rename_shows_new_label_everywhere(app: FastAPI, world: World) -> None:
    owner, stage, high, task_id = await _renamed_option(app, world)
    key = stage["key"]
    read = await read_task(owner, task_id)
    item = _item(read.json(), key)
    assert (item["value"], _labels(item["settings"]["options"])[high]) == (high, "Critical")
    boards = [
        await project_read(owner, "", INTRANET),
        await team_read(owner, "", PLATFORM),
    ]
    for board in boards:
        assert board.status == 200, board.body
        body = board.json()
        assert _labels(_card_field(body, key)["settings"]["options"])[high] == "Critical"
        values = {entry["key"]: entry["value"] for entry in _card(body, task_id)["card_values"]}
        assert values[key] == high
    filtered = await project_read(owner, cf(key, high), INTRANET)
    assert todo(filtered.json()) == ["Renamed card"]
    listed = await list_fields(owner, f"record_type=task&project_id={INTRANET}")
    (definition,) = [d for d in listed.json()["items"] if d["key"] == key]
    assert _labels(definition["settings"]["options"])[high] == "Critical"
    (entry,) = await value_entries(owner, task_id)
    assert entry["changes"][0]["after"] == "Critical"
    activity = await get(owner, f"/api/v1/tasks/{task_id}/activity")
    for result in (read, *boards, filtered, listed, activity):
        assert b"High" not in result.body


# AT-58.8 (CF-10): an option rename does not change the stored values. Adversarial: the task
# revisions and the value entries do not change either, because the rename writes no task.
async def test_at58_8_option_rename_keeps_stored_values(app: FastAPI, world: World) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    stage = await field(admin, "single_select", label="Stage")
    tags = await field(admin, "multi_select", label="Tags")
    high, low = option(stage, "High"), option(stage, "Low")
    tag_high, tag_low = option(tags, "High"), option(tags, "Low")
    first, second = await new_task(owner, title="First"), await new_task(owner, title="Second")
    values = {stage["key"]: high, tags["key"]: [tag_low, tag_high]}
    assert (await set_values(owner, first["id"], values)).status == 200
    assert (await set_values(owner, second["id"], {stage["key"]: low})).status == 200
    before = [await stored(world.engine, t["id"]) for t in (first, second)]
    marks = [await revisions(world.engine, t["id"]) for t in (first, second)]
    for definition, renamed in ((stage, high), (tags, tag_low)):
        options = [
            {**o, "label": "Renamed"} if o["id"] == renamed else o
            for o in definition["settings"]["options"]
        ]
        options = [{k: o[k] for k in ("id", "label", "colour")} for o in options]
        result = await edit_field(admin, definition["id"], {"settings": {"options": options}})
        assert result.status == 200, result.body
    assert [await stored(world.engine, t["id"]) for t in (first, second)] == before
    assert [await revisions(world.engine, t["id"]) for t in (first, second)] == marks
    assert len(await value_entries(owner, first["id"])) == 1


# ---- AT-59: the project custom field limit (CF-11, CF-09) ----


# AT-59.5 (CF-11, CF-09): with 29 active and 5 retired project custom fields of Intranet refresh,
# the owner creates the 30th active field. Control: the 31st is refused.
async def test_at59_5_retired_project_fields_do_not_count(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    await insert_fields(world.engine, world.users["owner"], 29, project=INTRANET)
    await insert_fields(
        world.engine, world.users["owner"], 5, project=INTRANET, state="retired", start=100
    )
    thirtieth = await new_field(owner, "Thirtieth", project=INTRANET)
    assert (thirtieth["state"], thirtieth["tier"]) == ("active", "project")
    over = await create_field(owner, "Thirty-first", project=INTRANET)
    assert (over.status, over.json()) == (409, FIELD_LIMIT_REACHED)


# AT-59.7 (CF-11, CF-09): with 30 active project custom fields of Intranet refresh, the owner's
# restore of a retired project custom field is refused, and the field stays retired. Controls: a
# retired field of another project restores, and the same restore passes once one field retires.
async def test_at59_7_project_restore_at_limit_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    retired = await new_field(owner, "Retired", project=INTRANET)
    other = await new_field(owner, "Other project", project=RESEARCH)
    for created in (retired, other):
        assert (await act(owner, created["id"], "retire")).status == 200
    await insert_fields(world.engine, world.users["owner"], 30, project=INTRANET)
    result = await act(owner, retired["id"], "restore")
    assert (result.status, result.json()) == (409, FIELD_LIMIT_REACHED)
    assert (await read_field(owner, retired["id"])).json()["state"] == "retired"
    assert (await act(owner, other["id"], "restore")).json()["state"] == "active"
    one = await value(
        world.engine,
        "SELECT id FROM field_definition WHERE project_id = :p AND state = 'active'"
        " AND label = 'Field 1'",
        p=INTRANET,
    )
    assert (await act(owner, one, "retire")).status == 200
    assert (await act(owner, retired["id"], "restore")).json()["state"] == "active"


# ---- AT-60: activity and audit (CF-12, AC-24) ----


# AT-60.4 (CF-12, ACT-01): a long text edit over a stored long text value. The entry and the
# stored activity rows hold no old text and no new text.
async def test_at60_4_long_text_edit_holds_no_old_text(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    notes = await field(admin, "long_text", label="Notes")
    task = await new_task(owner)
    old, new = "Old secret text 4711", "New secret text 4712"
    assert (await set_values(owner, task["id"], {notes["key"]: old})).status == 200
    assert (await set_values(owner, task["id"], {notes["key"]: new}, 2)).status == 200
    assert await stored(world.engine, task["id"]) == {notes["key"]: new}
    newest, _first = await value_entries(owner, task["id"])
    assert newest["changes"] == [
        {
            "key": notes["key"],
            "label": "Notes",
            "values_shown": False,
            "before": None,
            "after": None,
        }
    ]
    activity = await get(owner, f"/api/v1/tasks/{task['id']}/activity")
    stored_rows = await _activity_rows(world, task["id"])
    for text in (old, new, "4711", "4712"):
        assert text.encode() not in activity.body
        assert text not in stored_rows


async def _field_audit(admin: Browser, field_id: str) -> list[dict[str, Any]]:
    page = await audit(admin, f"field_id={field_id}")
    assert page.status == 200, page.body
    items: list[dict[str, Any]] = page.json()["items"]
    return items


# AT-60.16, AT-60.17, AT-60.18 (CF-12, AC-24): the owner changes the label of a project custom
# field of Intranet refresh, retires it and restores it. The administrator audit has a
# `field.changed`, a `field.retired` and a `field.restored` entry for the field, each with the
# owner as the actor.
async def test_at60_16_17_18_owner_project_field_changes_audited(
    app: FastAPI, world: World
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_field(owner, "Phase", project=INTRANET)
    field_id = created["id"]
    assert (await edit_field(owner, field_id, {"label": "Stage"})).status == 200
    assert [i["action"] for i in await _field_audit(admin, field_id)][0] == "field.changed"
    assert (await act(owner, field_id, "retire")).status == 200
    assert [i["action"] for i in await _field_audit(admin, field_id)][0] == "field.retired"
    assert (await act(owner, field_id, "restore")).status == 200
    items = await _field_audit(admin, field_id)
    assert [item["action"] for item in items] == [
        "field.restored",
        "field.retired",
        "field.changed",
        "field.created",
    ]
    assert all(item["operator_account"] == f"api:{world.users['owner']}" for item in items)
    base = {
        "field_id": field_id,
        "key": created["key"],
        "tier": "project",
        "record_type": "task",
        "project_id": str(INTRANET),
    }
    assert [item["details"] for item in items[:2]] == [base, base]
    assert items[2]["details"]["changes"] == {"label": {"before": "Phase", "after": "Stage"}}
    assert items[2]["details"]["field_id"] == field_id


# ---- AT-61: a promoted field with a value (CF-14) ----


# AT-61.22 (CF-14): a promoted text field and a task that holds a value in it. The owner reads the
# task detail, and it shows the field with its value, now as an organisation field. Control: the
# same detail before the promotion shows it as a project custom field.
async def test_at61_22_promoted_field_shows_value_in_detail(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    created = await new_field(owner, "Shared code", project=INTRANET)
    task = await new_task(owner)
    assert (await set_values(owner, task["id"], {created["key"]: "SC-17"})).status == 200
    before = _item(await _detail(owner, task["id"]), created["key"])
    assert (before["tier"], before["value"]) == ("project", "SC-17")
    shown = (await preview(admin, created["id"])).json()
    result = await promote(admin, created["id"], if_match=shown["field"]["revision"])
    assert result.status == 200, result.body
    after = _item(await _detail(owner, task["id"]), created["key"])
    assert (after["tier"], after["label"], after["type"], after["value"]) == (
        "organisation",
        "Shared code",
        "text",
        "SC-17",
    )


# ---- AT-99: select changes notify nobody (DEC-21) ----


async def _changes_notify_nobody(
    app: FastAPI, world: World, type_: str, label: str, first: Any, second: Any
) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    definition = await field(admin, type_, label=label)
    task = await new_task(owner)
    assert (await assign(owner, task["id"], world.users["contributor"])).status == 201
    before = await notifications(world.engine, task["id"])
    assert len(before) == 1  # control: the assignment notifies the assignee
    contributor = await world.browser(app, "contributor")
    inbox_before = (await inbox(contributor, "state=all")).json()["items"]
    for sent in (first(definition), second(definition), None):
        revision = (await _detail(owner, task["id"]))["detail_revision"]
        result = await set_values(owner, task["id"], {definition["key"]: sent}, revision)
        assert result.status == 200, result.body
    assert await notifications(world.engine, task["id"]) == before
    assert (await inbox(contributor, "state=all")).json()["items"] == inbox_before
    assert len(await value_entries(owner, task["id"])) == 3


# AT-99.17 (DEC-21): a task with an assignee and a "Priority" single-select field. The owner sets,
# changes and clears "Priority". No notification is written.
async def test_at99_17_priority_change_notifies_nobody(app: FastAPI, world: World) -> None:
    await _changes_notify_nobody(
        app,
        world,
        "single_select",
        "Priority",
        lambda d: option(d, "High"),
        lambda d: option(d, "Low"),
    )


# AT-99.18 (DEC-21): a task with an assignee and a "Labels" multi-select field. The owner sets,
# changes and clears "Labels". No notification is written.
async def test_at99_18_labels_change_notifies_nobody(app: FastAPI, world: World) -> None:
    await _changes_notify_nobody(
        app,
        world,
        "multi_select",
        "Labels",
        lambda d: [option(d, "High")],
        lambda d: [option(d, "High"), option(d, "Low")],
    )
