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
- Packet 034 of the spec 025 build plan: the non-live browser cases of AT-108 in the Playwright harness of `e2e/` (DEC-37.13, N-017, DEC-45.15, DEC-38). David started it on 2026-12-09.
- `make e2e-dev` runs five new cases in Chromium, in the new project `at108`:
  1. Two tabs: owner signs out in tab one. Tab one clears before it renders. Tab two shows the sign-in link at its next focus and after Back.
  2. Back and Forward after the sign-out of owner. Then viewer signs in in the same tab and goes through the list, board and task page entries of owner.
  3. Restored tab: a board of owner comes back from the back-forward cache after owner signed out and viewer signed in in another tab. The page shows viewer and no data of owner, also in the first frame.
  4. Account switch: contributor signs in through Dex in a third tab, with no sign-out. The search term of owner (packet 037), the My tasks filter and the board filter (packet 024) are gone in every tab.
  5. Session expiry: the e2e stack sets `PM_SESSION_IDLE_SECONDS=60`, the API minimum. After the server ends the session, the open tabs show the sign-in link at their next focus. "Sign in" signs in again, as viewer.
- Each case checks every tab, the form fields, `history.state`, the browser storage, the Cache Storage, the addresses and `Cache-Control: no-store`.
- The shared checks are in `e2e/tests/browser-state.ts`. `leak-check.spec.ts` has a negative control of the new focus check.
- No change to `web/src`, `api/`, `deploy/`, `.github/workflows/` or a dependency. The Compose defaults of the idle limit stay 1800 and 28800.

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
- [x] AC2: The Back and Forward case passes. Every Back and Forward step after the sign-out shows the signed-out shell. Every step of user B shows B and no data of A. Back reaches the task page entry and the list entry of A.
- [x] AC3: The restored-tab case passes. The board document comes from the back-forward cache, with no reason from Chromium. No frame after the restore shows data of A.
- [x] AC4: The account-switch case passes. No tab shows the search term, the My tasks filter, the board filter or other data of A after the switch. The addresses after the switch have no filter query of A. After the switch, Back and Forward and a restore from the back-forward cache show only B. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC5: The session expiry case passes. The e2e stack uses `PM_SESSION_IDLE_SECONDS=60`. The Compose defaults stay 1800 and 28800. The board return state and seeded storage entries are gone after the expiry. The next action after the expiry signs in again, as user B. Back and Forward and a restore from the back-forward cache then show only B. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC6: The project `at108` runs the five cases after `leak-check`, with the back-forward cache on. Its limit covers the expiry wait.
- [x] AC7: Every case checks the frames of each tab, the storage, the history state, the addresses and `Cache-Control: no-store`. Only the three focus cases use the focus check, and its negative control fails as expected. The recorder reports visible form values and visibility changes. A frame check over no report fails. Each address holds only known query keys with their allowed values. Partial: the strict frame check waits for packet 029 (David, PM-23 A, 2026-12-09).
- [x] AC8: README "Browser smoke test" names the cases and the idle limit.
- [x] AC9: `make e2e-dev` passes twice in a row on the developer host. The test plan records both runs and the containers of the Compose project `pm-app` before and after each run.
- [x] AC10: No file under `web/src`, `api/`, `deploy/` or `.github/workflows/` changes. No dependency changes.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - Tests and the e2e harness only. No product code changes.
  - The short idle limit applies only to the throwaway stack of `make e2e-dev`. The Compose defaults do not change.
  - The cases use the public development-only Dex passwords. The env file of the run gets one more value with no secret.
  - The failure artifact of the `E2E` workflow keeps its allowlist. Playwright traces stay out.

## Validation
- Round 2, `make e2e-dev`: four recorded runs on the developer host (2026-12-09), each with 23 tests:
  - run 1 (`pm-app-e2e-7765c782f45c`): 22 passed, 1 failed. The restored-tab case found the restore flash of question 2.
  - run 2 (`pm-app-e2e-9b08d4d7d2f3`): 23 passed.
  - run 3 (`pm-app-e2e-443c308b6f05`): 23 passed.
  - run 4 (`pm-app-e2e-3368ccd89153`): 22 passed, 1 failed. The Back and Forward case found the same restore flash.
