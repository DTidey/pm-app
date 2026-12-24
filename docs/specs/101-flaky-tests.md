# Flaky test fixes

**Spec file:** `docs/specs/101-flaky-tests.md`  
**Spec slug:** flaky-tests  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- Three tests fail now and then with no code change (David, PM-297 A):
  1. `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello`. It failed in CI run 51374327470 on `750c5ff` with `InvalidStatus: server rejected WebSocket connection: HTTP 403`. It also failed twice in full local `make test` runs under host load.
  2. Vitest `web/src/TaskDiscussion.test.tsx`, "AT-87: a late list answer from before a purge shows no hidden body". It failed in CI run 51217179959 at 1,017 ms. The message was `Unable to find an element with the text: An administrator hid this comment.`
  3. Playwright `e2e/tests/at108-first-frame.spec.ts:272`, "session expiry: both tabs of A before their first frame (AT-108)". It failed in E2E run 51418442564 on `c9395f6` with `AT-108.39: the Cache Storage at the first render (expiry)`.
- Goal: find the cause of each failure with evidence. Remove the race. Keep what each test proves.
- Expected outcome: the result of each test depends only on the application behaviour, not on the speed of the host. The application code does not change.

## Cause
### Test 1: the absolute deadline before the handshake
- The test set the absolute session deadline 0.3 seconds after an `UPDATE`. Then it opened the WebSocket.
- The handshake admission reads the session (`_admit()` in `api/src/pm/live/router.py`). A session with a passed deadline is refused with `403` before the upgrade.
- So the client had 0.3 seconds for the connection, the HTTP upgrade request and the admission read. Under load, this took longer, and the admission refused the session.
- The test cannot set the deadline after the handshake. The connection takes its deadlines from the admission read and does not read the absolute deadline again (packets 055 and 059).
- Evidence:
  - A probe test (not committed) recorded the seconds left at the admission read, in 20 runs.
  - With no extra load, 72 to 184 milliseconds of the 300 milliseconds were gone at the admission.
  - With 8 busy CPU loops on the 4-core host, 155 to 253 milliseconds were gone in 19 runs. Run 15 got the CI error, `HTTP 403`.
  - The same probe with a 0.35-second delay before the handshake got `HTTP 403` in its one run.
- With the fix, the 0.3 seconds start at the admission read. The client sends `hello` after the upgrade, so a gap remains between the admission and `hello`.
  - A probe (not committed) measured this gap in 20 runs under 8 busy CPU loops. It was 0.7 to 13.0 milliseconds.
  - When the gap is longer than 0.3 seconds, the server closes with `4001 session_ended` before `hello` leaves. The send then raises `ConnectionClosed`.
  - The test therefore ignores `ConnectionClosed` of the `hello` send only. Then it asserts the close code and reason, so only `4001 session_ended` passes.
  - A temporary copy of the test waited 0.4 seconds before `hello`. Its `hello` send met the close, and the test passed on `4001 session_ended`.
  - The committed test `test_late_handshake_and_late_hello` covers both cases. It sleeps 0.35 seconds before the handshake and gets the upgrade. It waits for the close, then its `hello` raises `ConnectionClosed`, and the close is `4001 session_ended`.
  - With the old deadline, set 0.3 seconds before the late handshake, a temporary copy of this test failed with `HTTP 403`.

### Test 2: the purge before the first list request
- The test waited for the "Discussion" heading. Then it purged the discussion. It expected the first list read to be in flight at the purge.
- The heading comes from the task load, which ends outside `act()`. The passive effects of that render can still wait when the heading shows. One of them starts the first list load, and one registers the purge listener.
- When the purge came first, no listener heard it. The first load then started after the purge and got the slow answer, which held the hidden body. That answer was current, so the placeholder never showed.
- From the code, the application is correct here. A purge before the first load starts needs no reload, because that load reads after the purge.
- Evidence:
  - The CI failure took 1,017 milliseconds, and the `findByText` limit is 1,000 milliseconds. So the setup took about 17 milliseconds, and the placeholder never came. This timing points to a lost purge, not to a slow host.
  - An instrumented copy of the test counted the list requests at the purge. Under 8 busy CPU loops, 50 runs gave 48 passes with 1 request and 2 failures with 0 requests. The 2 failures had the CI message.

