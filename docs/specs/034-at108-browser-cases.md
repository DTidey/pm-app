# Browser state cases of AT-108 in Playwright

**Spec file:** `docs/specs/034-at108-browser-cases.md`  
**Spec slug:** at108-browser-cases  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-09

## Problem statement
- Problem:
  - DEC-37.13 deferred the evidence of finding N-017: "the browser cases of AT-108". The replacement gate is Increment 2 acceptance.
  - DEC-45.15 keeps this gate as written. Spec 025, "Replacement gates", says: "034, all cases. The gate stays as written".
  - Packet 015 tests only Back after sign-out in one tab. Two tabs, Forward, a restored tab of another tab, an account switch and session expiry have no browser test.
- David started this packet on 2026-12-09. It is packet 034 of the build plan in `docs/specs/025-live-updates-design.md`.
- Goal: run the non-live browser cases of AT-108 in the Playwright harness of `e2e/` (DEC-38, Chromium only):
  1. two tabs, and clearing in both tabs after sign-out in one
  2. Back and Forward after sign-out
  3. a restored tab, from the back-forward cache
  4. an account switch to a second Dex user in the same browser
  5. session expiry, with a short idle limit for the e2e stack only.
- Affected area:
  - `e2e/tests/`: five new spec files, a shared module and a negative control
  - `e2e/playwright.config.ts`: one new project
  - `e2e/run_e2e.py`: the idle limit in the env file of the run
  - `tests/test_e2e_at108.py`, `tests/test_e2e_runner.py` and `tests/test_workflow_docs.py`
  - `README.md`, "Browser smoke test"
  - `CHANGELOG.md` and `log/changelog-2026-12-09.md`.
- Expected outcome: `make e2e-dev` runs the five cases and passes. The live parts of AT-108 wait for packet 029.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-108 | C | docs/requirements/03-access-control.md, section 5 | The browser cases: two tabs, Back and Forward, a restored tab, an account switch and session expiry. Not the live parts (packet 029) |
| AC-29 rules 7, 8, 10 and 11 | C (DEC-29.5, DEC-37.3) | docs/requirements/03-access-control.md, section 2.9 | Browser evidence: the clearing in every tab, no data of the previous account, URLs with IDs only and `no-store`. Also Back, Forward and a restored tab |
| DEC-37.13 (N-017) | C | docs/requirements/07-decision-register.md | The evidence for the deferred browser cases of AT-108. The gate does not change |
| DEC-45.15 | C | docs/requirements/07-decision-register.md | Unchanged: N-017 keeps its gate. This packet runs all the browser cases |
| DEC-38 | C | docs/requirements/07-decision-register.md | Unchanged: Playwright 1.65.2, Chromium only, local smoke tests |
| DEC-39 | C | docs/requirements/07-decision-register.md | Unchanged: the `E2E` workflow runs `make e2e-dev` on push to `main` and on manual start. It is not a required check |
| OI-16 | O | docs/requirements/07-decision-register.md | Unchanged: other browsers and a required `E2E` check stay open |
| SES-01 | C (DEC-09) | docs/ARCHITECTURE.md, section 4.3 | Unchanged: the idle limit, its 30-second tolerance and `MIN_IDLE_SECONDS`. Only the e2e stack uses the minimum |

The AT-108 parts in the decision register, section 5.10, are C (DEC-29.5, DEC-37.3). This packet changes no requirement, no marker and no product code.

## Scope
In scope:
- One Playwright project, `at108`, with five spec files `e2e/tests/at108-*.spec.ts`. It runs after the negative control `leak-check`. The back-forward cache stays on, as for the Back test of packet 015.
- A shared module `e2e/tests/browser-state.ts` with the checks of every case.
- A negative control of the focus check in `e2e/tests/leak-check.spec.ts`.
- `PM_SESSION_IDLE_SECONDS=60` in the env file of each run. The Compose defaults do not change.
- Unit tests of the idle limit, the project and the shared checks.
- README, test plan, PR draft, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- The live parts of AT-108, that is no queued refetch after sign-out. Packet 029 builds them. Refer to "Follow-ups".
- Firefox and WebKit (OI-16).
- A change of the `E2E` workflow, or a required `E2E` check (OI-16).
- Any change to `web/src`, the API, the outbox or the hub. Packets 026 and 038 run in parallel.
- The requirement documents, ARCHITECTURE.md and the ADRs. Refer to "Follow-ups".
- A new dependency. Playwright stays 1.65.2.

