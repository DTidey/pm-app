# Test Plan: eslint-test-timeout

Path: `docs/test-plans/125-eslint-test-timeout.md`

## What changed
- `web/scripts/eslint-config.test.mjs`: the test "the normal lint run ignores the fixture and finds no error" gets the third argument `WHOLE_TREE_TIMEOUT_MS` (30,000 milliseconds). A comment names the measured times.
- The body and the assertions of the test do not change.
- The other five tests keep the default timeout of 5,000 milliseconds.

## Acceptance tests (06)
- No acceptance test (`AT-nn`) in `docs/requirements/06-delivery-and-acceptance.md` covers the ESLint check.
- The test belongs to packet 002, AC8. The table maps it.

| Packet AC | Part | Level | Test |
|---|---|---|---|
| 002 AC8 | The normal lint run ignores the fixture and finds no error | Vitest, node | `eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" (timeout only) |
| 002 AC8 | The fixture with `eval` fails lint when it is linted on purpose | Vitest, node | `eslint-config.test.mjs` (not changed) |
| 002 AC8 | `no-eval`, `no-new-func` and `no-implied-eval` reject each adversarial text | Vitest, node | `eslint-config.test.mjs` "adversarial: ..." (4 cases, not changed) |

## Acceptance criteria coverage
- AC1: the diff of `eslint-config.test.mjs`. One test lints the whole tree, and it has the timeout and the comment. `npm --prefix web run lint` passes.
- AC2: the diff adds 4 lines and changes 1 line in one test file. It adds a 2-line comment, the constant and a blank line. It changes the closing line of the test. No `expect` line changes. `web/vite.config.ts` and `web/eslint.config.js` do not change.
- AC3: "Measured run times" below.
- AC4: "Repeat runs" below.

## Adversarial cases
- The CI failure reproduced locally before the change. The third full Vitest run failed with `TestTimeoutError: Test timed out in 5000ms` at 5,568 milliseconds (load 12.5 on 6 cores).
- After the change, a full run took 5,831 milliseconds for this test and passed. Before the change, the same time fails.
- A lint error in the tree still fails the test at once. The `errorCount` assertion does not wait for the timeout.
- A fixture in the results still fails the test at once. The `fixtures` path assertion does not change.

## Measured run times
- Times come from the Vitest JSON reporter (`duration` of each test). The host has 6 cores and runs other jobs, so the load changes.
- "Alone" means one Vitest run of the file with `-t` for one test, 10 runs for each test.
- "Full suite" means `vitest run` of all of `web/`, 1552 tests each.
- All times are in milliseconds.

### Before the change (`a0fbc40`)

| Test | Alone min | Alone median | Alone max | Full suite min | Full suite median | Full suite max |
|---|---|---|---|---|---|---|
| the fixture with eval fails lint when it is linted on purpose | 383 | 400 | 423 | 386 | 524 | 685 |
| the normal lint run ignores the fixture and finds no error | 3382 | 3745 | 3844 | 4028 | 4413 | 5568 (failed) |
| adversarial: src/a.ts (`no-eval`) | 379 | 411 | 430 | 4 | 5 | 278 |
| adversarial: src/b.tsx (`no-new-func`) | 362 | 395 | 486 | 3 | 3 | 13 |
| adversarial: src/c.tsx (`no-implied-eval`) | 368 | 400 | 419 | 2 | 3 | 9 |
| adversarial: scripts/d.mjs (`no-implied-eval`) | 352 | 386 | 467 | 2 | 2 | 3 |

- Load average during the runs: 3.8 to 4.2 alone, 4.2 to 12.5 in the full suite.
- Full suite: 2 of 3 runs passed. Run 3 failed on the whole-tree test only.
- Alone, each adversarial test pays the start of ESLint, about 350 milliseconds. In the full file, the earlier tests pay it.

### After the change

| Test | Alone min | Alone median | Alone max | Full suite min | Full suite median | Full suite max |
|---|---|---|---|---|---|---|
| the fixture with eval fails lint when it is linted on purpose | 373 | 376 | 419 | 402 | 510 | 533 |
| the normal lint run ignores the fixture and finds no error | 2982 | 3122 | 3833 | 3028 | 5666 | 5831 |
| adversarial: src/a.ts (`no-eval`) | 364 | 369 | 419 | 5 | 13 | 23 |
| adversarial: src/b.tsx (`no-new-func`) | 364 | 369 | 392 | 2 | 9 | 11 |
| adversarial: src/c.tsx (`no-implied-eval`) | 364 | 371 | 389 | 2 | 4 | 9 |
| adversarial: scripts/d.mjs (`no-implied-eval`) | 351 | 353 | 367 | 2 | 7 | 8 |

- Load average during the runs: 3.3 to 9.8 alone, 3.3 to 16.9 in the full suite.
- The 20 runs of the whole file (see "Repeat runs") gave 2,630 / 2,895 / 3,595 milliseconds (min / median / max) for the whole-tree test.
- The code of the test is the same before and after. The differences come from the host load.

## Repeat runs
- `vitest --repeat` is not used. A shell loop ran separate Vitest runs.
- `scripts/eslint-config.test.mjs`, 20 runs in a row: 20 of 20 passed, 6 tests each (load 9.8 at the start, 5.5 at the end).
- The full Vitest suite, 3 runs in a row: 3 of 3 passed, 1552 tests each (load 3.3 to 16.9).

## Timeouts
- One test gets a per-test timeout of 30,000 milliseconds. The largest measured time is 5,831 milliseconds, so the limit gives about 5 times that.
- The global `testTimeout` does not change.
