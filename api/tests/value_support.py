"""Helpers for the custom field value tests -- packet 086-field-values-api."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import value
from asgi_client import Result
from detail_support import activity, patch_task, read_task
from field_support import new_field
from identity_support import Browser

OPTIONS = [{"label": "High", "colour": "red"}, {"label": "Low", "colour": "green"}]
LINK_WITH_DETAIL_CHANGE = {
    "type": "link_with_detail_change",
    "title": "Change the project link without other fields.",
    "status": 422,
}
VALUE_KEYS = {
    "field_id",
    "key",
    "tier",
    "label",
    "help_text",
    "type",
    "settings",
    "display_order",
    "value",
}


def value_not_valid(key: str, label: str) -> dict[str, Any]:
    return {
        "type": "field_value_not_valid",
        "title": "A field value is not valid.",
        "status": 422,
        "key": key,
        "label": label,
    }


def person_not_available(key: str) -> dict[str, Any]:
    return {
        "type": "person_values_not_available",
        "title": "Person field values are not available yet.",
        "status": 422,
        "key": key,
    }


async def field(
    browser: Browser,
    type_: str = "text",
    project: uuid.UUID | None = None,
    label: str | None = None,
) -> dict[str, Any]:
    """A new task field of the type. Select fields get the options High and Low."""
    settings: dict[str, Any] = {}
    if type_.endswith("select"):
        settings = {"options": OPTIONS}
    elif type_ == "person":
        settings = {"cardinality": "multiple"}
    created: dict[str, Any] = await new_field(
        browser, label or type_, type_, project, settings=settings
    )
    return created


def option(definition: dict[str, Any], label: str) -> str:
    found = [o["id"] for o in definition["settings"]["options"] if o["label"] == label]
    return str(found[0])


async def set_values(
    browser: Browser, task_id: uuid.UUID | str, values: dict[str, Any], revision: int = 1
) -> Result:
    return await patch_task(browser, task_id, {"custom_values": values}, revision)


async def stored(engine: AsyncEngine, task_id: uuid.UUID | str) -> dict[str, Any]:
    found = await value(
        engine, "SELECT custom_values FROM task WHERE id = :id", id=uuid.UUID(str(task_id))
    )
    return dict(found)


async def revisions(engine: AsyncEngine, task_id: uuid.UUID | str) -> tuple[int, int]:
    found = await value(
        engine,
        "SELECT json_build_array(detail_revision, change_revision) FROM task WHERE id = :id",
        id=uuid.UUID(str(task_id)),
    )
    return int(found[0]), int(found[1])


async def shown_values(browser: Browser, task_id: uuid.UUID | str) -> dict[str, Any]:
    """The values of the task detail by key, absent keys as None."""
    result = await read_task(browser, task_id)
    assert result.status == 200, result.body
    return {item["key"]: item["value"] for item in result.json()["custom_fields"]}


async def value_entries(browser: Browser, task_id: uuid.UUID | str) -> list[dict[str, Any]]:
    """The value entries of the task activity, newest first."""
    result = await activity(browser, task_id)
    assert result.status == 200, result.body
    actions = ("task.custom_values_changed", "task.custom_values_removed")
    return [entry for entry in result.json()["items"] if entry["action"] in actions]
