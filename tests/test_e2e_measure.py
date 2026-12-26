"""The AT-130 measurement runner and its Playwright project -- packet 033 (AC1-AC11, AC14, AC17).

Packet 126 (AC1-AC7): the team board and two-board sample kinds, at the end of the file.

These tests never start a stack. They check the functions of `e2e/run_measure.py`, that the
measurement stays out of `make test`, `make e2e-dev` and CI, and the rules of the measure spec.
`make measure-at130` runs the real measurement.
"""

from __future__ import annotations

import importlib
import json
import os
import re
import shutil
import subprocess  # nosec B404 - node with fixed arguments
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


# ---- round 2 ----

SAMPLE_JSON = ROOT / "docs/reviews/live-acceptance-measurement/at130-sample.json"


def _complete_output(measure, changes: int = 2):  # noqa: ANN001, ANN202
    """Lines of a complete run of the plan at PM_E2E_CHANGES=`changes`."""
    plan = measure.expected_plan(changes)
    lines = [_line("PM-MEASURE-PLAN", plan)]
    number = 0
    for name, count in plan.items():
        kind, mode = name.split(" ")
        for _ in range(count):
            number += 1
            key = f"c{number}"
            entry = {"key": key, "kind": kind, "mode": mode, "start": 1000.0, "ack": 1040.0}
            entry |= {"paint": 1400.0, "frame": None, "closed": None, "resubscribed": None}
            if mode == "delayed-response":
                entry |= {"ack": 1800.0, "paint": 1300.0}
            if mode == "reconnect":
                entry |= {"closed": 990.0, "resubscribed": 2100.0, "paint": 2300.0}
            lines += [_line("PM-MEASURE-SAVED", {"key": key}), _line("PM-MEASURE", entry)]
    return lines + ["  1 passed (3.5m)\n"]


def _problems(measure, lines: list[str], status: int = 0) -> list[str]:  # noqa: ANN001
    return measure.validate(measure.parse_output(lines), 2, status, "".join(lines))


# Finding 3: a complete sample of the plan has no problem
def test_complete_sample_is_valid(measure) -> None:  # noqa: ANN001
    assert _problems(measure, _complete_output(measure)) == []
    assert measure.expected_plan(100)["move normal"] == 60
    assert sum(measure.expected_plan(100).values()) == 400  # packet 126: 100 team, 100 two-board


# Finding 3 adversarial: an empty sample, a skipped test and a failed Playwright run fail
def test_empty_or_skipped_sample_fails(measure) -> None:  # noqa: ANN001
    assert "the sample is empty" in _problems(measure, ["  1 skipped\n"])
    assert "Playwright skipped the measurement" in _problems(measure, ["  1 skipped\n"])
    assert "Playwright exited with status 1" in _problems(measure, _complete_output(measure), 1)


# Finding 3 adversarial: a missing planned change fails, also when the rest is complete
def test_missing_planned_change_fails(measure) -> None:  # noqa: ANN001
    lines = _complete_output(measure)
    last_saved = max(i for i, line in enumerate(lines) if line.startswith("PM-MEASURE-SAVED"))
    del lines[last_saved : last_saved + 2]
    problems = _problems(measure, lines)
    assert any("planned" in problem for problem in problems), problems


# Finding 3 adversarial: three refusals for one step fail the run
def test_failed_step_fails(measure) -> None:  # noqa: ANN001
    lines = _complete_output(measure)
    lines.append(_line("PM-MEASURE-FAILED-STEP", {"kind": "move", "mode": "normal", "attempts": 3}))
    assert "A could not save a move normal change" in _problems(measure, lines)


# Finding 3 adversarial: a delayed response that did not paint first fails (AT-130.5)
def test_missing_early_paint_fails(measure) -> None:  # noqa: ANN001
    lines = [
        line.replace('"paint": 1300.0', '"paint": 1900.0') if "delayed-response" in line else line
        for line in _complete_output(measure)
    ]
    problems = _problems(measure, lines)
    assert "a delayed-response change did not paint before its acknowledgement" in problems


