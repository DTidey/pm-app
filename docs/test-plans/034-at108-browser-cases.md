# Test Plan: at108-browser-cases

Path: `docs/test-plans/034-at108-browser-cases.md`

Spec: `docs/specs/034-at108-browser-cases.md`

## What changed
- `e2e/tests/`:
  - six new cases: `at108-two-tabs.spec.ts`, `at108-back-forward.spec.ts`, `at108-restored-tab.spec.ts`, `at108-account-switch.spec.ts`, `at108-session-expiry.spec.ts` and, in round 3, `at108-screen-signed-out.spec.ts`
  - `browser-state.ts`: the shared checks of the cases
  - `leaks.ts`: the recorder script is a separate function, `installRecorderScript()`. Each report of the recorder holds:
    - the page text and the values of the visible inputs, text areas and selects (round 2). Password fields and the Dex pages are left out
    - a report at each change, at the first frame after `pageshow`, and at each `visibilitychange` with a first-frame report after it (round 2)
    - a report when a field value changes with no event, from a check in each animation frame (round 3)
  - `leak-check.spec.ts`: negative control tests of the focus check, the form values, the addresses, the return state and the history writes.
- `e2e/playwright.config.ts`: the project `at108`.
- `e2e/run_e2e.py`: `PM_SESSION_IDLE_SECONDS=60` in the env file of the run.
- `README.md`, "Browser smoke test": the AT-108 cases and the idle limit.
- Round 3 (David, PM-29 A, 2026-12-09), web client changes:
  - `web/src/App.tsx`: the `pageshow` handler of a restored page and the `visibilitychange` resume hide the content with `flushSync`, before the browser paints. `onSignedOut()` runs the purge of the `/me` path.
  - `web/src/api.ts`: `clearBrowserState()` replaces the history state before its asynchronous Cache Storage step.
  - `web/src/App.test.tsx`: three Vitest tests, written first. They failed on `7ec58da` and pass with the fixes.
- No change to `api/`, `deploy/`, `.github/workflows/` or a dependency.
- Round 5 (David, PM-37 A, 2026-12-09):
  - `web/src/route.ts`: the history account is unknown until the first confirmed session answer. After a confirmed 401, a stamped entry loses its filter query and its state (finding 1).
  - `web/src/App.test.tsx`: two Vitest tests, written first.
  - The Back and Forward case: A sets a team filter, signs out, and goes Back to that entry. The entry loads fresh, and its address and state hold no filter.
  - Each `pageshow` report and its first-frame report share a token. Each restore from the cache needs exactly one first-frame report of its token (finding 3).
  - A failed purge stays an open risk (finding 2).
- Round 4 (David, PM-33 A, 2026-12-09), web client changes:
  - `web/src/App.tsx`: `onSignedOut()` hides the content, waits for the whole purge, checks the sign-in generation, then shows the signed-out view (F1).
  - `web/src/route.ts`: each history write with a filter or a board return names its account. After an account switch, an entry of another account loses its query and state before a screen reads it (F2).
  - `web/src/App.test.tsx`: two Vitest tests, written first, and one older test adjusted to the F1 behaviour.
- Round 4 test changes:
  - The screen 401 case holds the Cache Storage delete of the purge. While it waits, no signed-in content and no sign-in link show (F1).
  - The account switch goes Back as B to the board entry that A filtered, and Forward again. The filter stays empty (F2).
  - Tab one of the two-tab case signs out from a task page. The purge clears the return state of that entry at its own address (F5).
  - The Back and Forward case requires a first-frame report for each restore from the cache (F6).
  - The return-state check accepts the new `account` stamp, a full ID.
- Round 3 (Codex findings 3-7):
  - The two-tab case seeds storage in both tabs. It checks the session storage and the return state of each tab, and the shared storage before B's first view.
  - The account switch filters the board by "page list" and team Platform, so task T-1 stays visible. The return from T-1 restores the filter for A. The same return as B shows no filter.
  - The address check accepts only the routes of `web/src/route.ts` with full IDs, and no fragment. Every `pushState` and `replaceState` is recorded and checked, also the writes that a purge later replaces. A history state is null or the board return state with known keys and values.
  - A restore proof needs the first-frame report of that restore.
  - `historyStep()` waits for the load of a page outside the application, so the next history step cannot start during its navigation.
