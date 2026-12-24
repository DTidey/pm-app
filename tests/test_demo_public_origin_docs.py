"""DEC-51 and the public origin of the development demo in the documents -- packet 066 AC11."""

from __future__ import annotations

import re
from pathlib import Path

REGISTER = Path("docs/requirements/07-decision-register.md")
ARCHITECTURE = Path("docs/ARCHITECTURE.md")
README = Path("README.md")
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
        "<br>- The value has no path and no query.<br>",
        "<br>- The value uses `https` and the default port only.<br>",
        "<br>- Production and test refuse `PM_DEV_PUBLIC_ORIGIN` at start-up.<br>",
        "<br>- Production still refuses every development issuer.<br>",
        "So the access gate is the real protection.",
        "Documents and tests use `example.org` names.",
        "DEC-50 is reserved for packet 061.",
    ]:
        assert phrase in section, phrase
    assert "| DEC-51 | Selected (C) | David Tidey, 2026-12-19 | David Tidey, 2026-12-19 |" in text
    assert "| Split set 0.6, DEC-51 · 19 Dec 2026 |" in text
    assert "The approver of DEC-51 is David Tidey, on 2026-12-19." in text
    # Packet 061 records DEC-50 in section 5.30. Packet 106 runs the ranges to DEC-54.
    assert "## 5 Decisions DEC-15–DEC-54 (" in text
    assert 'Superseded by DEC-51: "the decisions DEC-01–DEC-49"' in text
    assert "### 5.29 Decision DEC-50" not in text
    assert "### 5.30 Decision DEC-50 (2026-12-20, Increment 2 acceptance answers)" in text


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


def _publish_steps() -> dict[int, str]:
    """The numbered steps of the publish procedure in the README runbook, by number."""
    text = README.read_text(encoding="utf-8")
    section = text.split("### Publish the demo behind an access gate\n", 1)[1].split("\n## ", 1)[0]
    publish = section.split("Publish the demo in this order", 1)[1].split("Go back to", 1)[0]
    parts = re.split(r"^(\d+)\. ", publish, flags=re.M)
    return {int(number): body for number, body in zip(parts[1::2], parts[2::2], strict=True)}


def _step_of(steps: dict[int, str], phrase: str) -> int:
    (number,) = [number for number, body in steps.items() if phrase in body]
    return number


