"""The packet 033 record `docs/reviews/live-acceptance-measurement.md` (AC11, AC14-AC16).

The record maps the 20 catalogue cases of packet 033, keeps AT-130.11 to AT-130.13 open, and has
the manual items with empty result fields. Nobody but David runs the manual items.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "docs/reviews/live-acceptance-measurement.md"
CATALOGUE = ROOT / "docs/acceptance/increment-2-catalogue.md"
MANUAL = {
    "M1": "AT-31.1",
    "M2": "AT-31.2",
    "M3": "AT-31.4",
    "M4": "AT-31.7",
    "M5": "AT-136.1",
    "M6": "AT-136.8",
    "M7": "AT-136.9",
    "M8": "AT-136.10",
    "M9": "AT-136.29",
}


def _text() -> str:
    return RECORD.read_text("utf-8")


def _section(text: str, start: str, end: str) -> str:
    return text.split(start, 1)[1].split(end, 1)[0]


def _packet_033_cases() -> list[str]:
    row = next(
        line
        for line in CATALOGUE.read_text("utf-8").splitlines()
        if line.startswith("| 033 Live acceptance measurement")
    )
    cases: list[str] = []
    for part in row.split("|")[2].split(","):
        part = part.strip()
        span = re.fullmatch(r"AT-(\d+)\.(\d+)–AT-\1\.(\d+)", part)
        if span:
            test, first, last = span.groups()
            cases += [f"AT-{test}.{n}" for n in range(int(first), int(last) + 1)]
        else:
            cases.append(part)
    return cases


# AC15: every catalogue case of packet 033 has a row in the map, and only those
def test_catalogue_map() -> None:
    cases = _packet_033_cases()
    assert len(cases) == 20
    table = _section(_text(), "## 7. Catalogue map", "Open cases")
    rows = re.findall(r"^\| (AT-\d+\.\d+) \|", table, re.M)
    assert sorted(rows) == sorted(cases) and len(rows) == len(set(rows))


# AC15: the Q3 gap stays open and is not built
def test_open_q3_cases() -> None:
    opened = _section(_text(), "Open cases, not built (pending decision Q3)", "## 8.")
    assert re.findall(r"^\| (AT-130\.\d+) \|", opened, re.M) == [
        "AT-130.11",
        "AT-130.12",
        "AT-130.13",
    ]


# AC16: each manual item names its case, has steps and an expected result
def test_manual_items() -> None:
    manual = _section(_text(), "## 8. Manual record", "## 9.")
    headings = re.findall(r"^### (M\d)\. (AT-\d+\.\d+)", manual, re.M)
    assert dict(headings) == MANUAL
    for item in re.split(r"^### ", manual, flags=re.M)[1:]:
        assert "Expected result" in item, item[:20]
        assert "Steps" in item, item[:20]
        assert "| Result |" in item or "| Result | Evidence | Date |" in item, item[:20]


# AC16 adversarial: no manual item is marked as run. Every result row is empty
def test_manual_items_not_run() -> None:
    manual = _section(_text(), "## 8. Manual record", "## 9.")
    assert "No item is marked as run." in manual
    for line in manual.splitlines():
        if line.startswith("| ") and not line.startswith("|---"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            header = {"Result", "Evidence", "Date", "Participant", "Session", "Item"}
            if header & set(cells):
                continue
            # The last three cells are Result, Evidence and Date, and they stay empty.
            assert cells[-3:] == ["", "", ""], line
    assert not re.search(r"\|\s*(Passed|Failed)\s*\|", manual)


# AC11: the record states that exports do not exist (DEC-47.5)
def test_exports_stated() -> None:
    assert "Exports do not exist yet." in _text()


# AC14: the record marks the central instance as not run yet, and names no shared database
@pytest.mark.parametrize("phrase", ["Central PostgreSQL 17 instance | Not run yet"])
def test_central_instance_not_run(phrase: str) -> None:
    text = _text()
    assert phrase in text
    assert "Central PostgreSQL 17 instance: not run yet." in text
    assert "No run used `pm_app_dev` or the shared PostgreSQL server" in text
