## Summary

- Spec: `docs/specs/119-live-timing-flakes.md`
- Test plan: `docs/test-plans/119-live-timing-flakes.md`
- PR draft: `.ai/pr-description/119-live-timing-flakes.md`
- Four Vitest tests failed now and then with no code change. CI on main `c702e18` (run 51808712030) was red because of test 1.
- Tests 1 and 2, `CloseOutFocus.test.tsx`, the Move to focus on the narrow and the wide view:
  - An application defect (KX-09). `useCardFocus()` cleared its keep in a late effect of the render before the key press, with the idle `busy` of that render. Then the focus fell to `<body>` after the write.
  - React runs the effects of a commit outside an event in a later task, so a user can press Move to first. A probe showed the effect of a render 39 milliseconds older run after the key press.
  - Fixed: a keep acts only after a render that saw its write. A new test presses in the microtask after the board commit. It failed 5 of 5 before the fix, with the CI messages.
- Test 3, `BoardLive.test.tsx`: the start of background work renders in a transition (packet 091). The test checked `aria-disabled` at once after the read went out. A probe failed 9 of 40 at that line under load. The test now waits for it.
- Test 4, `DiscussionPurge.test.tsx` AT-87: `subscribed` reloads the task, and the choices load again. The form opened between the two options answers. A probe gave the exact text of the failure. The test now waits for the comment.

## Changes

- `web/src/Board.tsx`, `useCardFocus()`: the keep has a `started` flag. An effect sets it when its render saw `busy` true. Before that, the effect does nothing with the keep.
- `web/src/CloseOutFocus.test.tsx`: the helper `pressInCommitOf()` and the test "a Move to pressed before the effects of the board answer still moves the focus" (`wide`, `narrow`).
- `web/src/BoardLive.test.tsx`: test 3 waits for `aria-disabled="true"`, then checks the focus and `disabled` false before the click.
- `web/src/DiscussionPurge.test.tsx`: test 4 waits for the hidden-comment text in the form.
- Packet documents: spec, test plan, this draft, `log/119-live-timing-flakes.md` and the changelog fragment.

## Tests

- Before the fix: the whole `CloseOutFocus.test.tsx` failed 4 of 12 runs. The new AC1 test failed 5 of 5 on the old `Board.tsx`.
- Probes, not committed: test 3 failed 9 of 40 copies under 4 busy CPU loops, then passed 40 of 40 with the wait. Test 4 reproduced the failure text with a held options answer.
- Repeat runs of each changed file, 20 separate Vitest runs under 4 busy CPU loops:
  - `CloseOutFocus.test.tsx`: 20 of 20 passed (load 6.8 at the end)
  - `BoardLive.test.tsx`: 20 of 20 passed (load 10.0)
  - `DiscussionPurge.test.tsx`: 20 of 20 passed (load 8.7).
- The whole Vitest suite: 3 of 3 runs passed, 1535 tests each, at load 8.9 to 9.7.
- AT-31 and AT-87 stay covered. The test plan maps each test.

## Acceptance criteria

- [x] AC1: A Move to can come in the microtask after the commit of a board answer, before the effects of that commit run. The focus then stays on its button during the write. After the write, the focus goes to the title link of the moved card on the wide view. On the narrow view, it goes to the column selector. The new test fails on the code before this packet.
- [x] AC2: Test 3 waits for `aria-disabled="true"` on the focused button before the click. It keeps every other check. The focus stays, and the button is not disabled. The click sends nothing, and the button is active again after the reload.
- [x] AC3: Test 4 waits for the hidden-comment text of the preview after `subscribed`. It keeps the checks before `subscribed`: no options read, no Change project button and no discussion.
- [x] AC4: No test gets a longer timeout, a retry, `skip`, `todo` or `test.fails`. No focus check accepts `<body>` or any element.
- [x] AC5: Each of the four tests of the brief passes at least 20 times in a row under 4 busy CPU loops. The whole Vitest suite passes at least 3 times.

## Security review

- No meaningful security impact. The application change moves the keyboard focus only.
- No request, route, setting, migration or dependency changes.
- Test 4 still proves that no preview loads before `subscribed` (AT-87).

## Items for the approver

- Tests 1 and 2 show a real accessibility defect, now fixed. A user who pressed Move to just after the board rendered lost the focus to the page body. The fix adds one field and four lines to `useCardFocus()`.
- One more AT-87 test, "a task opened while the socket waits after 4003", reads the form at once after `subscribed`, as test 4 did. It has the same race in principle. It is outside the brief, and no log shows it failing.

- The first `make e2e-dev` run failed 1 of 142: `manual-m1-keyboard-reorder.spec.ts` (AT-96.1), at "the board after to bottom". The trace shows the cause, and it is not this packet:
  - Space on "Move T-123 to bottom" came about 0.41 seconds after the "to top" Enter. The button had the focus.
  - The board's own-write live column reload ran at that time (46.530 to 46.589 seconds). Background work ignores an action by design (packet 029), so no reorder went out.
  - `waitIdle()` passed in the gap between the follow-up board read and the live reload. This is the own-write live reload race that packet 105 met in other e2e tests. The test does not use `settleAfterWrite()`.
  - A rerun gave the result in "Checks".

## Not in this PR (Follow-ups)

- The same wait for the 4003 AT-87 test above, if the approver agrees.
- `manual-m1-keyboard-reorder.spec.ts`: wait for the own-write live reload after each reorder, for example with `settleAfterWrite()`. The `e2e/` files are outside this packet.
- Test 3 checks `aria-disabled` null at once after "Renamed". The live column answer paints with `flushSync`, and `working` ends a few microtasks later in a separate render. It did not fail in 40 probe runs or in any log, so it does not change here.

## Checks

- `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- `make test`: pytest passed, 5359 tests in 1,574 seconds. In that run, Vitest failed 1 of 1535: `scripts/eslint-config.test.mjs` timed out at 5 seconds while the host was busy with another packet's e2e run. This test is outside this packet and passes alone (6 of 6 in 3.8 seconds). After the other run ended, the web steps of `make test` ran again at load 1.6. Vitest passed 1535 of 1535 in 75 files, and the build and the no-eval check passed
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- `make changelog-check`: passed (53 fragments)
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: the first run failed 1 of 142 (`manual-m1-keyboard-reorder.spec.ts`, refer to "Items for the approver"). The rerun passed 142 of 142 in 13.7 minutes. Each cleanup left no container, network, volume, image tag or folder
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed

Generated with [Claude Code](https://claude.com/claude-code)
