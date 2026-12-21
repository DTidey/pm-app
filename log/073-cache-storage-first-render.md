# Packet 073: clear the Cache Storage before the first render

## 2026-12-21: why the view cannot hide at once any more

- The Cache Storage API has no synchronous delete. `caches.keys()` and `caches.delete()` answer in a later task.
- The hide of the signed-in view is a change of the document, so it is a render. AC-29 rule 7 (C) asks for the purge before any render.
- So the tab must keep the document unchanged until the delete ends. AC-29 rule 9 (C) accepts content already shown.
- "Hide at once" came from packet 029 round 2 (finding 1) and packet 034 rounds 3 and 4 (PM-29 A, PM-33 A). The requirement documents and ARCHITECTURE.md section 6.6 hold no such C rule. So no C rule blocks the fix.
- The token goes at once, as before. No request of the old session carries it during the purge.

## 2026-12-21: every render source between the signal and the purge end

Moving `setSession({ status: "loading" })` after the purge was not enough. The held Vitest cases found three more render sources.
- The live client told its listeners of the 4001 close. The board live mark and the inbox live mark then rendered. Fix: a 4001 close sets the state `stopped` and tells no listener. The App disposes the client after the purge.
- A screen renders its own 401 answer at once, for example the board clears itself. Fix: `failureOf()` tells the App of a 401 of the current session at once, and `requestJson()` holds the answer until the purge ends.
- An API answer of A that was in flight at the session end. Fix: the same hold in `requestJson()`. Every screen reads through `requestJson()`, so one place covers all screens.
- The Vitest recorder of packet 071 did not wrap the text setters. It missed the live mark text. It now wraps `nodeValue`, `textContent` and `data`, as the Playwright recorder does.
- Known gap: a render that a user action causes during the purge, for example the busy mark of a Refresh, is possible. It shows no data. React has no way to freeze every state change, and the window is one Cache Storage round trip.

## 2026-12-21: why the App learns of a screen 401 before the purge

- The first version purged inside `failureOf()` only. Then the App learned of the end only after the purge.
- That broke the rule of packet 051 round 3 (finding 1): the fail-closed mark is set before the purge. With a held Cache Storage, a failed resume read then never showed the sign-in link. `web/src/sessionChanged.test.tsx` found it.
- Fix: `registerSessionEnd()` in `api.ts`, in the style of `registerAdminGate()`. The listener runs the existing `onSignedOut()` of the App synchronously. `endSession()` changes no React state before the purge, so the call renders nothing.
- Consequence (changed reviewed behaviour): the first 401 of a session decides its reason, also when the screen discards that answer. Packet 051 round 4 let only the answer that the screen kept decide. Both reasons fail closed: `session_changed` reads `/me`, and `unauthenticated` shows the sign-in link.

## 2026-12-21: the held 403 of the admin switch case

- Packet 040 tested that a 403 of A during an account-switch purge stops the switch, and that a fresh `/me` decides.
- Now the 403 answer waits for the purge. The switch applies the `/me` answer of B first. The 403 then belongs to the old session epoch, so it reports no loss.
- Under DEC-48, the request of A carries the token of A. So its 403 says nothing about the access of B. The end state of the test is the same: B, an administrator, sees the administration link.

## 2026-12-21: flushSync for the hide after the purge

- `web/src/AppLive.test.tsx` "after a 4001 and the same user, the search memory and the browser state are gone" failed after the move.
- Cause: the hide and a fast `/me` answer of the same user landed in one React batch. The loading view never committed, so the search form never unmounted and kept its term.
- Fix: `endSession()` commits the hide with `flushSync` right after the purge. Packet 034 uses `flushSync` in the same way for the resume and the restore.

## 2026-12-21: a Cache Storage that never answers

- With this packet, the last view of A stays on the screen until the purge ends. If the Cache Storage never answers, it stays. It sends nothing with a token, and every API answer waits.
- Before this packet, the view hid at once and showed "Loading." for ever in that case.
- A time limit can hide the view after, for example, 1 second. But then the tab renders before the purge, so AC-29 rule 7 fails in that case. This is a decision for David. The spec, "Follow-ups", gives the two options.
- A Cache Storage step that fails (a rejected promise) is different. The App then shows "Loading.", as before.

## 2026-12-21: the first frame of a background tab

- The first `make e2e-dev` run failed the account switch case. The render snapshots of both tabs were clean. One frame snapshot was not:
  - `frame of /tasks/019ae4c0-... (live close 4001): Cache Storage holds pm-e2e-034-seed`
  - `... the delete that removed the seeded cache started after this moment`
