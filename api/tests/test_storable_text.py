"""Client text that PostgreSQL cannot store gives 422, never 500 -- packet 012 AC21 (round 2).

PostgreSQL refuses the NUL character in a text column, and psycopg cannot encode an unpaired
surrogate. `pm.common.text.storable_text()` refuses both at validation time. A walk over every
route checks that each client-supplied string refuses NUL, so a new field cannot miss the rule.
"""

from __future__ import annotations

import json
import types
import typing
from collections.abc import Iterator
from typing import Annotated, Any

import pytest
from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, iter_route_contexts
from pydantic import BaseModel, TypeAdapter, ValidationError

from access_support import World, get, value
from identity_support import identity_settings
from pm.common.pagination import InvalidCursorError, text_key
from pm.config import RuntimeSettings
from pm.main import create_app
from pm.operator.access_fixture import project_id, team_id
from task_support import post, write_headers

URL = "postgresql+psycopg://u:p@127.0.0.1:1/pm?sslmode=require"
PLATFORM, INTRANET = team_id("Platform"), project_id("Intranet refresh")
BAD_TEXT = ["Launch\x00", "\x00", "a\x00b"]

# Query strings that never reach the database as text, and why. A new string query parameter
# fails test_every_client_string_refuses_nul until somebody reviews it here.
QUERY_STRINGS = {
    "cursor": "decoded by pm.common.pagination: bad base64 or a NUL key gives 400",
    "code": "/auth/callback: sent to the issuer only",
    "state": "/auth/callback: compared in memory with the stored state",
    "error": "/auth/callback: only compared with None",
    # Packet 024 (KX-03): the board text filter reaches the database as a bound LIKE parameter.
    # StorableText refuses a NUL with 422 (test_board_filters_api.py::test_text_limits).
    "q": "board filter text: StorableText, then a bound ILIKE parameter with escaped wildcards",
    # Packet 037 (FND-01): the search term uses the same name and the same rule. StorableText
    # refuses a NUL with 422 (test_search_api.py::test_term_validation).
    # Packet 097 (CF-15): the board sort became a string with a pattern of the standard options
    # and `cf.<key>`. The pattern refuses a NUL with 422. Only the key reaches SQL, as a bound
    # parameter (test_board_field_sort_api.py::test_malformed_sort_refused).
    "sort": "board sort: a pattern of the standard options and cf.<key>, then a bound key",
}


async def _counts(world: World) -> tuple[int, int, int]:
    projects = await value(world.engine, "SELECT count(*) FROM project")
    tasks = await value(world.engine, "SELECT count(*) FROM task")
    events = await value(world.engine, "SELECT count(*) FROM activity")
    return projects, tasks, events


# AC21: a NUL in the project name or description gives 422. No row and no event is written.
@pytest.mark.parametrize("field", ["name", "description"])
@pytest.mark.parametrize("bad", BAD_TEXT)
async def test_project_text_with_nul(app: FastAPI, world: World, field: str, bad: str) -> None:
    before = await _counts(world)
    body = {"name": "Launch", field: bad}
    result = await post(await world.browser(app, "owner"), "/api/v1/projects", body)
    assert result.status == 422, result.body
    # The 422 body never echoes the client value (round 2: an unencodable echo gave 500).
    assert all(set(error) == {"type", "loc", "msg"} for error in result.json()["detail"])
    assert b"\\u0000" not in result.body and b"\x00" not in result.body
    assert await _counts(world) == before


# AC21: a NUL in the task title or description gives 422. No task and no event is written.
@pytest.mark.parametrize("field", ["title", "description"])
@pytest.mark.parametrize("bad", BAD_TEXT)
async def test_task_text_with_nul(app: FastAPI, world: World, field: str, bad: str) -> None:
    before = await _counts(world)
    body = {"title": "Draft", "team_id": str(PLATFORM), "project_id": str(INTRANET), field: bad}
    result = await post(await world.browser(app, "owner"), "/api/v1/tasks", body)
    assert result.status == 422, result.body
    assert await _counts(world) == before


