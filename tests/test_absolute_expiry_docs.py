"""DEC-49 and the absolute expiry of a live connection in the documents -- packet 059 AC12."""

from __future__ import annotations

from pathlib import Path

REGISTER = Path("docs/requirements/07-decision-register.md")
ARCHITECTURE = Path("docs/ARCHITECTURE.md")
SPEC_025 = Path("docs/specs/025-live-updates-design.md")
OLD_RULE = (
    "The hub re-reads the session deadlines from the database before it closes a connection, "
    "because HTTP activity in another tab can extend the idle deadline."
)


def _crlf_text(path: Path) -> str:
    raw = path.read_bytes()
    # Every line ends with CRLF: no bare LF is left after the CRLF pairs are removed.
    assert b"\n" not in raw.replace(b"\r\n", b""), path
    return raw.decode("utf-8")


def _line(text: str, start: str) -> str:
    return next(line for line in text.splitlines() if line.startswith(start))


# AC12: DEC-49 is recorded with its answer, record fields, superseded text and ledger rows, and
# the ranges of decisions name it
def test_register_records_dec49() -> None:
    text = _crlf_text(REGISTER)
    assert "### 5.28 Decision DEC-49 (2026-12-17, absolute expiry of a live connection)" in text
    assert "the re-read applies to the idle deadline only" in text
    assert "| DEC-49 | Selected (C) | David Tidey, 2026-12-17 | David Tidey, 2026-12-17 |" in text
    assert f'SES-01 (implementation) item 7: "{OLD_RULE}"' in text
    assert "| Split set 0.6, DEC-49 · 17 Dec 2026 |" in text
    # Packet 093 records DEC-53, so the ranges run to DEC-53 and include DEC-49.
    assert "revised for decisions DEC-15–DEC-53" in text
    assert "## 5 Decisions DEC-15–DEC-53" in text
    assert "- the decisions DEC-01–DEC-53" in text
    assert 'Superseded by DEC-49: "the decisions DEC-01–DEC-48"' in text
    assert "The approver of DEC-49 is David Tidey, on 2026-12-17." in text
    assert "PM-146" not in text and "PM-147" not in text


# AC12: SES-01 (implementation) item 7 limits the re-read to the idle deadline and keeps the old
# text in a "Superseded by DEC-49" note. The pool row names the idle deadline
def test_architecture_limits_the_re_read_to_the_idle_deadline() -> None:
    text = _crlf_text(ARCHITECTURE)
    item = _line(text, "7. **Live connections.**")
    assert "at the idle deadline, it re-reads the session from the database" in item
    assert "without a new database read (DEC-49)" in item
    assert f'(revised 2026-12-17, DEC-49) Superseded by DEC-49: "{OLD_RULE}"' in item
    assert item.count(OLD_RULE) == 1  # only in the superseded note
    connections = _line(text, "| Database connections per API process |")
    assert "the deadline timer at each idle deadline" in connections
    # Round 4 (Codex): the pool row keeps its old text too
    assert 'Superseded by DEC-49: "the deadline timer at each deadline"' in connections


# AC16, round 4 (Codex): the SES-01 summary row and the live connection pool row of spec 025 state
# the DEC-49 rule and keep the old text. The file keeps LF line endings
def test_spec_025_rows_follow_dec49() -> None:
    raw = SPEC_025.read_bytes()
    assert b"\r\n" not in raw
    text = raw.decode("utf-8")
    summary = _line(text, "| SES-01 (policy and implementation) |")
    assert "It re-reads the session first at the idle deadline only." in summary
    assert "At the absolute deadline it closes without a read (DEC-49)." in summary
    old = "The hub closes a connection at either deadline and re-reads the deadlines first"
    assert f'Superseded by DEC-49: "{old}"' in summary
    pool = _line(text, "| Live connection pool |")
    assert "The deadline timer at each idle deadline" in pool
    assert "At the absolute deadline the connection closes without a read (DEC-49)." in pool
    assert 'Superseded by DEC-49: "The deadline timer at each deadline"' in pool
