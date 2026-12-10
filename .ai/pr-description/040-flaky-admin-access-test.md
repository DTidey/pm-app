## Hand fix (Codex review of `933d644`, David, PM-46 A, 2026-12-10)
- Finding 1: `expectAdminClosed()` now also checks the Add member heading and button, and the named admin regions.
- Finding 2: the clearing check finds a leftover Sign out button with a text query. A hidden button has no accessible name, so the role query missed it.
- Two new tests prove that the helpers find a single leftover control. Both failed on `933d644` and pass now.
- Delta review of `5696011` (David, PM-47 A): the region self-check is now its own test. Its fixture has no heading, so only the region check catches it. With the region check removed, the test fails.
- Runs for the hand fixes (`5696011` and the PM-47 A commit):
  - `5696011`: 50 runs of the file in a row and 30 runs with 3 in parallel, 0 failures. Full web suite: 3 runs, 505 tests passed each.
  - PM-47 A commit: 30 runs of the file with 3 in parallel, 0 failures. Full web suite: 2 runs, 506 tests passed each. With the region check removed, the new region test fails.

## Round 3 (Codex review of `5c589aa`, approve with nits)
- F1: the account switch test checks, in the `waitFor` of the clearing, that the DOM holds no user bar of user A. It checks "Signed in as", "Ada Admin", the Sign out button and the list row "Grace Hopper" (`web/src/adminAccess.test.tsx`, the round 3 lines of the `waitFor`).
  - Mutation 6: the switch hides the view of user A with the `hidden` attribute and does not unmount it. The test fails at the "Signed in as" check. The heading check alone passes.
- F2: `expectAdminClosed()` checks the bare "Team" heading of the member screen. Generalising check: it also checks the "Retire team" heading, the admin navigation and the Reactivate button.
  - Mutation 7: the App keeps the member screen mounted while the admin screens are closed. Two tests fail at the new checks. With the round 2 form of the helper, all tests pass.
  - All 13 tests pass with the wider helper. No test depended on the gap.
- F3: the spec and the test plan name packet 034 as partial browser evidence. They list its gaps:
  - the live parts, which wait for packet 029
  - the focus frame before `/me` answers (PM-23 A)
  - hidden or suspended tabs, because headless Chromium never fires `visibilitychange`
  - Firefox and WebKit (OI-16).
- F4: the spec uses the active form "the App sends the list reload of user A". Generalising check: no other passive form and no other claim that another packet covers this work.
- New AC7 records the rule of this round.
- `git diff -- web/src/App.tsx` was empty after the mutation runs.
- Round 3 runs:
  - 240 runs of the file, 8 parallel workers: 0 failures.
  - Full web suite: 5 runs, each 25 files and 503 tests passed.
  - `make lint`, `make test`, `make security` and `make precommit` passed. `validate_pr.py` passed.

## Round 2 (Codex review of `7341c2d`, approve with nits)
- F1: "a /me answer sent before the loss" now waits for the re-check `/me`, the body read of the early answer and `settle()`. Only then does it check the screens.
  - Mutation runs with a 30 ms delay in the body read:
    - without only the generation check: the test passes. That is correct, because the id check drops the early answer first.
    - without only the cancel of older `/me` reads: the test fails.
    - without both: the test fails.
    - the round 1 form of the test with the same mutation: it passes. So the round 1 form gave no proof when the body read was slow.
  - `git diff -- web/src/App.tsx` was empty after the runs.
- F2: reload 3 of "an outdated list answer" adds the row "Hedy Lamarr". The test waits for that row before reload 2 answers 403.
- F3: AC1 is partial evidence for AT-108 (C, 03-access-control.md, section 5.5). Its account switch case requires the clearing before any render. The spec and the test plan map AC1 to AT-108 as partial evidence.
- F4: the spec splits the long line on the first list load into two sentences.
- STE: the spec, the test plan, this draft, the log and `CHANGELOG.md` use simple tenses and no "is pending".
- Generalising check: the Bea Admin test now checks the clearing and the rendered hide in one `waitFor`. Before, a poll between the `caches.keys()` call and the React commit was possible. No other check in the file runs before its cause.
- New AC6 records the rule of this round.
- Round 2 runs:
  - 240 runs of the file, 8 parallel workers: 0 failures.
  - Full web suite: 5 runs, each 25 files and 503 tests passed.
  - `make lint`, `make test`, `make security` and `make precommit` passed. `validate_pr.py` passed.