- So the first animation frame came before `caches.keys()` answered. The delete needs that answer to know the cache names, so it had not started.
- No application code can end an asynchronous browser call before the next animation frame. The frame comes from the browser, not from a change of the document.
- A frame with no change of the document shows only the view already shown (AC-29 rule 9). A hidden tab of a person paints no frame at all (packet 071 log).
- The catalogue text of AT-108.35, AT-108.37 and AT-108.39 is "clears its cached pages before it renders anything". The first-frame cases AT-108.19, AT-108.21 and AT-108.24, and DEC-50.9 A, name the history state and the storage.
- Decision: the Playwright cases check the Cache Storage at the render snapshots, and record the frame evidence in an annotation and a log line. The brief asked for the first frame too, so this is a decision for David (spec, "Follow-ups").

## 2026-12-21: PM-33 A, F1 of packet 034

- The first `make e2e-dev` run also failed both orders of `e2e/tests/at108-screen-signed-out.spec.ts`. The step held the Cache Storage delete and expected the user bar gone during the hold.
- That is F1 of PM-33 A: "hide the content, wait for the purge, then show the signed-out view". The hide is a render, so AC-29 rule 7 (C) puts it after the purge.
- The step now expects no sign-in link during the hold, and the signed-out view after the release. This changes a David answer of packet 034, so the PR lists it for review.

## 2026-12-21: round 2, the freeze of the old screens

- Codex found that the old screen stayed live while the purge waited. A queued `task.left_board` reload removed a card. A column choice rendered unseen cards and write the choice back to the purged sessionStorage.
- Options:
  - Set `inert` on the content. That is a change of the document, so it counts as a render in the packet 071 recorders. jsdom also does not apply it.
  - Unmount the screens. That is a render too.
  - Stop the work at its source, with no change of the document. We chose this option.
- `sessionFreeze.ts` adds a window capture listener for the user input events. It runs before the root listener of React, so a stopped event reaches no screen. It also cancels the default action, so a browser does not move the focus or follow a link.
- The column choice and the history writers check `sessionFrozen()`. A later screen that uses these writers gets the same guard.
- The live client gets `halt()`. It does what a 4001 close does: it drops the queued reloads and tells no listener. `liveContext.ts` registers it as a freeze hook, so the App does not need the client object.
- The freeze ends in a layout effect when the App commits a session state other than the frozen one. Then the old screens are unmounted or replaced.

## 2026-12-21: round 2, the 401 recovery choice

- Round 1 chose the recovery with the reason of the first 401. That broke the packet 051 round 4 rule: a discarded `unauthenticated` answer sent the user to Sign in before a kept `session_changed` answer came.
- The fix separates the two steps:
  - `started`: the first 401 of the current session freezes the screens and starts the purge. The token stays, so each later 401 of the session still records its reason.
  - The choice: `requestJson()` sets the reason of each answer on the session again just before the screen gets it. A screen that keeps the answer calls `onSignedOut()`, which reads that reason.
- A fallback is needed when no screen keeps an answer. `requestJson()` counts the requests of each session in flight. When the count of an ended session reaches 0, `settled` chooses with the last reason. Without it, the frozen view can stay for ever.
- A `/me` answer that applies while the screens are frozen gets a new session epoch and a new session handle. The old screens then remount, as after a session end.

## 2026-12-21: round 2, the generalising check

- Live events: `halt()` covers the board, the task page and the inbox. Their debounce timers go with the reset of each subscription.
- Timers: the notification poll skips while frozen. The `AppShell.tsx` timer changes only a ref.
- Pending request answers: `requestJson()` already holds them until the purge ends.
- `/me` answers of the same user during a purge now apply after it. Before, a focus refresh during the purge rendered at once.
- User actions: the window capture listener.
- Storage writes: `saveColumn()`, `rememberTaskOpening()`, `markBoardEntry()`, `replaceQuery()` and `navigate()`. The deletions `readColumn()`, `dropForeignColumns()` and `dropForeignEntry()` stay, because they only remove data.

## 2026-12-21: round 2, PM-232 A

- David accepted the render-snapshot checks. The first frame of a background tab is diagnostic evidence only. No time limit and no expected-fail mark.
- Step 1 of round 2 ran the checks on `ac2bc69` in a clean export in `/dev/shm`. The reason: the round 2 edits started in the worktree while the first attempt ran.

## 2026-12-21: round 2, the task page rendered its own 401 answer

