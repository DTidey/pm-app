# Test Plan: flaky-admin-access-test

Path: `docs/test-plans/040-flaky-admin-access-test.md`

Spec: `docs/specs/040-flaky-admin-access-test.md`

## What changed
- `web/src/adminAccess.test.tsx` only. No app, API or e2e file changes.
- New helpers `settle()` and `watchBody()`.
- Five tests wait on real conditions in place of the heading or a fixed wait. The spec lists them.
- Round 2: the early `/me` test waits for the body read. The outdated-list test waits for a new row of reload 3. The Bea Admin test checks the clearing and the hide in one `waitFor`.
- Round 3: the Bea Admin test checks that the DOM holds no user bar and no list row of user A during the clearing. `expectAdminClosed()` checks more forms of the admin screens. The spec lists them.

## How the stress runs work
- A shell loop runs `npx vitest run src/adminAccess.test.tsx` in 8 parallel workers. The parallel runs load the CPU.
- The loop counts passed and failed runs. It keeps the log of each failed run.

## Reproduction before the fix
- 80 runs, 8 workers: 6 failed.
  - 1 failure: the Bea Admin test, `adminAccess.test.tsx:354`, the same assertion as in CI.
  - 5 failures: the retry test, `adminAccess.test.tsx:101`, 1 list read where the test expected 2.
- 160 runs of a temporary copy of the Bea Admin test with request logs, 8 workers: 15 failed.
  - Each failed run showed the same order. At the focus, only one list read went out. The second list read went out after the clearing, from the screen of user B.
  - Hermes deleted the copy after the runs.

## Acceptance criteria and tests
| AC | Tests |
|---|---|
| AC1 | "an account switch held behind clearBrowserState() does not reopen after a loss". Mutation: without the generation check in `App.tsx` (`generation.current !== change`), this test fails |
| AC2 | "a 403 with a failed /me keeps the screens closed, shows a retry, and reopens on success" |
| AC3 | "a /me answer sent before the loss does not reopen the screens", "a pending team save is not re-enabled after the screens reopen", "an outdated list answer with 403 still closes the screens", "a second loss cancels the pending /me of the first loss". Mutation: without `appliedRead.current = sentReads.current` in the re-check, two of these tests fail |
| AC4 | 240 runs of the file, 8 workers, and 5 runs of `npm --prefix web test`. The PR draft records the counts |
| AC5 | `git diff --stat main` and `make lint`, `make test`, `make security`, `make precommit` |
| AC6 | "a /me answer sent before the loss does not reopen the screens" (mutations 3 to 5), "an outdated list answer with 403 still closes the screens" (the "Hedy Lamarr" row of reload 3), and the Bea Admin test |
| AC7 | The Bea Admin test (mutation 6) and the two member screen tests "a stalled member screen request" and "a second loss" (mutation 7). All 13 tests that call `expectAdminClosed()` pass with the wider check |

## Adversarial cases
- Mutation 1: remove the generation check after the clearing in `App.tsx`. The Bea Admin test fails at `expectAdminClosed()`.
- Mutation 2: remove the cancel of older `/me` reads in the re-check. "a /me answer sent before the loss" and "a second loss" fail.
- Round 2, mutations 3 to 5. Each run used `watchBody()` with an extra 30 ms delay before the body read ends. The delay stands for a slow body stream.
  - Mutation 3: remove only the generation check after the clearing. "a /me answer sent before the loss" passes. That is correct: the id check stops the early answer first.
  - Mutation 4: remove only the cancel of older `/me` reads in the re-check. The test fails at the "Checking your access." check.
  - Mutation 5: remove both. The test fails at the same check.
  - Contrast: with mutation 4 and the round 1 form of the test (no wait for the body read), the test passes. So the round 1 form gave no proof when the body read was slow.
- Round 3, mutations 6 and 7:
  - Mutation 6: the switch hides the view of user A with the `hidden` attribute and does not unmount it. The Bea Admin test fails at the "Signed in as" check. The role-based heading check alone passes, because it skips hidden elements.
  - Mutation 7: the App keeps the team member screen mounted while the admin screens are closed. The two member screen tests fail at the admin navigation check.
  - Mutation 7 without the navigation check: the two tests fail at the bare "Team" heading.
  - Mutation 7 with the round 2 form of `expectAdminClosed()`: all tests pass. So the round 2 form missed a mounted member screen.
- Load: 8 parallel runs of the file. Before the fix, this load gave the failure of CI.
- Hermes restored each mutation with the Edit tool. `git diff -- web/src/App.tsx` was empty after the runs.

## Mapping to the acceptance tests in 06
- AT-108 (C, 03-access-control.md, section 5.5), the account switch case, part: AC1.
  - The Bea Admin test checks the DOM while the clearing of the browser state waits. The DOM holds no user bar and no data of user A.
  - This test is partial evidence. It runs in jsdom, without a browser.
- Packet 034 is partial browser evidence for AT-108. It runs only the non-live cases, in Chromium only. Its recorded gaps:
  - The live parts of AT-108 wait for packet 029.
  - Packet 034 accepts the focus frame before `/me` answers until packet 029 (PM-23 A).
  - Headless Chromium never fires `visibilitychange`, so a hidden or suspended tab has no browser run.
  - Firefox and WebKit wait for OI-16.
- No acceptance test in 06 checks the client-side fail-closed rule of the admin screens. The other tests are mechanism evidence for packet 018, AC13.
