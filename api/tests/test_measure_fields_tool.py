"""The Increment 3 measurement tool, without Docker -- packet 112 AC6.

`make measure-fields` runs the real measurement on a throwaway database. These tests check the
command line, the request mix, the verdicts and the database guard.
"""

from __future__ import annotations

import contextlib
import datetime
import uuid
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest

import measure.__main__ as measure_main
from measure import database, fields
from measure.__main__ import arguments, main
from measure.cf10 import blocked_waits, job_steps
from measure.fields import (
    PAGE_TARGET_MS,
    SEND_DEADLINE_MS,
    Fields,
    Series,
    board_mix,
    check_fields,
    report,
)
from pm.operator.scale.load import Refused

TODAY = datetime.date(2026, 12, 25)

KEYS = {
    "Priority": "f_aaaaaa",
    "Estimate": "f_bbbbbb",
    "Due date": "f_cccccc",
    "Approved": "f_dddddd",
    "Owner": "f_eeeeee",
    "Component": "f_ffffff",
    "Organisation text 08": "f_gggggg",
}


def _fields() -> Fields:
    options = {"Component": [f"opt_{i:06d}" for i in range(100)]}
    return Fields(KEYS, options, {})


# AC6: the subcommand and its defaults: 20 samples of each request, 30 cursor pages, 10 clients.
def test_fields_arguments() -> None:
    options = arguments(["fields"])
    assert (options.command, options.rounds, options.depth, options.clients) == (
        "fields", 20, 30, 10,
    )  # fmt: skip
    assert options.database_url is None


# AC6 (spec 065 section j): the mix holds both boards, custom field sorts, number and date
# ranges, the most frequent and the rarest option, and a combined filter and sort.
def test_mix_covers_the_spec_065_reads() -> None:
    project, team = uuid.uuid7(), uuid.uuid7()
    mix = dict(board_mix(project, team, _fields(), TODAY))
    paths = list(mix.values())
    assert sum(1 for path in paths if f"/projects/{project}/board" in path) == 11
    assert sum(1 for path in paths if f"/teams/{team}/board" in path) == 3
    assert any(".from=" in path and ".to=" in path for path in paths)
    assert "opt_000000" in mix["project board, top option filter"]
    assert "opt_000099" in mix["project board, rare option filter"]
    assert f"sort=cf.{KEYS['Organisation text 08']}" in mix["project board, sort sparse text"]
    # Round 2: the date range uses the reference date of the load, not the clock of the host.
    assert ".from=2026-11-25" in mix["project board, date range filter"]


# AC7: p95 at the target passes. Above it is a miss. The verdict reads the raw values.
def test_verdicts() -> None:
    at_target = Series("a", "", values=[PAGE_TARGET_MS] * 20, statuses={200: 20})
    above = Series("b", "", values=[1.0] * 18 + [SEND_DEADLINE_MS + 0.1] * 2, statuses={200: 20})
    assert report(at_target, PAGE_TARGET_MS)["verdict"] == "pass"
    assert report(above, SEND_DEADLINE_MS)["verdict"] == "miss"


# Adversarial: an empty series, or a series with a status other than 200, is never a pass.
def test_empty_or_failed_series_is_a_miss() -> None:
    assert report(Series("empty", ""), PAGE_TARGET_MS)["verdict"] == "miss"
    denied = Series("404", "", values=[5.0] * 20, statuses={200: 18, 404: 2})
    assert report(denied, PAGE_TARGET_MS)["verdict"] == "miss"


# Adversarial (FIX-03, AC14 of packet 033): the shared database guard refuses `pm_app_dev` and
# `pm_app_demo` before any connection.
@pytest.mark.parametrize("name", ["pm_app_dev", "pm_app_demo", "PM_APP_DEV"])
def test_refuses_shared_databases(name: str, capsys: pytest.CaptureFixture[str]) -> None:
    url = f"postgresql+psycopg://pm_runtime:x@127.0.0.1:5432/{name}"
    assert main(["fields", "--database-url", url]) == 1
    assert "measure: refused:" in capsys.readouterr().err


def _field(label: str, tier: str, project: uuid.UUID | None, options: int = 0) -> Any:
    settings = {"options": [{"id": f"opt_{i:06d}"} for i in range(options)]}
    return SimpleNamespace(label=label, tier=tier, project_id=project, state="active",
                           settings=settings)  # fmt: skip


