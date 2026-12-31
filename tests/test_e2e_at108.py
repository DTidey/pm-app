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
    "at108-screen-signed-out.spec.ts": "a screen 401 in both orders (round 3)",
    "at108-evicted-tab.spec.ts": "a tab evicted with 4003 (packet 029 round 2)",
    "at108-first-frame.spec.ts": "the state before the first render and frame (packet 071)",
    "at108-account-switch-gap.spec.ts": "the account-switch Gap cases (packet 080)",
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
        # Packet 160: anchored on the at108 timeout, not on the end of the list, because later
        # projects follow at108.
        (
            f"      timeout: 240_000,\n      use: {{ launchOptions: {{ {BFCACHE_SWITCH} }} }},",
            "      timeout: 240_000,",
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


# AC7: only a tab that learns of the session end at its next focus uses the focus check, and it
# reports the frames before the session check. Packet 029 (AC13, PM-23 A): the live channel
# clears every tab at once, so only the screen 401 case, with a silent live mock, keeps it.
FOCUS_CASES = {"at108-screen-signed-out.spec.ts"}
# Packet 029 AC13: the cases where a background tab clears through the live channel. They use the
# strict check for every tab, and the tab clears before the test gives it the focus.
LIVE_CASES = {
    "at108-two-tabs.spec.ts",
    "at108-account-switch.spec.ts",
    "at108-session-expiry.spec.ts",
    "at108-evicted-tab.spec.ts",
    "at108-first-frame.spec.ts",
    "at108-account-switch-gap.spec.ts",
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_focus_check_only_for_focus_cases(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    if name in FOCUS_CASES:
        assert "focusLeaks(" in spec and "staleFrames(" in spec
        assert 'type: "frames before the session check"' in spec
        assert "await context.routeWebSocket(LIVE, () => undefined);" in spec
    elif name in LIVE_CASES:
        assert "focusLeaks(" not in spec and "staleFrames(" not in spec
        assert "with no focus" in spec
        assert ".leaks(0, forbidden" in spec
    else:
        assert "focusLeaks(" not in spec and "focusTab(" not in spec
        assert ".leaks(0, " in spec


# Packet 029 AC13 (adversarial): a live case that focuses the background tab before it checks
# the clearing does not prove the live purge
@pytest.mark.parametrize(
    ("name", "step"),
    [
        ("at108-two-tabs.spec.ts", "tab two clears at once, with no focus"),
        ("at108-session-expiry.spec.ts", "tab one clears with no focus"),
        ("at108-session-expiry.spec.ts", "tab two clears with no focus"),
        ("at108-account-switch.spec.ts", "tab one shows B with no focus"),
        ("at108-account-switch.spec.ts", "tab two shows B with no focus"),
        ("at108-evicted-tab.spec.ts", "the evicted tab clears with no focus"),
    ],
)
def test_live_cases_check_before_any_focus(name: str, step: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    body = spec.split(step, 1)[1].split("test.step(", 1)[0]
    assert "focusTab(" not in body


# Packet 029 round 2 (finding 9): generalising check. Every case in a live AT-108 file records its
# tabs and runs the strict frame check, so a transient frame of A cannot pass unseen
@pytest.mark.parametrize("name", sorted(LIVE_CASES))
def test_every_live_case_records_and_checks_its_frames(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    cases = spec.split('\ntest("')[1:]
    assert cases, name
    for case in cases:
        title = case.split('"', 1)[0]
        assert "await recordTabs(context);" in case, title
        assert "tabs.arm();" in case, title
        assert ".leaks(0, forbidden" in case, title


# Packet 029 AC13: the old page of A sends no read after the switch when the live channel purges
# it. Round 7 (DEC-48): the second case has no live delivery, so its old read of A gets 401
# session_changed from the server (packet 051)
def test_switch_has_no_old_read() -> None:
    spec = (TESTS / "at108-account-switch.spec.ts").read_text("utf-8")
    assert "expectNoOldRead(hold);" in spec
    assert 'expect(old, "a read of the old page of A from before the purge").toEqual([]);' in spec
    assert 'oldRead: "none",' in spec and 'oldRead: "released",' in spec
    title = 'test("after an account switch the task opening comes from the answer'
    second = spec.split(title, 1)[1]
    assert "await context.routeWebSocket(LIVE, () => undefined);" in second


# AC7: the negative control of the focus check runs in the leak-check project, before the cases
def test_focus_check_has_a_negative_control() -> None:
    control = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    assert control.count("focusLeaks(reports, focusForbidden, userBar, shownBefore)") == 3
    assert 'expect(found).toEqual(["Fix the date parsing"]);' in control
    assert 'expect(found).toEqual(["Data warehouse"]);' in control


def _address_query() -> dict[str, re.Pattern[str]]:
    """The ADDRESS_QUERY map of browser-state.ts: each query key and the values that it allows."""
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    id_match = re.search(r"^const ID = /(.+)/;$", shared, re.M)
    block = re.search(r"^export const ADDRESS_QUERY[^{]*\{\n(.*?)^\};$", shared, re.M | re.S)
    assert id_match is not None and block is not None
    query = {}
    for key, value in re.findall(r"^  (\w+): (.+),$", block.group(1), re.M):
        pattern = id_match.group(1) if value == "ID" else value.strip("/")
        query[key] = re.compile(pattern)
    return query


# AC7: the shared checks look at the storage, every form field, the history state, the Cache
# Storage and the Cache-Control header, with real window focus. Round 2: seeded entries prove
# the purge, and a frame check over no report fails
def test_shared_checks() -> None:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    for text in (
        "localStorage.length, sessionStorage.length",
        "caches.keys()",
        "window.history.state",
        'document.getElementsByTagName("select")',
        '"cache-control"',
        "Emulation.setFocusEmulationEnabled",
        'found: ["no report recorded"]',
        "localStorage.setItem(seed, seed);",
        "await cache.put(",
    ):
        assert text in shared, text


# AC7 (PM-23 A): the code names the closed gap and the one case that keeps the focus check
def test_focus_gap_is_named() -> None:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    comment = shared.split("export function focusLeaks", 1)[0]
    assert "Packet 029 closed the known gap of packet 034 (David, PM-23 A, 2026-12-09)" in comment
    assert "KNOWN GAP" not in comment


# AC7 round 2: the recorder reports visible form values and visibility changes
def test_recorder_reports_fields_and_visibility() -> None:
    leaks = (TESTS / "leaks.ts").read_text("utf-8")
    for text in (
        'document.getElementsByTagName("input")',
        'document.getElementsByTagName("textarea")',
        'document.getElementsByTagName("select")',
        "field.checkVisibility()",
        'attributeFilter: ["value", "hidden"]',
        'document.addEventListener("visibilitychange", () => {',
        'export const BEFORE_PAINT: Report["event"][] = ["pageshow", "visibilitychange"];',
    ):
        assert text in leaks, text
    control = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    assert '"/field-flash"' in control
    assert "expect(leaks.flatMap((leak) => leak.found)).toContain(OLD_TERM);" in control
    assert '"https://pm.localhost/search?q=confidential",' in control
    assert "a visibilitychange snapshot is not a leak, but the frame after it is" in control


# AC2-AC5 round 2: Back and Forward and the restore from the cache run again under user B after
# the account switch and after the expiry. The restored-tab case records from before the sign-out
@pytest.mark.parametrize("name", ["at108-account-switch.spec.ts", "at108-session-expiry.spec.ts"])
def test_back_forward_and_restore_after_the_transition(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    assert "await backAndForward(" in spec
    assert "expectRestoredFromCache(" in spec


def test_restored_tab_records_from_before_the_sign_out() -> None:
    spec = (TESTS / "at108-restored-tab.spec.ts").read_text("utf-8")
    assert spec.index("tabs.arm();") < spec.index("await signOut(one);")
    assert "tabs.reportsOf(one).leaks(0, forbidden)" in spec


# AC5 round 2: the expiry case proves the purge with the board return state and seeded entries
def test_expiry_proves_the_purge() -> None:
    spec = (TESTS / "at108-session-expiry.spec.ts").read_text("utf-8")
    assert 'expect(state?.projectId, "the board return state before the expiry")' in spec
    assert 'window.history.state), "the board return state").toBeNull();' in spec
    assert spec.count("await seedBrowserStorage(page);") == 1
    assert spec.count('"seeded entries after the expiry").toEqual([]);') == 2


# AC7: the address keys are the keys that the app writes into a page address. `q` stays out
def test_address_keys() -> None:
    assert set(_address_query()) == {
        "sort",
        "dir",
        "assignment",
        "assignee",
        "team",
        "project",
        "state",
        "origin",
    }


# AC7: each key accepts the values that the app writes
@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("team", "0f0e0d0c-0b0a-4908-8706-050403020100"),
        ("state", "in_progress"),
        ("sort", "state_entered_at"),
        ("dir", "desc"),
        ("assignment", "people"),
        ("origin", "operational"),
    ],
)
def test_address_value_accepts_known_values(key: str, value: str) -> None:
    assert _address_query()[key].fullmatch(value)


# AC7 adversarial: a lowercase search term, a name, an unknown option and a display ID are refused
@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("state", "confidential"),
        ("team", "Private budget"),
        ("team", "confidential"),
        ("assignment", "anyone"),
        ("state", "Done"),
        ("project", "T-1042"),
    ],
)
def test_adversarial_address_value_with_data_detected(key: str, value: str) -> None:
    assert _address_query()[key].fullmatch(value) is None


def test_adversarial_search_key_refused() -> None:
    assert "q" not in _address_query()


# Round 3 (PM-29 A): the route paths, the fragment, the history writes and the return state
def test_round3_address_and_history_checks() -> None:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    for text in (
        "export const ADDRESS_PATHS: RegExp[] = [",
        "new RegExp(`^/tasks/${UUID}$`),",
        "unexpected fragment",
        "export function returnStateProblems(",
        "problems.push(...keyProblems(record), ...accountProblems(record, context));",
        "export async function recordHistoryWrites(",
        'for (const method of ["pushState", "replaceState"] as const) {',
        'const problems = shown.length === 0 ? ["no history write recorded"] : [];',
    ):
        assert text in shared, text


@pytest.mark.parametrize("name", sorted(CASES))
def test_each_case_checks_history_writes(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    assert "await recordHistoryWrites(context)" in spec
    assert "historyWriteProblems(historyWrites," in spec


# Round 3: a restore proof needs the first-frame report of that restore, after a mark
def test_restore_needs_its_own_first_frame() -> None:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    assert 'next.event === "first-frame" && next.persisted && next.show === report.show' in shared
    assert "if (frames !== 1) {" in shared
    for name in (
        "at108-restored-tab.spec.ts",
        "at108-account-switch.spec.ts",
        "at108-session-expiry.spec.ts",
    ):
        spec = (TESTS / name).read_text("utf-8")
        assert re.search(r"expectRestoredFromCache\([^;]*, (from|restoreFrom)\);", spec), name


# Round 3: the recorder polls the field values each frame, and its negative control sets and
# clears an existing field value with no event
def test_recorder_polls_field_values() -> None:
    leaks = (TESTS / "leaks.ts").read_text("utf-8")
    assert "requestAnimationFrame(pollFields);" in leaks
    control = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    assert '"/field-set-clear"' in control
    assert "a script that sets and clears a field value across frames fails" in control


# Round 3: the screen 401 case runs both orders and requires the same purge
def test_screen_401_case_runs_both_orders() -> None:
    spec = (TESTS / "at108-screen-signed-out.spec.ts").read_text("utf-8")
    assert '{ name: "the screen 401 before the /me 401", first: SCREEN, held: ME },' in spec
    assert '{ name: "the /me 401 before the screen 401", first: ME, held: SCREEN },' in spec
    assert (
        'expect(answers, "the order of the 401 answers").toEqual([order.first, order.held]);'
        in spec
    )
    assert 'expect(await returnState(page), "the board return state").toBeNull();' in spec
    assert 'expect(await storedSeeds(page), "seeded entries after the 401").toEqual([]);' in spec


# Round 3: the two-tab and account-switch cases seed storage and check the return state
@pytest.mark.parametrize("name", ["at108-two-tabs.spec.ts", "at108-account-switch.spec.ts"])
def test_seeds_and_return_state_in_sign_out_and_switch(name: str) -> None:
    spec = (TESTS / name).read_text("utf-8")
    assert "await seedBrowserStorage(page" in spec
    assert "expect(await returnState(two)" in spec and ").toBeNull();" in spec


# Round 3: the account switch returns from a known task, for A with the filter, for B without
def test_switch_return_from_the_known_task() -> None:
    spec = (TESTS / "at108-account-switch.spec.ts").read_text("utf-8")
    assert 'const KNOWN_TASK = "Agree the page list";' in spec
    assert "the return from the known task restores the filter for A" in spec
    assert "B returns to the board from the task: the filter stays empty" in spec


# Packet 048: the checker accepts the task opening of packet 043 with IDs only, on its own task
# path, and the account switch accepts only the task opening of B, never the account of A
def test_task_opening_group_and_own_opening_of_b() -> None:
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    for text in (
        '["account"], ["projectId", "query"], ["openingTaskId", "openingProjectId"]',
        "context.path !== `/tasks/${openingTaskId}`",
        "const state = returnStateProblems(write.state, forbidden, { ...phase.context, path });",
        "returnStateProblems(state.historyState, forbidden, { ...context, path: state.path })",
        "export async function ownTaskOpening(page: Page)",
        # Round 2: each key on its own, the signed-out and signed-in context, the hidden IDs
        "keys.filter((key) => !STATE_KEYS.includes(key))",
        'problems.push("a task opening without an account");',
        "await expectNoStoredData(page, forbidden, { account: null });",
        "await expectNoStoredData(page, forbidden, { account, hidden });",
        "export function onlyFirstIds(first: Visible, second: Visible): string[] {",
        "writes.push({ ...write, page: source.page });",
    ):
        assert text in shared, text
    assert "keys.join(" not in shared
    spec = (TESTS / "at108-account-switch.spec.ts").read_text("utf-8")
    for text in (
        "firstAccount = String(opening.account);",
        'expect(own.account, "the account of B").not.toBe(firstAccount);',
        'expect(own.openingProjectId, "the project of the task, as B reads it").toBe(',
        'await expect.poll(() => returnState(page), "only the task opening of B")',
    ):
        assert text in spec, text
    checks = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    for text in (
        "a task opening with data, a non-ID, a missing half or another task fails",
        "a key that joins the names of a key group with commas fails the state check",
        "an account stamp or a task opening on a signed-out page fails the state check",
        "a stamp of another account or an ID that only A reads fails the state check of B",
    ):
        assert text in checks, text


# Packet 048 round 2: the account switch proves the write order of tab two, and the cases that
# know the data of A and B pass the IDs that only A reads to the state check of B
def test_switch_write_order_and_hidden_ids() -> None:
    spec = (TESTS / "at108-account-switch.spec.ts").read_text("utf-8")
    for text in (
        'expect(writes[0].state, "the first write after the switch: the purge").toBeNull();',
        "const byLoadOfB = loads.some(",
        "(load) => load.status === 200 && load.requested >= 1 && load.answered >= releasedAt",
        "historyWriteProblems(historyWrites, notInAddresses, phases)",
    ):
        assert text in spec, text
    for name in sorted(CASES):
        case = (TESTS / name).read_text("utf-8")
        if "expectSignedInAs(" in case:
            assert "const hiddenForSecond = onlyFirstIds(" in case, name
            assert re.search(r"expectSignedInAs\([^)]*\)", case) is not None, name
            assert all(
                call.endswith("hiddenForSecond)")
                for call in re.findall(r"expectSignedInAs\([^)]*\)", case)
            ), name


# Round 4 (PM-33 A, F1): the screen 401 case holds the Cache Storage delete of the purge and
# requires no signed-out view and no signed-in content while it waits
def test_screen_401_holds_the_cache_delete() -> None:
    spec = (TESTS / "at108-screen-signed-out.spec.ts").read_text("utf-8")
    assert "await holdCacheDelete(page);" in spec
    assert 'await expect(page.getByRole("link", { name: "Sign in" })).toHaveCount(0);' in spec
    assert "pmE2eReleaseDelete?.()" in spec


# Round 4 (F2): B goes Back to the board entry that A filtered, and the filter stays empty
def test_switch_back_to_the_filtered_entry_of_a() -> None:
    spec = (TESTS / "at108-account-switch.spec.ts").read_text("utf-8")
    assert "B goes Back to the filtered board entry of A: the filter stays empty" in spec
    assert 'expect(await returnState(two), "the state of the entry of A").toBeNull();' in spec


# Round 4 (F5): tab one signs out from a task page, and the purge clears that entry
def test_two_tabs_sign_out_from_a_task_page() -> None:
    spec = (TESTS / "at108-two-tabs.spec.ts").read_text("utf-8")
    assert 'expect(new URL(purge?.url ?? "https://x.invalid/").pathname).toBe(taskPath);' in spec
    assert (
        'expect(purge?.state, "the state of the task page entry after the purge").toBeNull();'
        in spec
    )


# Round 4 (F6): every restore from the cache in the Back and Forward case has a first frame
def test_back_forward_restores_have_first_frames() -> None:
    spec = (TESTS / "at108-back-forward.spec.ts").read_text("utf-8")
    assert "restoreFrameProblems(reports.reports)" in spec
    assert "cacheRestores(reports.reports)" in spec
    control = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    assert "a restore from the cache without its first-frame report fails" in control


# Round 5 (PM-37 A, finding 3): each pageshow has its own token, and a restore needs exactly one
# first-frame report of that token. Two restores with one report fail the negative control
def test_restore_tokens() -> None:
    leaks = (TESTS / "leaks.ts").read_text("utf-8")
    assert "const show = `${documentId}:${shows}`;" in leaks
    assert 'requestAnimationFrame(() => send("first-frame", event.persisted, show));' in leaks
    control = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    assert (
        "two restores of the same page with one first-frame report fail the restore check"
        in control
    )


# Round 5 (PM-37 A, finding 1): Back after the sign-out loads the filtered entry of A fresh, and
# the address and the history state hold no filter while signed out
def test_fresh_signed_out_entry_has_no_filter() -> None:
    spec = (TESTS / "at108-back-forward.spec.ts").read_text("utf-8")
    assert "A signs out, then Back loads the filtered board entry fresh: no filter" in spec
    assert 'expect(fresh, "a fresh load of the filtered entry").toBe(true);' in spec
    assert (
        'expect(await page.evaluate(() => window.history.state), "the history state").toBeNull();'
        in spec
    )


# Packet 048 round 3: the account switch holds the task read of B and changes its project, the
# board return query is checked for hidden IDs, every case splits its write log into session
# phases, and the account read must answer 200 with a full ID
def test_round3_hold_query_phases_and_account() -> None:
    spec = (TESTS / "at108-account-switch.spec.ts").read_text("utf-8")
    for text in (
        "await page.route(isPath, hold);",
        'expect(await returnState(page), "the state while the reads wait").toBeNull();',
        'expect(at, "the opening of B comes after the release")',
        "const expected = { ...own, openingProjectId: checks.writtenProject };",
        'page.on("requestfailed", (request) => finished(request, writes(), 0));',
        # Round 4: the packet 034 case keeps the real answer and checks the board of B exactly.
        "holdTaskReads(two, knownTaskPath, () => tabTwoWrites().length, continueRead);",
        "realProject: website.id,\n      writtenProject: website.id,",
        'expect(new URL(two.url()).pathname, "the board of B").toBe(`/projects/${website.id}`);',
        # Round 4 (F3): the reads after the purge first. Packet 029: no old read exists
        "hold.releaseAfterPurge();",
        "expectNoOldRead(hold);",
        # Round 4 (F2): the changed answer is a separate case
        'test("after an account switch the task opening comes from the answer to B (AT-108)"',
        "realProject: website.id,\n      writtenProject: warehouse.id,",
    ):
        assert text in spec, text
    shared = (TESTS / "browser-state.ts").read_text("utf-8")
    for text in (
        "problems.push(...hiddenProblems([record.query, ...queryValues(record.query)], context));",
        "const decoded = safeDecode(text);",
        "export function sessionEndPhases(",
        "export function purgeIndex(",
        'expect(me.status, "GET /api/v1/me").toBe(200);',
        "const account = await currentAccount(page);",
    ):
        assert text in shared, text
    for name in sorted(CASES):
        case = (TESTS / name).read_text("utf-8")
        assert "historyWriteProblems(historyWrites, " in case, name
        assert ", phases)" in case, name
        # Packet 080: an account switch has no signed-out phase between A and B.
        if name not in {"at108-account-switch.spec.ts", "at108-account-switch-gap.spec.ts"}:
            assert "sessionEndPhases(historyWrites, firstAccount, endFrom" in case, name
    checks = (TESTS / "leak-check.spec.ts").read_text("utf-8")
    for text in (
        "an ID that only A reads in the query of a board return fails the state check of B",
        "a write of A after the purge fails the phase check of the write log",
    ):
        assert text in checks, text
