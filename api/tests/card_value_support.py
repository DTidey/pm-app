"""Helpers for the card field value tests -- packet 102-card-field-api."""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastapi import FastAPI
from sqlalchemy import event

from access_support import World, run
from detail_support import PLATFORM, RESEARCH
from field_support import card_fields, edit_field
from identity_support import Browser
from value_support import field

CARD_FIELD_KEYS = {"field_id", "key", "tier", "label", "type", "settings", "display_order"}
CARD_VALUE_KEYS = {"key", "value", "people"}
READS = {
    "project-board": f"/api/v1/projects/{RESEARCH}/board",
    "project-column": f"/api/v1/projects/{RESEARCH}/board/columns/todo",
    "team-board": f"/api/v1/teams/{PLATFORM}/board",
    "team-column": f"/api/v1/teams/{PLATFORM}/board/columns/todo",
}


def todo_cards(body: dict[str, Any]) -> list[dict[str, Any]]:
    """The To Do cards of a board answer or of a column page answer."""
    if "columns" in body:
        (column,) = [c for c in body["columns"] if c["status"] == "todo"]
        items: list[dict[str, Any]] = column["items"]
        return items
    found: list[dict[str, Any]] = body["items"]
    return found


def shown_keys(body: dict[str, Any]) -> list[str]:
    return [item["key"] for item in body["card_fields"]]


def values_of(card: dict[str, Any]) -> dict[str, Any]:
    """The card values by key, in answer order."""
    return {item["key"]: item["value"] for item in card["card_values"]}


def by_title(body: dict[str, Any], title: str) -> dict[str, Any]:
    (found,) = [card for card in todo_cards(body) if card["title"] == title]
    return found


async def set_card_keys(admin: Browser, project: uuid.UUID, keys: list[str]) -> None:
    result = await card_fields(admin, project, keys)
    assert result.status == 200, result.body


async def shown_setup(admin: Browser) -> dict[str, dict[str, Any]]:
    """Two organisation fields, one with "show on cards", and two Research custom fields, one in
    `card_field_keys`. An Intranet custom field too."""
    found = {
        "shown": await field(admin, "text", label="Shown"),
        "hidden": await field(admin, "text", label="Hidden"),
        "chosen": await field(admin, "text", RESEARCH, label="Chosen"),
        "other": await field(admin, "text", RESEARCH, label="Other"),
    }
    await flag(admin, found["shown"], True)
    await set_card_keys(admin, RESEARCH, [found["chosen"]["key"]])
    return found


async def flag(admin: Browser, definition: dict[str, Any], on: bool) -> dict[str, Any]:
    """Set "show on cards" of an organisation field. The field keeps its new revision."""
    result = await edit_field(
        admin, definition["id"], {"show_on_cards": on}, definition["revision"]
    )
    assert result.status == 200, result.body
    definition.update(result.json())
    return definition


@contextmanager
def statements(app: FastAPI) -> Iterator[list[str]]:
    """The SQL statements of the API engine while the block runs."""
    traced: list[str] = []
    engine = app.state.engine.sync_engine

    def trace(_conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
        traced.append(statement)

    event.listen(engine, "before_cursor_execute", trace)
    try:
        yield traced
    finally:
        event.remove(engine, "before_cursor_execute", trace)


async def bulk_cards(world: World, count: int, values: dict[str, Any], state: str = "todo") -> None:
    """`count` Research cards of Platform in one statement, each with these values."""
    await run(
        world.engine,
        "INSERT INTO task (id, title, team_id, project_id, workflow_state, project_board_rank,"
        " team_board_rank, created_by, updated_by, custom_values)"
        " SELECT gen_random_uuid(), :state || ' ' || lpad(n::text, 4, '0'), :team, :project,"
        " :state, 'a' || lpad(n::text, 6, '0'), 'a' || lpad(n::text, 6, '0'), :by, :by,"
        " CAST(:values AS jsonb)"
        " FROM generate_series(1, CAST(:count AS integer)) AS n",
        state=state,
        team=PLATFORM,
        project=RESEARCH,
        by=world.users["admin"],
        values=json.dumps(values),
        count=count,
    )
