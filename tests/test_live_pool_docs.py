"""The pool sizes and the reconnect rule in the documents -- packet 055 AC12."""

from __future__ import annotations

import re
from pathlib import Path

from pm.db import engine

ARCHITECTURE = Path("docs/ARCHITECTURE.md")
SPEC_025 = Path("docs/specs/025-live-updates-design.md")
SPEC_053 = Path("docs/specs/053-reconnect-spread.md")
REQUEST_POOL = 15  # the default QueuePool of the request engine: 5 and overflow 10
LISTEN = 1
TOTAL = REQUEST_POOL + engine.LIVE_CONNECTION_POOL_SIZE + engine.LIVE_CHECK_POOL_SIZE + LISTEN


def _crlf_text(path: Path) -> str:
    raw = path.read_bytes()
    # Every line ends with CRLF: no bare LF is left after the CRLF pairs are removed.
    assert b"\n" not in raw.replace(b"\r\n", b""), path
    return raw.decode("utf-8")


def _row(text: str, start: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(start))


# AC12: ARCHITECTURE.md 6.8 keeps CRLF and names the delay rule and the connections of each API
# process, with the pool sizes of the code
def test_architecture_names_the_rule_and_the_pools() -> None:
    text = _crlf_text(ARCHITECTURE)
    reconnect = _row(text, "| Client reconnect |")
    assert "Exponential backoff with jitter, 1 to 30 seconds." in reconnect
    assert "5 seconds x 2^n" in reconnect and "first window is 1 to 5 seconds" in reconnect
    assert "(revised 2026-12-16, packet 053)" in reconnect
    connections = _row(text, "| Database connections per API process |")
    assert f"| {TOTAL}: the request pool {REQUEST_POOL} (5 and overflow 10)" in connections
    assert f"the live connection pool {engine.LIVE_CONNECTION_POOL_SIZE}" in connections
    assert f"the live check pool {engine.LIVE_CHECK_POOL_SIZE}" in connections
    assert "(added 2026-12-16, packets 053 and 055)" in connections
    # Round 2: the timer uses the pool only at a deadline. Packet 059 (DEC-49): only at an idle one
    assert "the deadline timer at each idle deadline" in connections
    assert "the timer reads nothing when a connection opens" in connections


# AC12: spec 025 names the same rule, pools and total
def test_spec_025_names_the_rule_and_the_pools() -> None:
    text = SPEC_025.read_text("utf-8")
    assert "The first window is 1 to 5 seconds" in text
    assert f"| Live check pool | {engine.LIVE_CHECK_POOL_SIZE} connections, no overflow" in text
    assert f"| Live connection pool | {engine.LIVE_CONNECTION_POOL_SIZE} connections" in text
    assert f"each API process needs at most {TOTAL} connections" in text
    assert f"Each API process needs up to {TOTAL} connections" in text
    assert "The deadline timer at each deadline" in text
    assert "The admission read gives the first deadline" in text


# AC12: spec 053 and the engine docstrings name 3 live check connections, not 2
def test_live_check_pool_size_is_named_correctly() -> None:
    text = SPEC_053.read_text("utf-8")
    ac14 = _row(text, "- AC14:")
    assert "every connection of the live check pool (3 connections" in ac14
    assert "up to 3 more connections to PostgreSQL" in text
    assert "up to 2 more connections" not in text
    assert not re.search(r"\b(two|2) connections\b", engine.create_live_check_engine.__doc__ or "")
    assert "three connections" in (engine.create_live_check_engine.__doc__ or "")
    assert "15 connections" in (engine.create_live_connection_engine.__doc__ or "")
