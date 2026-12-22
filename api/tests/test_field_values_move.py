"""Custom field values on a project move -- packet 086 AC6 and AC7.

Spec 065 sections d and f. CF-17, CF-14, DEC-28.1 (C). AC-25 rule 23 (C). AT-82 and AT-123 (move,
preview, activity and audit, the refused combined PATCH, promotion after the move with I3-11).
The `log_details` keyword of `write_audit()` (spec 065 section d, OPS-04).
"""

from __future__ import annotations

import json
import logging
from typing import Any

import pytest
from fastapi import FastAPI

from access_support import World
from admin_support import audit_rows
from detail_support import INTRANET, RESEARCH, new_task, patch_task, read_task
from field_support import act, audit, promote
from link_support import link, options
from task_support import NOT_FOUND
from value_support import (
    LINK_WITH_DETAIL_CHANGE,
    field,
    revisions,
    set_values,
    shown_values,
    stored,
    value_entries,
)

SECRET = "Pre-move secret 7731"


async def _moved_task(app: FastAPI, world: World) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    """A task in Intranet with an organisation value and an Intranet value."""
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    org = await field(admin, "text", label="Org")
    project = await field(owner, "text", project=INTRANET, label="Intranet only")
    task = await new_task(owner)
    values = {org["key"]: "Stays", project["key"]: SECRET}
    assert (await set_values(owner, task["id"], values)).status == 200
    return task, org, project


# AC6 (CF-17, DEC-28.1, AT-123): a move removes the source project's values in the same
# transaction. Organisation values stay. The removed value is in the administrator audit only.
async def test_at123_move_removes_source_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    task, org, project = await _moved_task(app, world)
    assert (await link(owner, task["id"], RESEARCH, if_match=2)).status == 200
    assert await stored(world.engine, task["id"]) == {org["key"]: "Stays"}
    (row,) = [
        r for r in await audit_rows(world.engine) if r["action"] == "task.custom_values_removed"
    ]
    assert row["details"] == {
        "task_id": task["id"],
        "from_project_id": str(INTRANET),
        "to_project_id": str(RESEARCH),
        "values": {project["key"]: SECRET},
    }
    admin = await world.browser(app, "admin")
    found = await audit(admin, f"task_id={task['id']}")  # AT-82: the audit read route
    assert found.status == 200
    assert SECRET in found.body.decode()


