"""The names that ARCHITECTURE.md gives exist in the code -- packet 103 AC6.

The check goes from the document to the code: every route of a section 10.2 route table, every
action of the section 4.5 action list and every problem type of the 10.2 Errors row. The other
direction fails on gaps from packets before 069, which packet 103 does not fill.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from pathlib import Path

import pytest
from fastapi.routing import APIRoute

import pm
from pm.policy.actions import Action

ARCHITECTURE = Path("docs/ARCHITECTURE.md")
METHODS = "GET|POST|PUT|PATCH|DELETE"
ROUTE_CELL = re.compile(rf"^\| `({METHODS}) (/api/v1/[^`?]*)` \|", re.M)
DOTTED = re.compile(r"`([a-z_]+(?:\.[a-z_]+)+)`")
SNAKE = re.compile(r"`([a-z][a-z_]*)`")
TYPE_IN_CODE = re.compile(r"(?:\"type\": |_TYPE = )\"([a-z][a-z_]*)\"")
# Backticked words of the Errors row that are body members or headers, not problem types.
NOT_TYPES = {"type", "current", "input", "ctx", "detail", "key", "label"}


def _text() -> str:
    raw = ARCHITECTURE.read_bytes()
    assert b"\n" not in raw.replace(b"\r\n", b""), "ARCHITECTURE.md must keep CRLF"
    return raw.decode("utf-8").replace("\r\n", "\n")


def _between(text: str, start: str, end: str) -> str:
    head, found, rest = text.partition(start)
    assert found, start
    body, found, _ = rest.partition(end)
    assert found, end
    return body


def _shape(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{}", path.rstrip("/"))


def _code_routes() -> set[tuple[str, str]]:
    routes: set[tuple[str, str]] = set()
    for module in pkgutil.walk_packages(pm.__path__, "pm."):
        if not module.name.endswith(".router"):
            continue
        router = importlib.import_module(module.name).router
        for route in router.routes:
            if isinstance(route, APIRoute):
                routes |= {(method, _shape(route.path)) for method in route.methods}
    return routes


def _doc_routes(text: str) -> set[tuple[str, str]]:
    section = _between(text, "### 10.2 API-first internal API", "## 11. ")
    return {(method, _shape(path)) for method, path in ROUTE_CELL.findall(section)}


def _doc_actions(text: str) -> set[str]:
    block = _between(text, "**Action names (P).**", "- **Authority inside the write transaction")
    return set(DOTTED.findall(block))


def _errors_row(text: str) -> str:
    return next(line for line in text.splitlines() if line.startswith("| Errors |"))


def _doc_types(text: str) -> set[str]:
    return set(SNAKE.findall(_errors_row(text))) - NOT_TYPES


def _code_types() -> set[str]:
    found: set[str] = set()
    for path in Path("api/src/pm").rglob("*.py"):
        found |= set(TYPE_IN_CODE.findall(path.read_text(encoding="utf-8")))
    return found


# AC6: every route of the 10.2 route tables exists, with its method
def test_route_tables_name_existing_routes() -> None:
    routes = _doc_routes(_text())
    assert ("GET", "/api/v1/teams/{}/board") in routes  # packet 075
    assert ("POST", "/api/v1/tasks/bulk") in routes  # packet 087
    assert ("GET", "/api/v1/people") in routes  # packet 094
    assert routes - _code_routes() == set()


# AC6: every action of the 4.5 action list is an action of the policy module
def test_action_list_names_existing_actions() -> None:
    actions = _doc_actions(_text())
    assert {"comment.hide", "field.people.read", "audit.read"} <= actions
    assert actions - {action.value for action in Action} == set()


# AC6: every problem type of the Errors row exists in the code
def test_errors_row_names_existing_types() -> None:
    types = _doc_types(_text())
    assert {"comment_hidden", "field_value_not_valid", "bulk_stale"} <= types
    assert types - _code_types() == set()


# AC6 adversarial: an invented route, a wrong method and a wrong path segment are caught
@pytest.mark.parametrize(
    "row",
    [
        "| `GET /api/v1/tasks/{task_id}/watchers` | `task.read` | Invented |",
        "| `DELETE /api/v1/comments/{comment_id}` | `comment.hide` | No delete (CO-01) |",
        "| `GET /api/v1/team-board` | `team.board.read` | Missing plural |",
    ],
)
def test_adversarial_invented_route_detected(row: str) -> None:
    text = _text().replace("## 11. ", f"{row}\n\n## 11. ", 1)
    assert len(_doc_routes(text) - _code_routes()) == 1


# AC6 adversarial: an action name that the policy module lacks is caught
@pytest.mark.parametrize("name", ["comment.delete", "field.values.read", "audit.write"])
def test_adversarial_invented_action_detected(name: str) -> None:
    marker = "- **Authority inside the write transaction"
    text = _text().replace(marker, f"  - `{name}`\n{marker}", 1)
    assert _doc_actions(text) - {action.value for action in Action} == {name}


# AC6 adversarial: a problem type that the code lacks is caught. Packet 110 built
# `field_change_pending`, so the second name is `field_change_lost`
@pytest.mark.parametrize("name", ["comment_deleted", "field_change_lost", "bulk_partial"])
def test_adversarial_invented_type_detected(name: str) -> None:
    row = _errors_row(_text())
    text = _text().replace(row, row.removesuffix(" |") + f" `{name}` (`409`) |", 1)
    assert _doc_types(text) - _code_types() == {name}
