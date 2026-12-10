## Round 5 (Codex review of cc49582, David's PM-37 A)
- No merge: `origin/main` did not move.
- Finding 1, `web/src/route.ts`: the history account is unknown until the first confirmed session answer. A confirmed 401 sets it to "signed out", on the `/me` path and in `onSignedOut()`. `dropForeignEntry()` then drops the query and the state of a stamped entry and keeps the path.
- Finding 1, tests: two Vitest tests, written first, failed on `cc49582`. The Back and Forward case signs out and goes Back to the filtered entry of A on a fresh load. It checks the address and the state.
- Finding 3, `e2e/tests/leaks.ts` and `browser-state.ts`: each `pageshow` and its first-frame report share a token. Each restore needs exactly one first-frame report of its token. A negative control with two restores and one report fails.
- Finding 4: AC10 names `route.ts`. AC7 names the four focus cases. Every Markdown sentence has 25 words or fewer. Each label stands on its own line where a sentence was long.
- Finding 2: an open risk (David, PM-37 A, 2026-12-09), with a follow-up for a web packet.

## Round 4 (Codex review of 48a60df, David's PM-33 A and PM-34 A)
- Merge of `origin/main` (`9994d1d`: packets 038 and the docs sync of 036 and 037). Only `log/changelog-2026-12-09.md` conflicted. Main's entries come first, then packet 034's entries.
- F1, `web/src/App.tsx` (`onSignedOut()`): the content hides at once. The signed-out view shows only after the whole purge, and only when no newer change came.
- F2, `web/src/route.ts`: each history write with a filter or a board return names its account. After an account switch, an entry of another account loses its query and state. This runs on `popstate` and at the first `/me` answer of a new document.
- F3 (PM-34 A): accepted. A sign-in in a new tab still purges no shared storage. AC4 and AC7 keep this evidence open.
- F5, `e2e/tests/at108-two-tabs.spec.ts`: tab one signs out from a task page. The purge clears the return state of that entry at its own address.
- F6, `e2e/tests/at108-back-forward.spec.ts`: each restore from the cache needs its own first-frame report.
- F7: the spec, the test plan and this draft describe the web client changes of rounds 3 and 4 and six cases.
- The screen 401 case holds the Cache Storage delete of the purge. The account switch goes Back as B to the board entry that A filtered.

## Round 3 (Codex review of 7ec58da, David's PM-29 A)
- Findings 1 and 2: two small web client fixes. Refer to "Web client changes".
- Finding 3, `e2e/tests/at108-two-tabs.spec.ts`: both tabs get seeded storage before the sign-out. Each tab must lose its own session storage and its return state, and tab two's return state must become `null`. The shared storage is empty before B's first view. The account switch seeds the session storage of tabs one and two.
- Finding 4, `e2e/tests/at108-account-switch.spec.ts`: the filter "page list" with team Platform keeps task T-1 "Agree the page list" visible. The return from T-1 restores the filter for A. The same return as B shows "No filters." and an empty field.
- Finding 5, `e2e/tests/browser-state.ts`:
  - `ADDRESS_PATHS` accepts only the routes of `web/src/route.ts` with full IDs, and a fragment fails.
  - `recordHistoryWrites()` records every `pushState` and `replaceState` from the start of each document, also before a purge.
  - `returnStateProblems()` accepts only null or the board return state with exactly `projectId` and `query`.
- Finding 6: `expectRestoredFromCache()` needs the first-frame report of that restore, after a mark. The recorder checks the field values in each animation frame. A new negative control sets and clears an existing field value across frames.
- Finding 7: the test plan describes the recorder directly, the 401 text is split, and every new Markdown sentence has 25 words or fewer.
- New case `e2e/tests/at108-screen-signed-out.spec.ts`: it holds `/me` or the screen request until the other 401 arrives. Both orders must purge the same state.
- `historyStep()` waits for the load of a page outside the application. An exploratory run lost the page target when the next Back started during a Dex navigation.

## Web client changes
- `web/src/App.tsx`:
  - The `pageshow` handler of a page from the back-forward cache, and the `visibilitychange` resume, commit the hide with `flushSync`. The browser then paints no frame of the old session before `/me` confirms it.
  - `onSignedOut()` calls `clearBrowserState(window.location.pathname)`, the purge of the `/me` path. A screen 401 that answers before `/me` now clears the history state and the storage.
