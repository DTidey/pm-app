## Summary

- Spec: `docs/specs/125-eslint-test-timeout.md`
- Test plan: `docs/test-plans/125-eslint-test-timeout.md`
- PR draft: `.ai/pr-description/125-eslint-test-timeout.md`
- CI run 51838921064 on main `a0fbc40` failed on one Vitest test. The test is `web/scripts/eslint-config.test.mjs`, "the normal lint run ignores the fixture and finds no error". It took 5,204 milliseconds, and the default timeout is 5,000 milliseconds.
- The test runs a real ESLint pass over all of `web/src` and `web/scripts`. Its time grows with the code and the host load. It is not a race.
- The test now has a per-test timeout of 30,000 milliseconds, as David approved. What it asserts does not change.

## Changes

- `web/scripts/eslint-config.test.mjs`: the constant `WHOLE_TREE_TIMEOUT_MS` (30,000) with a comment that names the measured times. The whole-tree test passes it as its third argument. The body does not change.
- The other five tests of the file lint one fixture or one text. They keep the default timeout.
- Packet documents: spec, test plan, this draft, `log/125-eslint-test-timeout.md` and the changelog fragment.

## Tests

- Before the change, the whole-tree test took 3,382 to 3,844 milliseconds alone (10 runs). In the full Vitest suite, it took 4,028 to 5,568 milliseconds (3 runs).
- The third full run before the change failed with the CI message, `Test timed out in 5000ms`, at 5,568 milliseconds.
- After the change:
  - `eslint-config.test.mjs`, 20 separate runs in a row: 20 of 20 passed
  - the full Vitest suite, 3 runs in a row: 3 of 3 passed, 1552 tests each. One run took 5,831 milliseconds for this test and passed.
- The test plan records the minimum, the median and the maximum of each test, alone and in the full suite, before and after.

## Acceptance criteria

- [x] AC1: Each test in `web/scripts/eslint-config.test.mjs` that lints the whole tree has a per-test timeout of 30,000 milliseconds. A comment names the measured times and the reason.
- [x] AC2: The tests that lint one file or one text keep the default timeout. No assertion changes. The global `testTimeout`, the ESLint config, the rules and every other test do not change.
- [x] AC3: The test plan records the run time of each test in the file, before and after the change. The records give the minimum, the median and the maximum, alone and in the full Vitest suite.
- [x] AC4: The file passes 20 separate Vitest runs in a row. The full Vitest suite passes 3 runs in a row.

## Security review

- No meaningful security impact. The ESLint rules `no-eval`, `no-implied-eval` and `no-new-func` do not change, and the test still proves them.
- A lint error still fails the test at once. The longer limit applies only to a slow pass.
- No application code, route, setting, migration or dependency changes.

## Items for the approver

- Packet 119, AC4, says that no test of that packet gets a longer timeout. This packet gives one test a longer timeout. That test has no race, and you approved the timeout on 2026-12-25.
- The full-suite time of the test reached 5,831 milliseconds at load 16.9. The 30-second limit gives about 5 times that.

## Not in this PR (Follow-ups)

- None.

## Checks

- `make lint`: passed.
- `make test`: passed. Pytest 5364 passed. Vitest 1552 of 1552 passed. The build and the no-eval check of the bundle passed.
- `make security`: passed. Bandit found no issue. pip-audit and npm audit found no vulnerability.
- `make changelog-check`: passed, 56 fragments.
- `make e2e-dev`: passed, 142 of 142. The run cleanup reported that nothing remained, so `make e2e-clean` did not run. That target also removes the runs of other jobs.
- `.github/scripts/validate_pr.py` with a local event (base `origin/main`, head `HEAD`): passed.