- Round 2 (Codex findings 2-6, David PM-23 A):
  - The expiry case asserts the board return state in `history.state` before the expiry, and its removal after it. It seeds entries in `localStorage`, `sessionStorage` and the Cache Storage, which the purge of the app must remove.
  - After the account switch and after the expiry, user B uses Back and Forward.
  - A tab of A then comes back from the back-forward cache.
  - The recorder reports the values of the visible form fields and each `visibilitychange`. A frame check over no report fails. The restored-tab case records from before the sign-out in tab one.
  - Each address holds only the known query keys, each with its allowed values.
  - The code, the spec, this plan and the PR draft name the focus frame before `/me` answers as a known gap until packet 029.

## How the tests run
- `make e2e-dev` runs the Playwright cases against a throwaway stack. `make test` and the `CI` workflow do not run them (DEC-39).
- `make test` runs `tests/test_e2e_at108.py`, `tests/test_e2e_runner.py` and `tests/test_workflow_docs.py`. They read the files of the harness and need no browser. `test_e2e_compose_model` needs the Compose CLI only.
- The tests ran with `UV_NO_SYNC=1`, so the shared `.venv` did not change. `make e2e-dev` itself uses the standard library only.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `e2e/tests/at108-two-tabs.spec.ts`. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC2 | `e2e/tests/at108-back-forward.spec.ts`. Round 3: `web/src/App.test.tsx`, the restore and resume tests |
| AC3 | `e2e/tests/at108-restored-tab.spec.ts`. `tests/test_e2e_at108.py`: `test_restored_tab_records_from_before_the_sign_out`, `test_restore_needs_its_own_first_frame`. `web/src/App.test.tsx`: the restore test |
| AC4 | `e2e/tests/at108-account-switch.spec.ts`. `tests/test_e2e_at108.py::test_back_forward_and_restore_after_the_transition`. Round 4: `test_switch_back_to_the_filtered_entry_of_a`. Open: the shared storage after a sign-in in a new tab (David, PM-34 A, 2026-12-09). Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC5 | `e2e/tests/at108-session-expiry.spec.ts`. `tests/test_e2e_at108.py`: `test_expiry_proves_the_purge`, `test_back_forward_and_restore_after_the_transition`, `test_idle_limit_is_the_api_minimum`, `test_adversarial_expiry_values_detected` (4 cases), `test_short_idle_limit_only_in_the_e2e_env_file`. `tests/test_e2e_runner.py`: `test_env_file`, `test_e2e_compose_model`. Round 3: `e2e/tests/at108-screen-signed-out.spec.ts` (2 orders), `test_screen_401_case_runs_both_orders`, and the screen 401 test of `web/src/App.test.tsx`. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC6 | `tests/test_e2e_at108.py`: `test_at108_project`, `test_adversarial_at108_project_change_detected` (2 cases). `tests/test_e2e_runner.py`: `test_back_project_allows_the_back_forward_cache`, `test_playwright_projects` |
| AC7 | `tests/test_e2e_at108.py`: `test_each_case_checks_frames_addresses_and_caching` (5 cases), `test_focus_check_only_for_focus_cases` (5 cases), `test_focus_check_has_a_negative_control`, `test_shared_checks`, `test_focus_gap_is_named`, `test_recorder_reports_fields_and_visibility`, `test_address_keys`, `test_address_value_accepts_known_values` (6 cases), `test_adversarial_address_value_with_data_detected` (6 cases), `test_adversarial_search_key_refused`. `test_round3_address_and_history_checks`, `test_each_case_checks_history_writes` (6 cases), `test_recorder_polls_field_values`, `test_seeds_and_return_state_in_sign_out_and_switch` (2 cases), `test_switch_return_from_the_known_task`. `e2e/tests/leak-check.spec.ts`: the focus check, field, snapshot, address, return state and history write tests. Round 4: `test_screen_401_holds_the_cache_delete`, `test_two_tabs_sign_out_from_a_task_page`, `test_back_forward_restores_have_first_frames`. Open: the shared storage evidence (David, PM-34 A, 2026-12-09). Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC8 | `tests/test_workflow_docs.py::test_readme_browser_smoke_test` |
| AC9 | The run record below |
| AC10 | `git diff --stat main`: in `web/src`, only `App.tsx`, `api.ts`, `route.ts` and `App.test.tsx`. No change under `api/`, `deploy/` or `.github/workflows/`, and no change to `pyproject.toml`, `uv.lock` or a `package.json` |