## Assumptions
- Dex 2.46.1 keeps no sign-in session of its own. A second sign-in in the same browser shows the Dex login form again. The first `make e2e-dev` run of this packet confirmed it.
- The API callback ends the earlier session of the browser at each sign-in (`callback()` in `api/src/pm/auth/router.py`). A sign-in of user B in a browser with a session of user A is therefore an account switch.
- Headless Chromium reports every page as visible. A probe of this packet showed that `bringToFront()`, a background tab, a frozen page and a minimised window never fire `visibilitychange`. A real `focus` event fires when the focus emulation of Playwright is off.
- The full Chromium in new headless mode has a back-forward cache when the switch `--disable-back-forward-cache` is removed (packet 015, review round 2).

## Proposed behavior / API
### The harness
- `e2e/run_e2e.py` writes `PM_SESSION_IDLE_SECONDS=60` into the env file of each run. 60 is `MIN_IDLE_SECONDS` in `api/src/pm/config.py`. The API refuses a lower value at start-up.
- `deploy/compose/compose.yaml` keeps the defaults 1800 and 28800 (DEC-09). The developer stack and the production profile do not change.
- `e2e/playwright.config.ts` adds the project `at108`:
  - `testMatch: /at108-[a-z-]+\.spec\.ts$/`
  - `dependencies: ["leak-check"]`
  - `timeout: 240_000`, because the expiry case waits for the session to end
  - `ignoreDefaultArgs: ["--disable-back-forward-cache"]`.
- The run time of `make e2e-dev` grows by about 2 minutes.

### The shared checks (`browser-state.ts`)
- `recordTabs(context)`: the recorder of `leaks.ts` in every document of the context. Each report belongs to the tab that sent it. The recorder counts reports only after `arm()`.
- `visibleData(page)`: the project names, task titles and task IDs that the user can read, through in-page reads without the interaction marker.
- `onlyFirst(A, B)`: the names and titles that A can read and B cannot. Only these are data of A in a view of B.
- `expectSignedOut(page, forbidden)` and `expectSignedInAs(page, B, forbidden)`: the end state of a tab. Each also checks:
  - the page text, the values of the form fields and `history.state` hold no forbidden text
  - `localStorage`, `sessionStorage` and the Cache Storage are empty.
- `expectIdOnlyAddresses(addresses, forbidden)`: every address of the application holds no forbidden text. Each query value is an ID or an option key.
- `recordApiCaching(context)`: every answer under `/api/v1/` has `Cache-Control: no-store`.
- `focusTab(context, page)`: it turns off the focus emulation of Playwright, then selects the tab. The tab gets a real `focus` event.

### The frame checks
- The strict check (`leaks`): no frame after the session end or change shows a forbidden text. Back, Forward, the restored tab and the tab of the sign-out use it.
- The focus check (`focusLeaks`): a tab that is open in the background learns of the session end only at its next focus. Until the server answers, it keeps the view that it shows (AC-29 rule 9). The check:
  - Until the first frame without the user bar of A, a frame shows only forbidden texts that were already on the screen.
  - From that frame on, no frame shows any forbidden text.
- Each focus case reports the number of frames before the session check as a test annotation.
- Packet 029 removes this boundary. Its live channel purges the tab at once and drops a queued refetch.