### Test 3: the Cache Storage evidence of two tabs
- `cacheEvidence()` in `e2e/tests/first-frame.ts` gives the AT-108.39 defect in three cases:
  1. The delete that removed the seeded cache started after the render.
  2. That delete started before the render and reported its end after it ("was still running").
  3. The name list of the snapshot held the seeded cache.
- The CI log shows case 2. Hermes fetched the log of E2E run 51418442564, job 158880467562, on commit `c9395f6`. The failing case logged this defect:
  - `render of /tasks/019ae4c0-0000-7000-8000-000000000511 (live close 4001): the delete that removed the seeded cache was still running`
- The same run logged the same defect text at the first frame of the expiry case and of the sign-out case. These frame checks are recorded only, not asserted.
- The CI log shows which check fired. The code and the timing data of this packet support why it fired:
  - Both tabs of A share one Cache Storage. At the session expiry, both tabs learn of the end at about the same time, and each tab purges the browser state.
  - Each purge lists the caches and deletes each listed cache (`purgeBrowserState()` in `web/src/api.ts:465-472`). Only one delete of the seed returns `true`. The other deletes return `false`, or a later list no longer holds the seed.
  - The old rule counted only the delete that returned `true`. Its end time is the time that its own tab ran the promise callback.
  - In 24 runs of the expiry case with timing logs, each render came only 1.2 to 13.1 milliseconds after that end report. Refer to the test plan, "Test 3 evidence".
- This packet did not reproduce the failure itself. The old rule passed all 24 runs. The CI instance itself was not replayed.
- The fix accepts case 2 when the rendering tab itself proves that the cache was gone, by a settled delete or a name list. The CI log does not show that such a proof existed in that run.
- Cases 1 and 3 still fail the test, as before.

### Test 3: the early render of a tab
- Question: does the app render before its purge ends, against the packet 073 and 085 rules? Answer: no race was found. The code and the data show the following.
- Each tab runs two session-end purges at the expiry:
  - its own `4001` close calls `endSession(true)` (`web/src/App.tsx:475`)
  - the session channel message of the other tab calls `endSession(true, false)` (`web/src/App.tsx:483-486`).
- Each `endSession()` call freezes the old screens with no render (`web/src/App.tsx:187-190`) and raises `generation`. Then it starts `clearBrowserState()` (`web/src/App.tsx:242`).
- Only the purge of the newest call renders. `purged()` returns when `generation` changed (`web/src/App.tsx:218-221`). Then it commits `status: "loading"` with `flushSync` (`web/src/App.tsx:223-227`).
- This render unmounts the screens of A and shows only "Loading." (`web/src/App.tsx:730-731`). It shows no data of A.
- A view with data waits for every purge, also the older one:
  - the /me answer waits with `purgeEnd()` (`web/src/App.tsx:329-331`)
  - each request waits with `purgeEnd()` (`web/src/api.ts:360`).
- `web/src/api.ts:432-434` already states that the second purge can end before the first.
- Data: 10 runs of the expiry case with a temporary timing log (not committed). Each name list carried the ID of its tab. 5 of the 20 renders came before the own delete of their tab settled. In all 5, the tab showed this order:
  1. purge 1 lists the seed and starts its delete
  2. purge 2 lists no seed and ends, with nothing to delete
  3. the tab renders
  4. the delete of purge 1 settles with `false`.
