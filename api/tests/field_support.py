"""Helpers for the field definition tests -- packet 084-field-definitions-api."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

from access_support import get, run, value
from asgi_client import Result
from identity_support import Browser
from task_support import post, write_headers

FIELD_KEYS = {
    "id",
    "key",
    "tier",
    "record_type",
    "project_id",
    "label",
    "help_text",
    "type",
    "settings",
    "display_order",
    "state",
    "revision",
    "required_on_create",
    "show_on_cards",
    "contributors_only",
    "show_in_summary",
    "change",  # packet 110: the active or failed CF-10 change
}
KEY_FORM = r"f_[0-9a-hjkmnp-tv-z]{6}"
FIELD_LIMIT_REACHED = {
    "type": "field_limit_reached",
    "title": "The limit of active fields is reached.",
    "status": 409,
}
RECORD_TYPE_NOT_AVAILABLE = {
    "type": "record_type_not_available",
    "title": "Custom fields on this record type are not available yet.",
    "status": 422,
}
SETTINGS_NOT_VALID = {
    "type": "field_settings_not_valid",
    "title": "The settings or flags are not valid for this field.",
    "status": 422,
}
OPTION_REMOVAL_NOT_ALLOWED = {
    "type": "option_removal_not_allowed",
    "title": "Remove an option with the remove option action.",
    "status": 422,
}
NOT_PROMOTABLE = {
    "type": "field_not_promotable",
    "title": "Only an active project custom field can be promoted.",
    "status": 409,
}


def key_not_available(key: str) -> dict[str, Any]:
    return {
        "type": "field_key_not_available",
        "title": "A field key is not available.",
        "status": 422,
        "key": key,
    }


async def create_field(
    browser: Browser,
    label: str = "Priority",
    type_: str = "text",
    project: uuid.UUID | str | None = None,
    **extra: Any,
) -> Result:
    body: dict[str, Any] = {"record_type": "task", "label": label, "type": type_, **extra}
    if project is not None:
        body["project_id"] = str(project)
    return await post(browser, "/api/v1/fields", body)


async def new_field(
    browser: Browser,
    label: str = "Priority",
    type_: str = "text",
    project: uuid.UUID | str | None = None,
    **extra: Any,
) -> Any:
    result = await create_field(browser, label, type_, project, **extra)
    assert result.status == 201, result.body
    return result.json()


async def list_fields(browser: Browser, query: str = "record_type=task") -> Result:
    return await get(browser, "/api/v1/fields", query)


async def read_field(browser: Browser, field_id: uuid.UUID | str) -> Result:
    return await get(browser, f"/api/v1/fields/{field_id}")


async def edit_field(
    browser: Browser, field_id: uuid.UUID | str, body: dict[str, Any], if_match: int | None = 1
) -> Result:
    headers = write_headers(browser)
    if if_match is not None:
        headers["if-match"] = f'"{if_match}"'
    encoded = json.dumps(body).encode()
    return await browser.send("PATCH", f"/api/v1/fields/{field_id}", headers=headers, body=encoded)


async def act(browser: Browser, field_id: uuid.UUID | str, verb: str) -> Result:
    """`verb` is `retire` or `restore`."""
    path = f"/api/v1/fields/{field_id}/{verb}"
    return await browser.send("POST", path, headers=write_headers(browser), body=b"")


async def preview(browser: Browser, field_id: uuid.UUID | str) -> Result:
    return await get(browser, f"/api/v1/fields/{field_id}/promotion")


async def promote(browser: Browser, field_id: uuid.UUID | str, if_match: int | None = 1) -> Result:
    headers = write_headers(browser)
    if if_match is not None:
        headers["if-match"] = f'"{if_match}"'
    path = f"/api/v1/fields/{field_id}/promote"
    return await browser.send("POST", path, headers=headers, body=b"")


async def card_fields(browser: Browser, project: uuid.UUID | str, keys: list[str]) -> Result:
    path = f"/api/v1/projects/{project}/card-fields"
    encoded = json.dumps({"keys": keys}).encode()
    return await browser.send("PUT", path, headers=write_headers(browser), body=encoded)


async def audit(browser: Browser, query: str) -> Result:
    return await get(browser, "/api/v1/admin/audit", query)


async def definitions(engine: AsyncEngine) -> list[dict[str, Any]]:
    rows = await value(
        engine, "SELECT coalesce(json_agg(f ORDER BY f.id), '[]') FROM field_definition f"
    )
    return list(rows)


async def card_keys(engine: AsyncEngine, project: uuid.UUID) -> list[str]:
    found = await value(engine, "SELECT card_field_keys FROM project WHERE id = :id", id=project)
    return list(found)


async def insert_fields(
    engine: AsyncEngine,
    creator: uuid.UUID,
    count: int,
    project: uuid.UUID | None = None,
    state: str = "active",
    start: int = 1,
    record_type: str = "task",
) -> None:
    """`count` text definitions on tasks in one statement, for the CF-11 limits. The keys are
    `f_` and the number in 6 hexadecimal digits, which fit the key form. Packet 163: another
    `record_type`."""
    tier = "organisation" if project is None else "project"
    await run(
        engine,
        "INSERT INTO field_definition (id, key, tier, record_type, project_id, label, type,"
        " display_order, state, created_by, updated_by)"
        " SELECT gen_random_uuid(), 'f_' || lpad(to_hex(n), 6, '0'), :tier, :record_type,"
        " :project, 'Field ' || n, 'text', n, :state, :u, :u"
        " FROM generate_series(CAST(:start AS integer), CAST(:stop AS integer)) AS n",
        tier=tier,
        record_type=record_type,
        project=project,
        state=state,
        u=creator,
        start=start,
        stop=start + count - 1,
    )
