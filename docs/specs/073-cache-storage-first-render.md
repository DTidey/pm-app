# Clear the Cache Storage before the first render after a session end

**Spec file:** `docs/specs/073-cache-storage-first-render.md`  
**Spec slug:** cache-storage-first-render  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-21

## Problem statement
- AC-29 rule 7 and DEC-29.5 (C) apply to a sign-out and an account switch. The client clears the history state, the cached pages and the stored query data before it renders anything. DEC-37.3 (C) adds session expiry.
- Packet 071 found a gap. `clearBrowserState()` in `web/src/api.ts` deletes the Cache Storage asynchronously. The session-end paths of `web/src/App.tsx` render the loading view before that delete ends.
- So the seeded Cache Storage entry of the packet 071 tests is still there at the first render. In the account switch and the session expiry cases, it is also there at the first frame.
- The application stores nothing in the Cache Storage today. Only the seeded test entry is exposed. The gap matters as soon as a packet stores pages there.
- Goal: the whole purge, the Cache Storage included, ends before the first render after a sign-out, an account switch and a session expiry.
- The brief also asked for the clear before the first frame. The application cannot guarantee that for a background tab. David decided PM-232 A: the tests check the render snapshots, and the first frame is diagnostic evidence only.
- Expected outcome: the four expected-fail marks of packet 071 go. The cases are normal passing tests.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-29, rule 7 | C | docs/requirements/03-access-control.md, section 2.9 | The purge, also of the Cache Storage, ends before the tab renders anything |
| AC-29, rule 8 | C | docs/requirements/03-access-control.md, section 2.9 | No data of the previous account appears: an API answer that comes during the purge waits for it |
| AC-29, rule 9 | C | docs/requirements/03-access-control.md, section 2.9 | Content already shown stays on the screen until the purge ends. It is not recalled, and nothing new renders |
| DEC-29.5 | C | docs/requirements/07-decision-register.md, ARCHITECTURE.md section 6.6 | The same rule as AC-29 rule 7 |
| DEC-37.3 | C | docs/requirements/07-decision-register.md | The same rule on session expiry |
| AT-108 | C | docs/requirements/06-delivery-and-acceptance.md, docs/acceptance/increment-2-catalogue.md | AT-108.1, AT-108.35, AT-108.37 and AT-108.39, the Cache Storage part, now pass |

The packet changes no requirement, no marker, no decision, no API and no session rule.

## Scope
In scope:
- `web/src/App.tsx`:
  - `endSession()` changes no React state before its purge ends. Then it commits the hide with `flushSync`.
  - The account-change path of a `/me` answer changes no React state before its purge ends.
  - The App registers its 401 handler with `registerSessionEnd()`.
- `web/src/api.ts`:
  - `clearBrowserState()` records the purge that runs.
  - `requestJson()` holds every answer until no purge runs.
  - A 401 of the current session starts the end in the App before the screen gets the answer. Round 2: it chooses no recovery.
  - New export `registerSessionEnd()`. Round 2: it takes a `started` and a `settled` function.
  - Round 4: the signed-out answer carries `reason`. New type `OnSignedOut`. Every screen passes the reason of the answer it keeps.
- `web/src/live.ts`: a 4001 close tells no listener of the live client. Round 2: new `LiveClient.halt()`.
- Round 2: new `web/src/sessionFreeze.ts`. It freezes the screens of an ended session, with no change of the document.
- Round 2: `web/src/liveContext.ts`, `web/src/columnChoice.ts`, `web/src/route.ts` and `web/src/useNotificationFeed.ts` obey the freeze.
- Vitest tests in `web/src/`. Refer to "Test guidance".
- `e2e/tests/at108-screen-signed-out.spec.ts`: the held-delete step no longer expects the signed-in content gone during the hold.
- `e2e/tests/at108-first-frame.spec.ts`: the Cache Storage evidence at the render snapshots becomes a hard check of each case. The evidence at the frame snapshots is recorded only. The three companion `test.fail` cases go.
- The packet files: this spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A change of the API, the session rules, the live protocol or any C rule.
- A new dependency.
- A change of the recorder in `e2e/tests/first-frame.ts` or of the negative controls in `e2e/tests/leak-check.spec.ts`.
- A change of the catalogue, the run record or the requirement documents. A later docs packet records the results.
- The resume and the back-forward restore paths. They hide before `/me` answers (AC-29 rule 11), and they purge before they render another account.