# AC6 (CF-17, AC-25 rule 23): the removal entry names the source project, never a key or value.
# The task detail and the activity show no removed value to an ordinary reader.
async def test_at123_removal_activity_without_values(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    task, org, project = await _moved_task(app, world)
    assert (await link(owner, task["id"], RESEARCH, if_match=2)).status == 200
    contributor = await world.browser(app, "contributor")
    for reader in (owner, contributor):
        assert await shown_values(reader, task["id"]) == {org["key"]: "Stays"}
        entries = await value_entries(reader, task["id"])
        assert [entry["action"] for entry in entries] == [
            "task.custom_values_removed",
            "task.custom_values_changed",
        ]
        removed, changed = entries
        assert removed["project"]["name"] == "Intranet refresh"
        assert set(removed) == {"id", "occurred_at", "action", "actor", "project"}
        assert [item["key"] for item in changed["changes"]] == [org["key"]]
        assert SECRET not in json.dumps(entries)


# AC6 (CF-17, C): a move to no project (operational work) also removes the values
async def test_cf17_move_to_operational_removes(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    task, org, _project = await _moved_task(app, world)
    assert (await link(owner, task["id"], None, if_match=2)).status == 200
    assert await stored(world.engine, task["id"]) == {org["key"]: "Stays"}


# AC6 (CF-17, C): the move preview names the fields whose values the move removes, without values
async def test_cf17_preview_names_removed_fields(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    task, _org, project = await _moved_task(app, world)
    result = await options(owner, task["id"])
    assert result.status == 200
    assert result.json()["removed_fields"] == [{"key": project["key"], "label": "Intranet only"}]
    assert SECRET not in result.body.decode()


# AC6 (spec 065 section d, OPS-04): the captured log lines of the move request hold no removed
# value. The audit line holds the action and the IDs.
async def test_move_log_lines_hold_no_removed_value(
    app: FastAPI, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    owner = await world.browser(app, "owner")
    task, _org, _project = await _moved_task(app, world)
    caplog.clear()
    with caplog.at_level(logging.DEBUG):
        assert (await link(owner, task["id"], RESEARCH, if_match=2)).status == 200
    assert caplog.records
    assert all(SECRET not in record.getMessage() for record in caplog.records)
    (line,) = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.name == "pm.audit" and "custom_values_removed" in record.getMessage()
    ]
    assert set(line) == {
        "action",
        "operator_account",
        "target_user_id",
        "task_id",
        "from_project_id",
        "to_project_id",
    }


# AC6 (packet 084 Follow-up, OPS-04): the field definition audit logs the IDs and the change kind,
# never the label or help text. The database row keeps them.
async def test_definition_audit_log_without_labels(
    app: FastAPI, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    owner = await world.browser(app, "owner")
    with caplog.at_level(logging.INFO, logger="pm.audit"):
        await field(owner, "text", project=INTRANET, label="Confidential label 5512")
    lines = [r.getMessage() for r in caplog.records if r.name == "pm.audit"]
    assert lines and all("Confidential" not in line for line in lines)
    assert "Confidential label 5512" in json.dumps(await audit_rows(world.engine))


# AC7 (AT-123, spec 065 round 7): a PATCH with `project_id` and `custom_values` gets 422
# `link_with_detail_change` after the authority check. Nothing changes.
async def test_at123_combined_patch_refused(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    task, org, project = await _moved_task(app, world)
    body = {"project_id": str(RESEARCH), "custom_values": {org["key"]: "New"}}
    result = await patch_task(owner, task["id"], body, 2)
    assert (result.status, result.json()) == (422, LINK_WITH_DETAIL_CHANGE)
    assert await stored(world.engine, task["id"]) == {org["key"]: "Stays", project["key"]: SECRET}
    assert await revisions(world.engine, task["id"]) == (2, 2)
    viewer = await world.browser(app, "viewer")
    denied = await patch_task(viewer, task["id"], body, 2)  # the authority check comes first
    assert (denied.status, denied.json()) == (404, NOT_FOUND)


# AC7 (AT-82, AT-123, CF-14, CF-17, DEC-28.1, spec 065 section d New test I3-12): move from P1 to
# P2, then promote the P1 field, then move back to P1. No ordinary reader sees a pre-move value at
# any step, in the task detail or in the activity. A new value after the move back shows.
async def test_at82_move_promote_move_back(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    contributor = await world.browser(app, "contributor")
    task, _org, project = await _moved_task(app, world)

    async def no_secret() -> None:
        for reader in (owner, contributor):
            detail = await read_task(reader, task["id"])
            entries = await value_entries(reader, task["id"])
            assert SECRET not in detail.body.decode() + json.dumps(entries)

    assert (await link(owner, task["id"], RESEARCH, if_match=2)).status == 200
    await no_secret()
    assert (await promote(admin, project["id"])).status == 200
    await no_secret()
    assert (await shown_values(owner, task["id"]))[project["key"]] is None
    detail = (await read_task(owner, task["id"])).json()
    back = await link(owner, task["id"], INTRANET, if_match=detail["detail_revision"])
    assert back.status == 200
    await no_secret()
    assert project["key"] not in await stored(world.engine, task["id"])
    detail = (await read_task(owner, task["id"])).json()
    again = await set_values(
        owner, task["id"], {project["key"]: "After"}, detail["detail_revision"]
    )
    assert again.status == 200
    assert (await shown_values(contributor, task["id"]))[project["key"]] == "After"
    await no_secret()


# AC7 (AC-25 rule 23): after a move back without promotion, the old entries of the P1 scope stay
# hidden, also an entry whose value was cleared before the move (it wrote no removal)
async def test_ac25_move_back_hides_cleared_value_entries(app: FastAPI, world: World) -> None:
    owner = await world.browser(app, "owner")
    admin = await world.browser(app, "admin")
    project = await field(owner, "text", project=INTRANET)
    task = await new_task(owner)
    await set_values(owner, task["id"], {project["key"]: SECRET})
    await set_values(owner, task["id"], {project["key"]: None}, 2)
    assert (await link(owner, task["id"], RESEARCH, if_match=3)).status == 200
    assert (await link(owner, task["id"], INTRANET, if_match=4)).status == 200
    assert await value_entries(owner, task["id"]) == []
    assert await value_entries(admin, task["id"]) == []


# AC6 (CF-17, round 2): a move also removes the value of a RETIRED source project field. The audit
# row keeps it, and neither the activity nor the log lines hold it.
async def test_cf17_move_removes_retired_field_value(
    app: FastAPI, world: World, caplog: pytest.LogCaptureFixture
) -> None:
    owner = await world.browser(app, "owner")
    task, org, project = await _moved_task(app, world)
    assert (await act(owner, project["id"], "retire")).status == 200
    caplog.clear()
    with caplog.at_level(logging.DEBUG):
        assert (await link(owner, task["id"], RESEARCH, if_match=2)).status == 200
    assert await stored(world.engine, task["id"]) == {org["key"]: "Stays"}
    rows = [
        r for r in await audit_rows(world.engine) if r["action"] == "task.custom_values_removed"
    ]
    assert rows[0]["details"]["values"] == {project["key"]: SECRET}
    assert all(SECRET not in record.getMessage() for record in caplog.records)
    assert SECRET not in json.dumps(await value_entries(owner, task["id"]))
