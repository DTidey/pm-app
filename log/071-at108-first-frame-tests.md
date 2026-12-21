# Packet 071: AT-108 history state and storage before the first frame

## 2026-12-20: what "before the first frame" means in headless Chromium

- Headless Chromium shows every tab as visible and paints frames in a background tab (packet 034 probe). A hidden tab in a browser of a person paints none until it is shown.
- So the first frame of a background tab is its first animation frame after it learns of the session end. Frames before that moment show the old view, which AC-29 rule 9 accepts, and the tab has not reacted yet.
- The recorder starts the watch of a document at its first signal. A signal is the logout answer, a 401 answer, a session channel message or a live close with a 4xxx code. It adds its listeners before the application, so the `signal` snapshot shows the state before the purge. This is also the live negative control of every case.
- "Renders anything" is the first change of the document after the signal. A MutationObserver callback reads the state after that change and before the next paint.

## 2026-12-20: the Cache Storage needs a time, not only a name list

- `caches.keys()` answers asynchronously. A list that holds the seed proves that the cache was still there at the moment. An empty list can come from a delete that ended after the moment.
- The recorder therefore wraps `CacheStorage.prototype.delete` and reports when each delete ended, on `performance.timeOrigin + performance.now()`. A cache counts as gone only when a delete ended at or before the snapshot.

## 2026-12-20: result, and why the Cache Storage checks are expected to fail

- History state, localStorage and sessionStorage: clean at the first render and frame in every case and every tab.
- Cache Storage: the seeded cache is still in the name list at the first render of tab one after the sign-out. In the switch and expiry cases it is still there at the first frame too.
- Cause: `clearBrowserState()` in `web/src/api.ts` clears the storage and the history state synchronously, then awaits `caches.keys()` and each delete. `endSession()` and the account-change path in `web/src/App.tsx` set the loading view first, and React commits it before the Cache Storage answers. The Vitest `test.fails` case shows the same order with held answers.
- The brief says: do not fix the application. The Cache Storage checks are separate `test.fail` cases with the case IDs. The history and storage checks stay hard checks.
- The three companion cases read the findings of their main case from a module map. When the main case does not record its snapshots, the companion case is skipped, so it never passes on no data.
- Risk: the application stores nothing in the Cache Storage today. Only the seeded test entry is exposed. The gap matters as soon as a packet stores pages there.

## 2026-12-20: tab one can hear of its own sign-out from tab two

- In one run, tab one got the session channel message of tab two before it handled its own logout answer. Tab two got its 4001 close first and posted the signal.
- The first signal starts the watch, whatever it is. The cache control at the signal needs the seeded cache, so it runs only when the logout answer came first. Before that, no tab has purged.

## 2026-12-20: inventory tests

- `tests/test_e2e_at108.py` lists every AT-108 spec file and checks each one. The new file joins `CASES` and `LIVE_CASES`. So it also runs the strict frame check, the address check, the history write phases and the `no-store` check, as the other live cases do.

## 2026-12-20: run evidence

- Full `make e2e-dev` on this branch: 88 passed, 11 skipped (the `test.fixme` cases of packet 063), result PASSED. The three companion cases failed as expected.
- Sign-out: the seeded cache was in the name list at the first render of tab one (logout answer) and of tab two (4001). At the first frame of tab two no delete had ended yet.
- Account switch and expiry: the seeded cache was in the name list of both tabs of A. This was true at the first render and at the first frame.
- Three earlier runs of the new file alone gave the same Cache Storage result. One of them found the session channel signal of tab one (refer to the entry above).

## 2026-12-20: review round 1, the render snapshot came too late

- Finding (Codex): the `render` snapshot ran in the MutationObserver callback, a microtask. React runs layout effects after its DOM writes and before that callback. So a purge in a layout effect passed, although it ran after the render.
- Fix: the init script wraps the DOM write methods and setters. It covers `Node`, `Element`, `HTMLElement`, `CharacterData`, `Document`, `DocumentFragment`, `CSSStyleDeclaration` and the form fields. The first write to a connected node after the signal takes the snapshot before the write runs.
- A write to a detached node changes nothing on the screen, so it does not count. React builds new nodes detached and then inserts them.
- The observer stays as a detector. If a change came through a method that no wrapper covers, `takeRecords()` finds it at the next wrapped write, or the callback finds it. The snapshot then has the source `observer`, and `expectWrittenRender()` fails the case.
- Negative controls in `leak-check.spec.ts`: a clear after the first write fails the check. This is true in a microtask and in the same task. A clear before the write passes. An unwrapped style change gives an `observer` render.
- The four Cache Storage expected-fail marks stay, as David decided (PM-215 A).

## 2026-12-20: review round 4, no old-document render needed in tab one

