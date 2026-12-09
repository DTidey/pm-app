"""Browser state cases of AT-108 -- packet 034-at108-browser-cases (AC5-AC7).

These tests never start the browser test. They check the short idle limit of the e2e stack, the
Playwright project of the AT-108 cases and the shared checks of each case. `make e2e-dev` runs
the real cases.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from container_support import ROOT
from test_e2e_runner import runner

E2E = ROOT / "e2e"
TESTS = E2E / "tests"
CONFIG = E2E / "playwright.config.ts"
API_CONFIG = ROOT / "api/src/pm/config.py"
COMPOSE = ROOT / "deploy/compose/compose.yaml"
# The server adds this tolerance to the idle limit (IDLE_TOLERANCE in pm/auth/sessions.py).
IDLE_TOLERANCE_SECONDS = 30
# One spec file for each browser case of AT-108 (spec 025, build plan 034).
CASES = {
    "at108-two-tabs.spec.ts": "two tabs",
    "at108-back-forward.spec.ts": "Back and Forward",
    "at108-restored-tab.spec.ts": "a restored tab",
    "at108-account-switch.spec.ts": "an account switch",
    "at108-session-expiry.spec.ts": "session expiry",
}
BFCACHE_SWITCH = 'ignoreDefaultArgs: ["--disable-back-forward-cache"]'


def _minimum_idle_seconds() -> int:
    match = re.search(r"^MIN_IDLE_SECONDS = (\d+)$", API_CONFIG.read_text("utf-8"), re.M)
    assert match is not None
    return int(match.group(1))


def _at108_project(config: str) -> str:
    return config.split('name: "at108"', 1)[1].split("\n    },", 1)[0]


def _number(text: str, name: str) -> int:
    match = re.search(rf"\b{name}: (\d[\d_]*),", text) or re.search(
        rf"^const {name} = (\d[\d_]*);$", text, re.M
    )
    assert match is not None, name
    return int(match.group(1).replace("_", ""))


def expiry_problems(idle_seconds: int, minimum: int, wait_ms: int, timeout_ms: int) -> list[str]:
    """Empty when the e2e idle limit is the API minimum and the expiry case can wait for it.

    The session ends at most idle + tolerance seconds after the last activity write. The wait of
    the case must cover that, and the project limit must cover the wait and the other steps.
    """
    problems = []
    if idle_seconds != minimum:
        problems.append(f"idle limit {idle_seconds} s is not the API minimum {minimum} s")
    if wait_ms < (idle_seconds + IDLE_TOLERANCE_SECONDS) * 1000:
        problems.append(f"wait {wait_ms} ms is shorter than the idle limit and the tolerance")
    if timeout_ms < wait_ms + 60_000:
        problems.append(f"project limit {timeout_ms} ms leaves under 60 s for the other steps")
    return problems


def _expiry_values() -> tuple[int, int]:
    spec = (TESTS / "at108-session-expiry.spec.ts").read_text("utf-8")
    project = _at108_project(CONFIG.read_text("utf-8"))
    return _number(spec, "EXPIRY_WAIT"), _number(project, "timeout")


# AC5: the idle limit of the e2e stack is the API minimum, 60 seconds, and the expiry case waits
# long enough for the server to end the session
def test_idle_limit_is_the_api_minimum() -> None:
    wait, timeout = _expiry_values()
    minimum = _minimum_idle_seconds()
    assert minimum == 60
    assert expiry_problems(runner.SESSION_IDLE_SECONDS, minimum, wait, timeout) == []


# AC5 adversarial: an idle limit that is not the minimum, a wait that ends before the session
# does, and a project limit that the wait uses up are each detected
@pytest.mark.parametrize(
    ("idle", "wait", "timeout", "problem"),
    [
        (59, 150_000, 240_000, "is not the API minimum"),
        (1800, 150_000, 240_000, "is not the API minimum"),
        (60, 89_000, 240_000, "shorter than the idle limit"),
        (60, 150_000, 200_000, "leaves under 60 s"),
    ],
)
def test_adversarial_expiry_values_detected(
    idle: int, wait: int, timeout: int, problem: str
) -> None:
    problems = expiry_problems(idle, 60, wait, timeout)
    assert any(problem in item for item in problems), problems


# AC5: only the e2e env file sets the short limit. The Compose defaults stay DEC-09 (1800 s)
def test_short_idle_limit_only_in_the_e2e_env_file(tmp_path: Path) -> None:
    current = runner.Run("0123456789ab", 18443, tmp_path)
    passwords = {"owner": "o", "runtime": "r"}
    values = runner.env_values(current, passwords, "172.29.40")
    assert values["PM_SESSION_IDLE_SECONDS"] == "60"
    assert "PM_SESSION_ABSOLUTE_SECONDS" not in values
    compose = COMPOSE.read_text("utf-8")
    assert compose.count("PM_SESSION_IDLE_SECONDS: ${PM_SESSION_IDLE_SECONDS:-1800}") == 2
    assert "PM_SESSION_IDLE_SECONDS" not in (E2E / "compose.e2e.yaml").read_text("utf-8")


# AC6: one Playwright project runs the five cases after the negative control of the leak check,
# with the back-forward cache on, and a spec file exists for each case
def test_at108_project() -> None:
    config = CONFIG.read_text("utf-8")
    project = _at108_project(config)
    assert "testMatch: /at108-[a-z-]+\\.spec\\.ts$/," in project
    assert 'dependencies: ["leak-check"],' in project
    assert BFCACHE_SWITCH in project
    pattern = re.compile(r"at108-[a-z-]+\.spec\.ts$")
    found = sorted(path.name for path in TESTS.glob("at108-*.ts"))
    assert found == sorted(CASES)
    assert all(pattern.search(name) for name in found)


# AC6 adversarial: a project without the leak-check dependency or without the cache is detected
@pytest.mark.parametrize(
    ("old", "new", "missing"),
    [
        ('      dependencies: ["leak-check"],\n      timeout', "      timeout", "leak-check"),
        (
            f"      use: {{ launchOptions: {{ {BFCACHE_SWITCH} }} }},\n    }},\n  ],",
            "    },\n  ],",
            BFCACHE_SWITCH,
        ),
    ],
)
def test_adversarial_at108_project_change_detected(old: str, new: str, missing: str) -> None:
    config = CONFIG.read_text("utf-8")
    changed = config.replace(old, new, 1)
    assert changed != config
    assert missing in _at108_project(config)
    assert missing not in _at108_project(changed)


# AC7: every case checks the frames of each tab, the addresses and Cache-Control: no-store
@pytest.mark.parametrize("name", sorted(CASES))
def test_each_case_checks_frames_addresses_and_caching(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    assert "await recordTabs(context)" in spec
    assert ("leaks(" in spec or "focusLeaks(" in spec) and ").toEqual([]);" in spec
    assert "expectIdOnlyAddresses(" in spec
    assert 'expect(caching, "API answers without Cache-Control: no-store").toEqual([]);' in spec
    assert "AT-108" in spec


# AC7: only the cases where a tab learns of the session end at its next focus use the focus
# check, and they report the frames before the session check. Back, Forward and the restored tab
# use the strict check: no frame after the session end shows any text of A.
FOCUS_CASES = {
    "at108-two-tabs.spec.ts",
    "at108-account-switch.spec.ts",
    "at108-session-expiry.spec.ts",
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_focus_check_only_for_focus_cases(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    if name in FOCUS_CASES:
        assert "focusLeaks(" in spec and "staleFrames(" in spec
        assert 'type: "frames before the session check"' in spec
    else:
        assert "focusLeaks(" not in spec and "focusTab(" not in spec
        assert ".leaks(0, " in spec


# AC7: the negative control of the focus check runs in the leak-check project, before the cases
def test_focus_check_has_a_negative_control() -> None:
    control = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    assert control.count("focusLeaks(reports, focusForbidden, userBar, shownBefore)") == 3
    assert 'expect(found).toEqual(["Fix the date parsing"]);' in control
    assert 'expect(found).toEqual(["Data warehouse"]);' in control


def _address_value() -> re.Pattern[str]:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    match = re.search(r"^const ADDRESS_VALUE = /(.+)/;$", shared, re.M)
    assert match is not None
    return re.compile(match.group(1))


# AC7: the shared checks look at the storage, the form fields, the history state, the Cache
# Storage and the Cache-Control header, with real window focus
def test_shared_checks() -> None:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    for text in (
        "localStorage.length, sessionStorage.length",
        "caches.keys()",
        "window.history.state",
        "Array.from(document.forms)",
        '"cache-control"',
        "Emulation.setFocusEmulationEnabled",
    ):
        assert text in shared, text


# AC7: an address value of the application is an ID or an option key
@pytest.mark.parametrize("value", ["0f0e0d0c-0b0a-4908-8706-050403020100", "done", "in_progress"])
def test_address_value_accepts_ids_and_keys(value: str) -> None:
    assert _address_value().fullmatch(value)


# AC7 adversarial: a name, a title, a search term or an e-mail address in an address is detected
@pytest.mark.parametrize(
    "value", ["Private budget", "at108 owner filter", "owner@example.invalid", "Done", "T-1042"]
)
def test_adversarial_address_value_with_data_detected(value: str) -> None:
    assert _address_value().fullmatch(value) is None