# Finding 3 adversarial: the keys must match one to one
def test_extra_sample_entry_fails(measure) -> None:  # noqa: ANN001
    lines = _complete_output(measure)
    lines.append(lines[2])  # the first sample entry twice
    assert "a change key appears twice" in _problems(measure, lines)


# Finding 2 (AC7): a reconnect change saved before the close or after the new subscription
@pytest.mark.parametrize(
    ("closed", "reopened"), [(1010.0, 2100.0), (990.0, 1020.0), (None, 2100.0)]
)
def test_reconnect_outside_the_window_fails(measure, closed, reopened) -> None:  # noqa: ANN001
    lines = [
        line.replace('"closed": 990.0', f'"closed": {json.dumps(closed)}').replace(
            '"resubscribed": 2100.0', f'"resubscribed": {json.dumps(reopened)}'
        )
        for line in _complete_output(measure)
    ]
    problems = _problems(measure, lines)
    assert any(p.startswith("reconnect changes saved outside") for p in problems), problems
    result = measure.summarise(measure.parse_output(lines))
    assert result["reconnect_window"]["inside"] < result["reconnect_window"]["planned"]


# Finding 4 (AT-130.14): one row for each change, with no credential field or value
CREDENTIAL = re.compile(r"token|cookie|csrf|session|password|secret|authorization", re.I)


def _credential_problems(rows: list[dict]) -> list[str]:
    found = []
    for row in rows:
        for name, value in row.items():
            if CREDENTIAL.search(name) or (isinstance(value, str) and CREDENTIAL.search(value)):
                found.append(f"{name}={value!r}")
            if isinstance(value, str) and len(value) >= 32:
                found.append(f"{name}: a long string")
    return found


def test_rows_hold_no_credentials(measure) -> None:  # noqa: ANN001
    lines = [
        line.replace('"frame": null', '"frame": null, "token": "abc", "csrf": "x"')
        for line in _complete_output(measure)
    ]
    rows = measure.summarise(measure.parse_output(lines))["changes"]
    assert len(rows) == sum(measure.expected_plan(2).values())
    assert set(rows[0]) == set(measure.ROW_FIELDS)
    assert _credential_problems(rows) == []


# Finding 4 adversarial: the check finds a credential in a row
def test_adversarial_credential_in_a_row_detected() -> None:
    assert _credential_problems([{"key": "c1", "cookie": "v"}]) != []
    assert _credential_problems([{"key": "_6M4o5OJD2sBE4iewrWEgNGtwZt12EpmW_RNn0B7YVI"}]) != []


# Finding 4: the committed rows of the recorded run hold the row fields only
def test_committed_sample_rows() -> None:
    rows = json.loads(SAMPLE_JSON.read_text("utf-8"))["changes"]
    assert len(rows) == 200
    assert all(set(row) == set(ROW_FIELDS_EXPECTED) for row in rows)
    assert _credential_problems(rows) == []


ROW_FIELDS_EXPECTED = (
    "key", "kind", "mode", "start", "ack", "paint", "interval_ms", "save_ms", "frame",
    "closed", "resubscribed", "in_reconnect_window",
)  # fmt: skip


# Finding 8: the measurement project keeps no trace, video or screenshot
def test_at130_project_keeps_no_trace() -> None:
    config = CONFIG.read_text("utf-8")
    project = config.split('name: "at130"', 1)[1].split("}", 2)
    block = "}".join(project[:2])
    for setting in ('trace: "off"', 'screenshot: "off"'):
        assert setting in block, setting
    # No project records a video: Playwright then records none (tests/test_e2e_workflow.py).
    assert "video" not in config