## Acceptance tests of 06
AT-108 is an access test of `docs/requirements/03-access-control.md`. The index of `docs/requirements/06-delivery-and-acceptance.md` lists it in the row AT-100–AT-111. Each sentence of AT-108 and its evidence in this packet:

| AT-108 sentence | Evidence | Status |
|---|---|---|
| User A with two tabs, cached board data and task detail pages in the browser history signs out in one tab | `at108-two-tabs.spec.ts`, `at108-back-forward.spec.ts` | Covered |
| Both tabs clear history state, cached pages and stored query data before they render anything | Tab of the sign-out: strict check. Other tab: at its next focus, focus check. The push to the other tab is the live part | Covered, except the live part (packet 029) |
| User B signs in in the same browser. B uses Back and Forward | `at108-back-forward.spec.ts`. Round 2: also after the account switch and after the expiry | Covered |
| B opens a restored or suspended tab | Restored: `at108-restored-tab.spec.ts`, and round 2 after the account switch and after the expiry. Round 3: no first frame shows A (PM-29 A). Suspended: headless Chromium cannot hide or freeze a page. The Vitest resume tests of `web/src/App.test.tsx` cover the app part | Restored covered. Suspended: Vitest only |
| No data from A appears in any view, browser storage or cache, even briefly | Every case: frames of each tab with form values, storage, Cache Storage, form fields, `history.state`. Expiry: seeded entries and the board return state | Partial: the focus frame before `/me` answers is a known gap until packet 029 (David, PM-23 A, 2026-12-09) |
| No URL or history entry holds a name, title or field value | `expectIdOnlyAddresses()` in every case | Covered |
| Authenticated responses carry `Cache-Control: no-store` | `recordApiCaching()` in every case | Covered |
| Repeat with an account switch instead of sign-out | `at108-account-switch.spec.ts`, with Back and Forward and a restore from the cache under B. The restored tab and Back and Forward cases also switch to B | Covered, with the focus frame gap |
| Repeat with session expiry instead of sign-out | `at108-session-expiry.spec.ts`, with Back and Forward and a restore from the cache under B | Covered, with the focus frame gap. Refer to "Known gaps" for the screen 401 order |

## Adversarial cases
Beyond the spec edge cases:
1. The expiry values (`test_adversarial_expiry_values_detected`). Each of these is detected:
   - an idle limit of 59 or 1800 seconds
   - a wait shorter than the idle limit and the tolerance
   - a project limit that the wait uses up.
2. The project: a project `at108` without the leak-check dependency, or without the back-forward cache, is detected (`test_adversarial_at108_project_change_detected`).
3. An address with data or an unknown query value fails (`test_adversarial_address_value_with_data_detected`, `test_adversarial_search_key_refused`, and the address tests of `leak-check.spec.ts`):
   - the search term `?q=confidential`, and `state=confidential`
   - a team named "Private budget", and a path with "Private budget"
   - `assignment=anyone`, a value that the app never writes, and `dir=sideways`
   - `state=Done` with a capital letter, and `project=T-1042`.
