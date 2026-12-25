"""The CF-10 routes and the job end to end -- packet 110 AC2 to AC5.

C (CF-10, AT-58, AT-60, AT-122, AT-120): the allowed conversions keep every value, every other
type change gets 422 `field_type_change_not_allowed`, an option removal maps its values to a
target or to empty, one transaction changes every value, and each changed task gets one activity
entry. The worker runs in the test process on the runtime role (`field_change_support`).

Fixture: the owner owns Intranet refresh. The contributor is a member of Platform and does not own
Intranet refresh.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from procrastinate import App
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import World
from admin_support import audit_rows
from detail_support import INTRANET, RESEARCH, new_task
from field_change_support import (
    activity_count,
    change_row,
    convert,
    dispatch,
    dispatch_and_work,
    remove_option,
    runtime_engine,
    set_value,
    values_of,
    work,
)
from field_support import act, edit_field, new_field, promote, read_field
from identity_support import Browser
from outbox_support import highest_pos, types_after
from task_support import write_headers
from worker_support import clean_worker_tables, open_jobs_app

NOT_ALLOWED = {
    "type": "field_type_change_not_allowed",
    "title": "This type change is not allowed. Create a new field for the new type.",
    "status": 422,
}
PENDING = {
    "type": "field_change_pending",
    "title": "A change of this field is in progress. Try again when it ends.",
    "status": 409,
}
OPTIONS = [
    {"label": "Low", "colour": "green"},
    {"label": "Medium", "colour": "yellow"},
    {"label": "High", "colour": "red"},
]


@pytest.fixture
async def owner(owner_async_engine: AsyncEngine) -> AsyncIterator[AsyncEngine]:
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


@pytest.fixture
async def admin(app: FastAPI, world: World) -> Browser:
    return await world.browser(app, "admin")


async def _tasks_with(browser: Browser, key: str, values: list[Any]) -> list[str]:
    ids = []
    for index, value in enumerate(values):
        task = await new_task(browser, title=f"Converted {index}")
        if value is not None:
            await set_value(browser, task["id"], key, value)
        ids.append(task["id"])
    return ids


async def _accepted(result: Any) -> dict[str, Any]:
    assert result.status == 202, result.body
    body: dict[str, Any] = result.json()
    assert set(body) == {"id", "kind", "state", "error"}
    assert (body["state"], body["error"]) == ("pending_dispatch", None)
    return body


# AC3 (CF-10, AT-58 bullet 1, AT-60): text to long text, number to text and date to text keep
# every stored value. Each task with a value gets exactly one activity entry, the field type
# changes, and the change ends `done`
@pytest.mark.parametrize(
    ("source", "target", "values", "expected"),
    [
        ("text", "long_text", ["alpha", "beta", None], ["alpha", "beta"]),
        ("number", "text", [12, 0.5, -1000000000000000], ["12", "0.5", "-1000000000000000"]),
        ("date", "text", ["2026-12-24", "2027-01-31"], ["2026-12-24", "2027-01-31"]),
    ],
    ids=["text-long-text", "number-text", "date-text"],
)
async def test_at58_conversions_keep_values(
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
    source: str,
    target: str,
    values: list[Any],
    expected: list[Any],
) -> None:
    field = await new_field(admin, "Converted", source)
    tasks = await _tasks_with(admin, field["key"], values)
    change = await _accepted(await convert(admin, field["id"], target))
    assert change["kind"] == "convert"
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(owner, change["id"]))["state"] == "done"
    stored = await values_of(owner, field["key"])
    assert [stored[task] for task in tasks[: len(expected)]] == expected
    for task in tasks[: len(expected)]:
        assert await activity_count(owner, task, field["key"]) == 1 + 1  # the edit, the job
    view = (await read_field(admin, field["id"])).json()
    assert (view["type"], view["change"], view["revision"]) == (target, None, 2)


# AC3 (CF-10, AT-58 bullet 1): single-select to multi-select wraps each option in a list
async def test_at58_single_to_multi_select(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Level", "single_select", settings={"options": OPTIONS})
    low, medium = (option["id"] for option in field["settings"]["options"][:2])
    tasks = await _tasks_with(admin, field["key"], [low, medium])
    await _accepted(await convert(admin, field["id"], "multi_select"))
    await dispatch_and_work(runtime, jobs_app)
    assert await values_of(owner, field["key"]) == {tasks[0]: [low], tasks[1]: [medium]}
    view = (await read_field(admin, field["id"])).json()
    assert view["type"] == "multi_select"
    assert [option["id"] for option in view["settings"]["options"]] == [
        option["id"] for option in field["settings"]["options"]
    ]


# AC3 (CF-16, AT-122 last C bullet): single to multiple people succeeds and keeps the values.
# Multiple to single gets the rejection, with the message that a new field is necessary
async def test_at122_single_to_multiple_people(
    app: FastAPI,
    world: World,
    admin: Browser,
    owner: AsyncEngine,
    runtime: AsyncEngine,
    jobs_app: App,
) -> None:
    field = await new_field(admin, "Reviewer", "person", settings={"cardinality": "single"})
    person = str(world.users["contributor"])
    tasks = await _tasks_with(admin, field["key"], [[person]])
    assert (await convert(admin, field["id"], "person")).json() == NOT_ALLOWED  # no cardinality
    await _accepted(await convert(admin, field["id"], "person", "multiple"))
    await dispatch_and_work(runtime, jobs_app)
    assert await values_of(owner, field["key"]) == {tasks[0]: [person]}
    view = (await read_field(admin, field["id"])).json()
    assert view["settings"]["cardinality"] == "multiple"
    back = await convert(admin, field["id"], "person", "single")
    assert (back.status, back.json()) == (422, NOT_ALLOWED)


# AC3 (CF-10, AT-58 bullet 2): every other type change gets 422 with the new-field message.
# Nothing is queued and the field does not change
@pytest.mark.parametrize(
    ("source", "target"),
    [
        ("long_text", "text"),
        ("multi_select", "single_select"),
        ("text", "number"),
        ("text", "date"),
        ("checkbox", "text"),
        ("url", "text"),
        ("text", "text"),
        ("number", "date"),
    ],
)
async def test_at58_other_changes_rejected(
    admin: Browser, owner: AsyncEngine, source: str, target: str
) -> None:
    field = await new_field(admin, "Fixed", source)
    before = await highest_pos(owner)
    result = await convert(admin, field["id"], target)
    assert (result.status, result.json()) == (422, NOT_ALLOWED)
    assert await types_after(owner, before) == []
    assert (await read_field(admin, field["id"])).json()["revision"] == 1


# AC3 (CF-10, AT-58 bullets 4 and 6, AT-60 bullet 3): an option removal with a target moves the
# values, one activity entry for each changed task, and no task holds the removed option. A task
# with another option does not change
async def test_at58_option_removal_maps_to_target(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Level", "single_select", settings={"options": OPTIONS})
    low, medium, high = (option["id"] for option in field["settings"]["options"])
    tasks = await _tasks_with(admin, field["key"], [low, low, high])
    change = await _accepted(await remove_option(admin, field["id"], low, medium))
    assert change["kind"] == "remove_option"
    await dispatch_and_work(runtime, jobs_app)
    assert await values_of(owner, field["key"]) == {
        tasks[0]: medium,
        tasks[1]: medium,
        tasks[2]: high,
    }
    assert [await activity_count(owner, task, field["key"]) for task in tasks] == [2, 2, 1]
    view = (await read_field(admin, field["id"])).json()
    assert [option["id"] for option in view["settings"]["options"]] == [medium, high]
    assert [option["order"] for option in view["settings"]["options"]] == [0, 1]
    (row,) = [row for row in await audit_rows(owner) if row["action"] == "field.option_removed"]
    assert (row["details"]["option_id"], row["details"]["target_option_id"]) == (low, medium)


# AC3 (CF-10): a multi-select removal to empty drops the option. A value that held only that
# option becomes empty (the key leaves), a value with the target keeps one copy of it
async def test_multi_select_removal(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Tags", "multi_select", settings={"options": OPTIONS})
    low, medium, high = (option["id"] for option in field["settings"]["options"])
    tasks = await _tasks_with(admin, field["key"], [[low], [low, high], [medium, low]])
    await _accepted(await remove_option(admin, field["id"], low, None))
    await dispatch_and_work(runtime, jobs_app)
    assert await values_of(owner, field["key"]) == {tasks[1]: [high], tasks[2]: [medium]}
    field2 = await new_field(admin, "Tags 2", "multi_select", settings={"options": OPTIONS})
    low2, medium2, _ = (option["id"] for option in field2["settings"]["options"])
    tasks2 = await _tasks_with(admin, field2["key"], [[medium2, low2]])
    await _accepted(await remove_option(admin, field2["id"], low2, medium2))
    await dispatch_and_work(runtime, jobs_app)
    assert await values_of(owner, field2["key"]) == {tasks2[0]: [medium2]}


# AC2 (CF-10): an unknown option is a missing record. A target that is the removed option or not
# an option of the field is not valid. A field that is not a select field has no options
async def test_option_removal_requests(admin: Browser) -> None:
    field = await new_field(admin, "Level", "single_select", settings={"options": OPTIONS})
    low, medium, _ = (option["id"] for option in field["settings"]["options"])
    assert (await remove_option(admin, field["id"], "opt_zzzzzz", None)).status == 404
    assert (await remove_option(admin, field["id"], low, low)).status == 422
    assert (await remove_option(admin, field["id"], low, "opt_zzzzzz")).status == 422
    text_field = await new_field(admin, "Notes", "text")
    assert (await remove_option(admin, text_field["id"], low, None)).status == 404
    missing = await admin.send(
        "POST",
        f"/api/v1/fields/{field['id']}/options/{low}/remove",
        headers=write_headers(admin),
        body=b"{}",
    )
    assert missing.status == 422  # the target key is required: the mapping is always explicit
    assert (await remove_option(admin, field["id"], low, medium)).status == 202


# AC2 (packet 116, review of #175): a malformed option ID is a request validation error, 422, and
# starts no change. A well-formed ID that is not an option of the field stays a missing record
@pytest.mark.parametrize(
    "option_id", ["opt_ZZZZZZ", "opt_zzzzz", "opt_zzzzzzz", "low", "opt_iiiiii"]
)
async def test_malformed_option_id_rejected(
    admin: Browser, owner: AsyncEngine, option_id: str
) -> None:
    field = await new_field(admin, "Level", "single_select", settings={"options": OPTIONS})
    before = await highest_pos(owner)
    result = await remove_option(admin, field["id"], option_id, None)
    assert result.status == 422
    assert [(error["loc"], error["type"]) for error in result.json()["detail"]] == [
        (["path", "option_id"], "string_pattern_mismatch")
    ]
    assert await types_after(owner, before) == []
    assert (await read_field(admin, field["id"])).json()["change"] is None
    assert (await remove_option(admin, field["id"], "opt_zzzzzz", None)).status == 404


# AC2 (admission, spec 065 sections f and g): one active change for each field. A second request
# and every other change of the field get 409 `field_change_pending` until the change ends. The
# field shows "Waiting for the worker" (`pending_dispatch`, `dispatched`). Another field accepts
# changes
async def test_admission_and_pending_refusal(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Notes", "text")
    other = await new_field(admin, "Other", "text")
    change = await _accepted(await convert(admin, field["id"], "long_text"))
    for result in (
        await convert(admin, field["id"], "long_text"),
        await edit_field(admin, field["id"], {"label": "Renamed"}),
        await act(admin, field["id"], "retire"),
    ):
        assert (result.status, result.json()) == (409, PENDING)
    assert (await read_field(admin, field["id"])).json()["change"] == {
        "id": change["id"],
        "kind": "convert",
        "state": "pending_dispatch",
        "error": None,
    }
    assert (await edit_field(admin, other["id"], {"label": "Still open"})).status == 200
    await dispatch(runtime, jobs_app)
    assert (await read_field(admin, field["id"])).json()["change"]["state"] == "dispatched"
    await work(runtime, jobs_app)
    assert (await read_field(admin, field["id"])).json()["change"] is None
    assert (await edit_field(admin, field["id"], {"label": "Renamed"}, if_match=2)).status == 200


# AC2 (C, CF-10, CF-07, AC-24 rule 9, LIF-03): an organisation field needs an administrator. A
# project field needs its owner or an administrator. No change on an archived project. A field of
# a project that the actor cannot read is a missing record
async def test_authority(app: FastAPI, world: World, admin: Browser, owner: AsyncEngine) -> None:
    owner_browser = await world.browser(app, "owner")
    contributor = await world.browser(app, "contributor")
    organisation = await new_field(admin, "Org", "text")
    project = await new_field(owner_browser, "Project", "text", project=INTRANET)
    assert (await convert(contributor, organisation["id"], "long_text")).status == 403
    assert (await convert(owner_browser, organisation["id"], "long_text")).status == 403
    assert (await convert(contributor, project["id"], "long_text")).status == 403
    assert (await convert(owner_browser, project["id"], "long_text")).status == 202
    viewer = await world.browser(app, "viewer")
    assert (await convert(viewer, project["id"], "long_text")).status == 404
    other = await new_field(admin, "Archived later", "text", project=INTRANET)
    await _archive(owner)
    assert (await convert(admin, other["id"], "long_text")).status == 403


async def _archive(engine: AsyncEngine) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            text("UPDATE project SET archived = true WHERE id = :id"), {"id": INTRANET}
        )


# AC2 adversarial (CF-14): a promotion of a project field waits while a change is active
async def test_adversarial_promotion_refused_while_pending(
    app: FastAPI, world: World, admin: Browser
) -> None:
    owner_browser = await world.browser(app, "owner")
    project = await new_field(owner_browser, "Project", "text", project=INTRANET)
    await _accepted(await convert(owner_browser, project["id"], "long_text"))
    assert (await promote(admin, project["id"], 1)).json() == PENDING


# AC3 adversarial (AT-58 bullet 5): a value edit and a definition read during a waiting change
# see the old type. The job then converts every value, also the one written meanwhile
async def test_adversarial_edit_while_waiting(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Count", "number")
    (task,) = await _tasks_with(admin, field["key"], [1])
    await _accepted(await convert(admin, field["id"], "text"))
    await set_value(admin, task, field["key"], 7.25)
    assert (await read_field(admin, field["id"])).json()["type"] == "number"
    await dispatch_and_work(runtime, jobs_app)
    assert await values_of(owner, field["key"]) == {task: "7.25"}


# AC3 (C, CF-10, spec 110 edge case, LIF-03 note): an organisation field change updates tasks in
# every state. A task that is Done and archived in a Closed project, and a task of an archived
# project, are both converted, each with its activity entry
async def test_organisation_change_reaches_every_state(
    admin: Browser, owner: AsyncEngine, runtime: AsyncEngine, jobs_app: App
) -> None:
    field = await new_field(admin, "Count", "number")
    closed = await new_task(admin, project=RESEARCH, title="Closed")
    in_archive = await new_task(admin, title="In an archived project")
    await set_value(admin, closed["id"], field["key"], 3)
    await set_value(admin, in_archive["id"], field["key"], 4.5)
    async with owner.begin() as connection:
        await connection.execute(
            text("UPDATE task SET workflow_state = 'done', archived = true WHERE id = :id"),
            {"id": closed["id"]},
        )
        await connection.execute(
            text("UPDATE project SET lifecycle_status = 'completed' WHERE id = :id"),
            {"id": RESEARCH},
        )
    await _archive(owner)
    change = await _accepted(await convert(admin, field["id"], "text"))
    await dispatch_and_work(runtime, jobs_app)
    assert (await change_row(owner, change["id"]))["state"] == "done"
    assert await values_of(owner, field["key"]) == {
        closed["id"]: "3",
        in_archive["id"]: "4.5",
    }
    for task in (closed["id"], in_archive["id"]):
        assert await activity_count(owner, task, field["key"]) == 1 + 1  # the edit, the job
    assert (await read_field(admin, field["id"])).json()["type"] == "text"
