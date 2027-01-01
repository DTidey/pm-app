"""The CF-10 job on project and risk/issue fields -- packet 168 AC9.

Spec 147 section f: the CF-10 job of `api/src/pm/worker/field_change.py` handles project and
risk/issue fields and writes one history entry for each changed record (C, CF-10, CF-12, LIF-03
note). AT-58 (projects and risks/issues). C (CF-10): mapping a required field to empty does not
make the record invalid, and CF-05 applies at the next edit. C (LIF-03): a project custom field of
an archived project is not changed.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World, value
from detail_support import INTRANET
from field_change_support import (
    change_row,
    convert,
    dispatch_and_work,
    remove_option,
    runtime_engine,
)
from field_support import edit_field, new_field
from identity_support import Browser
from outbox_support import highest_pos, outbox_after
from pm.operator.access_fixture import project_id
from project_archive_support import set_project_archived
from rag_support import read_project
from risk_support import created as new_risk
from risk_support import patch as patch_risk
from test_project_edit_api import patch_project
from worker_support import clean_worker_tables, open_jobs_app

FINANCE = project_id("Finance review")
OPTIONS = [{"label": "Low", "colour": "green"}, {"label": "High", "colour": "red"}]


@pytest.fixture
async def owner_engine_clean(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
    async with clean_worker_tables(owner_async_engine) as engine:
        yield engine


@pytest.fixture
async def runtime(identity_urls: tuple[str, str]) -> AsyncIterator[AsyncEngine]:
    async for engine in runtime_engine(identity_urls[1]):
        yield engine


@pytest.fixture
async def jobs_app(identity_urls: tuple[str, str]) -> AsyncIterator[App]:
    async with open_jobs_app(identity_urls[1]) as opened:
        yield opened


async def _rows(world: World, table: str, key: str) -> dict[str, Any]:
    """Each record ID with its revision and its stored value of `key` (null when absent)."""
    found: dict[str, Any] = await value(
        world.engine,
        f"SELECT coalesce(json_object_agg(id, json_build_object('revision', revision,"
        f" 'value', custom_values -> :key)), '{{}}') FROM {table}",
        key=key,
    )
    return found


async def _entries(world: World, action: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = await value(
        world.engine,
        "SELECT coalesce(json_agg(json_build_object('project_id', project_id, 'risk_issue_id',"
        " risk_issue_id, 'details', details, 'audience', audience) ORDER BY project_id,"
        " risk_issue_id), '[]') FROM activity WHERE action = :action",
        action=action,
    )
    return rows


async def _set(browser: Browser, project: Any, values: dict[str, Any]) -> None:
    revision = (await read_project(browser, project)).json()["revision"]
    result = await patch_project(browser, project, {"custom_values": values}, revision)
    assert result.status == 200, result.body


async def _required(admin: Browser, field: dict[str, Any]) -> dict[str, Any]:
    result = await edit_field(admin, field["id"], {"required_on_create": True})
    assert result.status == 200, result.body
    found: dict[str, Any] = result.json()
    return found


# AC9 (AT-58, CF-10, CF-12, CF-05): an option removal of an organisation project field, mapped to
# empty. Both projects lose the key in one job, each with one revision step, one history entry and
# one `project.changed` row that names the key. The field is required: the projects stay
# readable, and the next PATCH needs a value
async def test_at58_option_removal_on_projects(
    app: FastAPI,
    world: World,
    owner_engine_clean: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    admin = await world.browser(app, "admin")
    stage = await new_field(
        admin, "Stage", "single_select", record_type="project", settings={"options": OPTIONS}
    )
    low = stage["settings"]["options"][0]["id"]
    for project in (INTRANET, FINANCE):
        await _set(admin, project, {stage["key"]: low})
    edited = await _required(admin, stage)
    before = await _rows(world, "project", stage["key"])
    pos = await highest_pos(world.engine)
    requested = await remove_option(admin, stage["id"], low, None)
    assert requested.status == 202, requested.body
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(world.engine, requested.json()["id"]))["state"] == "done"
    after = await _rows(world, "project", stage["key"])
    for project in (INTRANET, FINANCE):
        assert after[str(project)]["value"] is None
        assert after[str(project)]["revision"] == before[str(project)]["revision"] + 1
    entries = await _entries(world, "project.custom_values_changed")
    job_entries = [entry for entry in entries if entry["details"]["after"] is None]
    assert sorted(entry["project_id"] for entry in job_entries) == sorted(
        [str(INTRANET), str(FINANCE)]
    )
    assert {entry["audience"] for entry in job_entries} == {"project_owner_and_administrators"}
    assert all(entry["details"]["before"] == low for entry in job_entries)
    changed = [
        row
        for row in await outbox_after(world.engine, pos)
        if row["event_type"] == "project.changed"
    ]
    assert sorted(row["payload"]["project_id"] for row in changed) == sorted(
        [str(INTRANET), str(FINANCE)]
    )
    assert all(row["payload"]["changed_keys"] == [stage["key"]] for row in changed)
    assert edited["required_on_create"] is True
    assert (await read_project(admin, INTRANET)).status == 200
    revision = (await read_project(admin, INTRANET)).json()["revision"]
    refused = await patch_project(admin, INTRANET, {"name": "Renamed"}, revision)
    assert (refused.status, refused.json()["key"]) == (422, stage["key"])


# AC9 (AT-58, CF-10, CF-12): a text to long text conversion of an organisation risk/issue field
# keeps every value. Each risk/issue gets one revision step and one history entry without text
async def test_at58_conversion_on_risks_issues(
    app: FastAPI,
    world: World,
    owner_engine_clean: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    notes = await new_field(admin, "Notes", record_type="risk_issue")
    risks = [
        await new_risk(owner, INTRANET, custom_values={notes["key"]: f"Secret {number}"})
        for number in range(2)
    ]
    untouched = await new_risk(owner, INTRANET)
    requested = await convert(admin, notes["id"], "long_text")
    assert requested.status == 202, requested.body
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(world.engine, requested.json()["id"]))["state"] == "done"
    after = await _rows(world, "risk_issue", notes["key"])
    for number, risk in enumerate(risks):
        assert after[risk["id"]] == {"revision": 2, "value": f"Secret {number}"}
    assert after[untouched["id"]]["revision"] == 1
    entries = await _entries(world, "risk_issue.custom_values_changed")
    job_entries = [entry for entry in entries if entry["details"].get("edited")]
    assert sorted(entry["risk_issue_id"] for entry in job_entries) == sorted(r["id"] for r in risks)
    assert "Secret" not in str(job_entries)


# AC9 (CF-10, LIF-03): a project custom field on risks/issues of a project that is archived before
# the job runs. The job fails with `denied`, and no value and no revision changes
async def test_lif03_archived_project_blocks_the_job(
    app: FastAPI,
    world: World,
    owner_engine_clean: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    owner = await world.browser(app, "owner")
    area = await new_field(
        owner, "Area", "single_select", project=INTRANET, record_type="risk_issue",
        settings={"options": OPTIONS},
    )  # fmt: skip
    low, high = (option["id"] for option in area["settings"]["options"])
    risk = await new_risk(owner, INTRANET, custom_values={area["key"]: low})
    requested = await remove_option(owner, area["id"], low, high)
    assert requested.status == 202, requested.body
    await set_project_archived(world, INTRANET)
    await dispatch_and_work(runtime, jobs_app)
    row = await change_row(world.engine, requested.json()["id"])
    assert (row["state"], row["error"]) == ("failed", "denied")
    assert (await _rows(world, "risk_issue", area["key"]))[risk["id"]] == {
        "revision": 1,
        "value": low,
    }


async def _value_on(browser: Browser, record: str, target: Any, key: str, value_: Any) -> None:
    if record == "project":
        await _set(browser, target, {key: value_})
        return
    result = await patch_risk(browser, target, {"custom_values": {key: value_}})
    assert result.status == 200, result.body


# AT-58.17 to AT-58.20, AT-58.30 to AT-58.33 (CF-10): each allowed conversion keeps every stored
# value. A number or a date becomes its text, and a single-select becomes a one-item list
@pytest.mark.parametrize(
    ("record", "source", "target_type", "stored", "expected"),
    [
        ("project", "text", "long_text", "Plain", "Plain"),
        ("risk_issue", "text", "long_text", "Plain", "Plain"),
        ("project", "number", "text", 12.5, "12.5"),
        ("risk_issue", "number", "text", 7, "7"),
        ("project", "date", "text", "2027-03-01", "2027-03-01"),
        ("risk_issue", "date", "text", "2027-03-01", "2027-03-01"),
        ("project", "single_select", "multi_select", "first", ["first"]),
        ("risk_issue", "single_select", "multi_select", "first", ["first"]),
    ],
)
async def test_at58_conversions_keep_values(
    app: FastAPI,
    world: World,
    owner_engine_clean: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    record: str,
    source: str,
    target_type: str,
    stored: Any,
    expected: Any,
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    settings = {"options": OPTIONS} if source == "single_select" else {}
    made = await new_field(admin, "Source", source, record_type=record, settings=settings)
    if source == "single_select":
        first = made["settings"]["options"][0]["id"]
        stored, expected = first, [first]
    target = INTRANET if record == "project" else (await new_risk(owner, INTRANET))["id"]
    await _value_on(owner, record, target, made["key"], stored)
    requested = await convert(admin, made["id"], target_type)
    assert requested.status == 202, requested.body
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(world.engine, requested.json()["id"]))["state"] == "done"
    table = "project" if record == "project" else "risk_issue"
    assert (await _rows(world, table, made["key"]))[str(target)]["value"] == expected


# AT-58.27, AT-58.29 (CF-10, CF-12): an option removal of a risk/issue field with a mapping. Each
# changed risk/issue gets exactly one history entry, and none holds the removed option
async def test_at58_option_removal_on_risks_issues(
    app: FastAPI,
    world: World,
    owner_engine_clean: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    admin = await world.browser(app, "admin")
    owner = await world.browser(app, "owner")
    tags = await new_field(
        admin, "Tags", "multi_select", record_type="risk_issue", settings={"options": OPTIONS}
    )
    low, high = (option["id"] for option in tags["settings"]["options"])
    risks = [await new_risk(owner, INTRANET, custom_values={tags["key"]: [low]}) for _ in range(2)]
    requested = await remove_option(admin, tags["id"], low, high)
    assert requested.status == 202, requested.body
    await dispatch_and_work(runtime, jobs_app)
    after = await _rows(world, "risk_issue", tags["key"])
    assert all(after[risk["id"]]["value"] == [high] for risk in risks)
    entries = await _entries(world, "risk_issue.custom_values_changed")
    job = [entry for entry in entries if entry["details"].get("after") == [high]]
    assert sorted(entry["risk_issue_id"] for entry in job) == sorted(r["id"] for r in risks)


# AT-120.213 (LIF-03, CF-10): an organisation project field maps the value of an archived project
async def test_at120_archived_project_mapped_for_organisation_field(
    app: FastAPI,
    world: World,
    owner_engine_clean: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    admin = await world.browser(app, "admin")
    stage = await new_field(
        admin, "Stage", "single_select", record_type="project", settings={"options": OPTIONS}
    )
    low, high = (option["id"] for option in stage["settings"]["options"])
    await _set(admin, INTRANET, {stage["key"]: low})
    await set_project_archived(world, INTRANET)
    requested = await remove_option(admin, stage["id"], low, high)
    assert requested.status == 202, requested.body
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(world.engine, requested.json()["id"]))["state"] == "done"
    assert (await _rows(world, "project", stage["key"]))[str(INTRANET)]["value"] == high
