## Summary

- Spec: `docs/specs/143-e2e-live-flakes.md`
- Test plan: `docs/test-plans/143-e2e-live-flakes.md`
- PR draft: `.ai/pr-description/143-e2e-live-flakes.md`
- Two Playwright tests failed now and then in the `E2E` workflow. DEC-60.1 records them as an open follow-up. Each failure is a race in the test, not a product defect.
- Test 1, `live-notifications.spec.ts` (AT-64.1, AT-64.2):
  - The user bar shows "Inbox" until the first count load, and also for 0. The test read the start count from that label at once.
  - In run 52363998527, it read 0 while B had 2 unread rows. It expected "Inbox (1 unread)", and both tabs showed the right "Inbox (3 unread)".
  - Fixed: the start count comes from the server, and both tabs must show it before the assignment. The subscription check counts only open sockets.
- Test 2, `manual-m4-live.spec.ts` (AT-31.7, AT-136.9), step 3:
  - A board frame starts a reload 300 ms later. The helper `waitIdle()` passed in that gap, so the click of A came at the start of the reload.
  - The buttons become inactive in a transition (packet 091). When that commits between the enabled check of Playwright and the click event, the button ignores the click (packet 029). No move request went.
  - Fixed: A clicks on a quiet board, and the test confirms the move request. Without a request, it clicks again on a quiet board, at most 3 clicks.

## Changes

- File `e2e/tests/live-notifications.spec.ts`: `watchLive()` counts `open` subscriptions and forwards each close. Test 1 reads the start count from the server and waits for it in both tabs.
- File `e2e/tests/manual-support.ts`: `settledPage()` gives `quiet()`. New helpers `waitQuiet()` and `clickUntilSent()`.
- File `e2e/tests/manual-m4-live.spec.ts`: `moveByA` uses `a.quiet()` and `clickUntilSent()`.
- Packet documents: spec, test plan, this draft, `log/143-e2e-live-flakes.md` and the changelog fragment.

## Tests

- Repeat run on one throwaway stack (`--repeat-each 20`): test 1 passed 20 of 20, and M4 passed 20 of 20. The checks of `make test` ran on the same host at that time.
- Probes, not committed. Each ran the old and the new way under the same disturbance, 2 times each:
  - Probe 1, every count read of B 3 s late, one unread row before: the old way failed 2 of 2 (`before=0 confirmed=2 open=1`). The new way passed 2 of 2.
  - Probe 2, a background reload of A just before the click: both ways passed 2 of 2. A Playwright click waits while the button shows `aria-disabled`.
  - Probe 3, as probe 2 with a forced first click: the old way failed 2 of 2 at the CI line. The new way passed 2 of 2 through the second click.
- AT-64.1, AT-64.2, AT-31.7 and AT-136.9 stay covered. The test plan maps each test.

## Acceptance criteria

- [x] AC1: Test 1 reads the start count from the server, and both tabs show that count before the assignment. It keeps every check: the live inbox row, both counts, the frames, Mark read in the other tab and no reload.
- [x] AC2: Test 1 waits for exactly 2 confirmed user subscriptions of open sockets. A confirmation of a closed socket does not count.
- [x] AC3: In test 2, A clicks Move to only on a quiet board. The test confirms that the click sent the move request. It clicks again only when no request went, after a quiet board, at most 3 clicks in total.
- [x] AC4: Test 2 keeps every check of M4. These are the focus, the drag, the typed text, the announcements and no board read of B during the drag.
- [x] AC5: No product code changes. The `retries` setting stays 0. No expect timeout gets longer.
- [x] AC6: The full `make e2e-dev` suite passes. Each of the two tests passes at least 20 times in a row on one throwaway stack.

## Security review

- No meaningful security impact. Only test code and documents change.
- No product code, request, route, setting, migration or dependency changes.

## Items for the approver

- The helper `clickUntilSent()` can click a second time. It does so only when the first click sent no request, that is the packet 029 rule. A click that sent its request is never repeated.
- Probe 3 forces the first click to reproduce the short window of test 2. No probe hit that window by timing alone. The probe shows the end state of the CI failure and the recovery of the new helper.
- The helper `waitIdle()` does not change. It has no frame record, so it cannot see a reload that is due. Other tests that call it keep the same risk in principle. Refer to "Not in this PR".

## Not in this PR (Follow-ups)

- Other callers of `waitIdle()` act after a live frame without a quiet-board wait. No log shows them failing, apart from the first one:
  - the file `manual-m1-keyboard-reorder.spec.ts` (packet 119 met the same race there)
  - the files `manual-m1-focus.spec.ts`, `manual-m3-focus.spec.ts`, `manual-m3-narrow.spec.ts` and `manual-m4-reorder-focus.spec.ts`
  - the files `manual-m5-access.spec.ts`, `manual-m5-conflict.spec.ts`, `manual-m5-held.spec.ts` and `manual-m5-real-denied.spec.ts`, also through `readyControls()`.
- The files `bulk-selection.spec.ts` and `team-board-order.spec.ts` have their own copies of `waitIdle()`.
- The file `feedback-timing.spec.ts` keeps its own quiet-board code. It can use `waitQuiet()` in a later packet.

## Checks

- Full suite, `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 143 of 143 in 13.3 minutes. The cleanup left no container, network, volume, image tag or folder
- Repeat run (`e2e/run_e2e.py -- --repeat-each 20 --grep` for the two titles): passed, 44 of 44 (20 of each test and 4 sign-in tests) in 7.6 minutes. The cleanup left nothing
- Lint, `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- A strict `tsc --noEmit` of the three changed `e2e/tests/` files: passed. The lint target does not check `e2e/`
- Tests, `make test`: passed. pytest 5474 tests in 1,574 seconds, Vitest 1584 tests in 81 files, the build and the no-eval check
- Security, `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- Changelog, `make changelog-check`: passed
- PR validator, `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