- So each early render followed the end of a whole purge of its own tab. The name list of that purge held no seed. The proof comes from the same tab, which is the only new proof that `seedGoneBy()` accepts.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-89 | C | 03-access-control.md | Tested, not changed: the server closes the live connection at the absolute session deadline. No frame leaves after it |
| AC-27 | C / P | 03-access-control.md | Tested, not changed: rule 21, the close at the session deadline with no wait for the next event |
| AT-87 | C | 03-access-control.md | Tested, not changed: a hidden comment shows the placeholder. No retained text shows |
| AC-29 | C | 03-access-control.md | Tested, not changed: rule 4, a late answer from before a purge changes nothing. The browser state clears before the first render after a session end |
| AT-108 | C | 03-access-control.md | Tested, not changed: AT-108.39, the Cache Storage of A at the first render after a session expiry |

## Scope
In scope:
- `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello`.
- The test "AT-87: a late list answer from before a purge shows no hidden body" in `web/src/TaskDiscussion.test.tsx`.
- The Cache Storage evidence of `e2e/tests/first-frame.ts`, which `e2e/tests/at108-first-frame.spec.ts` uses. New synthetic controls in `e2e/tests/leak-check.spec.ts`.

Out of scope / non-goals:
- Any application code.
- Any other test, requirement, spec of another packet, decision, migration or dependency.

## Assumptions
- A name list answers with the caches that exist when it runs. So a name list without the seed proves that the seed was gone before its answer.
- A delete that returns `false` found no cache of that name. This packet reads it as "the seed was already removed". This packet did not verify this reading. Refer to "Items for the approver".
- No step of the application creates a cache. The test seeds the only cache.
- The new evidence counts only when the document of the snapshot got it. The call ID of each delete and name list starts with the document ID (`e2e/tests/first-frame.ts`, the recorder). In one tab, the recorder callback of an answer runs before the purge of the application goes on, so the proof comes before the render. No order between tabs is necessary.
- The rule from before this packet stays. A delete of the seed that returned `true` in any tab counts when it ended at or before the snapshot.

## Items for the approver
- One reading is not verified: a delete of the seed that returns `false` in the same tab means that the seed was already removed. This packet found no specification section or Chromium source to cite for it.
- If the reading is wrong, a `false` delete can answer before the seed is really gone. The check then accepts a render at which a cache of A was still there.
- The passing repeat runs do not check this reading. They also pass if it is wrong.
- The answer "no race" for the early render does not depend on it. That proof is a name list without the seed.
- The CI failure of test 3 was not replayed. Assume that the "was still running" defect comes again after this change, with no proof from the same tab. Then it points to a real race in the app, not to the check.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `api/tests/test_live_deadlines.py`: the new helper `_absolute_deadline_at_admission()` and the new test `test_late_handshake_and_late_hello()`.
  - `web/src/TaskDiscussion.test.tsx`: one test.
  - `e2e/tests/first-frame.ts`: `CacheDelete.failed`, the new type `CacheNames`, `FirstFrames.names`, the recorder and `cacheEvidence()`.
- CLI entry points (if any): none.

### Inputs / outputs
- Test 1: the helper wraps the admission read in `pm.live.router`. It sets the absolute deadline 0.3 seconds after `clock_timestamp()`, in the admission transaction, just before the real read. The window therefore starts at the admission.
- Test 2: the test waits until the first list request is sent. Then it purges and checks that the purge sent a second list request.
- Test 3:
  - The recorder marks a delete that failed with `failed: true`.
  - The recorder reports each name list of the application after the session end signal of its document. It reports the start at the call and the answer with its time.
  - `waitForCacheAnswers()` also waits for the answer of each name list that started.
  - `cacheEvidence()` counts the seeded cache as gone at a moment in two more cases, both in the document of the snapshot. A delete of it settled with no failure at or before that moment. Or a name list without it answered at or before that moment.
  - The defect rules stay for every other case. A name list of the snapshot that holds the seeded cache is still a defect.
- Error handling: none. These are test changes.

### Examples
```ts
// Tab two renders at T = 10. Tab one removed the seed, but reports its end at 12.
// Tab two's own delete found no cache and ended at 9, so the cache was gone at 10.
cacheEvidence(snapshotAt(10), [removing(8, 12), foundNone(8.5, 9)]); // { defects: [], missing: [] }
```

