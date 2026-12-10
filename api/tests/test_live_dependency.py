"""The pinned WebSocket library -- packet 027 AC1. No Docker.

C (DEC-45.2): `websockets==17.4` is a runtime dependency, pinned exactly. It has no dependencies of
its own, and Uvicorn selects its sans-I/O protocol for `ws="auto"`.
"""

from __future__ import annotations

import tomllib
from importlib.metadata import version
from pathlib import Path

from uvicorn.protocols.websockets.auto import AutoWebSocketsProtocol
from uvicorn.protocols.websockets.websockets_sansio_impl import WebSocketsSansIOProtocol

ROOT = Path(__file__).parents[2]


# AC1: the exact runtime pin, the installed version and the Uvicorn protocol
def test_websockets_pinned_and_selected() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "websockets==17.4" in project["project"]["dependencies"]
    assert version("websockets") == "17.4"
    assert AutoWebSocketsProtocol is WebSocketsSansIOProtocol


# AC1: the lock holds websockets 17.4 without dependencies of its own
def test_lock_entry() -> None:
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    (entry,) = [package for package in lock["package"] if package["name"] == "websockets"]
    assert entry["version"] == "17.4"
    assert "dependencies" not in entry
