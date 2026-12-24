## Summary

- Spec: `docs/specs/101-flaky-tests.md`
- Test plan: `docs/test-plans/101-flaky-tests.md`
- PR draft: `.ai/pr-description/101-flaky-tests.md`
- David, PM-297 A: three tests failed now and then with no code change. No application code changes.
- Test 1, `test_deadline_passed_during_hello`: the 0.3-second absolute deadline started before the handshake. A handshake that was slower than 0.3 seconds under load got `403`. A probe reproduced it. The deadline now starts at the admission read. A `hello` that meets the close passes only on `4001 session_ended`.
- Test 2, the AT-87 late list answer test: the purge can come before the first list request, and then no listener hears it. A probe reproduced it. The test now waits for that request.
- Test 3, the AT-108 session expiry case: the CI log of run 51418442564 (job 158880467562, `c9395f6`) shows the "was still running" check. Both tabs delete the shared seeded cache, and the old rule trusted only the end report of the delete that returned `true`. That report can arrive after the other tab rendered. The check now also accepts a settled delete and a name list of the application in the rendering tab. The CI instance itself was not replayed.

## Changes

- `api/tests/test_live_deadlines.py`:
  - the new helper `_absolute_deadline_at_admission()` sets the deadline with `clock_timestamp()` in the admission transaction, just before the real read
  - the test sends `hello` itself. It ignores `ConnectionClosed` of that send only, and asserts the close code and reason.
  - the new test `test_late_handshake_and_late_hello`: a handshake 0.35 seconds late gets the upgrade, and a `hello` after the close meets `4001 session_ended`.
- `web/src/TaskDiscussion.test.tsx`: the AT-87 late list answer test waits for the first list request before the purge. It checks the second request after the purge.
- `e2e/tests/first-frame.ts`:
  - a failed delete reports `failed: true`
  - the recorder reports the name lists of the application after the session end signal of a document (`FirstFrames.names`). It reports the start at the call and the answer later.
  - `waitForCacheAnswers()` also waits for the answer of each name list that started
  - `cacheEvidence()` takes the name lists as an optional third argument. A settled delete of the seeded cache, or a name list without it, at or before a snapshot proves that the cache was gone. Both count only when the document of the snapshot got them.
  - a comment at `seedGoneBy()` names the three proofs and the unverified reading of a `false` delete.
- `e2e/tests/at108-first-frame.spec.ts`: passes the name lists to `waitForCacheAnswers()` and `cacheEvidence()`.
- `e2e/tests/leak-check.spec.ts`: eleven new synthetic controls of the cache evidence, and the static-page control "only the name lists after the signal are reported". That control also feeds its real name list into `cacheEvidence()`.
- Packet documents: spec, test plan, this draft, `log/101-flaky-tests.md` and the changelog fragment.

## Tests

- Test 1:
  - Before the fix, a probe got the CI error `HTTP 403` in 1 of 20 runs under 8 busy CPU loops.
  - The gap from the admission read to the `hello` send was 0.7 to 13.0 milliseconds in 20 runs under the same load.
  - A copy that waited 0.4 seconds before `hello` passed on `4001 session_ended`.
  - With the deadline at the admission read only: 20 of 20 separate pytest runs passed under 8 busy CPU loops. With the final code: 20 of 20 passed under the same load.
  - `test_late_handshake_and_late_hello`: 20 of 20 passed under 8 busy CPU loops. A copy with the old deadline failed with `HTTP 403`.