# Finding 1: the paint checks, run in Node on fixed views
NODE_CHECKS = """
import { satisfied } from %s;
const view = (todo, inProgress = [], heading = null) => ({ todo, inProgress, heading });
const cases = [
  ["moved", view(["b"], ["a"]), { id: "a" }],
  ["moved", view(["b"], []), { id: "a" }],
  ["moved", view(["a"], ["a"]), { id: "a" }],
  ["top", view(["a", "b"]), { id: "a" }],
  ["top", view(["x", "a"]), { id: "a" }],
  ["top", view([]), { id: "a" }],
  ["title", view([], [], "Measure 033 edit 12 (T-41)"), { id: "a", title: "Measure 033 edit 12" }],
  ["title", view([], [], "Measure 033 edit 12 (T-41)"), { id: "a", title: "Measure 033 edit 1" }],
  ["title", view([], [], null), { id: "a", title: "Measure 033 edit 1" }],
];
console.log(JSON.stringify(cases.map(([check, v, t]) => satisfied(check, v, t))));
"""


def test_paint_checks_in_node() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed")
    module = (E2E / "tests/measure/predicates.mjs").as_uri()
    script = NODE_CHECKS % json.dumps(module)
    result = subprocess.run(  # nosec B603 - fixed arguments
        [node, "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    # moved: in In Progress only. An unrelated card that leaves To Do first does not count.
    # top: the target is the first card. title: the exact title, not a prefix of a longer one.
    assert json.loads(result.stdout) == [True, False, False, True, False, False, True, False, False]


# Finding 1: the measure spec uses the pure checks and the reserved cards
def test_measure_spec_uses_the_checks() -> None:
    text = SPEC.read_text("utf-8")
    assert 'import { satisfied } from "./predicates.mjs";' in text
    assert "PM_E2E_RESERVED" in text and 'drop: { board: "project", to: "top" }' in text
    assert "startsWith(extra.title" not in text and "before:" not in text
    assert "await Promise.all([" in text  # finding 2: both closes are awaited


# ---- round 3 ----


def _result(measure, lines: list[str], status: int = 0) -> dict:  # noqa: ANN001
    output = measure.parse_output(lines)
    problems = measure.validate(output, 2, status, "".join(lines))
    return {"problems": problems, **measure.verdict(measure.summarise(output), problems)}


# Finding 3: an invalid sample has no verdict and exits 1. It never writes pass true
def test_invalid_sample_has_no_pass(measure) -> None:  # noqa: ANN001
    result = _result(measure, ["  1 skipped\n"])
    assert result["live_interval"]["pass"] is None and result["save_time"]["pass"] is None
    assert measure.exit_status(result) == 1
    lines = _complete_output(measure)
    lines.append(_line("PM-MEASURE-FAILED-STEP", {"kind": "move", "mode": "normal", "attempts": 3}))
    assert _result(measure, lines)["live_interval"]["pass"] is None


# Finding 3: a valid sample over the threshold exits 1, a valid sample within it exits 0
def test_valid_sample_over_the_threshold_exits_1(measure) -> None:  # noqa: ANN001
    fast = [
        line.replace('"paint": 2300.0', '"paint": 1900.0') for line in _complete_output(measure)
    ]
    assert measure.exit_status(_result(measure, fast)) == 0
    slow = [
        line.replace('"paint": 1400.0', '"paint": 2600.0') for line in _complete_output(measure)
    ]
    result = _result(measure, slow)
    assert result["problems"] == [] and result["live_interval"]["pass"] is False
    assert measure.exit_status(result) == 1


# Finding 2: one miss is a sample entry, not an abort. The sample stays valid
def test_one_miss_keeps_the_sample_valid(measure) -> None:  # noqa: ANN001
    lines = _complete_output(measure)
    first = next(i for i, line in enumerate(lines) if '"mode": "normal"' in line)
    lines[first] = lines[first].replace('"paint": 1400.0', '"paint": null')
    result = _result(measure, lines)
    assert result["problems"] == []
    assert result["live_interval"]["whole_sample"]["misses"] == 1


# Finding 1 and 2: the drop closes with 1000, and the miss deadline starts at the acknowledgement
def test_spec_drop_and_miss_deadline() -> None:
    text = SPEC.read_text("utf-8")
    assert "code: 1001" not in text and text.count('close({ code: 1000, reason: "measure" })') == 2
    assert "scope.pmResult = (key: string, ack: number, limit: number) =>" in text
    assert "Math.max(0, ack + limit - now())" in text
    assert "pmArm(k, c, t);" in text  # the arm step starts no timer


# Finding 9: the runner log masks passwords
def test_runner_log_masks_passwords(measure, capsys) -> None:  # noqa: ANN001
    measure.harness.log("url postgresql+psycopg://pm_e2e_runtime:abc123@db:5432/pm_e2e")
    output = capsys.readouterr().out
    assert "abc123" not in output and "pm_e2e_runtime:***@db" in output


# ---- round 4 ----


# Finding 4: an account that did not take part makes the sample invalid
def test_absent_account_invalidates_the_sample(measure) -> None:  # noqa: ANN001
    class Driver:
        refused = {"fix02-user-0007": 401}

        def absent(self, accounts: list) -> list[str]:
            return ["fix02-user-0007"]

    problems = measure.workload_problems(Driver(), [])
    assert problems == [
        "workload accounts that did not take part: ['fix02-user-0007']"
        " (failed /me: {'fix02-user-0007': 401})"
    ]
    lines = _complete_output(measure)
    output = measure.parse_output(lines)
    found = measure.validate(output, 2, 0, "".join(lines)) + problems
    result = {"problems": found, **measure.verdict(measure.summarise(output), found)}
    assert result["live_interval"]["pass"] is None and measure.exit_status(result) == 1


# Finding 7: the AT-130 runner refuses a URL with the guard of the other tools
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@h:5432/pm_app_dev",
        "postgresql+psycopg://u:p@h:5432/",
        "postgresql+psycopg://u:p@h:5432/postgres",
        "postgresql+psycopg://u:p@h:5432/pm_measure?dbname=pm_app_dev",
    ],
)
def test_runner_refuses_a_database_that_is_not_a_throwaway(measure, url: str, tmp_path) -> None:  # noqa: ANN001
    ca = tmp_path / "ca.pem"
    ca.write_text("x", "utf-8")
    with pytest.raises(measure.harness.E2EError, match="refused"):
        measure.external_from(url, str(ca))