- `web/src/api.ts`: `clearBrowserState()` replaces the history state before its asynchronous Cache Storage step.
- `web/src/App.test.tsx`: three Vitest tests, written first. All three failed on `7ec58da` and pass with the fixes.
- Round 4 (PM-33 A):
  - `web/src/App.tsx`: `onSignedOut()` hides the content, waits for the whole purge, checks the sign-in generation, then shows the signed-out view.
  - `web/src/route.ts`: history writes with a filter or a board return name their account (`account`, the user ID). An entry of another account loses its query and state before a screen reads it.
  - `web/src/App.test.tsx`: two Vitest tests, written first. Both failed on `48a60df` and pass with the fixes. The older test of a 401 during a switch now expects the sign-in link after the held purge.
- Round 5 (PM-37 A):
  - `web/src/route.ts`: a confirmed 401 sets the history account to "signed out". A stamped entry then loses its filter query and its state, also on a page that a Back loads fresh.
  - `web/src/App.test.tsx`: two Vitest tests, written first. Both failed on `cc49582` and pass with the fix.
- No API change. The focus frame of PM-23 A does not change. It waits for packet 029.

## Round 2 (Codex review of 471372e, David's PM-23 A)
- Finding 1, PM-23 A: the focus frame before `/me` answers stays accepted until packet 029. The code (`e2e/tests/browser-state.ts`, comment of `focusLeaks`), the spec, the test plan and this draft name it as a known gap. AC1, AC4, AC5 and AC7 are partial until the strict frame check replaces the focus check.
- Finding 2, `e2e/tests/at108-session-expiry.spec.ts`:
  - Before the expiry, the case asserts the board return state in `history.state` of the task page. After the expiry, it asserts `null`.
  - The case seeds entries in `localStorage`, `sessionStorage` and the Cache Storage in two tabs. After the expiry, none remains (`seedBrowserStorage()` and `storedSeeds()` in `browser-state.ts`).
  - The app keeps all of these after a screen 401 that answers before `/me`. Refer to "Questions for David".
- Finding 3: after the account switch and after the expiry, user B uses Back and Forward. A tab of A then comes back from the back-forward cache. The helpers are `backAndForward()`, `recordCacheNotUsed()` and `expectRestoredFromCache()` in `browser-state.ts`. The expiry case now signs in `viewer` as user B.
- Finding 4, `e2e/tests/leaks.ts`:
  - The recorder adds the values of visible inputs, text areas and selects. It also reports each `visibilitychange`, with a first-frame report after it.
  - A `visibilitychange` report is a snapshot before the paint, like `pageshow`. Chromium fires it when a document enters or leaves the back-forward cache.
  - A frame check over no report fails (`NO_REPORT`). The restored-tab case records from before the sign-out in tab one.
  - New browser negative control: a search field that shows an old term for one frame.
- Finding 5, `browser-state.ts`: `ADDRESS_QUERY` allows only the known query keys of the board and My tasks, each with its own values. The negative control refuses `?q=confidential`.
- Finding 6: the `visibilitychange` statement under "Open Risks" now covers ordinary tab switches only. The Back and Forward sentence of the summary is split. The test plan has no perfect tense at the old line 105.

## Summary
- Packet 034 of the spec 025 build plan:
  - the non-live browser cases of AT-108 in the Playwright harness of `e2e/`
  - decisions DEC-37.13 (N-017), DEC-45.15 and DEC-38
  - David started it on 2026-12-09.
- `make e2e-dev` runs six new cases in Chromium, in the new project `at108`. The sixth came in round 3:
  1. Two tabs: owner signs out in tab one. Tab one clears before it renders. Tab two shows the sign-in link at its next focus and after Back.
  2. Back and Forward after the sign-out of owner. Then viewer signs in in the same tab and goes through the list, board and task page entries of owner.
  3. Restored tab: a board of owner comes back from the back-forward cache after owner signed out and viewer signed in in another tab. The page shows viewer and no data of owner, also in the first frame.
  4. Account switch: contributor signs in through Dex in a third tab, with no sign-out. The search term of owner (packet 037), the My tasks filter and the board filter (packet 024) are gone in every tab.
  5. Session expiry: the e2e stack sets `PM_SESSION_IDLE_SECONDS=60`, the API minimum. After the server ends the session, the open tabs show the sign-in link at their next focus. "Sign in" signs in again, as viewer.
