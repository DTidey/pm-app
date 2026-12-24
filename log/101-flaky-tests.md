# Packet 101: flaky test fixes

## 2026-12-24: test 1, why the deadline goes into the admission transaction

- The old test set `absolute_expires_at = now() + 0.3 s` and then opened the WebSocket. The admission read (`_admit()` in `api/src/pm/live/router.py`) refuses an ended session with `403`, before the upgrade.
- The connection takes its idle and absolute deadlines from the admission read (packet 055). It closes at the absolute expiry with no new read (packet 059). So a deadline that the test sets after the handshake has no effect before the old deadline.
- Options:
  - A longer window, for example 2.5 seconds as in `test_absolute_deadline`. It only makes the race less likely, and the brief allows it only with a measured reason.
  - A retry of the handshake. The brief forbids retries.
  - Set the deadline in the admission transaction, just before the real read. Chosen. The window then starts at the admission, as the window of the server does.
- The helper wraps `check_session_time_left` in `pm.live.router` with `monkeypatch`. The `UPDATE` uses `clock_timestamp()`, the clock of the admission query (`_seconds_left()`), not `now()`, the start of the transaction.
- The helper imports `check_session_time_left` from `pm.auth.sessions`. mypy refuses the attribute of `pm.live.router`, because that module does not export it.
- The test still sends `hello` at once. Round 1 said that a late `hello` gives the same result. Review round 2 found that claim unsupported. Refer to the round 2 entry.

## 2026-12-24: test 2, the named event before the purge

- The test name and comment say "a purge while the first list read is in flight". The old test did not wait for that request.
- The heading "Discussion" comes from the task load. Its promise ends outside `act()`, so React can commit the heading and run the passive effects later. `findByRole` resolves on the DOM change, before those effects.
- The probe showed 0 list requests at the purge in both failed runs, and 1 in every passed run.
- The fix waits for the first request with `waitFor()` and checks the second request after the purge. This proves the precondition. A longer timeout cannot fix it, because the purge was lost, not slow.
- No application change. A purge before the first load starts needs no reload. The first load reads after the purge.

## 2026-12-24: test 3, the cache evidence of two tabs

- The CI log of E2E run 51418442564 shows the "was still running" check. Refer to the round 3 entry.
- The application purge (`purgeBrowserState()` in `web/src/api.ts`) lists the caches and deletes each one. Each `endSession()` call in `web/src/App.tsx` starts its own purge. Only the purge of the newest call renders, after that purge ends (`web/src/App.tsx:218-227`).
- At the session expiry, both tabs of A get `4001` at about the same time. Both purge. The Cache Storage runs the two deletes in order, so one returns `true` and the other `false`. Or the second tab already gets an empty name list and deletes nothing.
- `cacheEvidence()` used only the delete that returned `true`. Its `done` time is taken in the promise callback of the tab that removed the cache. That tab can run the callback after the other tab rendered. The check then says "was still running", but the Cache Storage possibly already removed the cache.
- The fix accepts two more kinds of evidence. Both are answers of the Cache Storage. Under the ordering assumption of the spec, each time comes after the real removal (superseded by the round 5 entry):
  - a delete of the seeded cache that settled with no failure, also with `false`
  - a name list of the application without the seeded cache.
- A rejected delete reported `deleted: false` before. It now also reports `failed: true`, so it proves nothing.
- A name list from before the seed holds no seed either. So the recorder reports only the name lists that a document asks for after its session end signal. The test seeds before `tabs.arm()`, so every such list comes after the seed.
- The application is not changed. The CI log (round 3) shows that the evidence check fired, not a cache of A at the render.

## 2026-12-24: the repeat runs

- `pytest-repeat` is not installed, so test 1 ran 20 times in a shell loop of separate pytest runs.
- The CPU load was 8 busy loops of `python3 -I -c 'while True: pass'`, started and stopped by their PIDs. No tool was installed.
- Test 3 ran with `--repeat-each 20` on a throwaway stack under `flock /dev/shm/pm-e2e.lock`. Temporary `P101DIAG` lines (not committed) logged the delete reports, the name lists, the snapshot times and the verdict of the old rule.

## 2026-12-24: final checks