def _generated(largest: uuid.UUID) -> list[Any]:
    rows = [_field(label, "organisation", None) for label in ("Priority", "Estimate", "Due date",
                                                            "Approved", "Owner")]  # fmt: skip
    rows.append(_field("Component", "organisation", None, 100))
    rows += [_field(f"Organisation text {i}", "organisation", None) for i in range(44)]
    return rows + [_field(f"Project text {i}", "project", largest) for i in range(30)]


# Round 2 (AC6): the FIX-02 field data of generator version 5 passes the check.
def test_field_check_accepts_generated_data() -> None:
    largest = uuid.uuid7()
    check_fields(_generated(largest), largest)


# Round 2, adversarial: a database of generator version 4 (no field), a missing 100-option
# select, or project fields on another project is refused with a clear message, never a
# KeyError.
@pytest.mark.parametrize("damage", ["none", "no big select", "other project"])
def test_field_check_refuses_other_data(damage: str) -> None:
    largest = uuid.uuid7()
    rows = _generated(largest)
    if damage == "none":
        rows = []
    elif damage == "no big select":
        rows[5] = _field("Component", "organisation", None, 8)
    else:
        rows = rows[:-30] + [_field(f"P {i}", "project", uuid.uuid7()) for i in range(30)]
    with pytest.raises(Refused, match="FIX-02 field data"):
        check_fields(rows, largest)


# Round 2 (AC6): an answer with a field notice is no pass, and the card counts are kept.
def test_notice_is_a_miss() -> None:
    series = Series("n", "", values=[5.0] * 2, statuses={200: 2}, notices=1, cards=[3, 7])
    item = report(series, PAGE_TARGET_MS)
    assert (item["verdict"], item["field_notices"], item["cards"]) == ("miss", 1, [3, 7])


def _row(seen: float, query: str, pid: int = 7, waiting: bool = False) -> Any:
    zero = datetime.datetime(2026, 12, 25, tzinfo=datetime.UTC)
    at = zero + datetime.timedelta(seconds=seen)
    starts = {"BEGIN": 0.0, "SELECT x FOR NO KEY UPDATE": 0.1, "UPDATE task SET custom": 2.0}
    return SimpleNamespace(
        pid=pid, query=query, xact_start=zero, seen=at, lock_step="FOR NO KEY UPDATE" in query,
        query_start=zero + datetime.timedelta(seconds=starts.get(query, seen)),
        wait_event_type="Lock" if waiting else None, blockers=[7] if waiting else [],
    )  # fmt: skip


# Round 2 (AC7): the steps of the job transaction come from the samples, on the database clock,
# and a probe that the job backend blocks is counted.
def test_job_steps_and_blocked_waits() -> None:
    zero = datetime.datetime(2026, 12, 25, tzinfo=datetime.UTC)
    rows = [
        _row(0.12, "SELECT x FOR NO KEY UPDATE"),
        _row(2.5, "UPDATE task SET custom"),
        _row(3.0, "UPDATE task SET title = title WHERE id = $1", pid=9, waiting=True),
    ]
    timing = job_steps(rows, zero)
    assert [step["start_s"] for step in timing["steps"]] == [0.1, 2.0]
    assert timing["transaction_last_seen_s"] == 2.5
    assert blocked_waits(rows, timing["job_pid"]) == {
        "probe_samples_waiting": 1,
        "blocked_by_job": 1,
        "blocked_by_other": 0,
    }


@pytest.mark.parametrize("outcome", ["done", "fenced"])
def test_cf10_outcome_sets_the_exit_status(
    outcome: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Any
) -> None:
    """Round 3: a CF-10 job that does not end `done` is a fault of the run (exit status 1), with
    one clear line. A miss of a target is a result (exit status 0)."""

    @contextlib.contextmanager
    def stub_target(_options: Any) -> Iterator[database.Target]:
        yield database.Target("postgresql+psycopg://x@h/pm_measure", "stub")

    async def stub_measure(_url: str, _options: Any) -> dict[str, Any]:
        return {"cf10_job": {"done": outcome == "done", "outcome": outcome}}

    monkeypatch.setattr(measure_main, "target", stub_target)
    monkeypatch.setattr(fields, "measure_fields", stub_measure)
    monkeypatch.setattr(fields, "text_report", lambda _result: "report")
    status = main(["fields", "--out", str(tmp_path / "fields.json")])
    error = capsys.readouterr().err
    if outcome == "done":
        assert (status, error) == (0, "")
    else:
        assert status == 1
        assert "CF-10 job did not end done: fenced" in error
