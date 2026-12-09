# Test Plan: at108-browser-cases

Path: `docs/test-plans/034-at108-browser-cases.md`

Spec: `docs/specs/034-at108-browser-cases.md`

## What changed
- `e2e/tests/`:
  - five new cases: `at108-two-tabs.spec.ts`, `at108-back-forward.spec.ts`, `at108-restored-tab.spec.ts`, `at108-account-switch.spec.ts` and `at108-session-expiry.spec.ts`
  - `browser-state.ts`: the shared checks of the cases
  - `leaks.ts`: the recorder script is a separate function, `installRecorderScript()`. The behaviour of the recorder does not change
  - `leak-check.spec.ts`: three negative control tests of the focus check.
- `e2e/playwright.config.ts`: the project `at108`.
- `e2e/run_e2e.py`: `PM_SESSION_IDLE_SECONDS=60` in the env file of the run.
- `README.md`, "Browser smoke test": the AT-108 cases and the idle limit.
- No change to `web/src`, `api/`, `deploy/`, `.github/workflows/` or a dependency.
- Round 2 (Codex findings 2-6, David PM-23 A):
  - The expiry case asserts the board return state in `history.state` before the expiry, and its removal after it. It seeds entries in `localStorage`, `sessionStorage` and the Cache Storage, which the purge of the app must remove.
  - After the account switch and after the expiry, user B uses Back and Forward, and a tab of A comes back from the back-forward cache.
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
| AC2 | `e2e/tests/at108-back-forward.spec.ts` |
| AC3 | `e2e/tests/at108-restored-tab.spec.ts`. `tests/test_e2e_at108.py::test_restored_tab_records_from_before_the_sign_out` |
| AC4 | `e2e/tests/at108-account-switch.spec.ts`. `tests/test_e2e_at108.py::test_back_forward_and_restore_after_the_transition`. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC5 | `e2e/tests/at108-session-expiry.spec.ts`. `tests/test_e2e_at108.py`: `test_expiry_proves_the_purge`, `test_back_forward_and_restore_after_the_transition`, `test_idle_limit_is_the_api_minimum`, `test_adversarial_expiry_values_detected` (4 cases), `test_short_idle_limit_only_in_the_e2e_env_file`. `tests/test_e2e_runner.py`: `test_env_file`, `test_e2e_compose_model`. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC6 | `tests/test_e2e_at108.py`: `test_at108_project`, `test_adversarial_at108_project_change_detected` (2 cases). `tests/test_e2e_runner.py`: `test_back_project_allows_the_back_forward_cache`, `test_playwright_projects` |
| AC7 | `tests/test_e2e_at108.py`: `test_each_case_checks_frames_addresses_and_caching` (5 cases), `test_focus_check_only_for_focus_cases` (5 cases), `test_focus_check_has_a_negative_control`, `test_shared_checks`, `test_focus_gap_is_named`, `test_recorder_reports_fields_and_visibility`, `test_address_keys`, `test_address_value_accepts_known_values` (6 cases), `test_adversarial_address_value_with_data_detected` (6 cases), `test_adversarial_search_key_refused`. `e2e/tests/leak-check.spec.ts`: the focus check, field flash, snapshot and address tests. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09) |
| AC8 | `tests/test_workflow_docs.py::test_readme_browser_smoke_test` |
| AC9 | The run record below |
| AC10 | `git diff --stat main`: no change under `web/`, `api/`, `deploy/` or `.github/workflows/`, and no change to `pyproject.toml`, `uv.lock` or a `package.json` |

## Acceptance tests of 06
AT-108 is an access test of `docs/requirements/03-access-control.md`. The index of `docs/requirements/06-delivery-and-acceptance.md` lists it in the row AT-100–AT-111. Each sentence of AT-108 and its evidence in this packet:

| AT-108 sentence | Evidence | Status |
|---|---|---|
| User A with two tabs, cached board data and task detail pages in the browser history signs out in one tab | `at108-two-tabs.spec.ts`, `at108-back-forward.spec.ts` | Covered |
| Both tabs clear history state, cached pages and stored query data before they render anything | Tab of the sign-out: strict check. Other tab: at its next focus, focus check. The push to the other tab is the live part | Covered, except the live part (packet 029) |
| User B signs in in the same browser. B uses Back and Forward | `at108-back-forward.spec.ts`. Round 2: also after the account switch and after the expiry | Covered |
| B opens a restored or suspended tab | Restored: `at108-restored-tab.spec.ts`, and round 2 after the account switch and after the expiry. Suspended: headless Chromium cannot hide or freeze a page. The Vitest resume tests of `web/src/App.test.tsx` cover the app part | Restored covered. Suspended: Vitest only |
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
- `docker ps --filter label=com.docker.compose.project=pm-app`, before and after each of the four runs (16:33:17 to 16:46:29 UTC): `b0c80d00197a pm-app-proxy-dev-1`, `ab07927ff61b pm-app-api-dev-1 (healthy)`, `9d47717187c9 pm-app-web-dev-1` and `f9e13f4a1c9a pm-app-dex-1`, each `Up 4 hours`. The same four containers stayed up.
- Before and after each run, the listings of e2e containers, networks, volumes, image tags and temporary folders gave "none". Each run reported "no container, network, volume, image tag or folder of the run remains".
- Two exploratory runs came before the recorded runs. The first failed five tests on the `visibilitychange` snapshots (refer to `log/changelog-2026-12-09.md`). The second passed with 23 tests.

## Known gaps
- The focus frame (David, PM-23 A, 2026-12-09): a background tab learns of the session end only at its next focus. Its own focus refresh can render one frame before `/me` answers. In an account switch, this frame can show the refetched answer of B under the user bar of A. The focus check accepts it. Packet 029 closes the gap, and then the strict frame check replaces the focus check.
- The purge after a screen 401 (round 2, refer to "Questions for David" in the PR draft): when the 401 of a screen refresh answers before `/me`, the app shows the sign-in link but keeps `history.state`, `localStorage`, `sessionStorage` and the Cache Storage. A temporary Vitest test proved it, and the file is restored. The expiry case asserts the purge, so it fails when this order happens. In the recorded runs, `/me` purged first.

- The restore flash (round 2, refer to "Questions for David" in the PR draft): the first recorded round 2 run failed the restored-tab case. The first painted frame after the restore from the back-forward cache still showed the board and the user bar of owner. React commits the "loading" state of the `pageshow` handler after that frame in some runs. The check stays strict.

## Not covered
- The live parts of AT-108 (packet 029): a push to the other tabs at sign-out, and no queued refetch after the session end.
- A suspended tab. Headless Chromium reports every page as visible and does not freeze a visible page.
- Firefox and WebKit (OI-16).
- The `E2E` workflow run on `main`. It runs after the merge (DEC-39).