- `make test` ran at the same time as `make e2e-dev`, so the host was under load (load average 9.3 at the end). Both passed. `test_deadline_passed_during_hello` and the AT-87 late answer test passed in these full runs.
- `make e2e-dev`: 120 passed and 11 skipped. The session expiry case and the new synthetic controls ran in it.
- The first repeat run of test 3 hit the 1,800-second limit of the Playwright container in `run_e2e.py`, during its 20th run. That is not a test failure. A second run of 5 passed, so 24 of 24 finished runs passed.

## 2026-12-24, review round 2: test 1 and the `hello` send

- Finding: the 0.3 seconds start at the admission read, but `live_client()` sends `hello` after the upgrade. A gap longer than 0.3 seconds makes the `hello` send raise `ConnectionClosed`, and the test errors.
- Measured: a probe (not committed) timed the admission read in the wrapper and the `hello` send in the client with `time.monotonic()`. Uvicorn runs in the event loop of the test, so one clock serves both. 20 runs under 8 busy CPU loops gave 0.7 to 13.0 milliseconds.
- Option (a), a window that starts at `hello`, needs the server to read the deadline again after `hello`. The server takes its deadlines from the admission read (packets 055 and 059). So (a) needs an application change, which is out of scope.
- Chosen, option (b): the test uses `dial()` and `hello()`. It ignores `ConnectionClosed` of the `hello` send only. `close_of()` then returns the close code and reason, and the test asserts `4001 session_ended`. Any other close still fails.
- Check: a temporary copy waited 0.4 seconds before `hello` and raised an error if the send did not meet the close. It passed, so the send raised `ConnectionClosed`, and the close was `4001 session_ended`.
- The 0.3-second window stays, because the measured gap is far below it.

## 2026-12-24, review round 2: test 3

- Finding: the cause of test 3 was stated without a reproduction. The spec now gives it as the most likely cause. It lists the three cases of the AT-108.39 defect and the missing evidence.
- Finding: `waitForCacheAnswers()` did not wait for the name lists. A list that answered before a render was possibly still in transit through the binding. The recorder now reports a start at the call, as for a delete. `waitForCacheAnswers()` waits until each started list has its answer.
  - Assumption: the binding calls of one page arrive in order. The delete start reports of round 6 rely on the same assumption. Then each list that a tab started before its frame is known when `waitForWatch()` returns, because it waits for the frame of each tab.
  - A list that a tab starts after its own frame can still be unknown at the wait. Such a list cannot prove an earlier render of that tab, but in theory it can prove a render of the other tab. If it is lost, the evidence of that render is weaker, never wrongly clean.
- Finding: AC4 had no control. The static page "list-before-and-after-the-signal" lists the caches before its 401 signal and again after it. The control asserts that the page listed the seed before the signal and that `frames.names` holds only the list after it.
- Check of a round 1 claim: 6 renders came before the own delete of their tab settled. Each of them had an earlier name list without the seed and an earlier settled delete. I checked all 6 in the round 1 logs. The round 1 draft said "a later purge of that tab". The data does not attribute the lists to a tab, so the draft no longer says it.
- Finding: the 20-run batch of round 1 was cut after 19 runs. Round 2 runs two complete batches of 10.

## 2026-12-24, review round 2: checks

- Test 1 on the round 2 code: 20 of 20 separate pytest runs passed under 8 busy CPU loops.
- Test 3 on the round 2 code: batch A 10 of 10 and batch B 10 of 10. Each batch ran 15.4 minutes, inside the 1,800-second limit.
- `make lint test` ran at the same time as `make e2e-dev`. Both passed. `make e2e-dev` had 121 passed, one more than round 1, which is the new AC4 control.

## 2026-12-24, review round 3: the CI log

- Hermes fetched the log of E2E run 51418442564, job 158880467562, commit `c9395f6`. The failing case logged `render of /tasks/019ae4c0-0000-7000-8000-000000000511 (live close 4001): the delete that removed the seeded cache was still running`.
- So case 2 of `cacheEvidence()` fired. The fix accepts this case when a proof of the cache removal exists (round 5: only proof of the rendering tab). The CI instance itself was not replayed. The same text came at the first frame of the expiry case and of the sign-out case, which are recorded only.
- The log shows which check fired. The timing data of round 1 supports why. The end report of the removing delete came only 1.2 to 13.1 milliseconds before the render of the other tab.

## 2026-12-24, review round 3: the early render, no app race

