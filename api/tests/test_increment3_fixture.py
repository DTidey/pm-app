"""The Increment 3 small fixture -- packet 112 AC1 to AC3.

FIX-01 (C / P), spec 065 build row I3-20: custom fields of all nine types with values, comments,
team board tasks and the person-field fixture of N-021, on top of the access fixture and the
demo fixture (DEC-50.2). Fixed IDs, fixed data and an injected reference time. The API reads the
rows like rows that its own writes made.
"""

from __future__ import annotations

import datetime
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import TEST_ISSUER, World, get, value
from board_field_support import notice, team_read, todo
from comment_support import enable_comments
from pm.modules.fields.enums import FieldType
from pm.modules.fields.values import normalise
from pm.operator.demo_fixture import WAREHOUSE, WEBSITE, demo_project_id, lock_demo_columns
from pm.operator.demo_fixture import seed_demo_fixture as seed_demo
from pm.operator.fields_people import PICKER_PEOPLE, picker_person_id
from pm.operator.increment3_data import (
    COMMENTS,
    FIELDS,
    LONG_TEXT_MAX,
    NUMBER_EDGE,
    OPERATIONAL_TASKS,
    ORGANISATION_FIELDS,
    TEXT_MAX,
    URL_MAX,
    WAREHOUSE_FIELDS,
    WEBSITE_FIELDS,
    People,
    option_id,
    task_values,
)
from pm.operator.increment3_fixture import (
    PEOPLE_AGE,
    SUSPENDED_PERSON,
    Seeded,
    field_times,
    lock_increment3_columns,
    seed_increment3_fixture,
    task_ids,
)

REFERENCE = datetime.datetime(2026, 12, 20, 9, 0, tzinfo=datetime.UTC)
RP09_STARTS = ("=", "+", "-", "@", "'", "\t", "\r")  # RP-09 (C)
PRIORITY, LABELS, STAKEHOLDERS, OLD_CODE = "f_fx0005", "f_fx0006", "f_fx0008", "f_fx0011"
LEGACY_REFERENCE = "f_fx0030"
_STATE = (
    "SELECT json_build_object("
    "'fields', (SELECT json_agg(json_build_array(key, settings, state, created_at, updated_at)"
    " ORDER BY key) FROM field_definition),"
    "'people', (SELECT json_agg(json_build_array(u.okta_subject, u.created_at, u.updated_at,"
    " (SELECT json_agg(m.created_at ORDER BY m.team_id) FROM team_membership m"
    ' WHERE m.user_id = u.id)) ORDER BY u.okta_subject) FROM "user" u'
    " WHERE u.okta_subject LIKE 'picker-%' OR u.okta_subject = 'increment3-suspended'),"
    "'audit', (SELECT json_agg(json_build_array(id, occurred_at) ORDER BY id) FROM admin_audit),"
    "'comment_times', (SELECT json_agg(json_build_array(id, created_at, updated_at) ORDER BY id)"
    " FROM task_comment),"
    "'values', (SELECT json_agg(json_build_array(id, custom_values) ORDER BY id) FROM task),"
    "'comments', (SELECT count(*) FROM task_comment),"
    "'users', (SELECT count(*) FROM \"user\"),"
    "'activity', (SELECT count(*) FROM activity),"
    "'task_sequence', (SELECT last_value FROM task_display_number_seq))"
)


async def _seed(world: World, reference: datetime.datetime = REFERENCE) -> Seeded:
    async with world.engine.begin() as connection:
        await lock_demo_columns(connection)
        await lock_increment3_columns(connection)
        await seed_demo(connection, world.users, world.users["admin"])
        return await seed_increment3_fixture(connection, world.users, TEST_ISSUER, reference)


async def _stored(world: World) -> dict[str, dict[str, Any]]:
    rows = await value(world.engine, "SELECT json_object_agg(title, custom_values) FROM task")
    return {title: values for title, values in rows.items() if values}


# AC1 (FIX-01): the first run writes 30 fields, 5 operational tasks and 12 comments. A rerun
# writes nothing and changes nothing.
async def test_seed_is_idempotent(world: World) -> None:
    assert await _seed(world) == Seeded(len(FIELDS), len(OPERATIONAL_TASKS), len(COMMENTS))
    assert (len(FIELDS), len(OPERATIONAL_TASKS), len(COMMENTS)) == (30, 5, 12)
    before = await value(world.engine, _STATE)
    assert await _seed(world) == Seeded(0, 0, 0)
    assert await value(world.engine, _STATE) == before


