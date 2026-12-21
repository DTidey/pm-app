# Test Plan: at108-first-frame-tests

Path: `docs/test-plans/071-at108-first-frame-tests.md`

## What changed
- `e2e/tests/first-frame.ts` (new): the recorder of the `start`, `signal`, `render` and `frame` snapshots. It also holds the checks of the history state, the storage and the Cache Storage.
- `e2e/tests/at108-first-frame.spec.ts` (new): three Playwright cases and three companion cases that are expected to fail.
- `web/src/AppFirstRender.test.tsx` (new): Vitest tests of the purge order.
- `e2e/tests/leak-check.spec.ts`: ten negative controls of the first-render snapshot and the cache evidence.
- `tests/test_e2e_at108.py`: the new spec file joins `CASES` and `LIVE_CASES`.
- No application code changes.

## Acceptance tests (06)
The ten cases of DEC-50.21, row 3, from `docs/acceptance/increment-2-catalogue.md`. "Result" is the result of the run of 2026-12-20 on this branch.

| Case | What the case asks | Test | Result |
|---|---|---|---|
| AT-108.1 | Tab one clears the signed-in state before it renders | Playwright "sign-out: tab one before its first render, tab two before its first frame (AT-108)", step "AT-108.1". Vitest "AT-108.1: the own sign-out clears storage and history state before the first render" | History state and storage: Pass. Cache Storage: Fail, expected-fail case "AT-108.1, AT-108.35: ... (sign-out)" |
| AT-108.19 | The history state of each background tab holds no data of A before its first frame (sign-out) | Playwright sign-out case, step "AT-108.19, AT-108.35, AT-108.36". Vitest "AT-108.19, AT-108.36: ..." | Pass |
| AT-108.21 | The same, for the account switch | Playwright "account switch: both tabs of A before their first frame (AT-108)". Vitest "AT-108.21, AT-108.24, AT-108.38, AT-108.40: ..." | Pass |
| AT-108.24 | The same, for the session expiry | Playwright "session expiry: both tabs of A before their first frame (AT-108)". Vitest 4001 case | Pass |
| AT-108.35 | Each background tab clears its cached pages before it renders anything (sign-out) | Expected-fail case "AT-108.1, AT-108.35: ... (sign-out)". Vitest `test.fails` case | Fail (known, application) |
| AT-108.36 | Each background tab clears its stored query data before it renders anything (sign-out) | Playwright sign-out case. Vitest session channel case | Pass |
| AT-108.37 | Cached pages, account switch | Expected-fail case "AT-108.37: ... (switch)". Vitest `test.fails` case | Fail (known, application) |
| AT-108.38 | Stored query data, account switch | Playwright account switch case. Vitest 4001 case | Pass |
| AT-108.39 | Cached pages, session expiry | Expected-fail case "AT-108.39: ... (expiry)". Vitest `test.fails` case | Fail (known, application) |
| AT-108.40 | Stored query data, session expiry | Playwright session expiry case. Vitest 4001 case | Pass |

## How each moment is observed
- `signal`: the recorder adds its listener in the constructor of `BroadcastChannel` and `WebSocket`. It adds its handler to the fetch promise before the application awaits it. So the snapshot shows the state before the purge.
- `render`: inside the first wrapped DOM write to a node of the document after the signal, before the write runs. The wrappers cover the node, element, character data and style write methods, the markup and text setters, and the form field setters.
- A MutationObserver finds a change that no wrapper covers. Then the `render` snapshot has the source `observer`, and `expectWrittenRender()` fails the case.
- `frame`: a `requestAnimationFrame` callback after the signal. It runs before the paint of that frame.
- Cache Storage: a name in the list read at the moment proves that the cache was there. The clear counts only when a delete of the cache ended at or before the moment.
- Vitest: the test wraps `Storage.prototype.clear`, `History.prototype.replaceState` and the DOM methods that React calls, so the order is the call order.