- Test 2: 50 of 50 runs passed under 8 busy CPU loops (`--repeats 49`). Before the fix, 2 of 50 failed with the CI message. Both failed runs had 0 list requests at the purge. The full file passed 71 of 71.
- Test 3:
  - 24 runs with a timing log, on an earlier version of the new check: 24 of 24 finished runs passed. These were 19 of a `--repeat-each 20` batch that the 1,800-second container limit cut, then 5 of 5. The old rule also passed all 24.
  - In these runs, each render came only 1.2 to 13.1 milliseconds after one report. That report is the end of the delete that removed the cache in the other tab.
  - The check that also took proof of another tab, two batches of `--repeat-each 10`: 10 of 10 and 10 of 10 passed. So 20 consecutive finished runs passed. The synthetic controls and the AC4 control passed in both batches.
  - 10 more runs with a timing log that tied each name list to its tab: 10 of 10 passed. They answer the early render question below.
  - In that log, all 20 renders had a proof of their own document, 1.3 to 3.5 milliseconds before the render.
  - The same-document rule, the whole `at108-first-frame.spec.ts` file in three batches of `--repeat-each 7`: 21 of 21, 21 of 21 and 21 of 21 cases passed. So the file passed 21 times in a row. The controls passed in each batch.
- AT-89, AT-87 and AT-108 (C) stay covered. The test plan maps each test.

## Acceptance criteria

- [x] AC1: `test_deadline_passed_during_hello` starts its 0.3-second absolute deadline at the admission read. `test_late_handshake_and_late_hello` shows that a handshake late by 0.35 seconds still gets the upgrade. It also shows that a `hello` after the close meets it, with the close `4001 session_ended`. Each test passes 20 times in a row under CPU load.
- [x] AC2: The AT-87 late answer test purges only after the first list request is sent. It checks that the purge sends a second request. It passes 50 times in a row under CPU load.
- [x] AC3: `cacheEvidence()` counts two more kinds of proof that the seeded cache was gone, both in the document of the snapshot. These are a settled delete of it that found none and a name list of the application without it. A failed delete, a later list, a list that holds the cache and proof of another document prove nothing. Synthetic controls in `leak-check.spec.ts` show each rule.
- [x] AC4: The recorder reports only the name lists that a document asks for after its session end signal. So a list from before the seed never counts. `waitForCacheAnswers()` waits for the answer of each reported list.
- [x] AC5: The session expiry case of `at108-first-frame.spec.ts` passes 20 times in a row on a throwaway E2E stack.
- [x] AC6: No application code changes. The other assertions of the three tests stay.

## Security review

- Only tests change. No application code, route, migration, setting or dependency changes.
- The tests still check the session deadline (AT-89), the purge of a hidden comment (AT-87) and the browser state after a session end (AT-108).
- The new cache evidence is an answer of the Cache Storage in the rendering tab itself, before the render. A name list without the seed cannot hide a cache of A. A `false` delete can, if the unverified reading under "Items for the approver" is wrong.
- The test SQL uses bound parameters. No secret.

## Items for the approver

- Test 3, the CI failure was not replayed. Assume that the "was still running" defect comes again after this change, with no proof from the same tab. Then it points to a real race in the app, not to the check.
- Test 3, the CI failure: the CI log of E2E run 51418442564 (job 158880467562, commit `c9395f6`) shows the defect `render of /tasks/019ae4c0-0000-7000-8000-000000000511 (live close 4001): the delete that removed the seeded cache was still running`.
  - The fix accepts this case when the rendering tab itself proves that the cache was gone, by a settled delete or a name list.
  - The CI instance itself was not replayed. The log does not show that such a proof existed in that run.
  - The same text came at the first frame of the expiry and sign-out cases, which are recorded only.
- `cacheEvidence()` still gives the other two defects. These are a removing delete that "started after this moment" and a snapshot list that holds the seed.
- Test 3 changes a shared check. `cacheEvidence()` and the recorder also serve the sign-out and account switch cases of `at108-first-frame.spec.ts` and the leak check.
- The new evidence counts only in the document of the snapshot, so it needs no order between tabs. The rule from before this packet stays: a delete that returned `true` in any tab.
- Test 3, not verified: the check reads a delete of the seed that returns `false` in the same tab as "already removed". This packet found no specification section or Chromium source to cite for it.
  - If the reading is wrong, a `false` delete can answer before the seed is really gone. The check then accepts a render with a cache of A.
  - The passing repeat runs do not check the reading. They also pass if it is wrong.
