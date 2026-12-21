# AT-108 history state and storage before the first frame (tests)

**Spec file:** `docs/specs/071-at108-first-frame-tests.md`  
**Spec slug:** at108-first-frame-tests  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-20

## Problem statement
- AC-29 and DEC-29.5 (C) cover sign-out and account switch. The client clears the history state, the cached pages and the stored query data before it renders anything.
- The AT-108 browser tests check the history state and the storage after the signed-out view shows. They do not check the state before the first render or frame.
- The catalogue run therefore records ten cases as Gap: AT-108.1, AT-108.19, AT-108.21, AT-108.24 and AT-108.35 to AT-108.40 (review record, section 8, item 4).
- David answered item 4 on 2026-12-20 with A and D (DEC-50.9, DEC-50.21 row 3):
  - A: a test packet records the history state and the storage at the first frame of each background tab.
  - D: a test observes the storage of tab one before its first render after the sign-out (AT-108.1).
- Goal: tests that close these ten cases with evidence. The packet adds test code and harness helpers only. It does not change the application.
- Expected outcome: each case has a test with a result. A case that fails because of the application gets a test that is expected to fail, with the case ID.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-108 | C | docs/requirements/03-access-control.md, docs/requirements/06-delivery-and-acceptance.md | Tests for AT-108.1, AT-108.19, AT-108.21, AT-108.24 and AT-108.35 to AT-108.40 of the Increment 2 catalogue |
| AC-29 | C | docs/requirements/03-access-control.md, section 2.9, rule 7 | Checks the clear of the history state, the Cache Storage and the browser storage before the first render and frame |
| DEC-29.5 | C | docs/requirements/07-decision-register.md | The same rule, from the decision register and ARCHITECTURE.md, section 6.6 |
| DEC-50.9 | C | docs/requirements/07-decision-register.md, section 5.30 | Implements answers A and D of review item 4 |
| DEC-50.21, row 3 | C | docs/requirements/07-decision-register.md, section 5.30 | The test packet of row 3 |
| DEC-38 | C | docs/requirements/07-decision-register.md | The browser tests use Playwright with Chromium |

The packet changes no requirement, no marker, no decision and no application code.

## Scope
In scope:
- `e2e/tests/first-frame.ts` (new): a recorder in every document of a browser context. It takes a snapshot of the history state, localStorage, sessionStorage and the Cache Storage names at four moments:
  - `start`: the start of each document, before any script of the page.
  - `signal`: the moment that the tab learns of the session end, before the handler of the application runs.
  - `render`: the first write to the document after the signal. The recorder wraps the DOM write methods and setters. It takes this snapshot inside the first write, before the write runs.
  - `frame`: the first animation frame after the signal, before its paint.
- The recorder also reports the end time of each Cache Storage delete of the application.
- `e2e/tests/at108-first-frame.spec.ts` (new): three Playwright cases and three companion cases that are expected to fail.
- `web/src/AppFirstRender.test.tsx` (new): Vitest tests of the order of the purge steps and the first change of the document.
- `e2e/tests/leak-check.spec.ts`: ten negative controls of the first-render snapshot and the cache evidence, on static pages and synthetic data.
- `tests/test_e2e_at108.py`: the new spec file joins the lists of AT-108 case files and live case files.
- The packet files: this spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A fix of the application. Refer to "Follow-ups".
- A change of the existing AT-108 specs, the Playwright configuration or the shared helpers.
- A change of the catalogue, the run record, the requirement documents or the decision register.
- Other browsers than Chromium (OI-16).

## Assumptions
- "Cached pages" in AC-29 is the Cache Storage of the origin. The application keeps no other page cache. API answers use `Cache-Control: no-store`, and other AT-108 cases cover the back-forward cache.
- "Stored query data" is localStorage and sessionStorage. The application stores the board column choice of packet 047 there.
- "Renders anything" is the first write to the document after the tab learns of the session end.
- A MutationObserver callback runs too late for this snapshot. React layout effects and microtasks run after the write and before the callback. The observer only finds changes that no wrapper covers. Such a change fails the case.
- Headless Chromium shows every tab as visible (packet 034 probe). A background tab therefore paints frames before it learns of the end. A hidden tab in a browser of a person paints none. The "first frame" of a background tab is its first animation frame after it learns of the end.
- A tab learns of the end through one of these signals:
  - the answer of `POST /auth/logout`
  - a `401` answer
  - a message on the session channel of another tab
  - a live close with a 4xxx code.
- The first signal of a document starts its watch.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `e2e/tests/first-frame.ts`: `recordFirstFrames()`, `waitForWatch()`, `firstWatch()`, `historyProblems()`, `storageProblems()`, `cacheEvidence()` and `expectStateBeforePurge()`.
  - No application module changes.
- CLI entry points (if any):
  - None. `make e2e-dev` runs the new Playwright file in the existing `at108` project. `make test` runs the new Vitest file.

### Inputs / outputs
- Inputs: the throwaway e2e stack, the synthetic Dex users `owner`, `contributor` and `viewer`, and seeded entries in localStorage, sessionStorage and the Cache Storage (`pm-e2e-034-seed`).
- Outputs: pass or fail of each check, and a log line with the Cache Storage problems of each case.
- Error handling:
  - A missing signal, render or frame snapshot fails the case. A check over no snapshot proves nothing.
  - The Cache Storage name list answers asynchronously. A name in the list proves that the cache was still there.
  - Round 6: `cacheEvidence()` sorts the evidence of each snapshot into defects, clean evidence and missing evidence.
  - A defect is a seed in the list, or a delete of the seed that started after the snapshot or ended after it.
  - Clean evidence is a delete of the seed that ended at or before the snapshot.
  - Missing evidence fails the main case as inconclusive. Only defects feed the expected-fail cases.