- Runs 2 and 3 passed in a row. Runs 1 and 4 failed only on the first frame after a restore from the back-forward cache, a timing race of the app (question 2).
- The four containers of the Compose project `pm-app` kept their IDs and stayed up before and after each run. After each run, no e2e container, network, volume, image tag or temporary folder remained. The test plan has the record.
- Round 1: two passing runs and two negative control runs with faults in `web/src/App.tsx`. `git diff web/` is empty.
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
- The focus frame is a known gap until packet 029 (David, PM-23 A, 2026-12-09). A background tab learns of a session end only at its next focus. Until `/me` answers, its own focus refresh can render its open view once more. The runs showed 0 or 1 such frame. The check accepts this frame only when it shows no data of A that was not already on the screen.
- In the account switch, that refresh runs with the session cookie of B. It can render B's answer under the user bar and filter of A for one frame (David, PM-23 A, 2026-12-09).
- The restore flash (refer to "Questions for David", question 2). The restored-tab, Back and Forward and packet 015 Back tests fail when the first frame after a restore still shows the old session.
- The purge after a screen 401 (refer to "Questions for David"). The expiry case asserts the purge. It fails when the screen 401 answers before `/me`. In the recorded runs, `/me` answered first.
- In an ordinary tab switch, headless Chromium fires no `visibilitychange`. A person who switches tabs gets the resume path, which hides the content until `/me` answers. The cases drive the plain focus path, the harder case. Vitest covers the resume path.
- The cases select tabs with real focus events through `Emulation.setFocusEmulationEnabled`, a DevTools protocol command of Chromium. A later Playwright or Chromium version can change it. The cases then fail, and do not pass silently.
- `make e2e-dev` takes about 2 minutes longer, because the expiry case waits for the server to end the session.

## Questions for David
- Round 1 question 1 (the focus frame) is decided: PM-23 A, 2026-12-09.
1. A screen 401 does not purge the browser state (new in round 2). AC-29 rule 7 says that on session expiry the client clears history state, stored query data and browser storage.
   - Code: `onSignedOut()` in `web/src/App.tsx` (about line 109) sets the signed-out state. It does not call `clearBrowserState()`. It also marks every pending `/me` read as applied, so the later `/me` 401 changes nothing.
   - Only the `/me` path purges: `apply(null)` with an earlier user calls `clearBrowserState()`.
   - Evidence: a temporary Vitest test in `web/src/App.test.tsx`, removed afterwards. The board answered 401 on a focus refresh before a deferred `/me`. After the sign-in link showed, `history.state` was still `{"projectId": ..., "query": ""}`, with one `localStorage` and one `sessionStorage` entry. After `/me` answered 401, all three were still there.
   - Effect: an expired tab can keep the board return state (IDs only, AC-29 rule 10) and any stored entry. The app stores nothing in browser storage today, so only the return state is real.
   - The e2e expiry case asserts the purge. It fails when the screen answer comes first.
   - Options:
     - A. A small web fix packet: `onSignedOut()` also calls `clearBrowserState(window.location.pathname)` before it renders the sign-in link (recommended).
     - B. Wait for packet 029, which ends sessions through the live channel. A screen 401 can still come first without a live connection.
     - C. Accept the gap, and assert the purge only after a `/me` 401.
2. A page restored from the back-forward cache can paint one frame of the old session (new in round 2).
   - Evidence: the first recorded round 2 run (`pm-app-e2e-7765c782f45c`) failed the restored-tab case. Both first-frame reports after the restore showed the board of Data warehouse and "Signed in as owner (Contributor)". The report reads the page in `requestAnimationFrame`, so this is the content of the first painted frame. The later end state showed viewer only.
   - Code: the `pageshow` handler and the `visibilitychange` resume of `web/src/App.tsx` set React state. React can commit that state after the first frame. The packet 015 Back test uses the same first-frame check, and it passed in every run so far.
   - Effect: AC-29 rule 8 and AT-108 say "even briefly". The flash depends on timing. It showed in 2 of 4 recorded round 2 runs, each with several restores.
   - Options:
     - A. A small web fix packet: the `pageshow` and resume handlers hide the signed-in content in the DOM at once, or use `flushSync`, before the browser paints (recommended).
     - B. Accept the race until packet 029. Packet 029 does not change the restore path, so the race stays.
     - C. Relax the first-frame check. This hides a real flash, so it is not recommended.

## Follow-ups
- Packet 029: the live parts of AT-108, and possibly one case with a live connection.
- Packet 029: replace the focus check with the strict frame check in the two-tab, account-switch and session expiry cases. Then AC1, AC4, AC5 and AC7 are complete (David, PM-23 A, 2026-12-09).
- OI-16: Firefox and WebKit, and whether `E2E` becomes a required check.
- The `E2E` workflow run on `main` after the merge, the second evidence of build plan 034.
- A docs packet can record the AT-108 browser evidence for Increment 2 acceptance, for example in `docs/reviews/gate-i2-evidence.md`. This packet changes no review record, requirement document, ARCHITECTURE.md or ADR.
- A suspended tab needs a headed browser. Headless Chromium cannot hide or freeze a page.

Generated with [Claude Code](https://claude.com/claude-code)