- Each case checks every tab, the form fields, `history.state`, the browser storage, the Cache Storage, the addresses and `Cache-Control: no-store`.
- The shared checks are in `e2e/tests/browser-state.ts`. `leak-check.spec.ts` has a negative control of the new focus check.
- Round 3 (PM-29 A): a restored page paints no frame of the old session, and a screen 401 purges the browser state. Refer to "Web client changes".
- Round 3: a sixth case checks a screen 401 and the `/me` 401 in both orders.
- No change to `api/`, `deploy/`, `.github/workflows/` or a dependency. The Compose defaults of the idle limit stay 1800 and 28800.

## Spec
- Spec: `docs/specs/034-at108-browser-cases.md`
- Test plan: `docs/test-plans/034-at108-browser-cases.md`
- PR draft path: `.ai/pr-description/034-at108-browser-cases.md`
- Requirements covered:
  - AT-108, the browser cases (C). The live parts wait for packet 029
  - AC-29 rules 7, 8, 10 and 11 (C, DEC-29.5, DEC-37.3)
  - DEC-37.13 (N-017) and DEC-45.15: the gate does not change
  - DEC-38, DEC-39 and OI-16: unchanged.
- AT mapping: AT-108. The test plan maps each sentence of AT-108 to its evidence.

## Acceptance Criteria
- [x] AC1: The two-tab case passes. After the sign-out in tab one, tab one renders no signed-in frame. Tab two shows the sign-in link at its next focus and after Back. The focus check passes for tab two. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC2: The Back and Forward case passes. Every Back and Forward step after the sign-out shows the signed-out shell. Every step of user B shows B and no data of A. Back reaches the task page entry and the list entry of A. Round 3: no first frame after a restore shows data of A, in every run (PM-29 A).
- [x] AC3: The restored-tab case passes. The board document comes from the back-forward cache, with no reason from Chromium. No frame after the restore shows data of A. Round 3: the first-frame report of that restore exists and shows no data of A, in every run (PM-29 A).
- [x] AC4: The account-switch case passes. No tab shows the search term, the My tasks filter, the board filter or other data of A after the switch. The addresses after the switch have no filter query of A. After the switch, Back and Forward and a restore from the back-forward cache show only B. Round 4: Back to a filtered entry of A shows no filter for B. Open: the shared storage after a sign-in in a new tab (David, PM-34 A, 2026-12-09). Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC5: The session expiry case passes. The e2e stack uses `PM_SESSION_IDLE_SECONDS=60`. The Compose defaults stay 1800 and 28800. The board return state and seeded storage entries are gone after the expiry. The next action after the expiry signs in again, as user B. Back and Forward and a restore from the back-forward cache then show only B. Round 3: a screen 401 and the `/me` 401 purge the same state in both orders (PM-29 A). Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC6: The project `at108` runs the six cases after `leak-check`, with the back-forward cache on. Its limit covers the expiry wait.
- [x] AC7: Every case checks the frames of each tab, the storage, the history state, the addresses and `Cache-Control: no-store`. Only the four focus cases use the focus check: two tabs, the account switch, the expiry and the screen 401. Its negative control fails as expected. The recorder reports visible form values and visibility changes. A frame check over no report fails. Each address holds only known query keys with their allowed values. Open: the shared storage evidence after a sign-in in a new tab (David, PM-34 A, 2026-12-09). Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC8: README "Browser smoke test" names the cases and the idle limit.
- [x] AC9: `make e2e-dev` passes twice in a row on the developer host. The test plan records both runs and the containers of the Compose project `pm-app` before and after each run.
- [x] AC10: In `web/src`, only `App.tsx`, `api.ts`, `route.ts` and `App.test.tsx` change, for PM-29 A, PM-33 A and PM-37 A. No file under `api/`, `deploy/` or `.github/workflows/` changes. No dependency changes.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - Rounds 3 and 4 change the purge of the web client. They reduce exposure:
    - no frame of an ended session paints after a restore
    - a screen 401 purges before the signed-out view
    - B never gets A's filters after Back.
  - The history state can hold the user ID of its writer (`account`). AC-29 rule 10 allows record IDs. It holds no name, title or field value.
  - No server, API or authorisation change.
  - The short idle limit applies only to the throwaway stack of `make e2e-dev`. The Compose defaults do not change.
  - The cases use the public development-only Dex passwords. The env file of the run gets one more value with no secret.
  - The failure artifact of the `E2E` workflow keeps its allowlist. Playwright traces stay out.