# AC1 (FIX-01, CF-03, CF-02): organisation task fields of all nine types, and project custom
# fields of all nine types on two projects, one of them restricted (Data warehouse).
def test_all_nine_types_in_each_tier() -> None:
    nine = set(FieldType)
    assert {f.type for f in ORGANISATION_FIELDS} == nine
    assert {f.type for f in WEBSITE_FIELDS} == {f.type for f in WAREHOUSE_FIELDS} == nine
    assert {f.project for f in WEBSITE_FIELDS + WAREHOUSE_FIELDS} == {WEBSITE, WAREHOUSE}
    assert [f.label for f in FIELDS if f.retired] == ["Old code"]
    assert {f.show_on_cards for f in ORGANISATION_FIELDS} == {True, False}


# AC1 (FIX-01, CF-09, CF-12): one field is retired with stored values, and one field was retired
# and then restored. Each change has its administrator audit row and raised the revision once.
async def test_retired_and_restored_fields(app: FastAPI, world: World) -> None:
    await _seed(world)
    query = (
        "SELECT json_agg(json_build_array(f.key, f.state, f.revision,"
        " (SELECT json_agg(a.action ORDER BY a.occurred_at) FROM admin_audit a"
        "  WHERE a.details->>'field_id' = f.id::text))"
        " ORDER BY f.key) FROM field_definition f WHERE f.key IN ('f_fx0011', 'f_fx0030')"
    )
    assert await value(world.engine, query) == [
        [OLD_CODE, "retired", 2, ["field.retired"]],
        [LEGACY_REFERENCE, "active", 3, ["field.retired", "field.restored"]],
    ]
    stored = await _stored(world)
    assert [t for t, v in stored.items() if LEGACY_REFERENCE in v] != []
    admin = await world.browser(app, "admin")
    restored = next(f.id for f in FIELDS if f.key == LEGACY_REFERENCE)
    history = await get(admin, "/api/v1/admin/audit", f"field_id={restored}")
    assert history.status == 200, history.body
    assert [item["action"] for item in history.json()["items"]] == [
        "field.restored",
        "field.retired",
    ]  # newest first


# AC1 (FIX-01, DEC-23, KX-04): the manual orders of the project board and the team board differ
# for the same tasks. A rerun keeps the team board order.
async def test_board_orders_differ(world: World) -> None:
    await _seed(world)
    pair = ("Order the floor stands", "Write the visitor guide")

    async def order(rank: str) -> list[str]:
        query = (
            f"SELECT json_agg(title ORDER BY {rank}, id) FROM task"
            " WHERE title IN ('Order the floor stands', 'Write the visitor guide')"
        )
        return list(await value(world.engine, query))

    assert await order("project_board_rank") == list(pair)
    assert await order("team_board_rank") == list(reversed(pair))
    await _seed(world)
    assert await order("team_board_rank") == list(reversed(pair))


# AC1 (FIX-01 "an injected reference clock", round 3): every timestamp that the fixture writes
# comes from REFERENCE, none from the database clock. A field is created before its audit rows.
async def test_timestamps_follow_the_reference(world: World) -> None:
    await _seed(world)
    joined = (REFERENCE - PEOPLE_AGE).isoformat()

    async def rows(query: str) -> list[Any]:
        return list(await value(world.engine, query) or [])

    fields = await rows(
        "SELECT json_agg(json_build_array(key, created_at, updated_at)) FROM field_definition"
    )
    expected = {f.key: [t.isoformat() for t in field_times(f, REFERENCE)] for f in FIELDS}
    assert {key: [_iso(c), _iso(u)] for key, c, u in fields} == expected
    people = await rows(
        "SELECT json_agg(json_build_array(u.created_at, u.updated_at, m.created_at))"
        ' FROM "user" u LEFT JOIN team_membership m ON m.user_id = u.id'
        " WHERE u.okta_subject LIKE 'picker-%' OR u.okta_subject = 'increment3-suspended'"
    )
    assert {_iso(t) for row in people for t in row if t is not None} == {_iso(joined)}
    later = await value(
        world.engine,
        "SELECT count(*) FROM admin_audit a JOIN field_definition f"
        " ON a.details->>'field_id' = f.id::text WHERE a.occurred_at <= f.created_at",
    )
    assert later == 0
    operational = ", ".join(repr(str(t.id)) for t in OPERATIONAL_TASKS)
    pairs = await rows(
        "SELECT json_agg(json_build_array(created_at, updated_at)) FROM task_comment"
    ) + await rows(
        "SELECT json_agg(json_build_array(created_at, updated_at)) FROM task"
        f" WHERE id IN ({operational})"
    )
    stamps = [_iso(t) for pair in pairs for t in pair]
    assert stamps and max(stamps) <= _iso(REFERENCE.isoformat())