### The cases
1. Two tabs (`at108-two-tabs.spec.ts`): user `owner` signs in in tab one. Tab two opens the board of Data warehouse and a task page. Owner signs out in tab one. Tab one clears before it renders. Tab two gets the focus and shows the sign-in link. Back in tab two shows no data.
2. Back and Forward (`at108-back-forward.spec.ts`): owner opens the list, a board and a task page as full page loads, then leaves the task page. Owner signs out. Back to the list entry and Forward to the signed-out page show the signed-out shell. Then `viewer` signs in in the same tab. Viewer goes Back to the list entry of owner and Forward again. Every page shows viewer and no data of owner.
3. Restored tab (`at108-restored-tab.spec.ts`): tab two keeps the board of Data warehouse of owner in the back-forward cache. Owner signs out in tab one, and viewer signs in there. Tab two goes Back. The board document comes from the cache (`pageshow` with `persisted` true, and no reason from Chromium). The page shows viewer, "This project was not found." and no data of owner, also in the first frame.
4. Account switch (`at108-account-switch.spec.ts`): owner searches for "Private budget" (packet 037) and sets a My tasks filter in tab one. Owner sets a text filter and a team filter on a board in tab two (packet 024). `contributor` signs in through Dex in tab three, with no sign-out. At the next focus:
   - Tab one shows contributor on My tasks, with no query, the default states and an empty search field.
   - Back in tab one shows the search prompt, with no results.
   - Tab two shows contributor on the board, with no query, "No filters." and an empty text field.
5. Session expiry (`at108-session-expiry.spec.ts`): `contributor` opens a task page in tab one and a board in tab two. The case reads `GET /api/v1/me` in the page every 5 seconds, without the interaction marker, until it answers 401. The wait is at most 150 seconds. Each tab then gets the focus and shows the sign-in link. The next action, "Sign in" in tab one, signs contributor in again.

### Inputs / outputs
- Inputs: the dev stack of `make e2e-dev`, the synthetic Dex users and the demo data of `dev-seed`.
- Outputs: one result line for each test. Each case logs its restore path or its number of frames before the session check.

## Acceptance criteria
- AC1: The two-tab case passes. After the sign-out in tab one, tab one renders no signed-in frame. Tab two shows the sign-in link at its next focus and after Back. The focus check passes for tab two.
- AC2: The Back and Forward case passes. Every Back and Forward step after the sign-out shows the signed-out shell. Every step of user B shows B and no data of A. Back reaches the task page entry and the list entry of A.
- AC3: The restored-tab case passes. The board document comes from the back-forward cache, with no reason from Chromium. No frame after the restore shows data of A.
- AC4: The account-switch case passes. No tab shows the search term, the My tasks filter, the board filter or other data of A after the switch. The addresses after the switch have no filter query of A.
- AC5: The session expiry case passes. The e2e stack uses `PM_SESSION_IDLE_SECONDS=60`. The Compose defaults stay 1800 and 28800. The next action after the expiry signs in again.
- AC6: The project `at108` runs the five cases after `leak-check`, with the back-forward cache on. Its limit covers the expiry wait.
- AC7: Every case checks the frames of each tab, the storage, the history state, the addresses and `Cache-Control: no-store`. Only the three focus cases use the focus check, and its negative control fails as expected.
- AC8: README "Browser smoke test" names the cases and the idle limit.
- AC9: `make e2e-dev` passes twice in a row on the developer host. The test plan records both runs and the containers of the Compose project `pm-app` before and after each run.
- AC10: No file under `web/src`, `api/`, `deploy/` or `.github/workflows/` changes. No dependency changes.

## Security considerations
- Auth/authz impact: none on the product. The packet adds tests. The short idle limit applies only to the throwaway e2e stack.
- Input handling or injection risk: none. The tests use fixed synthetic values.
- Secrets or credential handling:
  - The tests use the public development-only Dex passwords of `deploy/dex/config.dev.yaml`.
  - The env file of the run holds one more value, the idle limit. It holds no secret.
  - The failure artifact of the `E2E` workflow keeps its allowlist. Traces stay out.
- Data exposure or privacy impact: none. The data is synthetic. The tests check that the client exposes no data of an ended session.
- File system access impact: none beyond the result folder of each run.
- Network or external service impact: none. The browser reaches only the stack of the run.
- Dependency or supply-chain impact: none. No version changes.
- Security notes for reviewers/testers:
  - The focus check accepts the view that a background tab already shows until the server answers. It never accepts new data of the old session. Refer to "Open risks" in the PR draft.
  - The session expiry case reads `/api/v1/me` without the marker, so its reads never extend the session.