## Validation
- Round 5, `make e2e-dev`: three recorded runs in a row on the developer host (2026-12-09), each with 32 passed in 2.4 minutes:
  - run 1: `pm-app-e2e-2b224c0d8893`
  - run 2: `pm-app-e2e-87800ca256b5`
  - run 3: `pm-app-e2e-b0364d8bd26b`.
- No round 5 run failed. Each run counted 13 restores from the cache, each with exactly one first-frame report of its token.
- The four containers of the Compose project `pm-app` kept their IDs and stayed up before and after each run. After each run, no e2e object remained.
- Round 5 Vitest tests, written first: both failed on `cc49582`, and both pass with the fix.
- Round 5 checks:
  - `make lint` passed: Ruff, `ruff format --check` (410 files), mypy strict (217 files), import-linter (4 contracts kept), `tsc` and ESLint.
  - `make test` passed: pytest 2853 passed and 0 skipped, so every Docker test ran. Vitest: 25 files and 503 tests. The web build and `check:no-eval` passed.
  - `make security` passed: Bandit found no issue, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
  - `make precommit` passed.
  - Tests: 62 cases in `tests/test_e2e_at108.py`, and the negative controls in `e2e/tests/leak-check.spec.ts`.
- Earlier rounds:
- Round 4, `make e2e-dev`: three recorded runs in a row on the developer host (2026-12-09), after the merge of main, each with 31 passed:
  - run 1: `pm-app-e2e-9be2ee40ccb1` (2.6 minutes)
  - run 2: `pm-app-e2e-e431055bd291` (2.4 minutes)
  - run 3: `pm-app-e2e-da8de307f90f` (2.4 minutes).
- No round 4 run failed. The Back and Forward case counted 13 restores from the cache in each run, each with its first frame.
- The four containers of the Compose project `pm-app` kept their IDs and stayed up before and after each run. After each run, no e2e object remained.
- Round 4 Vitest tests, written first: both failed on `48a60df`, and both pass with the fixes.
- Round 4 checks:
  - `make lint` passed: Ruff, `ruff format --check` (410 files), mypy strict (217 files), import-linter (4 contracts kept), `tsc` and ESLint.
  - `make test` passed: pytest 2851 passed and 0 skipped, so every Docker test ran. Vitest: 25 files and 501 tests. The web build and `check:no-eval` passed.
  - `make security` passed: Bandit found no issue, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
  - `make precommit` passed.
  - Tests: 60 cases in `tests/test_e2e_at108.py`, and the negative controls in `e2e/tests/leak-check.spec.ts`.
- Earlier rounds:
- Round 3, `make e2e-dev`: three recorded runs in a row on the developer host (2026-12-09), each with 29 passed in 2.4 minutes:
  - run 1: `pm-app-e2e-3030aa77a860`
  - run 2: `pm-app-e2e-398e604f7174`
  - run 3: `pm-app-e2e-acf268b0082a`.
- No round 3 run failed. The restore flash did not appear, and the screen 401 case passed in both orders.
- The four containers of the Compose project `pm-app` kept their IDs and stayed up before and after each run. After each run, no e2e object remained.
- Round 3 Vitest tests, written first: all three failed on `7ec58da`, and all pass with the fixes.
- Round 3 checks:
  - `make lint` passed: Ruff, `ruff format --check` (404 files), mypy strict (214 files), import-linter (4 contracts kept), `tsc` and ESLint.
  - `make test` passed: pytest 2817 passed and 0 skipped, so every Docker test ran. Vitest: 25 files and 499 tests. The web build and `check:no-eval` passed.
  - `make security` passed: Bandit found no issue, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
  - `make precommit` passed.
  - Tests: 56 cases in `tests/test_e2e_at108.py`, and the negative controls in `e2e/tests/leak-check.spec.ts`.
- Round 2, `make e2e-dev`: four recorded runs on the developer host (2026-12-09), each with 23 tests:
  - run 1 (`pm-app-e2e-7765c782f45c`): 22 passed, 1 failed. The restored-tab case found the restore flash of question 2.
  - run 2 (`pm-app-e2e-9b08d4d7d2f3`): 23 passed.
  - run 3 (`pm-app-e2e-443c308b6f05`): 23 passed.
  - run 4 (`pm-app-e2e-3368ccd89153`): 22 passed, 1 failed. The Back and Forward case found the same restore flash.