# AC21 adversarial: an unpaired surrogate escape in the JSON body gives 422 or 400, never 500
@pytest.mark.parametrize("path", ["/api/v1/projects", "/api/v1/tasks"])
async def test_unpaired_surrogate(app: FastAPI, world: World, path: str) -> None:
    browser = await world.browser(app, "owner")
    raw = json.dumps({"name": "x", "title": "x", "team_id": str(PLATFORM)})
    raw = raw.replace('"x"', '"bad \\ud800 text"')
    result = await browser.send("POST", path, headers=write_headers(browser), body=raw.encode())
    assert result.status in {400, 422}, result.body
    assert await _counts(world) == (6, 0, 0)


# AC21: a cursor with a NUL gives the 400 invalid_cursor body, raw or inside the decoded key
async def test_cursor_with_nul(app: FastAPI, world: World) -> None:
    browser = await world.browser(app, "admin")
    for path in ("/api/v1/projects", "/api/v1/teams"):
        result = await get(browser, path, "cursor=ab%00cd")
        assert (result.status, result.json()["type"]) == (400, "invalid_cursor")
    with pytest.raises(InvalidCursorError):
        text_key("Data\x00", 100)


def _params(dependant: Dependant) -> Iterator[tuple[str, str, Any]]:
    for param in dependant.query_params:
        yield "query", param.name, param.field_info.annotation
    for param in dependant.body_params:
        yield "body", param.name, param.field_info.annotation
    for child in dependant.dependencies:
        yield from _params(child)


def _has_str(annotation: Any) -> bool:
    if annotation is str:
        return True
    return any(_has_str(arg) for arg in typing.get_args(annotation))


def _model_string_fields(model: type[BaseModel], prefix: str) -> Iterator[tuple[str, Any]]:
    """Every field of a request model, also nested, that can hold a client string."""
    for name, field in model.model_fields.items():
        annotation = field.annotation
        nested = [a for a in typing.get_args(annotation) or (annotation,) if _is_model(a)]
        for inner in nested:
            yield from _model_string_fields(inner, f"{prefix}.{name}")
        if _has_str(annotation):
            if field.metadata:
                yield f"{prefix}.{name}", Annotated[(annotation, *field.metadata)]
            else:
                yield f"{prefix}.{name}", annotation


def _is_model(annotation: Any) -> bool:
    return isinstance(annotation, type) and issubclass(annotation, BaseModel)


def _client_strings(app: FastAPI) -> tuple[dict[str, Any], set[str]]:
    body_fields: dict[str, Any] = {}
    query_names: set[str] = set()
    for context in iter_route_contexts(app.routes):
        route = context.original_route
        if not isinstance(route, APIRoute):
            continue
        dependant = getattr(context, "dependant", None) or route.dependant
        for kind, name, annotation in _params(dependant):
            if kind == "body" and _is_model(annotation):
                body_fields.update(_model_string_fields(annotation, annotation.__name__))
            elif kind == "body" and _has_str(annotation):
                body_fields[f"{route.path}:{name}"] = annotation
            elif _has_str(annotation):
                query_names.add(name)
    return body_fields, query_names


# AC21 (generalising check): every client string in a request body refuses NUL at validation,
# and every string query parameter is a reviewed one that never reaches the database as text
async def test_every_client_string_refuses_nul() -> None:
    app = create_app(RuntimeSettings(database_url=URL), identity_settings())
    try:
        body_fields, query_names = _client_strings(app)
    finally:
        await app.state.engine.dispose()
    assert set(body_fields) >= {
        "ProjectCreate.name",
        "ProjectCreate.description",
        "TaskCreate.title",
        "TaskCreate.description",
    }
    for annotation in body_fields.values():
        with pytest.raises(ValidationError):
            TypeAdapter(annotation).validate_python("ok\x00")
    assert query_names == set(QUERY_STRINGS)


# AC21 adversarial: the walk finds a new string field that forgets the rule
def test_adversarial_walk_finds_unchecked_field() -> None:
    class Probe(BaseModel):
        note: str | None = None
        inner: types.SimpleNamespace | None = None

        model_config = {"arbitrary_types_allowed": True}

    ((name, annotation),) = list(_model_string_fields(Probe, "Probe"))
    assert name == "Probe.note"
    assert TypeAdapter(annotation).validate_python("ok\x00") == "ok\x00"