def test_runner_accepts_a_throwaway_database(measure, tmp_path) -> None:  # noqa: ANN001
    ca = tmp_path / "ca.pem"
    ca.write_text("x", "utf-8")
    external = measure.external_from("postgresql+psycopg://u:p@h:5432/pm_measure_x", str(ca))
    assert external is not None and external.ca == ca
    assert measure.external_from(None, None) is None
    with pytest.raises(measure.harness.E2EError, match="database-ca"):
        measure.external_from("postgresql+psycopg://u:p@h:5432/pm_measure", "relative.pem")
    assert measure.libpq_url(external.url) == "postgresql://u:p@h:5432/pm_measure_x"
    assert measure.main(["--database-url", "postgresql+psycopg://u:p@h:5432/pm_app_dev"]) == 1


# Finding 7: a prepared database must hold FIX-02 at full size
def test_external_fixture(measure) -> None:  # noqa: ANN001
    board = "0198a5c0-0000-7000-8000-000000000001"
    assert measure.external_fixture(f"350\n20\n500\n50000\n{board}|5000\n") == board
    with pytest.raises(measure.harness.E2EError, match="full size"):
        measure.external_fixture(f"350\n20\n500\n5000\n{board}|500\n")
    with pytest.raises(measure.harness.E2EError, match="no FIX-02"):
        measure.external_fixture("")
    assert "log_min_error_statement" not in measure.sessions_sql(
        {"fix02-user-0006": "t"}, superuser=False
    )


# Findings 1 and 2: the next move card comes from the server, and the reconnect time starts at the
# subscription of the topic under test, after a close that the page confirmed
def test_spec_round_4_rules() -> None:
    text = SPEC.read_text("utf-8")
    assert "const ids = await serverTodo();" in text and "reservedTodo" not in text
    assert "resubscribed.get(topic)" in text and "resubscribed ??=" not in text
    assert (
        "last.readyState === WebSocket.CLOSED ? performance.timeOrigin + performance.now() : null"
        in text
    )
    assert "installSocketTracker" in text