4. The focus check: a refresh frame with new data of A fails, and a frame with text of A after the session check fails (`leak-check.spec.ts`).
5. A case that drops the focus check to the strict check, or the reverse, is detected (`test_focus_check_only_for_focus_cases`).
6. The search term of A is in a form field, not in the page text. `expectNoStoredData()` reads the values of every form field.
7. Round 2: a search field that shows an old term for one frame, then clears, fails the leak check. Its end state looks clean (`leak-check.spec.ts`).
8. Round 2: a focus check over no report fails (`leak-check.spec.ts`). A strict check over no report also fails (`NO_REPORT` in `browser-state.ts`).
9. Round 2: a `visibilitychange` snapshot alone is not a leak, but the frame after it is (`leak-check.spec.ts`).
10. Round 3: a script sets an existing empty field to a term for three frames, then clears it, with no event. The frame check catches the term (`leak-check.spec.ts`).
11. Round 3: `/projects/123`, an unknown path and a fragment fail the address check. A history state with an extra key, a display ID, an unknown query or a name fails the state check. A history write check over no write fails (`leak-check.spec.ts`).
12. Round 3: each order of the screen 401 and the `/me` 401 runs for certain, because one answer waits for the other. The case checks the recorded order (`at108-screen-signed-out.spec.ts`).
13. Round 4: an account stamp that is not a full ID fails the state check. A restore from the cache without a first-frame report fails the restore check (`leak-check.spec.ts`).
14. Round 4: the purge waits on a held Cache Storage delete. The signed-out view must not show before the release (`at108-screen-signed-out.spec.ts`).
15. Round 5: two restores of the same page with one first-frame report fail. A restore with two reports of its token, and a restore with no token, also fail (`leak-check.spec.ts`).
16. Round 5: Back after the sign-out loads the filtered entry of A as a new document. The case checks the fresh load, then the address and the state.

## Round 5 fail-first evidence (web client)
- The two new Vitest tests ran first on `cc49582`. Both failed:
  - the fresh signed-out page kept "/my-tasks?state=todo&state=in_progress..." in its address
  - after the screen 401, Back kept "?state=todo&state=in_progress..." while signed out.
- With the fix, Vitest passed: 25 files, 503 tests.

## Round 4 fail-first evidence (web client)
- The two new Vitest tests ran first on the code of `48a60df` (the merge of main changed no web file). Both failed:
  - F1: "expected <a href=\"/auth/login\"></a> to be null". The sign-in link showed while the Cache Storage delete waited.
  - F2: "expected '/my-tasks?state=todo&state=in_progres...' to be '/my-tasks'". B got the filter of A after Back.
- With the fix, Vitest passed: 25 files, 501 tests.

## Round 3 fail-first evidence (web client)
- The three new Vitest tests ran on `7ec58da` first (commit `test(web): cover the restore paint and the screen 401 purge`). All three failed:
  - the restored page still showed "A secret" right after `pageshow` ("expected true to be false")
  - the resumed tab still showed "A secret" right after `visibilitychange`
  - after a screen 401, `history.state` was still the board return state ("expected { ...(2) } to be null").
- With the fix, Vitest passed: 25 files, 499 tests.

## Negative controls (app faults)
Two local runs with faults in `web/src/App.tsx`. The editor restored the file after each run. `git diff web/` is empty.

| Fault | Cases that failed | Cases that passed, and why |
|---|---|---|
| Control 1: the `pageshow` handler off, and the `Screen` key without the user ID | Back and Forward: a first frame after a restore from the cache showed data of A | Restored tab: the `visibilitychange` resume also hides a restored page. Account switch: the switch unmounts the whole signed-in tree first |
| Control 2: the `pageshow` handler and the `visibilitychange` resume off, and no `clearBrowserState()` on an account switch | Restored tab: the user bar of owner stayed. Back and Forward, and the packet 015 Back test. Account switch: the My tasks address kept the filter query of owner | Two tabs and session expiry: the 401 of the screen refresh also ends the session |

## Round 1 run record of `make e2e-dev`
Two runs in a row on the developer host, on 2026-12-09, with `UV_NO_SYNC=1 make e2e-dev`. The script `record.sh` listed the containers of the Compose project `pm-app` and every e2e object before and after each run.