## Edge cases
- The session ends between two reads of the expiry case: the poll waits for the next read, at most 5 seconds.
- Chromium refuses the back-forward cache for the restored tab: the case fails with the reasons of `Page.backForwardCacheNotUsed`.
- A tab gets its focus while its screen refresh is still in flight: the focus check covers this frame.
- Sign-out replaces the current history entry (`web/src/api.ts`). The Back case therefore leaves the task page before the sign-out, so the task page entry stays in the history.
- The walk-through of packet 015 adds a project as contributor. The cases compute the data of each user at run time, so the extra project changes nothing.

## Test guidance
- AC1 -> `e2e/tests/at108-two-tabs.spec.ts`
- AC2 -> `e2e/tests/at108-back-forward.spec.ts`
- AC3 -> `e2e/tests/at108-restored-tab.spec.ts`
- AC4 -> `e2e/tests/at108-account-switch.spec.ts`
- AC5 -> `e2e/tests/at108-session-expiry.spec.ts`. `tests/test_e2e_at108.py`: `test_idle_limit_is_the_api_minimum`, `test_adversarial_expiry_values_detected`, `test_short_idle_limit_only_in_the_e2e_env_file`. `tests/test_e2e_runner.py`: `test_env_file`, `test_e2e_compose_model`
- AC6 -> `tests/test_e2e_at108.py`: `test_at108_project`, `test_adversarial_at108_project_change_detected`. `tests/test_e2e_runner.py::test_back_project_allows_the_back_forward_cache`
- AC7 -> `tests/test_e2e_at108.py`: `test_each_case_checks_frames_addresses_and_caching`, `test_focus_check_only_for_focus_cases`, `test_focus_check_has_a_negative_control`, `test_shared_checks`, `test_address_value_accepts_ids_and_keys`, `test_adversarial_address_value_with_data_detected`. `e2e/tests/leak-check.spec.ts`: the three focus check tests
- AC8 -> `tests/test_workflow_docs.py::test_readme_browser_smoke_test`
- AC9 -> the run record in the test plan
- AC10 -> `git diff --stat main`

Test plan: `docs/test-plans/034-at108-browser-cases.md`

## Follow-ups
- Packet 029: the live parts of AT-108. The live channel purges every tab at sign-out, account switch and session end, and drops a queued refetch. Then the focus check of this packet can become the strict check. Packet 029 can add one Playwright case with a live connection.
- OI-16: Firefox and WebKit, and whether `E2E` becomes a required check.
- The `E2E` workflow run on `main` after the merge is the second evidence of spec 025, build plan 034.
- A later docs packet can record the AT-108 browser evidence in `docs/reviews/gate-i2-evidence.md` or in the Increment 2 acceptance record. This packet changes no review record.
- The suspended tab of AT-108: headless Chromium cannot hide or freeze a page. The Vitest tests of `web/src/App.test.tsx` cover the resume path ("a resumed tab ..."). A headed browser run can add it later.

## Decision log
- 2026-12-09: David started packet 034 of the spec 025 build plan.
- 2026-12-09: one Playwright project for the five cases, after `leak-check`. The cases use the recorder of `leaks.ts`, so its negative control runs first.
- 2026-12-09: the back-forward cache is on for all five cases, as in the browser of a person. Two projects now drop the switch.
- 2026-12-09: the idle limit is the minimum, 60 seconds, set only in the env file of the run. A Compose override file also works, but the env file already sets every other value of the run.
- 2026-12-09: real focus events through `Emulation.setFocusEmulationEnabled`, not synthetic events. A synthetic `focus` event does not test the browser. `visibilitychange` cannot be driven in headless Chromium.
- 2026-12-09: the focus check for a tab that is open in the background. The first runs showed one frame in which the tab renders its open view again, from its own focus refresh, before `/me` answers. The frame shows only content that the tab already showed. AC-29 rule 9 says that content already shown cannot be recalled. Packet 029 closes the boundary. Refer to "Questions for David" in the PR draft.
- 2026-12-09: users. Owner and viewer for sign-out and the restored tab: viewer cannot read Private budget, Research pipeline or Data warehouse. Owner and contributor for the account switch: both have My tasks, and contributor cannot read Private budget.