# ---- round 5 ----


def _external(measure, tmp_path):  # noqa: ANN001, ANN202
    ca = tmp_path / "ca.pem"
    ca.write_text("x", "utf-8")
    return measure.External("postgresql+psycopg://u:p@h:5432/pm_measure", ca)


def _run(measure, tmp_path):  # noqa: ANN001, ANN202
    return measure.harness.Run("0123456789ab", 18443, tmp_path)


# Finding 1: the SQL client reads the SQL from its standard input. A real container runs the
# command of the runner with `cat` in place of psql: without --interactive, nothing comes back
def test_psql_container_reads_standard_input(measure, tmp_path) -> None:  # noqa: ANN001
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        from container_support import require_docker_daemon, unique_name
    finally:
        sys.path.remove(str(ROOT / "tests"))
    require_docker_daemon(os.environ)
    run, external = _run(measure, tmp_path), _external(measure, tmp_path)
    (tmp_path / "psql.env").write_text("PM_PSQL_URL=unused\n", "utf-8")
    command = measure.psql_command(run, external, script="cat")
    assert "--interactive" in command
    name = unique_name("p033-stdin")
    command[command.index("--name") + 1] = name
    command[command.index("--network") + 1] = "none"
    label = command.index("--label")
    del command[label : label + 2]

    def output(argv: list[str]) -> str:
        result = subprocess.run(  # nosec B603 - fixed arguments, no shell
            argv, input="SELECT 1;\n", capture_output=True, text=True, timeout=120, check=False
        )
        subprocess.run(["docker", "rm", "--force", name], capture_output=True, check=False)  # nosec B603 B607
        return result.stdout

    assert output(command) == "SELECT 1;\n"
    without = [arg for arg in command if arg != "--interactive"]
    assert output(without) == "", "without --interactive the container reads no SQL"


# Finding 2: the FIX-02 check and the sessions run before the API starts
def test_external_steps_check_before_the_api_starts(measure, tmp_path, monkeypatch) -> None:  # noqa: ANN001
    run, external = _run(measure, tmp_path), _external(measure, tmp_path)
    steps: list[str] = []

    def database(run_, passwords) -> None:  # noqa: ANN001
        steps.append("database")
        run.env_file.write_text(
            "PM_DEV_HTTPS_PORT=18443\nPM_COMPOSE_NETWORK_PREFIX=172.29.9\n", "utf-8"
        )

    def psql(run_, external_, sql: str) -> str:  # noqa: ANN001
        steps.append("fixture" if "count(*)" in sql else "sessions")
        return "350\n20\n500\n50000\nboard|5000\n"

    monkeypatch.setattr(measure.harness, "start_database", database)
    monkeypatch.setattr(measure.harness, "start_stack", lambda run_: steps.append("api"))
    monkeypatch.setattr(measure, "external_psql", psql)
    board, tokens = measure.prepare_external(run, external, {"owner": "o", "runtime": "r"})
    assert steps == ["database", "fixture", "sessions", "api"]
    assert board == "board" and len(tokens) == 30
    values = measure.read_env_file(run.env_file)
    assert values["PM_DATABASE_URL"] == external.url
    assert values["PM_COMPOSE_NETWORK_PREFIX"] == "172.29.9"


# Finding 2 adversarial: a refused fixture stops the run, and the API never starts
def test_refused_fixture_never_starts_the_api(measure, tmp_path, monkeypatch) -> None:  # noqa: ANN001
    run, external = _run(measure, tmp_path), _external(measure, tmp_path)
    started: list[str] = []
    monkeypatch.setattr(
        measure.harness, "start_database", lambda *a: run.env_file.write_text("A=1\n")
    )
    monkeypatch.setattr(measure.harness, "start_stack", lambda run_: started.append("api"))
    monkeypatch.setattr(measure, "external_psql", lambda *a: "350\n20\n500\n5000\nboard|500\n")
    with pytest.raises(measure.harness.E2EError, match="full size"):
        measure.prepare_external(run, external, {"owner": "o", "runtime": "r"})
    assert started == []