## Assumptions
- "Renders anything" is a change of the document after the tab learns of the session end. This is the definition of packet 071.
- AT-108.35, AT-108.37 and AT-108.39 ask that each background tab "clears its cached pages before it renders anything". The first-frame cases (AT-108.19, AT-108.21, AT-108.24) and DEC-50.9 A name the history state and the storage, not the Cache Storage.
- The first animation frame after the signal is outside the control of the application. The first `make e2e-dev` run of this packet showed a frame before the `caches.keys()` answer. So the delete had not started yet. A frame with no change of the document shows only the view already shown (AC-29 rule 9).
- PM-232 A (David, 2026-12-21): the tests check that the Cache Storage is empty at the first render. This applies after a sign-out, an account switch and a session expiry. The first animation frame of a background tab is diagnostic evidence only. No test asserts it. The new view stays hidden until the purge ends, with no time limit.
- The Cache Storage API has no synchronous delete. So the tab must not change the document while the delete runs.
- Content already shown can stay on the screen during the purge (AC-29 rule 9). Nothing new renders.
- Round 2: the screen of the old session is inert from the session end until the App commits the next view. No user action reaches it. No live work of the old session runs. No old-session component writes the history state or the browser storage.
- Every screen of the web client reads the API through `requestJson()`. No screen calls `apiFetch()` directly.
- Under DEC-48, a request carries the token of its session. So a 401 or a 403 of a request of user A says nothing about user B.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected:
  - `web/src/api.ts`: `clearBrowserState()` (records the running purge), `requestJson()` (holds answers), `failureOf()` (tells the App), new `registerSessionEnd(listener)`.
  - `web/src/App.tsx`: `endSession()`, the account-change path of `read()`, and one new effect.
  - `web/src/live.ts`: `LiveClient.lost()` for code 4001. Round 2: new `LiveClient.halt()`.
  - Round 2: `web/src/sessionFreeze.ts`: `freezeSession()`, `thawSession()`, `sessionFrozen()` and `onSessionFreeze()`.
- CLI entry points (if any):
  - None.

### Inputs / outputs
- Inputs: a session-end signal. That is one of these:
  - the answer of `POST /auth/logout`
  - a 401 of the current session
  - a message of the session channel
  - a 4001 live close
  - a `/me` answer of another user or of no user.
- Outputs: the order of the steps in the tab.
  1. The synchronous steps run at once:
     - the freeze of the old screens and the fail-closed mark
     - the clear of localStorage, sessionStorage and the history state
     - the start of the Cache Storage delete
     - for a chosen end, the removal of the token.
  2. No React state change and no API answer to a screen until the Cache Storage delete ends.
  3. Then the next view commits.
- Error handling:
  - A failed Cache Storage step: the App shows "Loading." and opens nothing. This keeps the result of the code before this packet. The answers that waited for the purge go on.
  - A 401 of an older session tells the App nothing. The screen gets `failed`, as before.
  - Round 2: a 401 of the current session starts the end, but it chooses no recovery. The answer that a screen keeps chooses: `session_changed` reads `/me`, and `unauthenticated` shows the sign-in link. When no answer of the session is in flight any more and no screen kept one, the reason of the last answer chooses.
  - Round 4: the reason travels only on the signed-out answer, as `reason`. A screen that keeps the answer calls `onSignedOut(reason)`. No answer writes a shared reason. The session handle gets an `ended` flag only.
  - Round 4: the fallback runs in a later task, after every caller kept or discarded its answer. It uses the reason of the newest request of the session, by start order.
  - Round 5: the end starts on the 401 status, before the body read. The body gives the reason later.
  - Round 5: any other answer of an ended session gives the caller `failed`. It shows no data.
  - Round 5: `purgeEnd()` waits for every purge that runs. The own sign-out navigates only after every purge ends.

### Examples
```ts
// web/src/api.ts
sessionEndListener.started(); // the App freezes the old screens and starts its purge, with no render
return { result: { kind: "signed-out" }, reason }; // requestJson() holds this until the purge ends
```