### Run 1
- Project `pm-app-e2e-d2d785dd1b65`, port 50581, tag `e2e-d2d785dd1b65`.
- Result: 18 passed (2.2 minutes). `[e2e] PASSED`, exit status 0.
- Logs of the cases:
  - account switch: frames of tabs one and two before the switch check: 0, 0
  - Back and Forward: pages of B `/`, `/tasks/<id>`, `/projects/<id>`, `/projects`
  - restored tab: from the cache true, reasons `[]`
  - session expiry: frames before the session check: 0, 0. The case took 1.6 minutes
  - two tabs: frames of tab two before it heard of the sign-out: 1.
- Cleanup: "no container, network, volume, image tag or folder of the run remains".

### Run 2
- Project `pm-app-e2e-56622c67f7d7`, port 43099, tag `e2e-56622c67f7d7`.
- Result: 18 passed (2.2 minutes). `[e2e] PASSED`, exit status 0.
- Logs of the cases: the same as run 1, except two tabs: 0 frames before the sign-out check.
- Cleanup: "no container, network, volume, image tag or folder of the run remains".

### The containers of the Compose project `pm-app`
`docker ps --filter label=com.docker.compose.project=pm-app`:

| Time (UTC) | Containers |
|---|---|
| Before run 1, 13:33:20 | `b0c80d00197a pm-app-proxy-dev-1 Up 32 minutes`, `ab07927ff61b pm-app-api-dev-1 Up 32 minutes (healthy)`, `9d47717187c9 pm-app-web-dev-1 Up 32 minutes`, `f9e13f4a1c9a pm-app-dex-1 Up 32 minutes` |
| After run 1, 13:36:08 | The same four IDs, `Up 34 minutes`, api-dev `(healthy)` |
| Before run 2, 13:36:08 | The same four IDs, `Up 34 minutes`, api-dev `(healthy)` |
| After run 2, 13:39:11 | The same four IDs, `Up 37 minutes`, api-dev `(healthy)` |

The same four containers stayed up through both runs. The runs never touched the project `pm-app`.

Another actor recreated these four containers before the first run of this packet. At the first check of this session, the IDs were different, for example `17e9a980c502 pm-app-proxy-dev-1 Up 41 hours`. At that time, this packet ran no container. Its runs use only the project `pm-app-e2e-<id>`.

### Remaining e2e objects
Before and after each run, each listing gave "none":
- containers with a Compose project label `pm-app-e2e-*` (`docker ps -a`)
- networks `pm-app-e2e-*`
- volumes `pm-app-e2e-*`
- image tags `*:e2e-<12 hexadecimal digits>`
- temporary folders `/tmp/pm-app-e2e-*`.

### Exploratory runs
Before the recorded runs, six other local runs refined the cases and ran the negative controls:
1. Five cases failed, for four reasons:
   - The focus emulation came back after a navigation.
   - The expiry poll used `context.request`.
   - The Back case expected the task page as the current entry.
   - The restored tab expected the wrong message.
2. and 3. Three focus cases failed with one frame each. Run 3 printed the frame texts. Refer to "Why the focus cases have their own frame check" in `log/changelog-2026-12-09.md`.
4. 18 passed with the focus check.
5. and 6. The negative controls above.

Each run reported "no container, network, volume, image tag or folder of the run remains". A probe of the runner image, under the container name `pm034-probe` with no network, checked the focus and visibility events. Its image tag `pm034-probe:local` is removed.

## Round 2 run record of `make e2e-dev`
Four runs on 2026-12-09, with `UV_NO_SYNC=1 make e2e-dev`, on the committed tip of the round 2 tests. `record.sh` listed the containers of the Compose project `pm-app` and every e2e object before and after each run.

| Run | Project | Result | Failure |
|---|---|---|---|
| 1 | `pm-app-e2e-7765c782f45c` | 22 passed, 1 failed | Restored tab: the first frame after the restore showed the board and the user bar of owner |
| 2 | `pm-app-e2e-9b08d4d7d2f3` | 23 passed | None |
| 3 | `pm-app-e2e-443c308b6f05` | 23 passed | None |
| 4 | `pm-app-e2e-3368ccd89153` | 22 passed, 1 failed | Back and Forward: the first frame after a restore showed the board and the user bar of owner |