# Finding 3: a URL or CA path with a line break or another control character is refused, also one
# that would add a second PM_DATABASE_URL line to the env file
@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@h:5432/pm_measure\nPM_DATABASE_URL=postgresql://u:p@h/pm_app_dev",
        "postgresql+psycopg://u:p@h:5432/pm_measure\r",
        "postgresql+psycopg://u:p@h:5432/pm_measure\t",
        "postgresql+psycopg://u:p@h:5432/pm_measure\x00",
        "postgresql+psycopg://u:p@h:5432/pm_measure\x7f",
    ],
)
def test_control_character_refused(measure, url: str, tmp_path) -> None:  # noqa: ANN001
    ca = tmp_path / "ca.pem"
    ca.write_text("x", "utf-8")
    with pytest.raises(measure.harness.E2EError, match="control character"):
        measure.external_from(url, str(ca))


def test_control_character_in_the_ca_path_refused(measure) -> None:  # noqa: ANN001
    with pytest.raises(measure.harness.E2EError, match="control character"):
        measure.external_from("postgresql+psycopg://u:p@h:5432/pm_measure", "/tmp/ca.pem\nX=1")


# Finding 3: the env file holds the checked URL unchanged, on one PM_DATABASE_URL line
def test_env_file_holds_the_checked_url(measure, tmp_path) -> None:  # noqa: ANN001
    external = _external(measure, tmp_path)
    path = tmp_path / "e2e.env"
    measure.harness.write_env_file(path, measure.external_env({"PM_DATABASE_URL": "old"}, external))
    lines = path.read_text("utf-8").splitlines()
    assert [line for line in lines if line.startswith("PM_DATABASE_URL=")] == [
        f"PM_DATABASE_URL={external.url}"
    ]


# ---- packet 126: team board and two-board samples ----

TEAM_1, TEAM_2, TEAM_3 = "t-1", "t-2", "t-3"


# Packet 126 AC2: the runner plans the new kinds with the mix of the project board plan
def test_packet_126_plan(measure) -> None:  # noqa: ANN001
    plan = measure.expected_plan(100)
    team = {k: v for k, v in plan.items() if k.startswith("team-")}
    two = {k: v for k, v in plan.items() if k.startswith("two-board-")}
    assert team == {
        "team-move normal": 60, "team-reorder normal": 30, "team-move reconnect": 5,
        "team-move delayed-request": 3, "team-move delayed-response": 2,
    }  # fmt: skip
    assert two == {
        "two-board-move normal": 90, "two-board-move reconnect": 5,
        "two-board-move delayed-request": 3, "two-board-move delayed-response": 2,
    }  # fmt: skip
    # AC6: the packet 033 entries keep their counts
    assert sum(v for k, v in plan.items() if k.split(" ")[0] in measure.PACKET_033_KINDS) == 200
    # 70 team moves and 100 two-board moves take one reserved team card each
    moves = sum(v for k, v in plan.items() if k.split(" ")[0] in ("team-move", "two-board-move"))
    assert moves == 170 < measure.RESERVED_TEAM_CARDS
    # the reconnect changes stay 5 percent of the whole sample, as in packet 033
    assert sum(v for k, v in plan.items() if k.endswith(" reconnect")) * 20 == sum(plan.values())


# Packet 126 AC2: the plan of the runner is the plan of the Playwright spec
def test_packet_126_spec_plan_matches_the_runner(measure) -> None:  # noqa: ANN001
    text = SPEC.read_text("utf-8")
    for kind, mode, count in measure.PLAN:
        assert f'["{kind}", "{mode}", {count}]' in text, (kind, mode)
    assert "...BOARD_PLAN, ...TASK_PLAN, ...TEAM_PLAN, ...TWO_BOARD_PLAN" in text