def _iso(moment: Any) -> str:
    """One text form for a JSON timestamp and an ISO string, in UTC."""
    parsed = datetime.datetime.fromisoformat(str(moment))
    return parsed.astimezone(datetime.UTC).isoformat()


# AC1 (CF-11, ARCHITECTURE.md 5.2): every stored value is in the stored form of its type and
# settings, and inside the CF-11 limits. normalise() is the check of the API writes.
async def test_values_are_valid(world: World) -> None:
    await _seed(world)
    definitions = {f.key: f for f in FIELDS}
    stored = await _stored(world)
    assert set(stored) == set(task_values(REFERENCE.date(), _people(world)))
    assert len(stored) == 14  # 12 tasks with values, and 2 tasks with the boundary values
    for title, values in stored.items():
        for key, raw in values.items():
            field = definitions[key]
            assert normalise(field.type, field.settings, raw) == raw, (title, key)


def _people(world: World) -> People:
    pickers = [picker_person_id(i) for i in range(1, PICKER_PEOPLE + 1)]
    return People(world.users["owner"], world.users["contributor"], world.users["viewer"],
                  SUSPENDED_PERSON, pickers)  # fmt: skip


# AC1 (FIX-01): the CF-11 edges, Unicode text, the RP-09 starts, past, today and future dates
# (AT-99) and the option that is ready for removal mapping (CF-10).
async def test_boundary_values(world: World) -> None:
    await _seed(world)
    values = [v for task in (await _stored(world)).values() for v in task.values()]
    texts = [v for v in values if isinstance(v, str)]
    assert {len(v) for v in texts} >= {TEXT_MAX, LONG_TEXT_MAX, URL_MAX}
    assert {NUMBER_EDGE, -NUMBER_EDGE, 0.123456} <= {v for v in values if type(v) in (int, float)}
    assert all(any(t.startswith(start) for t in texts) for start in RP09_STARTS)
    assert any(not t.isascii() for t in texts)
    today = REFERENCE.date()
    dates = {datetime.date.fromisoformat(t) for t in texts if len(t) == 10 and t[4] == "-"}
    assert min(dates) < today < max(dates) and today in dates
    obsolete = [t for t, v in (await _stored(world)).items() if v.get(PRIORITY) == option_id(5, 4)]
    assert len(obsolete) == 2


# AC2 (N-021, CF-16): 21 enabled people are eligible for the picker, and one task holds a
# multiple person value with 20 of them. A suspended person value stays stored (CF-08).
async def test_person_fixture(app: FastAPI, world: World) -> None:
    await _seed(world)
    enabled = await value(
        world.engine,
        "SELECT count(*) FROM \"user\" WHERE okta_subject LIKE 'picker-%' AND NOT suspended"
        " AND role = 'contributor'",
    )
    assert enabled == PICKER_PEOPLE == 21
    stakeholders = (await _stored(world))["Write the style guide"][STAKEHOLDERS]
    assert len(set(stakeholders)) == 20
    owner = await world.browser(app, "owner")
    stakeholder_field = next(f for f in FIELDS if f.key == STAKEHOLDERS)
    task = task_ids()["Write the style guide"]
    query = f"field_id={stakeholder_field.id}&task_id={task}&q=Picker"
    names: list[str] = []
    cursor = ""
    while cursor is not None:
        page = await get(owner, "/api/v1/people", query + (f"&cursor={cursor}" if cursor else ""))
        assert page.status == 200, page.body
        names += [item["name"] for item in page.json()["items"]]
        cursor = page.json()["next_cursor"]
    assert len(names) == PICKER_PEOPLE