- Runs 2 and 3 passed in a row. Runs 1 and 4 failed on the restore flash of "Known gaps". No other test failed.
- Logs of the passing runs: account switch 0 and 0 frames before the switch check. Expiry 0 and 0 frames. Two tabs 1 frame. Restored tab: no reason from Chromium.
- Pages of B after the expiry: `/tasks/<id>`, `/projects/<id>`, `/projects`.
- The containers of the Compose project `pm-app`, before and after each of the four runs:
  - the times: 16:33:17 to 16:46:29 UTC
  - the list of `docker ps --filter label=com.docker.compose.project=pm-app`: `b0c80d00197a pm-app-proxy-dev-1`, `ab07927ff61b pm-app-api-dev-1 (healthy)`, `9d47717187c9 pm-app-web-dev-1` and `f9e13f4a1c9a pm-app-dex-1`
  - each container was `Up 4 hours`. The same four containers stayed up.
- Before and after each run, the listings of e2e containers, networks, volumes, image tags and temporary folders gave "none". Each run reported "no container, network, volume, image tag or folder of the run remains".
- Two exploratory runs came before the recorded runs. The first failed five tests on the `visibilitychange` snapshots (refer to `log/changelog-2026-12-09.md`). The second passed with 23 tests.

## Round 5 run record of `make e2e-dev`
Three runs in a row on 2026-12-09, with `UV_NO_SYNC=1 make e2e-dev`. They ran on the committed tip of the round 5 tests and fix. `record.sh` listed the containers of the Compose project `pm-app` and every e2e object before and after each run.

| Run | Project | Result |
|---|---|---|
| 1 | `pm-app-e2e-2b224c0d8893` | 32 passed (2.4 minutes) |
| 2 | `pm-app-e2e-87800ca256b5` | 32 passed (2.4 minutes) |
| 3 | `pm-app-e2e-b0364d8bd26b` | 32 passed (2.4 minutes) |

- No run failed. The Back and Forward case counted 13 restores from the cache in each run, each with exactly one first-frame report of its token.
- The fresh-load step after the sign-out passed in each run: no filter query and a null history state.
- The containers of the Compose project `pm-app`, before and after each run:
  - the times: 22:24:57 to 22:34:09 UTC
  - the list of `docker ps --filter label=com.docker.compose.project=pm-app`: `b0c80d00197a pm-app-proxy-dev-1`, `ab07927ff61b pm-app-api-dev-1 (healthy)`, `9d47717187c9 pm-app-web-dev-1` and `f9e13f4a1c9a pm-app-dex-1`
  - each container was `Up 9 hours` or `Up 10 hours`. The same four containers stayed up.
- Before and after each run, the listings of e2e containers, networks, volumes, image tags and temporary folders gave "none". Each run reported "no container, network, volume, image tag or folder of the run remains".
- One exploratory run came first: 32 passed.

## Round 4 run record of `make e2e-dev`
Three runs in a row on 2026-12-09, with `UV_NO_SYNC=1 make e2e-dev`. They ran on the committed tip of round 4, after the merge of main. `record.sh` listed the containers of the Compose project `pm-app` and every e2e object before and after each run.

| Run | Project | Result |
|---|---|---|
| 1 | `pm-app-e2e-9be2ee40ccb1` | 31 passed (2.6 minutes) |
| 2 | `pm-app-e2e-e431055bd291` | 31 passed (2.4 minutes) |
| 3 | `pm-app-e2e-da8de307f90f` | 31 passed (2.4 minutes) |

- No run failed. The Back and Forward case counted 13 restores from the cache in each run, each with its first-frame report.
- The screen 401 case held the Cache Storage delete in both orders. No signed-in content and no sign-in link showed while it waited.
- The containers of the Compose project `pm-app`, before and after each run:
  - the times: 21:40:48 to 21:50:29 UTC
  - the list of `docker ps --filter label=com.docker.compose.project=pm-app`: `b0c80d00197a pm-app-proxy-dev-1`, `ab07927ff61b pm-app-api-dev-1 (healthy)`, `9d47717187c9 pm-app-web-dev-1` and `f9e13f4a1c9a pm-app-dex-1`
  - each container was `Up 9 hours`. The same four containers stayed up.
