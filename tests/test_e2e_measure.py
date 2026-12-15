"""The AT-130 measurement runner and its Playwright project -- packet 033 (AC1-AC11, AC14, AC17).

These tests never start a stack. They check the functions of `e2e/run_measure.py`, that the
measurement stays out of `make test`, `make e2e-dev` and CI, and the rules of the measure spec.
`make measure-at130` runs the real measurement.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
E2E = ROOT / "e2e"
SPEC = E2E / "tests/measure/at130.spec.ts"
CONFIG = E2E / "playwright.config.ts"


@pytest.fixture(scope="module")
def measure():  # noqa: ANN201 - a module loaded by path
    sys.path.insert(0, str(E2E))
    try:
        return importlib.import_module("run_measure")
    finally:
        sys.path.remove(str(E2E))


# AC14: the session hash is the one of pm.auth.tokens, so the API accepts the token
def test_session_hash_matches_the_api(measure) -> None:  # noqa: ANN001
    sys.path.insert(0, str(ROOT / "api/src"))
    try:
        from pm.auth.tokens import session_token_hash
    finally:
        sys.path.remove(str(ROOT / "api/src"))
    token = "a-test-token"
    assert bytes.fromhex(measure.session_hash(token)) == session_token_hash(token)


# AC14: the SQL holds hashes only, never a token, and refuses a subject outside the pattern
def test_sessions_sql(measure) -> None:  # noqa: ANN001
    sql = measure.sessions_sql({"fix02-user-0006": "secret-token-value"})
    assert "secret-token-value" not in sql
    assert measure.session_hash("secret-token-value") in sql
    assert sql.startswith("SET log_min_error_statement = panic;")
    assert "AND NOT suspended" in sql


@pytest.mark.parametrize("subject", ["fix02-user-6", "x'; DROP TABLE session; --", "admin"])
def test_adversarial_subject_refused(measure, subject: str) -> None:  # noqa: ANN001
    with pytest.raises(measure.harness.E2EError):
        measure.sessions_sql({subject: "token"})


def test_workload_accounts_are_the_packet_046_list(measure) -> None:  # noqa: ANN001
    assert measure.CONTRIBUTORS[0] == "fix02-user-0006" and len(measure.CONTRIBUTORS) == 20
    assert measure.VIEWERS[-1] == "fix02-user-0065" and len(measure.VIEWERS) == 10


def test_largest_board_from_the_report(measure) -> None:  # noqa: ANN001
    report = (
        "fixture-scale: tasks 50000\n"
        "fixture-scale: largest board 0198a5c0-0000-7000-8000-000000000001 5000 tasks\n"
    )
    assert measure.largest_board(report) == "0198a5c0-0000-7000-8000-000000000001"
    with pytest.raises(measure.harness.E2EError):
        measure.largest_board("fixture-scale: refused: the database is not empty")


def _line(tag: str, value: dict) -> str:
    return f"{tag} {json.dumps(value)}\n"


# AC3-AC11: the summary applies the rules once to the whole sample
def test_summary_of_a_sample(measure) -> None:  # noqa: ANN001
    sample = [
        {"key": "c1", "kind": "move", "mode": "normal", "start": 0, "ack": 100, "paint": 400},
        {"key": "c2", "kind": "reorder", "mode": "normal", "start": 0, "ack": 100, "paint": 300},
        {"key": "c3", "kind": "edit", "mode": "delayed-response", "start": 0, "ack": 900},
        {"key": "c4", "kind": "edit", "mode": "reconnect", "start": 0, "ack": 100, "paint": None},
    ]
    sample[2]["paint"] = 500  # B paints before the delayed acknowledgement of A
    lines = ["Running 1 test\n"]
    for entry in sample:
        lines.append(_line("PM-MEASURE-SAVED", {"key": entry["key"]}))
        lines.append(_line("PM-MEASURE", {**entry, "frame": None, "dropped": None}))
    result = measure.summarise(measure.parse_output(lines))
    live = result["live_interval"]
    assert live["whole_sample"]["count"] == 4 and live["whole_sample"]["misses"] == 1
    assert live["whole_sample"]["p95_ms"] is None and live["pass"] is False
    assert live["zero_ms"] == 1
    assert live["by_mode"]["delayed-response"]["max_ms"] == 0.0
    assert live["without_reconnects"]["p95_ms"] == 300.0
    assert result["save_time"]["max_ms"] == 900.0
    complete = {"saved": 4, "in_sample": 4, "missing": [], "refused_writes": 0}
    assert result["completeness"] == complete


# Adversarial (AT-130.8): a saved change without a sample entry is reported as missing
def test_missing_sample_entry_reported(measure) -> None:  # noqa: ANN001
    lines = [_line("PM-MEASURE-SAVED", {"key": "c1"}), _line("PM-MEASURE-SAVED", {"key": "c2"})]
    entry = {"key": "c1", "kind": "move", "mode": "normal", "start": 0, "ack": 1, "paint": 2}
    lines.append(_line("PM-MEASURE", {**entry, "frame": None, "dropped": None}))
    assert measure.summarise(measure.parse_output(lines))["completeness"]["missing"] == ["c2"]


def test_server_lock_waits(measure) -> None:  # noqa: ANN001
    log = (
        "api-dev-1 | Live summary: connections=2 outbox_lock_waits=12 outbox_lock_wait_max_ms=3.4\n"
        "api-dev-1 | Live summary: connections=2 outbox_lock_waits=5 outbox_lock_wait_max_ms=7.1\n"
    )
    assert measure.server_lock_waits(log) == {
        "summary_lines": 2,
        "outbox_lock_waits": 17,
        "max_ms": 7.1,
    }


# AC17: the measurement is not part of `make test`, `make e2e-dev` or CI
def test_measure_not_in_make_test_or_e2e() -> None:
    makefile = (ROOT / "Makefile").read_text("utf-8")
    for target in ("test", "e2e-dev", "lint", "security", "precommit"):
        recipe = makefile.split(f"\n{target}:", 1)[1].split("\n\n", 1)[0]
        assert "measure" not in recipe, target
    assert "\nmeasure-live:\n" in makefile and "\nmeasure-at130:\n" in makefile
    config = CONFIG.read_text("utf-8")
    assert 'process.env.PM_E2E_MEASURE === "at130"' in config
    for workflow in sorted((ROOT / ".github/workflows").glob("*.y*ml")):
        assert "measure" not in workflow.read_text("utf-8").lower(), workflow


# AC17: the measure spec follows the rules of the other e2e specs
def test_measure_spec_rules() -> None:
    text = SPEC.read_text("utf-8")
    assert "waitForTimeout" not in text and "setTimeout" not in text
    assert ".locator(" not in text and "querySelector" not in text and "$(" not in text
    assert "test.skip(!TOKEN_A || !TOKEN_B || !BOARD" in text
    # AT-130.9: both ends of the interval read the same clock
    assert text.count("performance.timeOrigin + performance.now()") >= 3
