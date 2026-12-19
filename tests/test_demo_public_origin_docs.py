"""DEC-51 and the public origin of the development demo in the documents -- packet 066 AC11."""

from __future__ import annotations

import re
from pathlib import Path

REGISTER = Path("docs/requirements/07-decision-register.md")
ARCHITECTURE = Path("docs/ARCHITECTURE.md")
# Packet 066: only example names and documentation addresses go into the repository.
PACKET_FILES = [
    Path("docs/specs/066-demo-public-origin.md"),
    Path("docs/test-plans/066-demo-public-origin.md"),
    Path(".ai/pr-description/066-demo-public-origin.md"),
    Path("deploy/nginx/05-pm-check-dev-public-origin.sh"),
]


def _crlf_text(path: Path) -> str:
    raw = path.read_bytes()
    # Every line ends with CRLF: no bare LF is left after the CRLF pairs are removed.
    assert b"\n" not in raw.replace(b"\r\n", b""), path
    return raw.decode("utf-8")


def _section(text: str, heading: str) -> str:
    match = re.search(rf"^{re.escape(heading)}\r?\n(.*?)(?=^##+ \d|\Z)", text, re.M | re.S)
    assert match, heading
    return match.group(1)


# AC11: DEC-51 is recorded with David as the approver, its rules and its record fields
def test_register_records_dec51() -> None:
    text = _crlf_text(REGISTER)
    section = _section(
        text, "### 5.29 Decision DEC-51 (2026-12-19, public origin of the development demo)"
    )
    for phrase in [
        "In development mode only, the operator can set one extra public origin,"
        " `PM_DEV_PUBLIC_ORIGIN`",
        "The value has no path and no query. It uses `https` and the default port only.",
        "Production and test refuse `PM_DEV_PUBLIC_ORIGIN` at start-up. Production still refuses"
        " every development issuer.",
        "So the access gate is the real protection.",
        "Documents and tests use `example.org` names.",
        "DEC-50 is reserved for packet 061.",
    ]:
        assert phrase in section, phrase
    assert "| DEC-51 | Selected (C) | David Tidey, 2026-12-19 | David Tidey, 2026-12-19 |" in text
    assert "| Split set 0.6, DEC-51 · 19 Dec 2026 |" in text
    assert "The approver of DEC-51 is David Tidey, on 2026-12-19." in text
    assert "## 5 Decisions DEC-15–DEC-49 and DEC-51 (" in text
    assert 'Superseded by DEC-51: "the decisions DEC-01–DEC-49"' in text
    assert "DEC-50 |" not in text and "### 5.29 Decision DEC-50" not in text


# AC11: LOCAL-01 and section 12.8 have the dated DEC-51 text, and the old text stays
def test_architecture_local01_revised() -> None:
    text = _crlf_text(ARCHITECTURE)
    local01 = next(line for line in text.splitlines() if line.startswith("**LOCAL-01  C / P.**"))
    assert local01.endswith("at start-up. (revised 2026-12-19, DEC-51)")
    assert "C (DEC-51): In development only, the operator can set one public origin," in local01
    assert "  - C (DEC-51): `PM_DEV_PUBLIC_ORIGIN` is set. The test environment refuses it" in text
    assert (
        'Superseded by packet 066: "It publishes the same port on `127.0.0.1` of the host."' in text
    )
    assert "| Packet 066, DEC-51 (2026-12-19) |" in text


# AC12: the packet files name no real host or address, only example names
def test_packet_files_use_example_names() -> None:
    for path in PACKET_FILES:
        text = path.read_text(encoding="utf-8")
        hosts = set(re.findall(r"\b(?:[a-z0-9-]+\.)+(?:org|com|net|io|dev|uk)\b(?![.\w-])", text))
        assert hosts <= {
            "example.org",
            "demo.example.org",
            "other.example.org",
            "pm.example.org",
        }, (path, hosts)
        addresses = set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text))
        assert addresses <= {"127.0.0.1", "192.0.2.10", "0.0.0.0"}, (path, addresses)