- Question: the round 2 data showed renders before the own delete of the tab settled. Is that a race under the packet 073 and 085 rules?
- Code: each tab runs `endSession()` twice at the expiry. Its own `4001` calls `endSession(true)` (`App.tsx:475`). The session channel message of the other tab calls `endSession(true, false)` (`App.tsx:483-486`).
- Each call raises `generation` and starts `clearBrowserState()` (`App.tsx:242`). Only the newest `purged()` passes the `generation` check (`App.tsx:218-221`). It commits the "Loading." view with `flushSync` (`App.tsx:223-227`, `App.tsx:730-731`).
- A view with data of a session waits for all purges: `purgeEnd()` in the /me apply (`App.tsx:329-331`) and in each request (`api.ts:360`).
- Data: a diagnostic batch of 10 runs tied each name list to its document. All 5 early renders came after purge 2 of the same tab ended with an empty name list. Purge 1 of that tab was still waiting for its delete, which then settled with `false`.
- Answer: no race. Round 5: this answer rests on a name list of the same tab. So it needs no order between tabs. The early render is the "Loading." hide after a whole purge of the tab. The name list of that purge held no seed.
- Single-tab case: a second purge also ends only after its own list and deletes. If its list still held the seed, it deletes the seed itself and waits. So the same order holds in one tab, under the ordering assumption of the spec. The new rule finds the proof in the same tab.
- `seedGoneBy()` got a comment with its assumption. No delete of the seed runs before the seed exists, because `purgeBrowserState()` deletes only the names of its own list.

## 2026-12-24, review round 3: checks

- Round 3 changes only a comment in `first-frame.ts`, so no new repeat run is necessary. The diagnostic batch of 10 ran on the same code plus one temporary log line, and 10 of 10 passed.
- `make lint test` ran at the same time as `make e2e-dev`. The load average was about 13.
- `scripts/eslint-config.test.mjs` timed out at 5000 milliseconds in the full Vitest run. Packet 085 records the same timeout under host load. A rerun of the file alone passed 6 of 6 at a load average of 12.3. This packet does not change ESLint or that test.
- `origin/main` moved from `275fc53` to `242af88` during the job, because another session fetched. The branch stays on `275fc53`. A two-dot diff against `origin/main` shows the new work of `main` as deletions. The three-dot diff and the validator show only the 10 files of this packet.

## 2026-12-24, review round 4: the ordering assumption and the wording

- The CI log shows that the "was still running" check fired. It does not show that the new rule passes that run. The documents now say that the fix accepts this case only with a proof that the cache was gone (round 5: of the same tab). They also say that the CI instance was not replayed.
- The ordering assumption: I found no specification section or Chromium source to cite in the sources of this job. So the spec lists it as not verified under "Items for the approver". It also says what a wrong assumption hides. The `seedGoneBy()` comment got one line that points there.
- The test plan and the PR draft no longer use review round labels. They name each run by what it measured.

## 2026-12-24, review round 4: checks

- `make lint test`: passed with no failure. The 1-minute load average was 2.91 at the start and 7.23 at the end. The ESLint test passed in the full run.
- `make e2e-dev`, first run: 120 passed and 1 failed. `manual-m2-pointer.spec.ts:160` waited 20 seconds for the "T-119 moved up." notice, and the status region stayed empty. This packet does not change that test, the board or the notices. The test passed in the three earlier runs of this packet.
- `make e2e-dev`, second run: 121 passed and 11 skipped. We recommend a follow-up for the M2 notice wait if it fails again.

## 2026-12-24, review round 5: proof of the same tab only

- Finding: the rule took proof from any tab. Every proof from another tab depends on an order of Cache Storage operations between tabs, which this packet did not verify. If that order does not hold, the check accepts a render with a cache of A.
- Change: `seedGoneBy()` takes the snapshot. A settled delete or a name list counts only when its call ID starts with `${snapshot.document}:`. The recorder builds each call ID from the document ID (`first-frame.ts`, `${documentId}:delete:` and `${documentId}:keys:`). The rule from before this packet stays: a delete that returned `true` in any tab.
- Why the same tab is enough: in one tab, the recorder attaches its callback before the application awaits the same promise. So the proof is reported before the purge of the application goes on, and before the render (`App.tsx:218-227`).
- Check on the logged data: 10 runs had lists that carried the document ID. All 20 renders of these runs had a proof of their own document. It came 1.3 to 3.5 milliseconds before the render. Only 19 of the 20 had a delete that returned `true` before the render. So the earlier rule from any tab mattered for 1 of 20 renders. The same-tab proof covers that render too.
- Still not verified: the reading of a `false` delete in the same tab as "already removed". The spec keeps it under "Items for the approver". The "no race" answer does not depend on it, because its proof is a name list.
- New synthetic controls: three cases give no clean evidence. These are a settled delete of another document, a name list of another document and a delete of another cache name. The AC4 page also feeds its real name list into `cacheEvidence()`. That list holds the seed, so the evidence stays missing.
- The changelog fragment no longer says "false defect". It states what the check accepts.
- Repeat runs with the same-document rule: the whole `at108-first-frame.spec.ts` file in three batches of `--repeat-each 7`. Each batch passed 21 of 21 cases. No run needed a wider rule.

