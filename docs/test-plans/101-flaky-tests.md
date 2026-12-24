# Test Plan: flaky-tests

Path: `docs/test-plans/101-flaky-tests.md`

## What changed
- `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello` sets its absolute deadline in the admission transaction, through the new helper `_absolute_deadline_at_admission()`.
- New test `test_late_handshake_and_late_hello`: a handshake 0.35 seconds late gets the upgrade. The test waits for the close, sends `hello`, gets `ConnectionClosed` and asserts `4001 session_ended` with no frame.
- The test opens the connection with `dial()` and sends `hello` itself. A `hello` send that meets the close raises `ConnectionClosed`, which the test ignores. The close code and reason then decide.
- `web/src/TaskDiscussion.test.tsx`, "AT-87: a late list answer from before a purge shows no hidden body", waits for the first list request before the purge. Then it checks that the purge sent a second request.
- `e2e/tests/first-frame.ts`:
  - The recorder marks a failed delete with `failed: true`.
  - The recorder reports the name lists of the application after the session end signal of a document. It reports the start at the call and the answer later.
  - `waitForCacheAnswers()` also waits for the answer of each name list that started.
  - `cacheEvidence()` counts a settled delete of the seeded cache and a name list without it as proof that the cache was gone. Both count only in the document of the snapshot.
- `e2e/tests/at108-first-frame.spec.ts` gives the name lists to `cacheEvidence()`.
- `e2e/tests/leak-check.spec.ts` has eleven new synthetic controls of the cache evidence and one new static-page control of the recorder.
- No application code changes. No timeout, retry, `skip`, `xfail` or `test.fixme` is added.

## Acceptance tests (06)
- AT-89 (C, 03-access-control): part. The server closes the live connection at the absolute deadline, and no frame leaves after it.
- AT-87 (C, 03-access-control): part. A hidden comment shows the placeholder, and a late answer from before a purge shows no hidden body.
- AT-108 (C, 03-access-control): part. AT-108.39, the Cache Storage of A at the first render after a session expiry.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-89 | The absolute deadline passes after a valid handshake. The close is `4001 session_ended`, and no frame leaves after the deadline | API, WebSocket | `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello` |
| AT-89 | A late handshake gets the upgrade. The deadline passes during the `hello` wait. A later `hello` meets the close `4001 session_ended` | API, WebSocket | `api/tests/test_live_deadlines.py::test_late_handshake_and_late_hello` |
| AT-87 | A purge while the first list read is in flight. The late answer shows no hidden body, and the reload shows the placeholder | Vitest | `web/src/TaskDiscussion.test.tsx` "AT-87: a late list answer from before a purge shows no hidden body" |
| AT-108 | AT-108.39: each tab of A at its first render after the session expiry holds no cache of A | Playwright | `e2e/tests/at108-first-frame.spec.ts` "session expiry: both tabs of A before their first frame (AT-108)" |
| AT-108 | The rules of the cache evidence on synthetic snapshots | Playwright | `e2e/tests/leak-check.spec.ts` "the cache evidence sorts defects, clean evidence and missing evidence" |
| AT-108 | A name list from before the signal is not reported | Playwright | `e2e/tests/leak-check.spec.ts` "only the name lists after the signal are reported" |

## Acceptance criteria coverage
- AC1: `test_deadline_passed_during_hello` and `test_late_handshake_and_late_hello`, both with `_absolute_deadline_at_admission(monkeypatch, 0.3)`. Repeat runs and the negative check are below.
- AC2: the AT-87 late answer test with `waitFor(... toHaveLength(1))` before the purge and `toHaveLength(2)` after it. Repeat run below.
- AC3: the synthetic controls in `leak-check.spec.ts`:
  - a delete that found none and ended before the render: clean
  - a name list without the seed that answered before the render: clean
  - a name list without the seed that answered after the render: defect
  - a name list that holds the seed: defect
  - a failed delete: defect
  - a name list with no answer: defect
  - a failed name list: defect
  - a snapshot name list that holds the seed, with a delete that found none before: defect
  - a settled delete of another document: defect
  - a name list without the seed of another document: defect
  - a delete of another cache name in the same document: defect.