# Packet 066 round 2 AC11 (Codex finding 2): the access gate and the Docker-aware firewall rule
# come before the stack starts with a LAN bind address. A check from the LAN follows the start,
# and the tunnel route comes last. The runbook says why a ufw rule does not help.
def test_readme_firewall_before_lan_start() -> None:
    steps = _publish_steps()
    gate = _step_of(steps, "Set up the access gate")
    firewall = _step_of(steps, "systemctl enable --now pm-demo-firewall.service")
    bind = _step_of(steps, "PM_DEV_BIND_ADDRESS=192.0.2.10")
    start = _step_of(steps, "--profile dev up --build")
    check = _step_of(steps, "another LAN computer: fails")
    route = _step_of(steps, "Route the tunnel")
    assert gate < firewall < bind < start < check < route, steps.keys()
    assert "tunnel host: succeeds" in steps[check]
    rule = steps[firewall]
    for phrase in [
        "Docker publishes a port through its own iptables rules.",
        "So a ufw rule does not block a published port.",
        "Put the rule in the `DOCKER-USER` chain, or use an equivalent Docker-aware rule.",
        "! -s 192.0.2.20 -j DROP",
        # Round 3 (Codex point 2): the rule matches the demo's own destination on every
        # interface, the bind address is IPv4, and the rule is permanent before Docker starts.
        "--ctorigdst 192.0.2.10 --ctorigdstport 8443",
        "on every interface",
        "`PM_DEV_BIND_ADDRESS` must be an IPv4 address.",
        "Docker publishes no IPv6 listener for the port",
        "The proxy has `restart: unless-stopped`.",
        "So the rule must be permanent and load before Docker starts.",
        "Before=docker.service",
        "RequiredBy=docker.service",
    ]:
        assert phrase in rule, phrase
    assert " -i " not in rule
    # Round 4 (Codex point 2): the backend check comes before the DOCKER-USER steps. The
    # nftables backend does not use DOCKER-USER, so it needs its own rule and the LAN check.
    for phrase in [
        "The firewall steps are best effort. Cloudflare Access in front of the tunnel is the"
        " real control.",
        "docker info --format '{{.FirewallBackend.Driver}}'",
        "Continue with the `DOCKER-USER` steps below only when the command prints `iptables`.",
        "When it prints `nftables`, Docker does not use the `DOCKER-USER` chain.",
        "Add an equivalent rule for the nftables backend instead",
        "Go on after step 6 only when another LAN host cannot reach the port.",
    ]:
        assert phrase in rule, phrase
    assert rule.index("FirewallBackend.Driver") < rule.index("[Service]")
    assert rule.index("best effort") < rule.index("FirewallBackend.Driver")
    assert rule.count("--ctorigdst 192.0.2.10") == 2  # the start and the stop line
    assert "for a longer time" not in rule
    assert "Run this check again after each reboot of the stack host." in steps[check]
    readme = README.read_text(encoding="utf-8")
    assert "Remove the `DOCKER-USER` rule of step 2" in readme
    back = readme.split("Go back to `https://pm.localhost:<port>` in this order:", 1)[1]
    assert back.index("listens on `127.0.0.1` only") < back.index("Remove the `DOCKER-USER` rule")


# Packet 066 round 3 (Codex point 5): a tunnel on the stack host keeps the loopback address,
# skips the firewall step and uses https://127.0.0.1:8443, so no LAN listener opens
def test_readme_same_host_tunnel() -> None:
    text = README.read_text(encoding="utf-8")
    section = text.split("### Publish the demo behind an access gate\n", 1)[1].split("\n## ", 1)[0]
    publish = section.split("Publish the demo in this order", 1)[1].split("\n1. ", 1)[0]
    for phrase in [
        "**Tunnel on the stack host.** Keep `PM_DEV_BIND_ADDRESS` unset",
        "Skip step 2.",
        "In steps 6 and 8, use `https://127.0.0.1:8443` on the stack host.",
        "Then no LAN listener opens.",
        # Round 4 (Codex point 1): before Docker Engine 28.0.0, a loopback port is reachable
        # from the same network segment, so the variant needs 28.0.0 or later.
        "This variant needs Docker Engine 28.0.0 or later.",
        "docker version --format '{{.Server.Version}}'",
        "On an older engine, do not use this variant.",
        "Use the procedure for a tunnel on another computer, with step 2,",
    ]:
        assert phrase in publish, phrase
    assert "With the tunnel on the stack host, leave out the third line" in _publish_steps()[3]


EXAMPLE_DOMAINS = ("example.org", "example.net", "example.com")


# AC12: the packet files name no real host or address, only example names
def test_packet_files_use_example_names() -> None:
    for path in PACKET_FILES:
        text = path.read_text(encoding="utf-8")
        hosts = set(re.findall(r"\b(?:[a-z0-9-]+\.)+(?:org|com|net|io|dev|uk)\b(?![.\w-])", text))
        # Round 3: any name under the reserved example domains of RFC 2606, for example
        # evil.example.net in the Vite guard test, and nothing else.
        unexpected = {
            host
            for host in hosts
            if host not in EXAMPLE_DOMAINS
            and not host.endswith(tuple(f".{d}" for d in EXAMPLE_DOMAINS))
        }
        assert unexpected == set(), (path, unexpected)
        addresses = set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text))
        assert addresses <= {"127.0.0.1", "192.0.2.10", "192.0.2.20", "0.0.0.0"}, (
            path,
            addresses,
        )