## Acceptance criteria coverage
- AC1: `expectStateBeforePurge()` in each Playwright case. It runs `storageProblems()` and `historyProblems()` on the `signal` snapshot and expects the seed and the history state of A. It does not check the shared cache, because another tab can delete it first.
- AC1, cache evidence: the two "a storage clear after the first DOM write fails the first-render check" controls in `e2e/tests/leak-check.spec.ts`. Each static page seeds a cache before the signal. `cacheEvidence()` must report it as a defect at the first render.
- AC2: the Playwright sign-out case and the Vitest cases "AT-108.1" and "AT-108.19, AT-108.36".
- AC3: the Playwright account switch case and the Vitest 4001 case.
- AC4: the Playwright session expiry case and the Vitest 4001 case.
- AC5: `web/src/AppFirstRender.test.tsx`, three order cases, five negative controls ("the order check refuses ...") and the held-answers check.
- AC6: `knownCacheFailure()` declares three `test.fail` cases in Playwright. Only observed defects of `cacheEvidence()` feed them. Missing evidence fails the main case as inconclusive, so the companion case is then skipped. `test.fails` marks the Vitest Cache Storage case. Both pass while the application renders first. Both fail when the application gets the fix, so the mark must go then.
- AC7: `tests/test_e2e_at108.py` (`test_at108_project`, `test_each_case_checks_frames_addresses_and_caching`, `test_focus_check_only_for_focus_cases`, `test_every_live_case_records_and_checks_its_frames`, `test_each_case_checks_history_writes` and `test_round3_hold_query_phases_and_account`).
- AC8: `e2e/tests/leak-check.spec.ts` on static pages. Each page seeds the storage and a history state, gets a `401` answer, then writes and clears:
  - a clear in a microtask after the write: the check finds the seed and the state
  - a clear in the same task after the write, as a layout effect does: the check finds them
  - a clear before the write: the check passes
  - an unwrapped style change first: the `render` snapshot has the source `observer`
  - a render with the stale state, then a clear and a navigation in the same task. The cache lookup never answers. The old render is still reported, and `navigationRenderProblems()` finds the seed. The new document alone is clean.
  - round 6: the same page gives missing cache evidence, not a defect
  - round 6: a cache delete that ends before the render, then a navigation with no name list: clean evidence
  - round 6: synthetic snapshots and delete reports: each kind of defect, clean and missing evidence.

## Edge cases
- From spec:
  - Round 6: a document deletes the cache, renders and navigates before its name list answers. The delete report gives clean evidence. With no list and no delete report, the evidence is missing, not a defect.
  - Tab one hears of its own sign-out first through the session channel: the check accepts any first signal. The live case has no cache control. The static-page controls of `leak-check.spec.ts` give the cache evidence.
  - The signed-out page is a new document: the check reads its `start` snapshot.
  - Tab one goes to the signed-out page with no render in the old document: the case still passes on the `start` snapshot. An old render before that start is checked when it exists.
  - B is signed in in a third tab during the switch. Both tabs of A still hold no state at their first render and frame.
  - No in-page read during the expiry wait.
- Additional adversarial cases:
  - The Vitest order check refuses five wrong orders:
    - a render before every purge step
    - a render before the history purge
    - a missing sessionStorage purge
    - a history write before the render
    - a run with no render.
  - The `signal` snapshot of each Playwright case is a live negative control. The same checks must find the seed and the history state of A there.
  - A missing `signal`, `render` or `frame` snapshot fails the case. A check over no snapshot proves nothing.
  - The Vitest check "with held Cache Storage answers, a 4001 close records a render and a cache delete" is unmarked. It fails when either event is missing.
  - The Vitest `test.fails` case reads only the order of that check. With no such order, it is skipped. Unmarked, it fails with "the cache delete before the first render: expected 59 to be less than 3".
  - Round 7: a failed cache name list is missing evidence, never a cache name. The control "a failed cache lookup is missing evidence, not a cache defect" proves it on a static page. A synthetic control shows that only a delete report resolves it.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest tests/test_e2e_at108.py -q
npm --prefix web test -- src/AppFirstRender.test.tsx
flock /dev/shm/pm-e2e.lock make e2e-dev
```
