# ESLint test timeout

**Spec file:** `docs/specs/125-eslint-test-timeout.md`  
**Spec slug:** eslint-test-timeout  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- GitHub CI run 51838921064 on main `a0fbc40` failed on one Vitest test.
- The test is `web/scripts/eslint-config.test.mjs`, "the normal lint run ignores the fixture and finds no error". It took 5,204 milliseconds. The default Vitest timeout is 5,000 milliseconds.
- The test runs a real ESLint pass over all of `web/src` and `web/scripts`. So its run time grows with the code. This is not a race.
- David approved a longer timeout for the tests that lint the whole tree (2026-12-25).
- Goal: the test passes on a slow or busy host. What it asserts does not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| None | Not applicable | Not applicable | No requirement, ADR or DEC names the ESLint check. The test belongs to packet 002, AC8 (decision D2). It is not changed in what it proves. |

This packet changes no requirement, no catalogue case and no decision.

## Scope
In scope:
- `web/scripts/eslint-config.test.mjs`: a per-test timeout of 30,000 milliseconds for each test that lints the whole tree. A comment names the measured times and the reason.
- The packet documents: this spec, the test plan, the PR draft, the log file and the changelog fragment.

Out of scope / non-goals:
- Any other test.
- The global `testTimeout` in `web/vite.config.ts`.
- The ESLint config, its rules and the fixture.
- Application code, dependencies, `web/package.json` and `web/package-lock.json`.
- Requirements, ADRs and DECs.

## Assumptions
- One test in the file lints the whole tree: "the normal lint run ignores the fixture and finds no error". It calls `lintFiles(["src", "scripts"])`.
- The other five tests lint one fixture file or one text with `lintText()`. They keep the default timeout.
- Packet 119, AC4, forbids a longer timeout for the four tests of that packet. That rule is local to packet 119. David approved this timeout for this packet.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `web/scripts/eslint-config.test.mjs`: the constant `WHOLE_TREE_TIMEOUT_MS` (30,000) and the third argument of the whole-tree `test()`.
- CLI entry points (if any):
  - None.

### Inputs / outputs
- Inputs: none changed.
- Outputs: the test fails only after 30 seconds, not after 5 seconds. Its assertions do not change.
- Error handling:
  - A real lint error still fails the test at once with the same assertion.

### Examples
```js
test("the normal lint run ignores the fixture and finds no error", async () => {
  // the body does not change
}, WHOLE_TREE_TIMEOUT_MS);
```

## Acceptance criteria
- AC1: Each test in `web/scripts/eslint-config.test.mjs` that lints the whole tree has a per-test timeout of 30,000 milliseconds. A comment names the measured times and the reason.
- AC2: The tests that lint one file or one text keep the default timeout. No assertion changes. The global `testTimeout`, the ESLint config, the rules and every other test do not change.
- AC3: The test plan records the run time of each test in the file, before and after the change. The records give the minimum, the median and the maximum, alone and in the full Vitest suite.
- AC4: The file passes 20 separate Vitest runs in a row. The full Vitest suite passes 3 runs in a row.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk: none. The ESLint rules `no-eval`, `no-implied-eval` and `no-new-func` do not change. The test still proves them.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No package changes.
- Security notes for reviewers/testers: no meaningful security impact. A longer limit cannot hide a lint error, because the assertions fail at once on an error.

## Edge cases
- A hung ESLint pass now fails after 30 seconds, not after 5 seconds. This is still well below the CI job limits.
- The tree grows. At the measured rate, the test stays far below 30 seconds for a long time. The comment names the times, so a reviewer can see a large growth.

## Test guidance
- AC1 -> `web/scripts/eslint-config.test.mjs` (diff review) and `npm --prefix web run lint`
- AC2 -> the diff, `git diff --stat`
- AC3 -> `docs/test-plans/125-eslint-test-timeout.md`, "Measured run times"
- AC4 -> `docs/test-plans/125-eslint-test-timeout.md`, "Repeat runs"

## Decision log
- 2026-12-25: a per-test timeout of 30,000 milliseconds, not a global one. Only the whole-tree test is slow. Refer to `log/125-eslint-test-timeout.md`.