### Examples
```ts
const frames = await recordFirstFrames(context);
const watch = firstWatch(frames.of(two), mark, "tab two");
expect(historyProblems(watch.frame)).toEqual([]);
expect([watch.render, watch.frame].flatMap(storageProblems)).toEqual([]);
```

## Acceptance criteria
- AC1: `e2e/tests/first-frame.ts` records the `start`, `signal`, `render` and `frame` snapshots of each tab and the end time of each Cache Storage delete. A negative control in each case shows that the same checks find the seeded state of A in the `signal` snapshot.
- AC2: The sign-out case checks tab one before its first render after the sign-out (AT-108.1). It also checks tab two before its first render and at its first frame (AT-108.19, AT-108.35, AT-108.36).
- AC3: B signs in in a third tab. The account switch case checks both tabs of A before their first render and at their first frame (AT-108.21, AT-108.37, AT-108.38).
- AC4: The session expiry case checks both tabs of A before their first render and at their first frame (AT-108.24, AT-108.39, AT-108.40).
- AC5: Vitest tests show the order of the purge steps and the first change of the document. They cover the own sign-out, a session channel message and a 4001 live close. Negative controls show that the order check finds a wrong order.
- AC6: A check that fails because of the application is a separate test that is expected to fail. Its title names the case IDs. The packet changes no application code.
- AC7: `tests/test_e2e_at108.py` lists the new spec file as an AT-108 case file and as a live case file. The new file passes the existing checks of these lists.
- AC8: The `render` snapshot comes from inside the first wrapped DOM write after the signal. A clear after that write, in a microtask or in the same task, fails the check. A first change through an unwrapped method fails the case.

## Security considerations
- Auth/authz impact: none. The packet adds tests only.
- Input handling or injection risk: none. The recorder reads browser state in the throwaway test browser.
- Secrets or credential handling: the tests use the public, development-only Dex users of README "Synthetic users". The recorder never reads cookies or the CSRF token.
- Data exposure or privacy impact: none. The test finds a real gap. After a sign-out, an account switch or an expiry, the Cache Storage of A is still there when the tab renders. The application stores nothing in the Cache Storage today, so only the seeded test entry is exposed. Refer to "Follow-ups".
- File system access impact: none.
- Network or external service impact: none. The tests run against the throwaway e2e stack.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: the recorder replaces `window.fetch`, `WebSocket`, `BroadcastChannel` and `CacheStorage.prototype.delete` in the test browser only. Each replacement calls the original and adds a listener.

## Edge cases
- Tab one can hear of its own sign-out first through the session channel. Tab two gets its 4001 close and posts the signal before tab one handles its logout answer. The first signal starts the watch.
- The signed-out page of the API is a new document. Its `start` snapshot is the state before its first render.
- Tab one can go to the signed-out page with no render in the old document. The test then checks only the `start` snapshot. A render of the old document before that start is optional. If it exists, it must hold no state of A.
- In the account switch, B is signed in in a third tab of the same browser. The tabs of A must still hold no history state and no storage at their first render and frame.
- The expiry case uses no in-page read during the wait. A `401` of the test itself starts the watch of a tab.

## Test guidance
- AC1 -> `e2e/tests/at108-first-frame.spec.ts`, every case, `expectStateBeforePurge()`
- AC2 -> "sign-out: tab one before its first render, tab two before its first frame (AT-108)"
- AC3 -> "account switch: both tabs of A before their first frame (AT-108)"
- AC4 -> "session expiry: both tabs of A before their first frame (AT-108)"
- AC5 -> `web/src/AppFirstRender.test.tsx`
- AC6 -> the three `knownCacheFailure()` cases, fed only by observed defects. Also the `test.fails` case of `web/src/AppFirstRender.test.tsx`, fed only by an order that an unmarked check validated
- AC7 -> `tests/test_e2e_at108.py`
- AC8 -> `e2e/tests/leak-check.spec.ts`, the ten first-render and cache evidence controls, `expectWrittenRender()` in every case and `navigationRenderProblems()` in the sign-out case

## Follow-ups
- Application fix (needs a code packet): `clearBrowserState()` in `web/src/api.ts` deletes the Cache Storage caches asynchronously. `endSession()` and the account-change path in `web/src/App.tsx` set the loading view before that delete ends. AT-108.1, AT-108.35, AT-108.37 and AT-108.39 fail on the Cache Storage part.
- Catalogue and run record: a later docs packet records the results of this packet for the ten cases (DEC-50.13 keeps the catalogue unchanged here).
- Decision: David decides whether the Cache Storage gap is a fix before Increment 2 acceptance or a deferral with the four DEC-37.2 fields.

## Decision log
- 2026-12-21, review round 7: a failed name list is a lookup error, recorded apart from the cache names. It is missing evidence. The Vitest expected-fail case reads only an order with a render and a cache delete, which an unmarked check validates.
- 2026-12-21, review round 6: a missing cache report no longer counts as the known defect. Only observed defects feed the expected-fail cases. Missing evidence fails the main case as inconclusive.
- 2026-12-21, review round 5: each snapshot is reported at once, before any await. The Cache Storage name list follows in a second report. So an old render before a navigation is never lost.
- 2026-12-20, review round 4: the sign-out case no longer needs a render of the old document in tab one. It waits for the start of the signed-out page.
- 2026-12-20, review round 1: the `render` snapshot moved from the MutationObserver callback into the wrapped DOM writes. A layout effect or a microtask that clears after the write no longer passes.
- 2026-12-20: the Cache Storage checks are separate tests, expected to fail. The history and storage checks stay hard checks, so a regression there still fails the run.
- 2026-12-20: a cache counts as gone at a moment only when a delete of it ended at or before that moment. The name list alone answers too late to prove the clear.