# Packet 126 AC3: each kind has its own series. The whole sample holds every kind (AT-130.1)
def test_packet_126_summary_by_kind(measure) -> None:  # noqa: ANN001
    lines = _complete_output(measure)
    slow_team = [
        line.replace('"paint": 1400.0', '"paint": 2900.0') if '"team-move"' in line else line
        for line in lines
    ]
    result = _result(measure, slow_team)
    live = result["live_interval"]
    assert result["problems"] == []
    assert set(live["by_kind"]) == set(measure.KINDS)
    assert live["by_kind"]["team-move"]["max_ms"] == 1860.0
    assert live["by_kind"]["two-board-move"]["count"] == 5
    assert live["whole_sample"]["count"] == sum(measure.expected_plan(2).values())
    assert live["packet_033_kinds"]["max_ms"] == 1260.0  # without the slow team moves
    # AC6: the packet 033 fields stay
    for name in ("whole_sample", "pass", "by_mode", "without_reconnects", "zero_ms"):
        assert name in live, name
    for kind in measure.PACKET_033_KINDS:
        assert kind in live["by_kind"]


# Packet 126 AC3: one log line for each kind
def test_packet_126_kind_log_lines(measure, capsys) -> None:  # noqa: ANN001
    measure.log_kinds(measure.parse_output(_complete_output(measure)))
    out = capsys.readouterr().out
    for kind in measure.KINDS:
        assert f"kind {kind}: n=" in out, kind


# Packet 126 AC4 adversarial: a two-board delayed response that painted late fails the sample
def test_packet_126_late_two_board_delayed_response_fails(measure) -> None:  # noqa: ANN001
    lines = [
        line.replace('"paint": 1300.0', '"paint": 1900.0')
        if '"two-board-move", "mode": "delayed-response"' in line
        else line
        for line in _complete_output(measure)
    ]
    assert "a delayed-response change did not paint before its acknowledgement" in _problems(
        measure, lines
    )


# Packet 126 AC4 adversarial: a team reconnect change outside the window fails the sample
def test_packet_126_team_reconnect_outside_the_window_fails(measure) -> None:  # noqa: ANN001
    lines = [
        line.replace('"closed": 990.0', '"closed": 1010.0')
        if '"team-move", "mode": "reconnect"' in line
        else line
        for line in _complete_output(measure)
    ]
    problems = _problems(measure, lines)
    assert any(p.startswith("reconnect changes saved outside") for p in problems), problems


# Packet 126 AC4 adversarial: a missing two-board change fails, also when the rest is complete
def test_packet_126_missing_two_board_change_fails(measure) -> None:  # noqa: ANN001
    lines = _complete_output(measure)
    index = next(i for i, line in enumerate(lines) if '"two-board-move"' in line)
    del lines[index - 1 : index + 1]
    problems = _problems(measure, lines)
    assert any(p.startswith("two-board-move") and "planned" in p for p in problems), problems


# Packet 126 AC5: the first readers that share a team board are A and B
def test_packet_126_pick_pair(measure) -> None:  # noqa: ANN001
    readers = ["r1", "r2", "r3"]
    boards = {"r1": {TEAM_2, TEAM_1}, "r2": {TEAM_1, TEAM_2}, "r3": {TEAM_3}}
    assert measure.pick_pair(readers, boards) == ("r1", "r2", [TEAM_1, TEAM_2])
    boards = {"r1": {TEAM_1}, "r2": {TEAM_2}, "r3": {TEAM_1}}
    assert measure.pick_pair(readers, boards) == ("r1", "r3", [TEAM_1])


# Packet 126 AC5 adversarial: no shared team board, or one reader only, gives no pair
def test_packet_126_no_shared_team_board(measure) -> None:  # noqa: ANN001
    boards = {"r1": {TEAM_1}, "r2": {TEAM_2}, "r3": set()}
    assert measure.pick_pair(["r1", "r2", "r3"], boards) is None
    assert measure.pick_pair(["r1"], boards) is None


