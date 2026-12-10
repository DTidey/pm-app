# Test Plan: flaky-admin-access-test

Path: `docs/test-plans/040-flaky-admin-access-test.md`

Spec: `docs/specs/040-flaky-admin-access-test.md`

## What changed
- `web/src/adminAccess.test.tsx` only. No app, API or e2e file changes.
- New helpers `settle()` and `watchBody()`.
- Five tests wait on real conditions in place of the heading or a fixed wait. The spec lists them.

## How the stress runs work
- A shell loop runs `npx vitest run src/adminAccess.test.tsx` in 8 parallel workers. The parallel runs load the CPU.
- The loop counts passed and failed runs. It keeps the log of each failed run.

## Reproduction before the fix
- 80 runs, 8 workers: 6 failed.
  - 1 failure: the Bea Admin test, `adminAccess.test.tsx:354`, the same assertion as in CI.
  - 5 failures: the retry test, `adminAccess.test.tsx:101`, 1 list read where the test expected 2.
- 160 runs of a temporary copy of the Bea Admin test with request logs, 8 workers: 15 failed.
  - Each failed run showed the same order. At the focus, only one list read had gone out. The second list read went out after the clearing, from the screen of user B.
  - Hermes deleted the copy after the runs.

## Acceptance criteria and tests
| AC | Tests |
|---|---|
| AC1 | "an account switch held behind clearBrowserState() does not reopen after a loss". Mutation: without the generation check in `App.tsx` (`generation.current !== change`), this test fails |
| AC2 | "a 403 with a failed /me keeps the screens closed, shows a retry, and reopens on success" |
| AC3 | "a /me answer sent before the loss does not reopen the screens", "a pending team save is not re-enabled after the screens reopen", "an outdated list answer with 403 still closes the screens", "a second loss cancels the pending /me of the first loss". Mutation: without `appliedRead.current = sentReads.current` in the re-check, two of these tests fail |
| AC4 | 240 runs of the file, 8 workers, and 5 runs of `npm --prefix web test`. The PR draft records the counts |
| AC5 | `git diff --stat main` and `make lint`, `make test`, `make security`, `make precommit` |

## Adversarial cases
- Mutation 1: remove the generation check after the clearing in `App.tsx`. The Bea Admin test fails at `expectAdminClosed()`.
- Mutation 2: remove the cancel of older `/me` reads in the re-check. "a /me answer sent before the loss" and "a second loss" fail.
- Load: 8 parallel runs of the file. Before the fix, this load gave the failure of CI.
- Hermes restored each mutation with the Edit tool. `git status` showed only the test file as changed.

## Mapping to the acceptance tests in 06
- No acceptance test in 06 covers the client-side fail-closed rule of the admin screens. The tests are mechanism evidence for packet 018, AC13.
