# Packet 090: E2E live team board preview token

## 2026-12-23: cause and fix

- `live-team-board.spec.ts:55` posts the project link with no `preview_token`. With comment deploy step 2 in the e2e stack (packet 082), the API answers `428 preview_token_required` (packet 077 rule).
- Test fault, not API fault. The fix copies the pattern of `purge-invalidation.spec.ts`: read `project-link-options`, pick the destination by project ID, send its token and the options `detail_revision`.
- The `If-Match` revision now comes from the options snapshot, not from `GET /tasks/<id>`. The token is a digest of the task ID, `detail_revision`, `discussion_revision`, the destination scope and its audience (`preview.py`). Both values come from one options read, so they agree.
- No shared helper: `support.ts` has no write helper, and each test has its own `write()`. Two call sites do not justify a new one.

## 2026-12-23: search for the same fault

- `grep -rn "project-link" e2e/`, with `node_modules` left out, matches only `live-team-board.spec.ts` and `purge-invalidation.spec.ts`. The second already sends the token. No `at108-*` test uses the route.

## 2026-12-23: E2E results

- Run 1 (`435ebdf6cddc`): 114 passed, 1 failed, 11 skipped. The live team board test passes. `manual-m1-keyboard-reorder.spec.ts:16` (AT-96.1) fails: after "to bottom", the board keeps the old order.
- AT-96.1 alone (`--project=manual-sessions --grep "AT-96.1"`): 5 passed.
- Run 2 (load average 7.4 to 8.1): 114 passed, 1 failed, 11 skipped. AT-96.1 passes. `manual-m1-keyboard.spec.ts:124` (M1, AT-31.1) fails at step 3: the card is not in In Progress after 20 seconds.
- Reading: intermittent keyboard-only failures, a different test in each run. This packet does not touch them. An order effect is not ruled out, because before this fix the live team board test stopped at its AT-86 step. AC3 stays open.

## 2026-12-23: round 2, token binding and AC3

- Review finding: the old text said that the token binds the revision of the options snapshot. `preview.py` digests the task ID, `detail_revision`, `discussion_revision`, the destination scope and its audience. The spec, the PR draft, this log and the test comment now say that. The test logic is unchanged.
- The load wait: 7.83 at 09:25:54, 3.41 at 09:33:54. Run 3 started at 09:34:01 with a 1-minute load of 3.72.
- Run 3 (`0ccc32738840`): 115 passed, 0 failed, 11 skipped (11.9 minutes). AT-96.1 and AT-31.1 pass.
- So no test failed in two full runs. AT-96.1 failed in run 1 only, AT-31.1 in run 2 only. Both runs had a load of about 7 or more. AC3 is met, and the spec status is Done. The two tests are a follow-up to watch.
- `make test` after run 3: pytest 4882 passed, 1 failed. The failure is the timing test `test_bound_fires_on_time_during_a_large_closure_set` (1.60 seconds, limit 1.5 seconds) at a load of about 5. It passed 3 times alone at a load of 2.73. The web steps ran alone after it and passed.