## Acceptance criteria
- AC1: After the own sign-out, a session channel message and a 4001 live close, the tab changes the document only after the Cache Storage delete ends. Then the hide commits at once, before `/me` answers.
- AC2: On an account switch through a `/me` answer, the tab changes the document only after its purge ends, the Cache Storage included. Then the view of the new answer replaces the old view in one commit.
- AC3: `requestJson()` holds every answer while a purge of `clearBrowserState()` runs, and gives it to the caller after the purge ends or fails. An answer that comes during the purge never shows data on the screen before the purge ends.
- AC4: The first 401 of the current session starts the end in the App before the screen gets the answer. The App freezes and purges, with no render. The recovery choice follows the packet 051 rule. The answer that the screen keeps chooses with its own reason. A discarded answer chooses nothing. A 401 of an older session tells the App nothing.
- AC5: A 4001 live close tells no listener of the live client. The client state is `stopped`, and the App gets the session end.
- AC6: A failed Cache Storage step shows "Loading.". It shows no sign-in link and no data of the old session.
- AC7: The four expected-fail marks of packet 071 are gone. The Playwright cases check the Cache Storage evidence at each render snapshot as a hard check, and record the evidence at each frame snapshot. The Vitest cases are normal tests. The history state, localStorage and sessionStorage checks of packet 071 still pass.
- AC8: From the session end until the App commits the next view, the screen of the old session is inert. This applies to the own sign-out, a session channel message, a 4001 live close, a 401 of the current session and an account switch.
  - No user action reaches it.
  - No live frame or queued live reload of the old session runs.
  - No old-session component writes sessionStorage or the history state.
  - The freeze itself changes nothing in the document.

## Security considerations
- Auth/authz impact: no change of the API or the session rules. The tab ends the session in the same steps as before. Only the time of the first render after the session end moves to after the purge.
- Input handling or injection risk: none.
- Secrets or credential handling: none. A chosen end removes the token at once, as before.
  - Round 2: after a first 401, the token of the ended session stays until the choice. The server already refused it. No user action can send a request in that time, because the screen is frozen.
- Data exposure or privacy impact:
  - Better: the Cache Storage of A is gone before the tab renders anything (AC-29 rule 7). An API answer of A that comes during the purge does not show (AC-29 rule 8).
  - Changed: the last view of A stays on the screen until the purge ends, for about one Cache Storage round trip. AC-29 rule 9 accepts content already shown. Before this packet, the view hid at once and the purge ended later.
  - Residual risk 1: if the Cache Storage never answers, the last view of A stays on the screen. It sends no request with a token. Refer to "Follow-ups".
  - Round 2: the screen of the old session is inert until the next view commits (AC8). A user action, a live event or a storage write of the old session cannot render or persist old-session state during the purge.
  - Residual risk 2: after a 401 of the current session, the frozen view waits. It waits for a kept answer, or for the last answer of the session. A request that never answers keeps the frozen view on the screen. It sends no further user request.
- File system access impact: none.
- Network or external service impact: none. No new request.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers:
  - Two reviewed behaviours change. Refer to "Decision log". Round 2 restores the packet 051 round 4 rule.
  - The fail-closed mark of packet 051 is still set before the purge. The App learns of a screen 401 at once through `registerSessionEnd()`.
  - The freeze listens for user input events on `window` in the capture phase. It stops each event and cancels its default action. It does not block focus, visibility, page show or network events.

## Edge cases
- The own sign-out: `signOut()` purges twice, once in `endSession()` and once before it navigates. Both purges end before the first render.
- A newer change during the purge: the stopped session end renders nothing. The newer change renders its own view. Examples are a resume, a restore, an access loss and a newer `/me` answer.
- Two 401 answers of one session with different reasons, in both orders: the first starts the end. The screen discards the superseded answer, so it chooses nothing. The later answer that the screen keeps chooses with its own reason.
- A 403 of a request of A during an account-switch purge: the answer waits. The switch applies the `/me` answer of B first. The 403 then belongs to the old session epoch and reports no loss.
- A purge that fails: the hold ends, and the App shows "Loading.".
- A tab without Cache Storage (an insecure context): the purge has no asynchronous step. The render follows in the next microtask.
- A `/me` answer of the same user while the old screens are frozen: it applies after the running purge. It starts a new session epoch and a new session handle, so the old screens remount.
- A notification poll timer that fires during the freeze: it sends nothing and checks again later.
- Round 5: a 401 body that stalls. The freeze and the purge start on the status, so an answer that comes meanwhile waits for the purge.
- Round 5: two purges where the second ends first. The answer hold ends only when both end.
- Round 4: a `/me` answer of the same user that replaces a frozen session drops the search term. The search form key holds the session epoch, so its typed text resets too.
- The chosen end after a first 401 whose purge already ended: the App commits the hide in the same call, with no second purge. The screen that kept the 401 answer unmounts before it renders that answer.