- Runs 2 and 3 passed in a row.
- Runs 1 and 4 failed only on the first frame after a restore from the cache. That was a timing race of the app (question 2).
- The four containers of the Compose project `pm-app` kept their IDs and stayed up before and after each run. After each run, no e2e container, network, volume, image tag or temporary folder remained. The test plan has the record.
- Round 1: two passing runs and two negative control runs with faults in `web/src/App.tsx`. The editor restored the file after the controls.
- Round 2 checks, before the round 3 changes:
- `make lint` passed: Ruff, `ruff format --check` (404 files), mypy strict (214 files), import-linter (4 contracts kept), `tsc` and ESLint.
- `make test` passed:
  - pytest: 2802 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers
  - Vitest: 25 files and 496 tests passed
  - the web build and `check:no-eval` passed.
- `make security` passed: Bandit found no issue, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- Tests: 41 cases in `tests/test_e2e_at108.py`, and 9 packet 034 tests in `e2e/tests/leak-check.spec.ts` (focus check, field flash, snapshot, zero-report and address controls). Changed tests: `tests/test_e2e_runner.py` and `tests/test_workflow_docs.py`.
- The e2e TypeScript files passed `tsc --strict` with a temporary configuration outside the repository. `make lint` does not check `e2e/`.
- `.github/scripts/validate_pr.py` passed on this draft.
- The checks ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, so the shared `.venv` did not change. No dependency changed.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
- The `E2E` workflow runs on push to `main` after the merge. It is not a required check (DEC-39, OI-16).

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- A failed purge (David, PM-37 A, 2026-12-09). When a storage or Cache Storage delete fails, the page stays on "Loading." for good. It fails closed and shows no content. The `/me` path on main has the same gap.
- The focus frame is a known gap until packet 029 (David, PM-23 A, 2026-12-09). A background tab learns of a session end only at its next focus. Until `/me` answers, its own focus refresh can render its open view once more. The runs showed 0 or 1 such frame. The check accepts this frame only when it shows no data of A that was not already on the screen.
- In the account switch, that refresh runs with the session cookie of B. It can render B's answer under the user bar and filter of A for one frame (David, PM-23 A, 2026-12-09).
- `flushSync` commits the hide before the paint in Chromium. A frame that the browser keeps from before the cache is outside the page, so no test can see it.
- The shared storage after a sign-in in a new tab (David, PM-34 A, 2026-12-09). localStorage and the Cache Storage of A stay until a tab of A learns of the switch. The app stores nothing there today.
- The account stamp in the history state depends on the user ID of `/me`. An entry with no stamp keeps its query, for example an entry from before this change.
- In an ordinary tab switch, headless Chromium fires no `visibilitychange`. A person who switches tabs gets the resume path, which hides the content until `/me` answers. The cases drive the plain focus path, the harder case. Vitest covers the resume path.
- The cases select tabs with real focus events through `Emulation.setFocusEmulationEnabled`, a DevTools protocol command of Chromium. A later Playwright or Chromium version can change it. The cases then fail, and do not pass silently.
- `make e2e-dev` takes about 2 minutes longer, because the expiry case waits for the server to end the session.

## Questions for David
- None. The questions of rounds 1-3 are decided: PM-23 A, PM-29 A, PM-33 A and PM-34 A (2026-12-09).

## Follow-ups
- PM-37 A: a web packet handles a failed purge, so the page leaves "Loading." with a clear message.
- PM-34 A: the first packet that stores data in the browser must add the purge of localStorage and the Cache Storage on sign-in.
- Packet 029: the live parts of AT-108, and possibly one case with a live connection.
- Packet 029: replace the focus check with the strict frame check in the two-tab, account-switch and session expiry cases. Then AC1, AC4, AC5 and AC7 are complete (David, PM-23 A, 2026-12-09).
- OI-16: Firefox and WebKit, and whether `E2E` becomes a required check.
- The `E2E` workflow run on `main` after the merge, the second evidence of build plan 034.
- A docs packet can record the AT-108 browser evidence for Increment 2 acceptance, for example in `docs/reviews/gate-i2-evidence.md`. This packet changes no review record, requirement document, ARCHITECTURE.md or ADR.
- A suspended tab needs a headed browser. Headless Chromium cannot hide or freeze a page.

Generated with [Claude Code](https://claude.com/claude-code)
