## Summary
- Spec: `docs/specs/090-e2e-live-board-preview-token.md`
- Test plan: `docs/test-plans/090-e2e-live-board-preview-token.md`
- PR draft path: `.ai/pr-description/090-e2e-live-board-preview-token.md`
- Requirements covered: AT-86 (C). No requirement, API, web code or migration changes.
- `live-team-board.spec.ts:55` (packet 081) fails on `main` from `85bf841` (`E2E` run 51186957440). Its project link sends no `preview_token`, and the API answers `428 preview_token_required`.
- Cause: the e2e stack runs comment deploy step 2 from packet 082. In step 2, a project link needs the preview token of the destination (packet 077). The test is older than that.
- Decision: test fault. The test now sends the token, as `purge-invalidation.spec.ts` does.

## Changes
- `e2e/tests/live-team-board.spec.ts`: the AT-86 step reads `project-link-options`, finds the restricted project by ID and checks that its token is defined. It sends the token and the options `detail_revision` as `If-Match`.
- The packet files: spec, test plan, this draft, `docs/changelog/unreleased/090-e2e-live-board-preview-token.md` and `log/090-e2e-live-board-preview-token.md`.
- No change in `api/`, `web/`, the migrations or `e2e/tests/at108-*`.

## Tests
- [x] AC1: The project link step of `live-team-board.spec.ts` sends the preview token of the restricted project from `project-link-options`. It sends the revision of the options snapshot. The test fails if the token is missing.
- [x] AC2: No other e2e test sends a project link without a preview token.
- [x] AC3: All E2E tests pass in `make e2e-dev`. No assertion of the test becomes weaker.
  - Round 2 full run: 115 passed, 0 failed, 11 skipped. Two earlier full runs each had one other keyboard test failure. Refer to "Checks".
- AC2 search: `grep -rn "project-link" e2e/` matches only `live-team-board.spec.ts` and `purge-invalidation.spec.ts`. The second already sends the token. No other case of the same fault exists.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- The change is in a browser test only. The test now follows the packet 077 token rule.

## Items for the approver
- The `If-Match` revision of the link now comes from the options snapshot, not from `GET /tasks/<id>`. The token is a digest of the task ID, `detail_revision`, `discussion_revision`, the destination scope and its audience. The test takes the token and the revision from the same options read, so they agree. Nothing writes the task between the options read and the link.
- No shared e2e helper is added. Each test has its own `write()`, and only two tests use the route.
- Two keyboard-only `manual-sessions` tests each failed once in round 1, a different test in each full run. The host load was high. Refer to "Checks".
  - The round 2 full run, at a load of 3.72, passed with no failure. The same test never failed twice.
  - This packet changes only the AT-86 step of the live team board test. Before this fix, that test stopped at the AT-86 step. We recommend a manual `E2E` run of this branch on GitHub before merge.

## Not in this PR (Follow-ups)
- Run `E2E` before merge, as packets 048 and 085 propose. Packets 081 and 082 each passed alone, and their merge failed on `main`.
- Watch the keyboard-only `manual-sessions` tests for intermittent failures under host load. Each failed once in round 1 and passed in the other full runs:
  - `manual-m1-keyboard-reorder.spec.ts:16` "AT-96.1: Move up, Move down, Move to top and Move to bottom by keyboard alone each move the card": failed in run 1, passed in runs 2 and 3, and passed alone.
  - `manual-m1-keyboard.spec.ts:124` "M1 (AT-31.1): the journey completes by keyboard only, with a visible focus": passed in runs 1 and 3, failed in run 2.
- Watch `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set` under host load. It failed once in the full `make test` run (1.60 seconds, limit 1.5 seconds) and passed 3 times alone.

## Checks
- [x] `UV_NO_SYNC=1 make lint`
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`, round 2 (run 3, `0ccc32738840`): 115 passed, 0 failed, 11 skipped (11.9 minutes). The 1-minute load at the start was 3.72.
  - Before run 3, the 1-minute load was 7.83. The run waited 8 minutes for it to drop below 4.
- Round 1, two full runs: `live-team-board.spec.ts:55` passes in both. Each run has one other failure in the `manual-sessions` project, and the failed test is different each time:
  - Run 1 (`435ebdf6cddc`): 114 passed, 1 failed, 11 skipped. `manual-m1-keyboard-reorder.spec.ts:16` "AT-96.1: Move up, Move down, Move to top and Move to bottom by keyboard alone each move the card". After "to bottom", the board still shows the old order.
  - The same test alone (`--project=manual-sessions --grep "AT-96.1"`): 5 passed.
  - Run 2 (`9:02` to `9:16`, load average 7.4 to 8.1): 114 passed, 1 failed, 11 skipped. AT-96.1 passes. `manual-m1-keyboard.spec.ts:124` "M1 (AT-31.1): the journey completes by keyboard only, with a visible focus" fails at step 3: the card is not in In Progress after 20 seconds.
  - Each run cleanup reported that nothing remained.
- [x] `make changelog-check`
- [x] `.github/scripts/validate_pr.py` with a fake event of `base.sha` = `origin/main`, `head.sha` = `HEAD` and `head.ref` = the branch: passes.
- [x] `UV_NO_SYNC=1 make security`: Bandit reports nothing. pip-audit, npm audit of `web/` and npm audit of `e2e/` find no known vulnerabilities.
- [ ] `UV_NO_SYNC=1 make test`, after the e2e run: pytest 4882 passed, 1 failed (32 minutes, 1-minute load 5.02 at the start).
  - The failed test: `api/tests/test_live_set_batches.py::test_bound_fires_on_time_during_a_large_closure_set`. The bound took 1.60 seconds, and the limit is 1.5 seconds. It is a timing test in `api/`, which this packet does not change.
  - The same test alone, 3 times at a load of 2.73: 3 passed.
  - The pytest failure stopped `make test`. So the web steps ran alone: Vitest 1317 passed and 4 expected fail, the build passes, and the no-eval check passes.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