# AC3 (KB-02, CF-06, CF-13, CF-15): the Platform team board mixes project tasks and
# operational tasks, shows the organisation card fields, and filters and sorts by them.
async def test_team_board_reads_the_data(app: FastAPI, world: World) -> None:
    await _seed(world)
    browser = await world.browser(app, "contributor")
    body = (await team_read(browser, "")).json()
    titles = todo(body)
    assert {"Agree the page list", "Renew the TLS certificates"} <= set(titles)
    shown = {f["key"] for f in body["card_fields"]}
    assert shown == {f.key for f in ORGANISATION_FIELDS if f.show_on_cards}
    urgent = (await team_read(browser, f"cf.{PRIORITY}={option_id(5, 3)}")).json()
    assert todo(urgent) == ["Agree the page list"] and notice(urgent) is None
    by_due = (await team_read(browser, "sort=cf.f_fx0004&dir=asc")).json()
    assert todo(by_due)[:2] == ["Agree the page list", "Renew the TLS certificates"]


# AC3 (comments, ARCHITECTURE.md 5.4): the comments read through the API. The hidden comment
# shows as hidden. The 10,000-character body is whole.
async def test_comments_read(app: FastAPI, world: World) -> None:
    await _seed(world)
    enable_comments(app)  # PM_COMMENTS_ENABLED=true (deploy step 2)
    browser = await world.browser(app, "contributor")
    ids = task_ids()
    result = await get(browser, f"/api/v1/tasks/{ids['Agree the page list']}/comments")
    assert result.status == 200, result.body
    first = result.json()
    assert len(first["items"]) == 3
    assert sum(1 for item in first["items"] if item.get("hidden")) == 1
    long = (await get(browser, f"/api/v1/tasks/{ids['Write the style guide']}/comments")).json()
    assert max(len(item.get("body") or "") for item in long["items"]) == 10_000


# AC3 (CF-04): the administrator reads the organisation fields and the project custom fields
# through the API, with the retired field in the retired list only.
async def test_field_lists(app: FastAPI, world: World) -> None:
    await _seed(world)
    admin = await world.browser(app, "admin")
    query = f"record_type=task&project_id={demo_project_id(WAREHOUSE)}"
    active = (await get(admin, "/api/v1/fields", query)).json()
    keys = [item["key"] for item in active["items"]]
    assert set(keys) == {f.key for f in FIELDS if not f.retired and f.project in (None, WAREHOUSE)}
    retired = (await get(admin, "/api/v1/fields", "record_type=task&state=retired")).json()
    assert [item["key"] for item in retired["items"]] == [OLD_CODE]


# ---- Adversarial cases ----


# Adversarial (FIX-01 "injected reference clock"): a reference time without a time zone is
# refused before any write.
async def test_naive_reference_is_refused(world: World) -> None:
    with pytest.raises(ValueError, match="time zone"):
        await _seed(world, REFERENCE.replace(tzinfo=None))
    assert await value(world.engine, "SELECT count(*) FROM field_definition") == 0


# Adversarial (CF-08, AC-26 rule 3): the viewer is a person value on a Data warehouse task. The
# selection grants no access: the task stays a missing record for the viewer.
async def test_person_value_grants_no_access(app: FastAPI, world: World) -> None:
    await _seed(world)
    viewer = await world.browser(app, "viewer")
    task = task_ids()["Map the source tables"]
    assert (await get(viewer, f"/api/v1/tasks/{task}")).status == 404


# Adversarial (ARCHITECTURE.md 5.3): a sort by the retired field falls back to the manual order
# with a notice. Its stored values stay (CF-09).
async def test_retired_field_sort_falls_back(app: FastAPI, world: World) -> None:
    await _seed(world)
    browser = await world.browser(app, "contributor")
    manual = todo((await team_read(browser, "")).json())
    body = (await team_read(browser, f"sort=cf.{OLD_CODE}&dir=desc")).json()
    assert notice(body) is not None and todo(body) == manual
    query = f"SELECT count(*) FROM task WHERE custom_values ? '{OLD_CODE}'"
    assert await value(world.engine, query) == 2


# Adversarial (determinism): the same reference date gives the same values, and another date
# moves only the date values.
def test_values_follow_the_reference_date(world: World) -> None:
    people = _people(world)
    first = task_values(REFERENCE.date(), people)
    assert task_values(REFERENCE.date(), people) == first
    later = task_values(REFERENCE.date() + datetime.timedelta(days=1), people)
    changed = {
        key for title in first for key in first[title] if first[title][key] != later[title].get(key)
    }
    assert changed and all(f.type is FieldType.DATE for f in FIELDS if f.key in changed)