- Test 3, the app race question: no race was found. Some renders came before the own delete of the tab settled.
  - Each tab runs two purges at the expiry: its own `4001` (`App.tsx:475`) and the channel message of the other tab (`App.tsx:483-486`).
  - Only the newest purge renders, after it ends (`App.tsx:218-227`). That render is the "Loading." hide, with no data of A (`App.tsx:730-731`).
  - Views with data wait for every purge (`App.tsx:329-331`, `api.ts:360`).
  - Data: 10 runs tied each name list to its tab. All 5 early renders came after purge 2 of the same tab ended. Its name list held no seed. This proof does not depend on the unverified reading.

## Not in this PR (Follow-ups)

- Packet 052 lists other tests that set a short session deadline before their setup, for example `test_live_hello_wait.py::test_deadline_during_hello_wait` (0.8 seconds) and `test_live_cancel.py::test_timer_read_is_bounded`. They did not fail in the runs of this packet. The helper of this packet can serve them in a later packet.
- `manual-m2-pointer.spec.ts:160` (M2, AT-31.2) failed once in a `make e2e-dev` run of this packet. The move notice did not show. It passed on the rerun. It is outside the scope of this packet.
- `src/BoardLive.test.tsx`, "a focused Move to button keeps the focus during a held live reload and after it", fails now and then. It failed alone under CPU load, with no file of this packet loaded. It is a timing flake outside the scope of this packet.
- `manual-m4-live.spec.ts:34` (M4) failed in two `make e2e-dev` runs of this packet, at two different steps. It passed on the third run. It is outside the scope of this packet.

## Checks

The checks ran on the final branch. The branch starts at `275fc53`. `origin/main` moved during the job. The validator diffs from the merge base.

- `make lint`: passed.
- `make test`: passed. pytest 5059 passed (28 minutes). Vitest 1360 passed and 4 expected fail, in 63 files. The web build and the no-eval check passed. The 1-minute load average was 9.25 at the start and 6.74 at the end.
- Two earlier `make test` runs of this packet failed on one test in `src/BoardLive.test.tsx`. It is "a focused Move to button keeps the focus during a held live reload and after it". Evidence that this packet does not cause it:
  - full Vitest suite with the branch version of `TaskDiscussion.test.tsx`: run 1 failed on that test (load 3.48 to 7.23). Run 2 passed (7.23 to 9.23).
  - full Vitest suite with `TaskDiscussion.test.tsx` of the merge base: run 1 passed (8.81 to 10.49), run 2 passed (10.49 to 10.48)
  - that test alone, `--repeats 49` under 8 busy CPU loops, with no other test file loaded: it failed with the same assertion (`BoardLive.test.tsx:675`)
  - Vitest runs each file in its own process (`forks` pool, `isolate: true`), so one file cannot leak state into another.
- `make security`: passed. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and in `e2e/`.
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`:
  - runs 1 and 2: 120 passed, 1 failed and 11 skipped. Both failures were in `manual-m4-live.spec.ts:34` (M4, AT-31.7, AT-136.9), at two different steps. Run 1 failed a deep equality in step 4. In run 2, a moved card did not show in "To Do" within 20 seconds.
  - run 3: 121 passed and 11 skipped (10.9 minutes). The cleanup of each run reported that nothing of the run remained.
  - M4 imports no file that this packet changes. The last change of e2e or application code in this packet came before an earlier `make e2e-dev` run with 121 passed.
- Earlier `make e2e-dev` run of this packet: `manual-m2-pointer.spec.ts:160` (M2, AT-31.2) failed once. The "T-119 moved up." notice did not show within 20 seconds. It passed on the rerun. This packet does not change that test, the board or the notices.
- `.github/scripts/validate_pr.py` with a fake event (base the merge base with `origin/main`, head `HEAD`): passed.