- The first final `make e2e-dev` run failed "the screen 401 before the /me 401" in `e2e/tests/at108-screen-signed-out.spec.ts`. A frame after the 401 showed "All projects" on the task page.
- Cause: after the early purge, `requestJson()` gave the 401 answer to the task page. The App then started a second purge before the hide. React rendered the page answer in the meantime. The back link read the purged history state, so it showed "All projects".
- In Vitest the fake `caches.keys()` answered in microtasks, so the hide came first. The new test answers the second purge in a later task, as a browser does. Then it fails without the fix.
- Fix: when the purge of the first 401 ended during the same freeze, `endSession()` commits the hide at once. `useApiData` calls `onSignedOut()` before it sets its result, so the page unmounts first. The freeze blocked every write since the purge, so a second purge is not needed.

## 2026-12-21: round 3, the kept answer chooses

- Codex found that the last 401 answer to arrive still chose the recovery. Both answers waited for the held purge. After it, the second delivery set its reason and called `settled()` before the screen continuation of the first answer ran.
- Options:
  - Carry the reason on each signed-out result. Every screen then passes it to `onSignedOut()`. That changes about 30 screen files.
  - Hand the answers of an ended session to their callers one at a time. We chose this option.
- `handOver()` sets the reason of one answer and gives it to its caller. A caller that keeps it calls `onSignedOut()` in the same microtasks. The next answer and the `settled` fallback wait for a message task.
- A message task, not a timer: a test clock or a Playwright clock holds the timers, not the message tasks.
- Generalising check: `adminRequest()` reports each admin 401 at once, kept or not. That is the packet 018 gate design, from before this packet. With the hand-over, it reads the reason of its own answer. `useApiData` drops a superseded answer before it calls `onSignedOut()`. `fetchMe()` is the read of the App itself. No other path lets a discarded answer choose.
- The background checks of Hermes on `f2468eb` all passed (PM-234 A). Round 3 reran `make lint` and `make test` only. It touched no e2e spec.

## 2026-12-21: round 4, the reason travels on the answer

- Codex found the same race for the third time. Each 401 still wrote the reason on the session handle. A superseded body can resolve after the hand-over and before the screen reads the reason.
- So the design changes, not the order:
  - The signed-out answer carries `reason`. The handle gets an `ended` flag only, for `started()` and the fail-closed mark.
  - The callback type `OnSignedOut` takes the reason. The compiler found every call site, 22 in all, and each passes the reason of its own answer.
  - The fallback reads the reason of the newest request of the session by start order, from a map that only the fallback reads.
- Round 3 chose the hand-over to avoid the change of about 30 screen files. That choice was wrong: an ordering rule cannot stop a writer that runs at any time.
- The new Vitest case sweeps the late body over 0 to 15 microtasks. On the `2c2f674` code, the offsets 4 and 5 failed. All pass now.
- Generalising check, every read and write of the end flag and the reason:
  - `api.ts`, `unauthorised()`: sets `ended` and records the reason for the fallback. It returns the reason on the answer.
  - `api.ts`, `currentSessionEnded()`: reads the flag. The App uses it as a gate only.
  - `api.ts`, `requestJson()`: reads the flag to plan the fallback, and reads the newest reason only in the fallback.
  - `App.tsx`, `onSignedOut(reason)`: chooses from its argument only.
  - `live.ts` (4001) and the session channel: they call `endSession(true)`. No answer reason takes part.
  - `useBoard.ts`, `forwardSignedOut()` and the stale-generation check: the board reports the 401 of an answer whose data it drops. This is an earlier board design. The board keeps the 401, so it passes the reason of that answer.
  - `adminSession.ts`, `adminRequest()`: it reports each admin 401 with its own reason (packet 018 design).
  - No shared reason remains. A discarded answer can set the flag and the fallback reason only.

## 2026-12-21: round 4, the search term after a frozen session

- A 4001 starts the recovery and a held purge. A focus `/me` of the same user then replaces the recovery. It applied with a new epoch, but the search memory and the typed text stayed.
- Fix: an answer that replaces a frozen session drops the search memory. The search form key holds the session epoch.

## 2026-12-21: round 5, the 401 status, ended-session data and every purge

- Finding 1: `unauthorised()` read the body before it started the end. A stalled body let another answer render while the Cache Storage still held data. The end now starts on the status. The body gives only the reason.
- Finding 2: after the purge, a successful answer of an ended session reached a mounted screen. Such an answer now gives `failed`.
  - The first version held the answer until the App chose the end. `web/src/AdminTeamMembers.test.tsx` then hung: the screen awaits three requests together, and nothing chose. So the answer fails at once. It shows no data.