- AC4: "only the name lists after the signal are reported". A static page lists the caches before its 401 signal and again after it. The test asserts that the page listed the seed before the signal. Then it asserts that `frames.names` holds one list, which started after the signal. That real list holds the seed. Fed into `cacheEvidence()` for the render of the same page, it gives no clean evidence.
- AC5: the session expiry case, two batches of `--repeat-each 10`, then the whole `at108-first-frame.spec.ts` file with the same-document rule in three batches of `--repeat-each 7`. Results below.
- AC6: `git diff --stat origin/main...HEAD` (from the merge base) lists only test files and packet documents.

## Adversarial cases
- Test 1: a 0.35-second delay before the handshake. Before the fix, the probe got `HTTP 403`. With the fix, the test passes.
- Test 1: a 0.4-second delay before `hello`. The `hello` send meets the close, and the test passes only on `4001 session_ended`.
- Test 3: a failed delete that settled before the render proves nothing (control "a failed delete").
- Test 3: a name list that answered after the render proves nothing (control "a later list").
- Test 3: a snapshot name list that holds the seed stays a defect, also with clean delete evidence. The control is "the name list still holds it".

## Test 1 evidence
- Probe (not committed): 20 runs that record the seconds left at the admission read, with the old 0.3-second deadline before the handshake.
  - No extra load: 72 to 184 milliseconds were gone at the admission. All 20 runs passed.
  - 8 busy CPU loops (`python3 -c 'while True: pass'`) on the 4-core host: 155 to 253 milliseconds were gone in 19 runs. Run 15 failed with `InvalidStatus: server rejected WebSocket connection: HTTP 403`.
  - A 0.35-second delay before the handshake: `HTTP 403` in its one run.
- With the deadline set at the admission read, and `hello` sent through `live_client()`:
  - 20 separate pytest runs under 8 busy CPU loops: 20 of 20 passed. `pytest-repeat` is not installed, so a shell loop ran them.
  - The same 0.35-second delay before the handshake: passed.
- The gap from the admission read to the `hello` send:
  - A probe (not committed) timed both moments with `time.monotonic()`. The server runs in the event loop of the test, so one clock serves both.
  - 20 runs under 8 busy CPU loops: 0.7 to 13.0 milliseconds. 17 of the 20 gaps were below 5 milliseconds.
  - So the 0.3-second window did not end before `hello` in these runs. The window stays at 0.3 seconds.
- With the final code, which ignores `ConnectionClosed` of the `hello` send and asserts the close:
  - A temporary copy waited 0.4 seconds before `hello`. Its `hello` send raised `ConnectionClosed`, and the test passed on `4001 session_ended`.
  - 20 separate pytest runs under 8 busy CPU loops: 20 of 20 passed.
- `test_late_handshake_and_late_hello`:
  - 20 separate pytest runs under 8 busy CPU loops: 20 of 20 passed. The load average was 6.20 at the start and 19.04 at the end.
  - Negative check: a temporary copy set the old deadline 0.3 seconds before the late handshake. It failed with `HTTP 403`.

## Test 2 evidence
- Probe (not committed): the test logged the number of list requests at the purge. `--repeats 49` (50 runs) under 8 busy CPU loops.
  - 48 runs: 1 request at the purge, passed.
  - 2 runs: 0 requests at the purge and after it. Both failed with `Unable to find an element with the text: An administrator hid this comment.`
- With the fix: 50 of 50 passed under 8 busy CPU loops (`--repeats 49`). The full file passed 71 of 71.