- Before and after each run, the listings of e2e containers, networks, volumes, image tags and temporary folders gave "none". Each run reported "no container, network, volume, image tag or folder of the run remains".
- One exploratory run came first (`pm-app-e2e-` with port 38147): 31 passed.

## Round 3 run record of `make e2e-dev`
Three runs in a row on 2026-12-09, with `UV_NO_SYNC=1 make e2e-dev`, on the committed tip of the round 3 tests and fixes. `record.sh` listed the containers of the Compose project `pm-app` and every e2e object before and after each run.

| Run | Project | Result |
|---|---|---|
| 1 | `pm-app-e2e-3030aa77a860` | 29 passed (2.4 minutes) |
| 2 | `pm-app-e2e-398e604f7174` | 29 passed (2.4 minutes) |
| 3 | `pm-app-e2e-acf268b0082a` | 29 passed (2.4 minutes) |

- No run failed. The restore flash of round 2 did not appear.
- Logs of each run: account switch 0 and 0 frames before the switch check. Expiry 0 and 0 frames. Two tabs 0 frames. Restored tab: no reason from Chromium.
- The screen 401 case passed in both orders in each run.
- The containers of the Compose project `pm-app`, before and after each run:
  - the times: 18:37:48 to 18:47:05 UTC
  - the list of `docker ps --filter label=com.docker.compose.project=pm-app`: `b0c80d00197a pm-app-proxy-dev-1`, `ab07927ff61b pm-app-api-dev-1 (healthy)`, `9d47717187c9 pm-app-web-dev-1` and `f9e13f4a1c9a pm-app-dex-1`
  - each container was `Up 6 hours`. The same four containers stayed up.
- Before and after each run, the listings of e2e containers, networks, volumes, image tags and temporary folders gave "none". Each run reported "no container, network, volume, image tag or folder of the run remains".
- Three exploratory runs came first:
  - Run 1: 28 passed. Playwright lost the page target during a Back step past a Dex page.
  - Run 2: 26 passed. `waitForLoadState("load")` never ended for a page from the back-forward cache.
  - Run 3: 29 passed, with the wait for a complete document.

## Known gaps
- The focus frame (David, PM-23 A, 2026-12-09): a background tab learns of the session end only at its next focus. Its own focus refresh can render one frame before `/me` answers. In an account switch, this frame can show the refetched answer of B under the user bar of A. The focus check accepts it. Packet 029 closes the gap, and then the strict frame check replaces the focus check.
- The purge after a screen 401: fixed in round 3 (David, PM-29 A).
  - Round 2 found the gap. When a screen 401 answered before `/me`, the app showed the sign-in link. It kept `history.state`, `localStorage`, `sessionStorage` and the Cache Storage.
  - `onSignedOut()` now runs the purge of the `/me` path. The screen 401 case checks both orders.
- The restore flash: fixed in round 3 (David, PM-29 A).
  - Round 2 found the gap in 2 of 4 runs. The first painted frame after a restore still showed the board and the user bar of owner.
  - The handlers now commit the hide with `flushSync`. The checks stay strict.
- A failed purge (David, PM-37 A, 2026-12-09): when a storage or Cache Storage delete fails, the page stays on "Loading." for good. It fails closed and shows no content. The `/me` path on main has the same gap. A web packet handles it.
- A sign-in in a new tab does not purge the shared storage of the previous account. David accepted it for now (PM-34 A, 2026-12-09). The first packet that stores data in the browser adds the purge.

## Not covered
- The live parts of AT-108 (packet 029): a push to the other tabs at sign-out, and no queued refetch after the session end.
- A suspended tab. Headless Chromium reports every page as visible and does not freeze a visible page.
- Firefox and WebKit (OI-16).
- The `E2E` workflow run on `main`. It runs after the merge (DEC-39).
