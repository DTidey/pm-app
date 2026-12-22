# Test Plan: cache-storage-first-render

Path: `docs/test-plans/073-cache-storage-first-render.md`

## What changed
- `web/src/App.tsx`: the session-end and account-change paths change no React state before the purge ends. The App registers its 401 handler with `registerSessionEnd()`.
- `web/src/api.ts`: `clearBrowserState()` records the running purge. `requestJson()` holds every answer until it ends. `failureOf()` tells the App of a 401 of the current session at once.
- `web/src/live.ts`: a 4001 close tells no listener. Round 2: new `LiveClient.halt()`.
- Round 2: new `web/src/sessionFreeze.ts`. A session end freezes the screens of the old session until the next view commits. `web/src/liveContext.ts`, `web/src/columnChoice.ts`, `web/src/route.ts` and `web/src/useNotificationFeed.ts` obey the freeze.
- Round 2: `web/src/api.ts` separates the purge start (`started`) from the recovery choice. The answer that a screen keeps chooses, as in packet 051 round 4.
- `e2e/tests/at108-first-frame.spec.ts`: the Cache Storage evidence at the render snapshots is a hard check of each case. The evidence at the frame snapshots is recorded in an annotation and a log line. The three `test.fail` cases are gone.
- `web/src/AppFirstRender.test.tsx`: the `test.fails` case is gone. New held Cache Storage cases for each signal, and adversarial cases. The recorder now also wraps the text setters (`nodeValue`, `textContent`, `data`), as the Playwright recorder does.
- Existing Vitest tests that expected the hide in the same task as the signal now wait for the purge. Refer to "Changed expectations".

## Acceptance tests (06)
The four Cache Storage cases of packet 071, from `docs/acceptance/increment-2-catalogue.md`. "Result" is the result of `make e2e-dev` on this branch, on 2026-12-21.

| Case | What the case asks | Test | Result |
|---|---|---|---|
| AT-108.1 | Tab one clears the signed-in state before it renders | Playwright "sign-out: tab one before its first render, tab two before its first frame (AT-108)", `recordCacheFindings("sign-out", ...)`. Vitest "AT-108.1: the own sign-out clears the Cache Storage before the first render" | Refer to the PR draft, "Validation" |
| AT-108.35 | Each background tab clears its cached pages before it renders anything (sign-out) | The same Playwright case, tab two. Vitest "AT-108.35: the session signal of another tab clears the Cache Storage before the first render" | Refer to the PR draft |
| AT-108.37 | Cached pages, account switch | Playwright "account switch: both tabs of A before their first frame (AT-108)". Vitest "AT-108.37, AT-108.39: a 4001 live close clears the Cache Storage before the first render" | Refer to the PR draft |
| AT-108.39 | Cached pages, session expiry | Playwright "session expiry: both tabs of A before their first frame (AT-108)". The same Vitest 4001 case | Refer to the PR draft |

The other six cases of packet 071 (AT-108.19, AT-108.21, AT-108.24, AT-108.36, AT-108.38 and AT-108.40) run unchanged in the same Playwright and Vitest cases.

## Acceptance criteria coverage
- AC1: `web/src/AppFirstRender.test.tsx`, the three held Cache Storage cases. Each one holds `caches.keys()` and `caches.delete()`. It checks that no document change comes while the answers are held, and that the cache delete comes before the first render. The three packet 071 order cases now wait for the render, and they still check the order.
- AC2: `web/src/App.test.tsx` "a 401 of the old session while the account switch clears the browser state changes nothing". It checks that B does not show and the view of A stays unchanged while the purge waits. Then B shows after the release.
- AC3, round 5: `web/src/api.test.ts` "the hold ends only when every purge ends, also when the second ends first" and "sign-out navigates only after the purge of the App ends too". The first purge waits, and the second ends first. Both fail on the `6d8ed87` code.
- AC3: `web/src/api.test.ts` "requestJson holds an answer until the running purge ends", "a failed purge ends the hold too" and "without a purge an answer is not held". `web/src/AppFirstRender.test.tsx` "a board answer that comes during the held purge never shows". `web/src/adminAccess.test.tsx` "an account switch held behind clearBrowserState() applies B, and a held 403 of A changes nothing".
- AC4: `web/src/api.test.ts` "a 401 of the current session starts the end once and settles after its last answer" and "a %s answer, then a %s answer: each answer carries its reason, and the last settles", in both orders. `web/src/App.test.tsx` "a screen 401 shows the sign-in link only after the Cache Storage purge ends". `web/src/sessionChanged.test.tsx`, the held purge cases and the restored packet 051 case "a discarded %s answer, then a current %s answer, follows the current reason", in both orders. The restored case fails on the round 1 code.
  - Round 3: `web/src/sessionChanged.test.tsx` "a kept %s answer, then a discarded %s answer that arrives last", in both orders. The Cache Storage step is held. The newest load answers first and starts the purge. The superseded load answers last, during the held purge. After the release, the kept reason chooses. Both orders fail on the `f2468eb` code.
  - Round 4: `web/src/sessionChanged.test.tsx` "a superseded 401 body that resolves during the hand-over of the kept answer". The body of the superseded `unauthenticated` answer resolves 0 to 15 microtasks after the purge ends. Every offset must give the `/me` recovery and no Sign in. On the `2c2f674` code, the offsets 4 and 5 fail.
  - Round 5: `web/src/sessionChanged.test.tsx` "a 401 whose body stalls", with both reasons. The Cache Storage step is held, and the body stalls. The purge starts on the status, and the unread count of the old session does not show. After the body and the purge end, the reason chooses. Both cases fail on the `ed7c957` code.
  - Round 5: `web/src/sessionChanged.test.tsx` "a data answer of the ended session never shows while the recovery waits". The superseded Projects load gets a 401 and the screen discards it. The unread count is still in flight. The newer load answers with a new row, which never shows. The case fails on the `009883e` code.
  - Round 4: `web/src/api.test.ts` "an older %s and a newer %s answer, %s: each carries its reason, the newer settles". Four cases: both reason orders and both arrival orders. The fallback always takes the newer request.
