## Summary
- Packet 034 of the spec 025 build plan: the non-live browser cases of AT-108 in the Playwright harness of `e2e/` (DEC-37.13, N-017, DEC-45.15, DEC-38). David started it on 2026-12-09.
- `make e2e-dev` runs five new cases in Chromium, in the new project `at108`:
  1. Two tabs: owner signs out in tab one. Tab one clears before it renders. Tab two shows the sign-in link at its next focus and after Back.
  2. Back and Forward: after the sign-out of owner, and then for viewer in the same tab, through the list, board and task page entries of owner.
  3. Restored tab: a board of owner comes back from the back-forward cache after owner signed out and viewer signed in in another tab. The page shows viewer and no data of owner, also in the first frame.
  4. Account switch: contributor signs in through Dex in a third tab, with no sign-out. The search term of owner (packet 037), the My tasks filter and the board filter (packet 024) are gone in every tab.
  5. Session expiry: the e2e stack sets `PM_SESSION_IDLE_SECONDS=60`, the API minimum. After the server ends the session, both tabs show the sign-in link at their next focus. "Sign in" signs in again.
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
- [x] AC1: The two-tab case passes. After the sign-out in tab one, tab one renders no signed-in frame. Tab two shows the sign-in link at its next focus and after Back. The focus check passes for tab two.
- [x] AC2: The Back and Forward case passes. Every Back and Forward step after the sign-out shows the signed-out shell. Every step of user B shows B and no data of A. Back reaches the task page entry and the list entry of A.
- [x] AC3: The restored-tab case passes. The board document comes from the back-forward cache, with no reason from Chromium. No frame after the restore shows data of A.
- [x] AC4: The account-switch case passes. No tab shows the search term, the My tasks filter, the board filter or other data of A after the switch. The addresses after the switch have no filter query of A.
- [x] AC5: The session expiry case passes. The e2e stack uses `PM_SESSION_IDLE_SECONDS=60`. The Compose defaults stay 1800 and 28800. The next action after the expiry signs in again.
- [x] AC6: The project `at108` runs the five cases after `leak-check`, with the back-forward cache on. Its limit covers the expiry wait.
- [x] AC7: Every case checks the frames of each tab, the storage, the history state, the addresses and `Cache-Control: no-store`. Only the three focus cases use the focus check, and its negative control fails as expected.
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
- `make e2e-dev` passed twice in a row on the developer host (2026-12-09), each with 18 passed in 2.2 minutes:
  - run 1: project `pm-app-e2e-d2d785dd1b65`
  - run 2: project `pm-app-e2e-56622c67f7d7`.
- The four containers of the Compose project `pm-app` kept their IDs and stayed up before and after each run. After each run, no e2e container, network, volume, image tag or temporary folder remained. The test plan has the record.
- Two negative control runs with faults in `web/src/App.tsx` made the restored-tab, Back and Forward and account-switch cases fail. The test plan lists them. `git diff web/` is empty.
- `make lint` passed: Ruff, `ruff format --check` (403 files), mypy strict (214 files), import-linter (4 contracts kept), `tsc` and ESLint.
- `make test` passed:
  - pytest: 2790 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers
  - Vitest: 25 files and 496 tests passed
  - the web build and `check:no-eval` passed.
- `make security` passed: Bandit found no issue, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- New tests: 29 cases in `tests/test_e2e_at108.py` and 3 focus check tests in `e2e/tests/leak-check.spec.ts`. Changed tests: `tests/test_e2e_runner.py` (`test_env_file`, `test_e2e_compose_model`, `test_back_project_allows_the_back_forward_cache`) and `tests/test_workflow_docs.py::test_readme_browser_smoke_test`.
- The e2e TypeScript files passed `tsc --strict` with a temporary configuration outside the repository. `make lint` does not check `e2e/`.
- `.github/scripts/validate_pr.py` passed on this draft.
- The checks ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, so the shared `.venv` did not change. `web/node_modules` and `e2e/node_modules` were installed in the worktree with `npm ci`. No dependency changed.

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
- The focus check: a background tab learns of a session end only at its next focus. Until `/me` answers, its own focus refresh can render its open view once more. The runs showed 0 or 1 such frame. The check accepts this frame only when it shows no data of A that was not already on the screen. Packet 029 closes the boundary.
- In the account switch, that refresh runs with the session cookie of B. It can render B's answer under the user bar and filter of A for one frame. The frame shows no new data of A.
- Headless Chromium never fires `visibilitychange`. A person who switches tabs gets the resume path, which hides the content until `/me` answers. The cases drive the plain focus path, the harder case. Vitest covers the resume path.
- The cases select tabs with real focus events through `Emulation.setFocusEmulationEnabled`, a DevTools protocol command of Chromium. A later Playwright or Chromium version can change it. The cases then fail, and do not pass silently.
- `make e2e-dev` takes about 2 minutes longer, because the expiry case waits for the server to end the session.

## Questions for David
1. AT-108 says that every tab clears "before they render anything". With no live channel, a tab in the background can render its open view once more at its next focus, before `/me` answers. In an account switch, that frame can show B's refetch answer under the user bar of A. Evidence: `log/changelog-2026-12-09.md`, "Why the focus cases have their own frame check".
   - A. Packet 029 closes it: its live channel purges every tab at sign-out, switch and expiry, and drops a queued refetch. Then the focus check of this packet becomes the strict check (recommended, as spec 025 plans).
   - B. A small web packet before 029: a `BroadcastChannel` message at sign-out and at a user change, so other tabs of the browser purge at once. It does not cover a session expiry or a sign-out in another browser.
   - C. A plain focus hides the content until `/me` answers, as a resume does. It adds a short "Loading." flash on every focus.

## Follow-ups
- Packet 029: the live parts of AT-108. Then make the focus check strict, and possibly add one case with a live connection.
- OI-16: Firefox and WebKit, and whether `E2E` becomes a required check.
- The `E2E` workflow run on `main` after the merge, the second evidence of build plan 034.
- A docs packet can record the AT-108 browser evidence for Increment 2 acceptance, for example in `docs/reviews/gate-i2-evidence.md`. This packet changes no review record, requirement document, ARCHITECTURE.md or ADR.
- A suspended tab needs a headed browser. Headless Chromium cannot hide or freeze a page.

Generated with [Claude Code](https://claude.com/claude-code)
