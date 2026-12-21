## Summary
- Packet 071 adds the test packet of DEC-50.9 (answers A and D) and DEC-50.21, row 3. It adds test code and harness helpers only. No application code changes.
- Spec: `docs/specs/071-at108-first-frame-tests.md`. Test plan: `docs/test-plans/071-at108-first-frame-tests.md`.
- A new recorder reads the history state, localStorage, sessionStorage and the Cache Storage of each tab after a session end. It reads them at three moments:
  - when the tab learns of the end
  - at its first render
  - at its first frame.
- Each read happens before the paint.
- Result for the ten cases:
  - Pass: AT-108.19, AT-108.21, AT-108.24, AT-108.36, AT-108.38 and AT-108.40. AT-108.1 passes for the history state and the storage.
  - Fail (application, known): the Cache Storage of A is still there at the first render after a sign-out, an account switch and an expiry. In the switch and expiry cases it is still there at the first frame too. This affects AT-108.1, AT-108.35, AT-108.37 and AT-108.39. The tests for these parts are expected to fail, with the case IDs in the titles.

## Changes
- `e2e/tests/first-frame.ts` (new): the recorder and its checks. It wraps `fetch`, `WebSocket`, `BroadcastChannel` and `CacheStorage.prototype.delete` in the test browser. So it finds the moment of the session end and the end time of each cache delete.
- `e2e/tests/at108-first-frame.spec.ts` (new): the sign-out, account switch and session expiry cases, and three companion `test.fail` cases for the Cache Storage.
- `web/src/AppFirstRender.test.tsx` (new): the order of the purge steps and the first change of the document. It has five negative controls and one `test.fails` case for the Cache Storage. Round 7: an unmarked check requires a render and a cache delete. The `test.fails` case reads only that validated order.
- `e2e/tests/leak-check.spec.ts`: four negative controls of the first-render snapshot. A clear after the first DOM write, in a microtask or in the same task, must fail the check.
- Review round 4: the sign-out case no longer needs a render of the old document in tab one. It waits for the start of the signed-out page. An old render before that start is checked when it exists.
- Review round 4: the cache control at the signal of tab one was racy, because tab two can delete the shared seed first. The static-page controls in `leak-check.spec.ts` now hold the cache control.
- Review round 5: the recorder reports each snapshot at once, before any await. The Cache Storage name list follows in a second report. A new control renders with stale state, then navigates while the cache lookup is still open. The old render is still reported, and the check fails on it.
- Review round 6: `cacheEvidence()` sorts the Cache Storage evidence into defects, clean evidence and missing evidence. Only observed defects feed the three expected-fail cases. Missing evidence fails the main case as inconclusive. The recorder reports the start and the end of each cache delete. The stalled lookup of the controls is now part of the one recorder script.
- Review round 7: a failed cache name list is now a lookup error, apart from the cache names. `cacheEvidence()` treats it as missing evidence unless a delete report resolves the snapshot. Two new controls cover it.
- `tests/test_e2e_at108.py`: the new spec file joins `CASES` and `LIVE_CASES`.
- `docs/changelog/unreleased/071-at108-first-frame-tests.md` and `log/071-at108-first-frame-tests.md` (new).

## Tests
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 98 passed, 11 skipped (the existing packet 063 `test.fixme` cases), PASSED.
  - The three companion cases failed as expected.
  - The ten first-render and cache evidence controls in `leak-check.spec.ts` passed.
- `npm --prefix web test -- src/AppFirstRender.test.tsx`: 9 passed, 1 expected fail.
- `tests/test_e2e_at108.py` and `tests/test_e2e_runner.py`: pass.

## Not in this PR (Follow-ups)
- An application fix: `clearBrowserState()` in `web/src/api.ts` deletes the Cache Storage caches asynchronously, and `web/src/App.tsx` sets the loading view before the delete ends. A code packet must make the tab wait for the delete before it renders, or David decides a deferral with the four DEC-37.2 fields. When the fix lands, the four expected-fail marks must go.
- A docs packet records the results of the ten cases in the run record (the catalogue stays unchanged, DEC-50.13).
- The observer of `e2e/tests/first-frame.ts` misses a write with no mutation record, for example `setRangeText()` on a connected text area. The Vitest recorder of `web/src/AppFirstRender.test.tsx` does not record React text writes through `nodeValue` or `textContent`.
- The expiry case leaves tab two focused during the expiry. A later round must focus a third document before the idle wait, so both tabs are background tabs.
- Packet 070, not this packet: the hidden-purge step of `e2e/tests/purge-invalidation.spec.ts` can count the normal subscription refresh as a purge read. The socket recorder adds to `confirmed` before it forwards the acknowledgement.
- The sign-out companion case pools AT-108.1 and AT-108.35. One expected failure covers both tabs. A later round can split it into one case for each tab.
- Open risk: the application stores nothing in the Cache Storage today, so only the seeded test entry is exposed. The gap matters when a packet stores pages there.

## Checks
- [x] AC1: `e2e/tests/first-frame.ts` records the `start`, `signal`, `render` and `frame` snapshots of each tab and the end time of each Cache Storage delete. A negative control in each case shows that the same checks find the seeded state of A in the `signal` snapshot.
- [x] AC2: The sign-out case checks tab one before its first render after the sign-out (AT-108.1). It also checks tab two before its first render and at its first frame (AT-108.19, AT-108.35, AT-108.36).
- [x] AC3: B signs in in a third tab. The account switch case checks both tabs of A before their first render and at their first frame (AT-108.21, AT-108.37, AT-108.38).
- [x] AC4: The session expiry case checks both tabs of A before their first render and at their first frame (AT-108.24, AT-108.39, AT-108.40).
- [x] AC5: Vitest tests show the order of the purge steps and the first change of the document. They cover the own sign-out, a session channel message and a 4001 live close. Negative controls show that the order check finds a wrong order.
- [x] AC6: A check that fails because of the application is a separate test that is expected to fail. Its title names the case IDs. The packet changes no application code.
- [x] AC7: `tests/test_e2e_at108.py` lists the new spec file as an AT-108 case file and as a live case file. The new file passes the existing checks of these lists.
- [x] AC8: The `render` snapshot comes from inside the first wrapped DOM write after the signal. A clear after that write, in a microtask or in the same task, fails the check. A first change through an unwrapped method fails the case.
- [x] Security review: tests only, no meaningful security impact. The run finds a real Cache Storage gap, recorded under Follow-ups.
- [x] `make lint`, `make test`, `make security`, `make changelog-check` and `flock /dev/shm/pm-e2e.lock make e2e-dev` pass.