- AC5: `web/src/live.test.ts` "a 4001 close tells no listener, and the state is stopped" and "halt stops the client with no listener told and no later frame".
- AC6: `web/src/AppFirstRender.test.tsx` "a failed Cache Storage step hides the content and opens nothing".
- AC7: `e2e/tests/at108-first-frame.spec.ts`. `recordCacheFindings()` fails a case on missing evidence and on a defect at a render snapshot. It records the frame evidence. No `test.fail` or `test.fails` mark is left in the two files.
  - PM-232 A (David): the frame evidence is diagnostic only. No test asserts the first frame, and no test adds a time limit or an expected-fail mark.
- AC8: `web/src/AppFirstRender.test.tsx`:
  - "a live event queued before the session signal changes nothing during the held purge". A `task.left_board` frame waits in the live debounce. The session signal comes with a held Cache Storage. The test waits past the debounce. Both cards stay, no request goes out and nothing renders before the cache delete.
  - "a column choice and a link click during a held sign-out change and store nothing". On a narrow board, the test changes the column and clicks "Projects" during the held delete. No unseen card renders, sessionStorage gets no column choice, and the history gets no entry.
  - Both cases fail on the round 1 code.
- AC1, round 4: `web/src/AppLive.test.tsx` "after a 4001 and the same user through %s, the search memory and the browser state are gone". The new case holds the Cache Storage step. A focus `/me` of the same user replaces the recovery. After the release, the search box is empty. It fails without the round 4 change.
- AC4, round 6: `web/src/teamBoardNav.test.tsx` "a %s answer of the team board list gives its reason". The packet 076 team board list passes the reason of its 401 answer to the App.
- AC8: `web/src/sessionFreeze.test.ts`: the event block and the thaw, the freeze hooks, and the writers that refuse at the source.
- AC1, AC8: `web/src/TaskLiveApp.test.tsx` "after a held purge of a screen 401, the task page never renders its signed-out answer". It reproduces the first final e2e failure. A later purge answers in a later task, as a browser does. The test fails without the hide in the same call.

## Changed expectations
These existing tests encoded "the content hides in the same task as the signal". AC-29 rule 7 puts the purge first, so each one now waits for the purge and then checks the same hidden state.
- `web/src/AppLive.test.tsx`: five cases of the 4001 close and the session channel.
- `web/src/NotificationLive.test.tsx` "a 4001 close ends the session and stops the feed".
- `web/src/TaskLiveApp.test.tsx` "a 4001 close removes the task page and its draft after the purge, and only /me goes out".
- `web/src/App.test.tsx`: the switch and the resume cases with a held Cache Storage, and the screen 401 case.
- `web/src/sessionChanged.test.tsx`: the held purge cases. Round 2 restored the round 4 reason case of packet 051 unchanged.
- `web/src/adminAccess.test.tsx`: the held switch case. Refer to the spec, "Decision log".
- `e2e/tests/at108-screen-signed-out.spec.ts`, both orders: during the held Cache Storage delete, the test no longer expects the user bar gone. It still expects no sign-in link before the release, and the signed-out view after it. Round 6: it also expects the "Sign out" button and the task heading during the hold.

## Edge cases
- From spec:
  - A newer change during the purge renders its own view: `web/src/App.test.tsx` resume cases.
  - Two 401 answers of one session, in both orders: `web/src/sessionChanged.test.tsx` reason case and `web/src/api.test.ts`.
  - A `/me` answer of the same user during a freeze, and a poll timer during a freeze. The existing resume and feed cases of the full Vitest run cover them.
  - A failed purge: `web/src/api.test.ts` and `web/src/AppFirstRender.test.tsx`.
- Additional adversarial cases:
  - A board read of A is in flight at the session end. Its answer holds new data and comes during the held purge. The data never shows, and nothing renders before the cache delete. Without the hold in `requestJson()`, the test fails.
  - The Cache Storage step fails. The tab shows "Loading.", no sign-in link and no data of A.
  - An older session gets a 401 while a newer session is current. The listener is not told, and the screen gets `failed`.
  - An answer with no purge running is not held.
  - Without the change in `web/src/live.ts`, the held 4001 case fails on the live mark text of the board. The test proves the need of that change.
  - Round 2: a live frame that comes after the session signal reaches no subscription (`halt()`).
  - Round 2: a frozen session writes no column choice and no history state, also through `saveColumn()`, `markBoardEntry()` and `replaceQuery()` directly.
  - Round 2: a freeze does not block a focus event, so the focus refresh of the App still runs.

## Notes
- Flaky risks: the frame snapshot is the first animation frame after the signal. It can come before any Cache Storage answer. So the frame evidence is recorded, not checked (PM-232 A). The render snapshot comes only after the purge, so its check does not depend on timing. Refer to the log file.
- Determinism considerations: the Vitest cases hold the Cache Storage answers and release them on demand. `afterEach` releases every held answer, so a failed case cannot hold the answers of the next one.