## 2026-12-24, review round 5: checks

- `make lint test`, run 1: lint passed. pytest 5058 passed. Vitest failed `src/BoardLive.test.tsx`, "a focused Move to button keeps the focus during a held live reload and after it". The load average was 5.26 at the start and 8.10 at the end, with the AT-108 repeat runs at the same time.
- `make test`, run 2, alone: the same failure at `BoardLive.test.tsx:675`, `aria-disabled` `null` instead of `"true"`. The load average was 2.42 at the start and 5.68 at the end. So the cause is not the host load alone.
- `BoardLive.test.tsx` alone passed 71 of 71. The full Vitest suite right after run 2 passed 1360 and 4 expected fail. The build and the no-eval check passed alone.
- This packet does not change that file or the board code. The packet changes only `TaskDiscussion.test.tsx` in `web/`, and Vitest runs each file in its own environment. The same web code passed the full run in round 4. So I record the failure as a follow-up, outside the scope of this packet.
- `make e2e-dev`: 121 passed and 11 skipped.

## 2026-12-24, review round 6: AC1 test, the BoardLive failure and the `false` delete

- AC1: the new committed test `test_late_handshake_and_late_hello` covers the two claims that only probes covered before. It sleeps 0.35 seconds before `dial()`, gets the upgrade, waits for the close, then sends `hello`.
  - The test waits for the close before `hello`, so the `ConnectionClosed` of the send does not depend on timing.
  - 20 of 20 separate runs passed under 8 busy CPU loops. A copy with the old deadline before the late handshake failed with `HTTP 403`.
- The BoardLive failure (`BoardLive.test.tsx:675`, `aria-disabled` `null` instead of `"true"`):
  - Full Vitest suite with the branch version of `TaskDiscussion.test.tsx`: run 1 failed on this test. The load average was 3.48 at the start and 7.23 at the end. Run 2 passed (7.23 to 9.23).
  - Full Vitest suite with `TaskDiscussion.test.tsx` of the merge base `275fc53`: run 1 passed (8.81 to 10.49). Run 2 passed (10.49 to 10.48). The branch file was restored afterwards with `git show HEAD:...`, and `git status` was clean.
  - Two runs each do not decide it. So the test also ran alone: `vitest run src/BoardLive.test.tsx -t "a focused Move to button ..." --repeats 49` under 8 busy CPU loops. It failed with the same assertion. In that run, `TaskDiscussion.test.tsx` was not loaded at all.
  - Vitest runs here with its defaults, the `forks` pool and `isolate: true` (`web/vite.config.ts` sets no other pool). So one test file cannot leak timers, mocks or subscriptions into another file.
  - This packet does not change `BoardLive.test.tsx` or any board code from the merge base.
  - Conclusion: the failure exists without the change of this packet. It is a timing flake of that test, outside the scope of this packet. It is a follow-up.
- The `false` delete: the TypeScript `lib.dom.d.ts` in `web/node_modules` describes `CacheStorage.delete()` with MDN text. It resolves to `false` when "no Cache object is found". That supports the reading, but it is not the W3C specification text. I did not confirm a precise W3C section, so the spec keeps the "not verified" item unchanged.

## 2026-12-24, review round 6: checks

- `make lint test`: passed. pytest 5059 passed, one more than before, which is the new AC1 test. Vitest 1360 passed and 4 expected fail. The load average was 9.25 at the start and 6.74 at the end.
- `make e2e-dev`, runs 1 and 2: `manual-m4-live.spec.ts:34` failed, at two different steps. Run 3: 121 passed and 11 skipped. M4 imports no file of this packet. No e2e or application code of this packet changed after an earlier run with 121 passed. So I record M4 as a flake outside the scope of this packet.
- `make security`, `make changelog-check` and the validator passed.
