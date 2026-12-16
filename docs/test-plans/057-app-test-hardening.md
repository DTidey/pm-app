# Test Plan: app-test-hardening

Path: `docs/test-plans/057-app-test-hardening.md`

## What changed
- Test 1, "a 401 of the old session while the account switch clears the browser state changes nothing":
  - Before: one shared `caches.keys()` promise for all purges. The test checked only the screen.
  - After: one held promise for each `caches.keys()` call. The test checks exactly one purge before the 401, after the 401 and after B shows. It checks that the 401 starts no `/me` read.
- Test 2, "a 401 during a resume wins over the later /me answer of that resume":
  - Before: the test checked the sign-in link and that no data of A shows.
  - After: it also checks exactly 2 board reads before the stale `/me` answer and exactly 2 after it.
- Test 3, "a resume during a pending switch stops it. The new answer decides the user":
  - Before: the newer `/me` answered A first, then the account-switch purge ended.
  - After: the purge ends while the newer `/me` is still pending. The test checks that nothing shows, then the newer answer shows A.
- New test, "a switch purge that ends after the newer /me answer of a resume changes nothing": the old order of test 3. Both tests use the new setup function `resumeDuringPendingSwitch()`.
- No application code changes.

## Acceptance tests (06)
- AT-108 (C, 03-access-control, section 5): part. The account switch and session expiry cases in the web client. These tests are mechanism evidence. Packets 034, 040 and 042 record the mapping and its gaps.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-108 | A 401 of the old session during an account switch starts no purge and shows no data of A | Web unit (Vitest) | "a 401 of the old session while the account switch clears the browser state changes nothing" |
| AT-108 | A stale `/me` answer after a screen 401 signs nobody in and mounts no board | Web unit (Vitest) | "a 401 during a resume wins over the later /me answer of that resume" |
| AT-108 | A resume stops a pending account switch, in both orders | Web unit (Vitest) | "a resume during a pending switch stops it. The new answer decides the user" and "a switch purge that ends after the newer /me answer of a resume changes nothing" |

## Acceptance criteria coverage
- AC1: test 1. It asserts `purges` has length 1 three times, and that `GET /api/v1/me` has 2 calls after the 401 and at the end.
- AC2: test 2. It asserts 2 board calls before and after `answerJson(resumeMe, ...)`.
- AC3: test 3. It calls `releaseKeys([])` before `resumeRead.resolve()`, then checks no "Bea Byte", no "A secret", no shown "Ada Lovelace", no sign-in link and a shown "Loading.".
- AC4: "a switch purge that ends after the newer /me answer of a resume changes nothing", with `resumeDuringPendingSwitch()`.
- AC5: the mutation runs below.
- AC6: `git diff --stat main` lists `web/src/App.test.tsx` and documents only. The repeat runs below.

## Mutation runs
Hermes copied the `main` version of `App.test.tsx` to a temporary test file, then ran it and the new file against each mutation. Hermes restored the application files and removed the temporary file afterwards.

| Mutation | `main` test | New test |
|---|---|---|
| `api.ts` maps every 401 to `signed-out`, and `onSignedOut()` uses `currentSessionEnd() ?? "session_changed"` | 1 passed | 1 failed: `purges` length 2 |
| `endSession()` does not set `appliedRead.current = sentReads.current` | 1 passed | 1 failed: board calls length 3 |
| `boundary()` does not add 1 to `generation.current` | 1 passed | new order failed. Old order passed |

The `onSignedOut()` change alone passed both versions of test 1. The `api.ts` check stops a 401 of a session that is not current before any screen calls `onSignedOut()`.

## Repeat runs
- 20 separate runs of the 4 changed tests (`npx vitest run src/App.test.tsx -t "<the 4 names>"`): 20 passed, 0 failed.
- 20 separate runs of the whole `src/App.test.tsx` (82 tests): 20 passed, 0 failed.

## Edge cases
- From spec:
  - A purge that never starts fails at the first `purges` length check of test 1.
  - A Cache Storage step called again after B shows fails at the last `purges` length check of test 1.
  - A stopped switch that shows the sign-in link when its purge ends fails test 3.
- Additional adversarial cases:
  - A 401 of the old session that starts a `session_changed` recovery. The recovery `/me` returns B, so the screen looks correct. The purge count and the `/me` count of test 1 detect it.
  - A stale `/me` answer that mounts the board again, which then gets a 401 and shows the sign-in link again. The board count of test 2 detects it.
  - A resume boundary that does not stop the pending switch. Only the new order of test 3 detects it, because in the old order the apply of the newer answer also stops the switch.

## Notes
- Flaky risks: the checks after each held answer run after `answerWithoutBody()` or `answerJson()` (packet 042). They wait for the App to handle the answer before a "nothing changed" check.
- Determinism considerations: every Cache Storage step and every `/me` answer is a held promise that the test releases. The tests use no timers.