## Test guidance
- AC1 -> `web/src/AppFirstRender.test.tsx`: "AT-108.1: the own sign-out clears the Cache Storage before the first render", "AT-108.35: the session signal ...", "AT-108.37, AT-108.39: a 4001 live close ...". Playwright `e2e/tests/at108-first-frame.spec.ts`, sign-out case.
- AC2 -> `web/src/App.test.tsx` "a 401 of the old session while the account switch clears the browser state changes nothing". Playwright account switch case.
- AC3 -> `web/src/api.test.ts` "the hold ends only when every purge ends, also when the second ends first" and "sign-out navigates only after the purge of the App ends too" (round 5), "requestJson holds an answer until the running purge ends", "a failed purge ends the hold too", "without a purge an answer is not held". `web/src/AppFirstRender.test.tsx` "a board answer that comes during the held purge never shows". `web/src/adminAccess.test.tsx` "an account switch held behind clearBrowserState() applies B, and a held 403 of A changes nothing".
- AC4 -> `web/src/api.test.ts` "a 401 of the current session starts the end once and settles after its last answer" and "an older %s and a newer %s answer, %s: each carries its reason, the newer settles". `web/src/App.test.tsx` "a screen 401 shows the sign-in link only after the Cache Storage purge ends". `web/src/sessionChanged.test.tsx` "a discarded %s answer, then a current %s answer, follows the current reason" (packet 051, restored), "a kept %s answer, then a discarded %s answer that arrives last" (round 3), "a superseded 401 body that resolves during the hand-over of the kept answer" (round 4), "a 401 whose body stalls" (round 5), "a data answer of the ended session never shows while the recovery waits" (round 5) and "a %s whose /me read fails gives the sign-in link".
- AC5 -> `web/src/live.test.ts` "a 4001 close tells no listener, and the state is stopped" and "halt stops the client with no listener told and no later frame".
- AC6 -> `web/src/AppFirstRender.test.tsx` "a failed Cache Storage step hides the content and opens nothing".
- AC7 -> `e2e/tests/at108-first-frame.spec.ts`, `recordCacheFindings()` in each case. `web/src/AppFirstRender.test.tsx`, all cases. `make e2e-dev`.
- Round 4 edge case -> `web/src/AppLive.test.tsx` "after a 4001 and the same user through %s, the search memory and the browser state are gone".
- AC8 -> `web/src/AppFirstRender.test.tsx` "a live event queued before the session signal changes nothing during the held purge" and "a column choice and a link click during a held sign-out change and store nothing". `web/src/sessionFreeze.test.ts`, all cases. `web/src/TaskLiveApp.test.tsx` "after a held purge of a screen 401, the task page never renders its signed-out answer".

## Follow-ups
- Decided, PM-232 A (David): the tests check the Cache Storage at the first render, as AT-108.35, AT-108.37 and AT-108.39 say. The first frame of a background tab is diagnostic evidence only. The new view stays hidden until the purge ends, with no time limit. No test adds a frame assertion, a time limit or an expected-fail mark.
- Catalogue and run record: a later docs packet records AT-108.1, AT-108.35, AT-108.37 and AT-108.39 as Pass.