## Summary
- `web/src/adminAccess.test.tsx` failed at random. CI failed on it on 2026-12-09, in the run of Dependabot PR #64.
- Root cause: a test bug. The app behaves correctly in each observed order.
  - `AdminUsers` renders its heading before its first-load effect sends the list read. Under load, the tests went on after the heading and before that read.
  - Bea Admin test: a focus came before the first load. The account switch closed the request gate, so the delayed first load sent nothing. The 403 meant for user A then reached the screen of user B after the clearing. User B was signed in, so the name of user B showed. That is correct.
  - The wait for "Loading." matched the text of the list screen, not the text of the held switch.
  - Retry test: it counted the list reads before the reopened screen sent its read.
- Fix: only `web/src/adminAccess.test.tsx` changes.
  - The tests wait for the loaded list, for each request, for `caches.keys()` of the switch and for each body read.
  - `settle()` (one macrotask) and `watchBody()` replace the fixed 30 ms and 50 ms waits that ordered app steps.
- No app, API, e2e or dependency change.

## Spec
- Spec: `docs/specs/040-flaky-admin-access-test.md`
- Test plan: `docs/test-plans/040-flaky-admin-access-test.md`
- PR draft path: `.ai/pr-description/040-flaky-admin-access-test.md`
- Requirements covered:
  - AC-16 (C) and DEC-29.5, AC-29 (C): no change. The tests check the fail-closed rule of packet 018, AC13.
  - AT-108 (C), the account switch case, part. While the clearing waits, the Bea Admin test checks that the DOM holds no user bar and no data of user A.

## Acceptance Criteria
- [x] AC1: The Bea Admin test checks the intended order. The App gets the 403 of user A and sends the re-check `/me` before the clearing ends. The test fails when `App.tsx` drops its generation check after the clearing.
- [x] AC2: The retry test counts the list reads only after the reopened screen shows its list.
- [x] AC3: The tests that depend on the first list load wait for the list, not for the heading. No test in the file uses a fixed wait to order app steps.
- [x] AC4: The file passes 240 runs under load (8 parallel runs) with 0 failures. The full web suite passes 5 runs.
- [x] AC5: No app, API or e2e file changes. `make lint`, `make test`, `make security` and `make precommit` pass.
- [x] AC6: Each check that a screen stays closed, or that a name does not show, runs after the event that can cause the wrong result. That event is a request, a body read or a state change.
- [x] AC7: `expectAdminClosed()` matches each heading, landmark and control of the admin screens, in the loading, error and loaded states. The account switch test checks that the DOM holds no user bar of user A during the clearing.

## Security Review
- Security impact: none. Only a test file changes.
- The tests still prove the fail-closed rule of the admin screens. Two mutations of `App.tsx` make them fail:
  - without the generation check after the clearing: the Bea Admin test fails
  - without the cancel of older `/me` reads in the re-check: two tests fail.
- `make security` passed.

## Validation
- Before the fix: 80 runs of the file, 8 parallel workers, 6 failures.
  - 1 failure at `adminAccess.test.tsx:354`, the CI assertion.
  - 5 failures at `adminAccess.test.tsx:101`, the retry test.
- Probe: 160 runs of a copy of the Bea Admin test with request logs, 15 failures, all in the order above. Hermes deleted the copy.
- After the fix (`933d644`): 240 runs of the file, 8 parallel workers, 0 failures.
- Full web suite (`npx vitest run`, `933d644`): 5 runs, each 25 files and 503 tests passed.
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test` passed: pytest 2909 passed on PostgreSQL 17 in testcontainers, Vitest 25 files and 503 tests, the web build and `check:no-eval`.
- `make security` passed. Bandit is clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `.github/scripts/validate_pr.py` passed on this draft, with `013dcae` as the base.
- `make e2e-dev` did not run. The brief excluded it.
- The Python tools ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The 50 ms wait of "a 403 with a slow /me" stays. It checks that nothing starts until the `/me` answer arrives. It cannot fail at random. A slow machine only gives it less proof.
- Other Vitest files can have the same heading-before-load pattern. This packet checked only `adminAccess.test.tsx`. The 5 full-suite runs passed.

## Questions for David
- None.