## Acceptance criteria
- AC1: `test_deadline_passed_during_hello` starts its 0.3-second absolute deadline at the admission read. `test_late_handshake_and_late_hello` shows that a handshake late by 0.35 seconds still gets the upgrade. It also shows that a `hello` after the close meets it, with the close `4001 session_ended`. Each test passes 20 times in a row under CPU load.
- AC2: The AT-87 late answer test purges only after the first list request is sent. It checks that the purge sends a second request. It passes 50 times in a row under CPU load.
- AC3: `cacheEvidence()` counts two more kinds of proof that the seeded cache was gone, both in the document of the snapshot. These are a settled delete of it that found none and a name list of the application without it. A failed delete, a later list, a list that holds the cache and proof of another document prove nothing. Synthetic controls in `leak-check.spec.ts` show each rule.
- AC4: The recorder reports only the name lists that a document asks for after its session end signal. So a list from before the seed never counts. `waitForCacheAnswers()` waits for the answer of each reported list.
- AC5: The session expiry case of `at108-first-frame.spec.ts` passes 20 times in a row on a throwaway E2E stack.
- AC6: No application code changes. The other assertions of the three tests stay.

## Security considerations
- Auth/authz impact: none. Only tests change. The tests still check the session deadline (AT-89), the purge of a hidden comment (AT-87) and the browser state after a session end (AT-108).
- Input handling or injection risk: none. The test SQL uses bound parameters.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The AT-108 check still fails on a cache of A that is there at the first render of a tab.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the Cache Storage rule accepts more evidence that the cache was gone. Each new kind of evidence is an answer of the Cache Storage in the rendering tab itself, before the render. A name list without the seed cannot hide a cache that was still there. A `false` delete can, if the unverified reading under "Items for the approver" is wrong.

## Edge cases
- Test 1: the client is so slow that the 0.3 seconds pass before it sends `hello`. The server then closes with `4001 session_ended` during the `hello` wait. The `hello` send raises `ConnectionClosed`, and the test asserts the close code and reason.
- Test 2: the purge and the first load come in the same render. The test still waits for one request before the purge.
- Test 3: a tab whose name list is already empty makes no delete. Its name list is the evidence.
- Test 3: a delete that fails reports `failed: true`. It proves nothing.

## Test guidance
- AC1 -> `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello` and `api/tests/test_live_deadlines.py::test_late_handshake_and_late_hello`, each with 20 runs under 8 busy CPU loops
- AC2 -> `web/src/TaskDiscussion.test.tsx` "AT-87: a late list answer from before a purge shows no hidden body", `--repeats 49` under 8 busy CPU loops
- AC3 -> `e2e/tests/leak-check.spec.ts` "the cache evidence sorts defects, clean evidence and missing evidence"
- AC4 -> `e2e/tests/leak-check.spec.ts` "only the name lists after the signal are reported"
- AC5 -> `e2e/tests/at108-first-frame.spec.ts` "session expiry: both tabs of A before their first frame (AT-108)", two batches of `--repeat-each 10`
- AC6 -> `git diff --stat` of the packet: no file under `api/src/` or `web/src/` other than the test file

## Decision log
- 2026-12-24: test 1 sets the deadline inside the admission transaction. A longer window only makes the race less likely. The admission read is the start of the deadline window of the server, so the test window starts there too.
- 2026-12-24: test 2 waits for the first list request, the named event of its precondition. No change to the application, because a purge before the first load is correct.
- 2026-12-24: test 3 changes the evidence rule, not the application. In 24 runs, no render showed a cache of A. Refer to `log/101-flaky-tests.md`.
- 2026-12-24: test 1 ignores `ConnectionClosed` of the `hello` send and asserts the exact close. The window cannot start at `hello`, because the server takes its deadlines from the admission read.
- 2026-12-24: the CI log shows that the "was still running" check fired. No app race was found for the early render. So the application stays unchanged.
- 2026-12-24: the new proofs count only in the document of the snapshot, so the check needs no order between tabs.