## Decision log
- 2026-12-21: the content hides after the purge, not at once. The Cache Storage delete is asynchronous, and the hide is a render. AC-29 rule 7 (C) puts the purge first. Rule 9 accepts content already shown. "Hide at once" came from packet 029 round 2 and packet 034 rounds 3 and 4. It is not a C rule.
- 2026-12-21: `requestJson()` holds every answer during a purge. A screen renders its answer at once. Every screen reads through `requestJson()`, so one place covers every screen.
- 2026-12-21: a 401 of the current session tells the App at once. A purge in `failureOf()` alone kept the App unaware until the purge ended. That broke the packet 051 rule that the fail-closed mark is set before the purge.
- 2026-12-21: changed reviewed behaviour 1 (packet 051 round 4): the first 401 of a session decided its reason. Round 2 withdrew this change. Refer to the round 2 entries.
- 2026-12-21: changed reviewed behaviour 2 (packet 018 and 040): a 403 of a request of A during an account-switch purge no longer stops the switch. The answer waits for the purge, and then it belongs to the old session epoch.
- 2026-12-21: changed reviewed behaviour 3 (packet 034 round 4, PM-33 A, F1): while the purge waits for its Cache Storage delete, the signed-in content is no longer gone. It stays until the purge ends, and the sign-in link shows only after it, as before. `e2e/tests/at108-screen-signed-out.spec.ts` checks the new order. The hide is a render, so AC-29 rule 7 (C) does not allow it before the purge.
- 2026-12-21: `endSession()` commits the hide with `flushSync`. Without it, the hide and a fast `/me` answer of the same user can land in one React batch. The screens of the old session then never unmount.
- 2026-12-21: the Playwright cases check the Cache Storage at the render snapshots only. The first `make e2e-dev` run failed the switch case at the frame of one background tab. The delete started after that frame, because `caches.keys()` had not answered. No application code can end an asynchronous browser call before the next frame. The catalogue text of the four cases says "before it renders anything".
- 2026-12-21: a 4001 close tells no live listener. The board live mark and the inbox live mark otherwise render before the purge ends. The App disposes the client after the purge.
- 2026-12-21, round 2 (finding 1): a session end halts the live client in the same call, through `onSessionFreeze()`. The halt drops the queued live reloads and tells no listener. So a `task.left_board` frame that came before the session signal never reaches the board.
- 2026-12-21, round 2 (finding 2): the screen of the old session is inert until the next view commits. A window capture listener stops user input events. The column choice and the history writes check `sessionFrozen()` at the source. The freeze changes nothing in the document, so it is no render.
- 2026-12-21, round 2 (finding 3): the purge start and the recovery choice are separate. The first 401 starts the freeze and the purge. The session token stays, so each later 401 still records its reason. The answer that a screen keeps chooses. When no answer of the session is in flight, the last reason chooses.
- 2026-12-21, round 2 (PM-232 A): the first frame of a background tab is diagnostic evidence only.
- 2026-12-21, round 2: the first final `make e2e-dev` run failed "the screen 401 before the /me 401". After the early purge, the task page rendered its own 401 answer before the hide. Its back link showed "All projects", because the purge removed the board return state. Fix: when the early purge ended during the freeze, the chosen end hides in the same call. The freeze blocked every write in between, so a second purge is not needed.
- 2026-12-21, round 3 (Codex finding 1): the last 401 answer to arrive still chose the recovery. A superseded `unauthenticated` answer reached its caller during the held purge. It replaced the reason before the screen kept the newer `session_changed` answer. Fix: `requestJson()` hands the answers of an ended session to their callers one at a time. The next answer and the `settled` fallback wait for a later task, after the caller kept or discarded its answer. A carried reason on each result changes about 30 screen files, so we did not choose it.
- 2026-12-21, round 3: `adminRequest()` reports every admin 401 at once, also for an answer that the screen later discards. This is the packet 018 gate design, from before this packet. With the hand-over, it reads the reason of its own answer. We keep it unchanged.
- 2026-12-21, round 4 (Codex finding 1 of `2c2f674`): a superseded 401 still wrote the shared reason on the session handle. Its body can resolve after the hand-over of the kept answer and before the screen reads it. Fix: the reason travels only on the answer. The handle gets an `ended` flag only. Every screen passes the reason of its kept answer to `onSignedOut(reason)`. The fallback takes the newest request by start order.
- 2026-12-21, round 4 (Codex finding 2 of `2c2f674`): a same-user `/me` answer that replaces a frozen session kept the search term. Fix: such an answer drops the search memory, and the search form key holds the session epoch.
- 2026-12-21, round 5 (Codex finding 1 of `ed7c957`): the end started only after the 401 body loaded. Fix: it starts on the status. The reason still travels on the answer (PM-236 A).
- 2026-12-21, round 5 (Codex finding 2 of `ed7c957`): a data answer of an ended session reached a screen that waited for the recovery. Fix: such an answer gives `failed`. A wait for the choice blocks a screen that awaits several requests together, so the answer fails at once.
- 2026-12-21, round 5 (Codex finding 3 of `ed7c957`): `purgeEnd()` tracked only the newest purge. Fix: it tracks every purge, and the own sign-out waits for all of them before it navigates.
- 2026-12-21, round 5 (reworded in round 6): the session-end views wait for their own purge only. `endSession()` and the account switch of a `/me` answer wait for the purge that they start. Each purge lists and deletes every cache that exists when it starts, so it is complete by itself. A wait for every purge lets a stuck purge block the fail-closed sign-in link of packet 051.
- 2026-12-22, round 6: a same-user `/me` answer that comes while a purge runs waits for `purgeEnd()`, so for every running purge. A purge that never ends then keeps this answer waiting. PM-232 A accepts this, with no time limit.
- 2026-12-22, round 6: the branch moved onto `origin/main` `0e34840` (packet 076, team board screen). The team board list and the team board filter upkeep take `OnSignedOut` and pass the reason of their own answer. Every new read of packet 076 goes through `requestJson()`, and its history writes go through the guarded writers of `route.ts`.
- 2026-12-22, round 7 (PM-254 A): the branch moved onto `origin/main` `be7ed2f` (packet 079, team board drag). The restore path of packet 079 in `useBoard.ts` passes the signed-out reason of its column reads.