- Finding (Codex, round 3): the sign-out case waited for a render of the old document in tab one. A tab that clears its state and goes straight to the signed-out page renders nothing there, so the case timed out.
- Fix: the case waits for the signal and the `start` snapshot of the signed-out page. It checks an old render only when one came before that start, by the snapshot time.
- Limit: a snapshot reports after its Cache Storage name list answers. An old document that unloads first can lose that report. The `start` snapshot of the new document still gives the state before its first render.
- The four Cache Storage expected-fail marks stay, as David decided (PM-215 A).
- Two findings wait for a later round. They are in the Follow-ups of the PR draft: writes with no mutation record, and the focus of tab two in the expiry case.
- The first e2e run of this round failed the cache control of tab one at its logout answer. The name list was already empty. The server ends the session at the logout, so tab two got its 4001 and deleted the shared seed first. The control was racy.
- Fix: the multi-tab cases no longer check the cache at the signal. The static-page controls in `leak-check.spec.ts` now seed a cache before the signal. The cache check must find it at the first render.
- The same run also failed `walk-through.spec.ts` at the packet 019 assignee step. The host load average was 14. This packet does not touch that test.

## 2026-12-21: review round 5, report each snapshot at once

- Finding (Codex, round 4): the recorder reported a snapshot only after `caches.keys()` answered. A tab that renders with stale state and then navigates can unload first. The old render was then lost, and AT-108.1 passed on the clean new document alone.
- Fix: the snapshot goes out in the same task, before any await. A binding call sends its message at once, so a document that unloads right after still reports. The name list follows in a second report with the snapshot ID.
- A snapshot with no name list gets the problem "the Cache Storage name list never answered" from `cacheProblems()`. The cases wait 5 seconds for the answers first. A missing answer stays a problem, so the four expected-fail marks behave as before (PM-215 A).
- The tab-one check moved to `renderAcrossNavigation()` and `navigationRenderProblems()`, so the sign-out case and the new control use the same code.
- New control: the recorder gets a `caches.keys()` that never answers. The page renders with the seed, clears and navigates in the same task. The old render arrives with no name list, and the check finds the seed. The new document alone is clean.
- Doc finding: the test plan still gave the live logout signal the cache evidence. It now points to the static-page controls.

## 2026-12-21: review round 6, only observed defects feed the expected failures

- Finding (Codex, round 5): a missing name list was a cache problem. So a lost report alone made the expected-fail cases pass, with no observed defect.
- Fix: `cacheEvidence()` sorts the evidence of each snapshot at its time T.
  - Defect: the list read at T holds a cache. Or the delete that removed the seed started after T, or it ended after T.
  - Clean: the delete that removed the seed ended at or before T.
  - Missing: neither, for example no list and no delete report.
- The recorder now reports each delete twice. The call gives the start time. The end gives the end time and whether it removed a cache. The start report goes out at once, so a document that unloads still gives it.
- `recordCacheFindings()` fails the main case when any evidence is missing (inconclusive). Only the defects go to the companion case. If the main case fails, the companion case is skipped. The four expected-fail marks stay unchanged (PM-215 A).
- The end time of a delete is an upper limit, because the promise settles after the browser removed the cache. A delete that ended after T counts as "deleted too late", as the review asked.
- Non-blocking finding: the stalled lookup of the navigation control was a separate init script, with an undefined order. The recorder script now takes a `stallCacheLookup` option and installs the stall first.
- New controls: the stale-render page with no evidence gives missing, not a defect. A page that deletes the cache before it renders, then navigates with no list, gives clean evidence. Synthetic data covers each kind.

## 2026-12-21: review round 7, lookup errors and the Vitest expected failure

- Finding 1 (Codex): a failed name list became the name "unreadable". The classifier read it as a cache name, so a lookup error alone gave a defect.
- Fix: the recorder sends a failed list as a lookup error in its own report. The snapshot keeps no name list. `cacheEvidence()` then gives missing evidence, unless a delete report resolves the snapshot.
- Controls: a static page with a failing lookup gives missing evidence and no defect. A synthetic control shows the effect of a delete report that ended before or started after the snapshot.
- Finding 2 (Codex): the Vitest expected-fail case passed also with no cache delete, and it used the render index without a render.
- Fix: an unmarked check runs the held-answers case and requires a render and a cache delete. Only then does it keep the order. The `test.fails` case compares the two indexes of that order. With no order, it is skipped, not passed.
- I checked both paths by a temporary edit. With no order, the case was skipped. With the mark removed, it failed on "expected 59 to be less than 3". The file was restored.
- The four expected-fail marks stay unchanged (PM-215 A). Finding 3 (the pooled sign-out companion) is a Follow-up in the PR draft.
