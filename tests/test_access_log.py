"""The Uvicorn access log is off on every start path -- packet 007, review round 2.

AC28 (finding 4, OPS-04). The access log line holds the full request line, so the
`/auth/callback?code=...&state=...` query string would reach the log.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

START_FILES = ["deploy/app/entrypoint.sh", "Makefile", "deploy/compose/compose.yaml"]
START_FILES += ["README.md", "CLAUDE.md", "Dockerfile"]
UVICORN_COMMAND = re.compile(r"\buvicorn\b(?!\.run|==)")


def _command_lines(text: str) -> list[str]:
    """Lines that start Uvicorn from a shell, joined with their continuation lines."""
    joined = re.sub(r"\s*\\\n\s*", " ", text)
    return [line for line in joined.splitlines() if UVICORN_COMMAND.search(line)]


def _missing_flag(text: str) -> list[str]:
    return [line.strip() for line in _command_lines(text) if "--no-access-log" not in line]


# AC28: every shell command that starts Uvicorn turns the access log off
@pytest.mark.parametrize("path", START_FILES)
def test_shell_start_paths_have_no_access_log(path: str) -> None:
    assert _missing_flag(Path(path).read_text(encoding="utf-8")) == []


# AC28: the entry point starts Uvicorn, and with the flag
def test_entrypoint_starts_uvicorn_without_access_log() -> None:
    lines = _command_lines(Path("deploy/app/entrypoint.sh").read_text(encoding="utf-8"))
    assert lines and all("--no-access-log" in line for line in lines)


# Packet 027 AC3 (P, ARCHITECTURE.md 6.8): Uvicorn refuses a live message of more than 16 KiB
# before it buffers it. The application checks the same limit.
def test_entrypoint_limits_websocket_messages() -> None:
    lines = _command_lines(Path("deploy/app/entrypoint.sh").read_text(encoding="utf-8"))
    assert lines and all("--ws-max-size 16384" in line for line in lines)


def _run_calls(source: str) -> list[ast.Call]:
    return [
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "run"
        and getattr(node.func.value, "id", None) == "uvicorn"
    ]


def _access_log_off(call: ast.Call) -> bool:
    return any(
        k.arg == "access_log" and isinstance(k.value, ast.Constant) and k.value.value is False
        for k in call.keywords
    )


# AC28: `python -m pm` (the README and CLAUDE.md command) passes access_log=False
def test_main_module_turns_access_log_off() -> None:
    calls = _run_calls(Path("api/src/pm/__main__.py").read_text(encoding="utf-8"))
    assert calls and all(_access_log_off(call) for call in calls)


# AC28 adversarial: the checks find a start path without the flag
def test_adversarial_missing_flag_detected() -> None:
    script = "exec uvicorn --factory pm.main:create_app \\\n    --port 8000\n"
    assert _missing_flag(script) == ["exec uvicorn --factory pm.main:create_app --port 8000"]
    assert not _access_log_off(_run_calls("uvicorn.run('pm.main:create_app', factory=True)")[0])
