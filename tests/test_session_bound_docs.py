"""DEC-48 and the session-bound read contract in the documents -- packet 051 AC12."""

from __future__ import annotations

import json
import re
from pathlib import Path

from pm.common.problems import SESSION_CHANGED

REGISTER = Path("docs/requirements/07-decision-register.md")
ARCHITECTURE = Path("docs/ARCHITECTURE.md")


def _crlf_text(path: Path) -> str:
    raw = path.read_bytes()
    # Every line ends with CRLF: no bare LF is left after the CRLF pairs are removed.
    assert b"\n" not in raw.replace(b"\r\n", b""), path
    return raw.decode("utf-8")


# AC12: DEC-48 is recorded with its question, answer, exemption, packet 029 consequence and
# record fields, and the range of decisions names it
def _range_end(text: str, prefix: str) -> int:
    """The last DEC number of the range that follows `prefix`."""
    found = re.search(re.escape(prefix) + r"(\d+)", text)
    assert found is not None, prefix
    return int(found.group(1))


def test_register_records_dec48() -> None:
    text = _crlf_text(REGISTER)
    assert "### 5.27 Decision DEC-48 (2026-12-14, session-bound reads)" in text
    assert "David's answer 2026-12-14" in text
    assert 'Answer (2026-12-14): A, "the server binds every read to the session"' in text
    assert "Exempt: `GET /api/v1/me`, because it gives the token to the client." in text
    assert "Consequence for packet 029: (added 2026-12-14, DEC-48)" in text
    assert "| DEC-48 | Selected (C) | David Tidey, 2026-12-14 | David Tidey, 2026-12-14 |" in text
    assert "| Split set 0.6, DEC-48 · 14 Dec 2026 |" in text
    # Packet 059: a later decision extends the range. DEC-48 stays inside it
    assert _range_end(text, "revised for decisions DEC-15–DEC-") >= 48
    assert _range_end(text, "## 5 Decisions DEC-15–DEC-") >= 48
    assert "PM-117" not in text


# AC12: the CSRF bullet covers reads, keeps the old text in a superseded note, and the error row
# names session_changed with the body of the code
def test_architecture_describes_session_bound_reads() -> None:
    text = _crlf_text(ARCHITECTURE)
    csrf = next(line for line in text.splitlines() if line.startswith("- **CSRF:**"))
    assert "on every API request, reads included" in csrf
    assert "(revised 2026-12-14, DEC-48) Superseded by DEC-48:" in csrf
    assert "Exempt (DEC-48): `GET /api/v1/me`" in text
    assert f"`{json.dumps(SESSION_CHANGED)}`" in text
    assert "| Packet 051, DEC-48 (2026-12-14) |" in text
    # Round 3: the versioning row records DEC-48 as an exception.
    versioning = next(
        line for line in text.splitlines() if line.startswith("| Base path and versioning |")
    )
    assert "Exception (DEC-48)" in versioning
    assert "(revised 2026-12-14, DEC-48)" in versioning