# Packet 126 AC5: the team board with the most cards. A tie takes the lower ID. Zero gives none
def test_packet_126_pick_team(measure) -> None:  # noqa: ANN001
    assert measure.pick_team({TEAM_1: 40, TEAM_2: 380, TEAM_3: 12}) == TEAM_2
    assert measure.pick_team({TEAM_3: 380, TEAM_2: 380}) == TEAM_2
    assert measure.pick_team({TEAM_1: 0}) is None
    assert measure.pick_team({}) is None


# Packet 126 AC5 adversarial: the sealed cursor is one encoded query value
def test_packet_126_cursor_is_encoded(measure) -> None:  # noqa: ANN001
    path = measure.team_todo_path(TEAM_1, "b-1", 200, "a+b/c=&project=x")
    assert path.endswith("&cursor=a%2Bb%2Fc%3D%26project%3Dx")
    assert path.count("project=") == 1 and "%26project" in path
    assert measure.team_todo_path(TEAM_1, "b-1", 1) == (
        "/api/v1/teams/t-1/board/columns/todo?project=b-1&limit=1"
    )


# Packet 126 AC5: a team board without enough cards refuses the run before the browsers start
def test_packet_126_team_setup_refuses_a_small_team_board(measure, monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setattr(measure, "team_boards", lambda *_: {"r1": {TEAM_1}, "r2": {TEAM_1}})
    monkeypatch.setattr(measure, "team_todo_counts", lambda *_: {TEAM_1: 90})
    monkeypatch.setattr(measure, "team_cards", lambda *_: ["c"] * 90)
    with pytest.raises(measure.harness.E2EError, match="only 90 team board cards"):
        measure.team_setup(None, {"r1": "x", "r2": "y"}, ["r1", "r2"], "b-1", [])
    monkeypatch.setattr(measure, "team_cards", lambda *_: ["c"] * 200)
    monkeypatch.setattr(measure, "team_board_totals", lambda *_: {"todo": 800})
    setup = measure.team_setup(None, {"r1": "x", "r2": "y"}, ["r1", "r2"], "b-1", [])
    assert (setup.a, setup.b, setup.team, setup.largest_board_todo) == ("r1", "r2", TEAM_1, 90)


# Packet 126 AC1: the spec measures the team board and the two-board changes on the pages of B
def test_packet_126_spec_phases() -> None:
    text = SPEC.read_text("utf-8")
    assert 'drop: { board: "team", to: "top" }' in text
    assert 'const body = { board: "team", column: "todo", to: "top" };' in text
    assert '[watch(board, "left", { id }), watch(teamBoard, "moved", { id }, c, liveC)]' in text
    assert "await b.goto(`/teams/${TEAM}`);" in text and "await c.goto(`/teams/${TEAM}`);" in text
    # the later paint of the two pages, and a miss in one page is a miss
    assert "Math.max(...(paints as number[]))" in text
    assert "paints.some((paint) => paint === null) ? null" in text
    assert "!TEAM || TEAM_RESERVED.size === 0" in text
    # the packet 081 team board subscription of B uses a team board that B opens (AC-18)
    assert "const teamTopic = `team-board:${TEAM}`;" in text and "first.team.id" not in text


# Packet 126 AC1: the "left" check, run in Node on fixed views
NODE_LEFT = """
import { satisfied } from %s;
const view = (todo, inProgress = []) => ({ todo, inProgress, heading: null });
console.log(JSON.stringify([
  satisfied("left", view(["b", "c"]), { id: "a" }),
  satisfied("left", view(["b", "a"]), { id: "a" }),
  satisfied("left", view([]), { id: "a" }),
  satisfied("left", view(["b"], ["a"]), { id: "a" }),
]));
"""


def test_packet_126_left_check_in_node() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed")
    module = (E2E / "tests/measure/predicates.mjs").as_uri()
    result = subprocess.run(  # nosec B603 - fixed arguments
        [node, "--input-type=module", "-e", NODE_LEFT % json.dumps(module)],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    # an empty To Do column during a load is not a departure
    assert json.loads(result.stdout) == [True, False, False, True]