## Test 3 evidence
### The CI failure
- Hermes fetched the log of E2E run 51418442564, job 158880467562, on commit `c9395f6`. The failing case logged this defect at the first render:
  - `render of /tasks/019ae4c0-0000-7000-8000-000000000511 (live close 4001): the delete that removed the seeded cache was still running`
- The same run logged the same defect text at the first frame of the expiry case and of the sign-out case. The frame checks are recorded only, not asserted.
- So the "was still running" check fired. The fix accepts this case when the rendering tab itself proves that the cache was gone, by a settled delete or a name list. The CI instance itself was not replayed, and no run of this packet reproduced the failure.

### Timing of the two tabs
- 24 runs of the expiry case with a temporary timing log (not committed). The log held the delete reports, the name lists, the snapshot times and the verdict of the old rule. These runs used an earlier version of the new check, which did not yet wait for the name lists.
  - A batch of `--repeat-each 20`: 19 runs finished and passed. The runner stops the Playwright container after 1,800 seconds, so it stopped the 20th run with no test failure.
  - A batch of `--repeat-each 5`: 5 of 5 passed.
- What these 24 runs show (48 renders):
  - The old rule gave no defect, but the margin was small. Each render came 1.2 to 13.1 milliseconds after the end report of the delete that removed the cache in the other tab. A report that comes after the render gives the CI message.
  - In 6 of the 48 renders, a tab rendered 3.0 to 15.6 milliseconds before its own delete settled. Each of these 6 renders had an earlier name list without the seed and an earlier settled delete. This log does not show which tab made that list.
  - Example: tab two lists the seed at 3.3 milliseconds and starts its delete at 3.4. A name list without the seed answers at 6.6. Tab two renders at 8.4. Its delete settles with `false` at 20.0. The delete of tab one that removed the cache reported its end at 4.1.

### Repeat runs of the final check
- Two batches of `--repeat-each 10` under `flock /dev/shm/pm-e2e.lock`, one after the other:
  - first batch: 10 of 10 passed (15.4 minutes for the run)
  - second batch: 10 of 10 passed (15.4 minutes for the run).
- So 20 consecutive finished runs passed. Both batches also ran the synthetic controls and the AC4 control once, and both passed.

### The early render
- 10 more runs of the expiry case with a temporary timing log (not committed). Each name list carried the ID of its document, so each list belongs to one tab. 10 of 10 passed.
  - 5 of the 20 renders came before the own delete of their tab settled.
  - All 5 show the same order in their own tab. Purge 1 lists the seed and starts its delete. Purge 2 lists no seed and ends. The tab renders. The delete of purge 1 settles with `false`.
  - Example, with times from the first list of the tab: purge 1 lists the seed at 0.5 milliseconds and starts its delete at 0.5. Purge 2 lists no seed at 0.6. The tab renders at 2.1. The delete settles with `false` at 5.0.
  - The spec, "Test 3: the early render of a tab", gives the code path with file and line.
- These 10 runs used a rule that also took proof of another tab.
- The same log, checked again for proof of the same document only. All 20 renders had such proof, 1.3 to 3.5 milliseconds before the render. Only 19 of the 20 had a delete that returned `true` before the render.

### Repeat runs with the same-document rule
- The whole `at108-first-frame.spec.ts` file holds the sign-out, account switch and session expiry cases. It ran in three batches of `--repeat-each 7` under `flock /dev/shm/pm-e2e.lock`, one after the other.
  - first batch: 21 of 21 passed (12.2 minutes for the run)
  - second batch: 21 of 21 passed (12.2 minutes for the run)
  - third batch: 21 of 21 passed (11.9 minutes for the run).
- So the file passed 21 times in a row, with each of its three cases. Each batch also ran the synthetic controls and the AC4 control once, and both passed.
- The reading of a `false` delete as "already removed" is not verified. The repeat runs do not check it. Refer to the spec, "Items for the approver".

## Timeouts
- No timeout, delay or limit was raised in this packet.