- Finding 3: `purgeEnd()` tracked only the newest purge. It now tracks a set of purges. `signOut()` waits for `purgeEnd()` before it navigates.
- A wait for every purge in the App views broke the packet 051 tests. There, a failed `/me` read must show the sign-in link while a stuck first purge waits. Each purge is complete by itself, so each view waits for its own purge only.
- Generalising check, every place that delivers data to a screen or ends the hold:
  - `api.ts`, `requestJson()`: waits for every purge. A 401 answer carries its reason. Any other answer of an ended session gives `failed`.
  - `api.ts`, `apiFetch()` direct callers: `fetchMe()` (the `/me` read of the App) and `signOut()`. `signOut()` waits for every purge before it navigates.
  - `App.tsx`, `endSession()`: commits the hide after its own complete purge, or at once when the purge of the first 401 ended during the freeze.
  - `App.tsx`, `apply()` of a `/me` answer: an account switch waits for its own complete purge. A same-user answer waits for `purgeEnd()` when a purge runs.
  - `App.tsx`, resume and page show: they only hide, with `flushSync`. They deliver no data.
  - `live.ts`: a freeze halts the client, and a 4001 close tells no listener. No frame reaches a screen of an ended session.
  - Screen hooks: the debounce timers of the board, the task page and the inbox go with the halt. The notification poll skips while frozen. Every screen read goes through `requestJson()`.

## 2026-12-22: round 6, rebase onto packet 076

- `origin/main` moved to `0e34840` (packet 076, team board screen). The rebase stopped once, with five content conflicts. Each one kept both sides:
  - `web/src/Board.tsx`: the import of packet 076 (`BoardTarget`), plus `type OnSignedOut`.
  - `web/src/TaskForm.tsx`: the imports and the `onBoardDenied` prop of packet 076, plus `OnSignedOut`.
  - `web/src/columnRange.ts`: the `rejected` flag of packet 076, plus the signed-out `reason`.
  - `web/src/route.ts`: the `ReturnState` type of packet 076, plus the `sessionFrozen()` guards of `markBoardEntry()` and `navigate()`.
  - `web/src/useFilterOptions.ts`: the team board reads and the `onDenied` and `refresh` parts of packet 076, plus `OnSignedOut`.
- The auto-merged `App.tsx`, `TaskDetail.tsx`, `useBoard.ts` and `useTaskPage.ts` keep every packet 073 change. The compiler found the two packet 076 sites that took `() => void`.
- Reviewer finding 1: `TeamBoardList.tsx` and `useTeamFilterUpkeep()` in `Board.tsx` take `OnSignedOut`. The upkeep passes the reason of its project read. A new Vitest case covers the team board list.
- Generalising check of the packet 076 code:
  - `onSignedOut`: every declaration uses `OnSignedOut`, and every call passes the reason of its own answer.
  - `useApiData`: `TeamBoardList.tsx` uses it, and it passes the reason.
  - `requestJson`: `getBoard()` for a team board, `getTeamBoardProjects()`, `listTeamBoards()`, `listTeamPeople()` and `listCreatableProjects()`. So the answer hold, the ended-session rule and the reason apply.
  - `apiFetch` and `fetch`: no new direct call. `columnRange.ts` calls its `ColumnFetch` argument, which is a `requestJson()` read.
  - `history.pushState` and `replaceState`: only in `route.ts`. The new team board return state goes through `markBoardEntry()` and `navigate()`, which check `sessionFrozen()`. `dropForeignEntry()` only removes data.
  - `localStorage.setItem` and `sessionStorage.setItem`: no new call.
- Reviewer finding 2: the spec now says that only the session-end views wait for their own purge. A same-user `/me` answer waits for every running purge.
- Reviewer finding 3: the e2e step also expects the signed-in view during the held delete.

## 2026-12-22: round 7, rebase onto packet 079

- `origin/main` moved to `be7ed2f` (packet 079, team board drag). The rebase stopped once, in the imports of `web/src/route.ts`. The resolution keeps both imports, `isPositionKey` of packet 079 and `sessionFrozen` of packet 073.
- Every history writer of `route.ts` still checks `sessionFrozen()`. Packet 079 adds no new writer.
- The compiler found one semantic clash. `extend()` in `useBoard.ts` (packet 079) rebuilt a signed-out result without its reason and called `signedOut()` with no reason. It now carries and passes the reason of its column read.
- `App.tsx`, `App.test.tsx`, `Board.tsx` and `TaskDetail.tsx` merged with no change to the packet 073 parts.
- The text of review nits 1, 2 and 4 is not on this host. So the PR draft does not list them yet.
