# Test Plan: live-board

Path: `docs/test-plans/029-live-board.md`

## What changed
- New web modules: `live.ts` (the live client), `liveContext.ts` (the client of the session), `useLiveBoard.ts` (the board subscription) and `LiveIndicator.tsx`.
- `useBoard.ts`: a live column reload unit, the departure notice and the purge. Also the drop of queued reads at a session end, and the last update time.
- `Board.tsx` shows the indicator. `App.tsx` owns one live client for each signed-in session and takes the resume path on a 4001 close.
- `testSetup.ts` gives every Vitest test an inert `WebSocket`. `liveTestSupport.ts` holds the fake sockets.
- The AT-108 Playwright cases two tabs, account switch and session expiry use the strict frame check. The screen 401 case runs with a silent live mock. New case `e2e/tests/live-board.spec.ts`.
- Two API tests. No change in `api/src/`, no migration and no new dependency.

## Acceptance tests (06 and 03)
- AT-62 (C), project board parts: `BoardLive.test.tsx` (the move, the counts in place, the drag hold, the filter-leave notice, the indicator) and `e2e/tests/live-board.spec.ts`. The task detail, team board and project page parts are later packets.
- AT-65 (C), board part, in `BoardLive.test.tsx`:
  - "a reconnect drops the reloads of the old connection ..."
  - "a server restart with refused attempts ..." (a long outage with 30 changes).
- AT-66 (C), client part: the marker checks in `BoardLive.test.tsx` and `AppLive.test.tsx`.
- AT-90 (C), client part: "a reconnect to a lost board shows the denial and removes every card".
- AT-96 (C), live reorder part: `api/tests/test_live_at96.py` and "a reorder frame reloads the column in the new order ...". The Playwright case also reorders. Packet 033 measures the time.
- AT-107 (C), the Increment 2 part (DEC-45.15, R-014): the purge on `subscription.closed`, the drag cancel and the web test of `view.refetch` in `BoardLive.test.tsx`. Packet 030 adds the editor purge.
- AT-108 (C), the live parts: `AppLive.test.tsx`, "a 4001 close ..." in `BoardLive.test.tsx`, and the three strict Playwright cases.
- AT-132 (C / P), RT-07 part: `api/tests/test_live_restart.py` and "a server restart with refused attempts ends with one load of the saved state".
- AT-31 and AT-136 (C / P): "a live reload keeps the focus on a control that stays on the page". Packet 033 runs the manual sessions.

## Acceptance criteria coverage
Client (`web/src/live.test.ts`, fake socket and fake timers):
- AC1:
  - "the client opens the live address with the subprotocol, sends hello first, then one subscribe each"
  - "the live address follows the page scheme and host, with no token"
  - "a subscribe on an open connection goes out at once, and the server answers drive the handlers"
  - "an unknown sub, an unknown frame type, a heartbeat and malformed JSON change nothing"
  - "subscription.closed closes the subscription. Renew subscribes again with a new sub, and the old sub is dead"
  - "error closes the subscription with the kind error", "close() of a subscription sends unsubscribe"
- AC2:
  - "after a close the client reconnects with backoff, and subscribes again with new sub IDs"
  - "the backoff doubles with jitter from 1 to 30 seconds, and the first frame resets it"
  - "retryDelay stays within half and all of the ceiling, and never under 1 second"
  - "a visibility change to visible and an online event end a reconnect wait at once"
  - "60 seconds without a frame close the socket and start a reconnect"
  - "a 4003 close reconnects only at the next visibility change, not on a timer"
  - "a close before the open asks for a session check, then reconnects with backoff"
  - "pagehide closes the socket and stops the client"
  - "dispose closes the socket, and a late close event of it changes nothing"
  - "the client tells its listeners each state change"
- AC9: "a 4001 close drops the queued work first, then reports the session end, and never reconnects"

Board (`web/src/BoardLive.test.tsx`, a real `LiveClient` on a fake socket):
- AC3:
  - "a reconnect drops the reloads of the old connection and loads the board again"
  - "a server restart with refused attempts ends with one load of the saved state"
  - "a reconnect to a lost board shows the denial and removes every card"
- AC4:
  - "the indicator shows Live, then Reconnecting with the time of the last update"
  - "a board without a live client shows no indicator"
- AC5:
  - "a move gives one reload for each named column, and the counts update in place"
  - "a column waiting in the queue gets no second unit, and a frame during its run queues one more"
  - "a live reload keeps the filters of the address"
  - "on the narrow view, the column counts follow a live reload"
  - "Load more after a live reload uses the cursor of the reload"
  - "a filter change drops a queued live reload, and the board loads the new filter"
- AC6: "a live reload waits while a drag runs, and runs after the drag ends"
- AC7:
  - "a card that leaves a filtered board gives the filter notice, which names no task"
  - "task.left_board removes the card, reloads its column and says that a task left"
  - and the no-notice check in the move test
- AC8:
  - "subscription.closed purges the board at once and the reload shows the denial"
  - "subscription.closed during a drag ends the drag with the lost-drag notice"
  - "view.refetch drops the queued reloads, purges the board and keeps only what the reload returns"
  - "an error answer purges and does not subscribe again on the same connection"
- AC9: "a 4001 close reports the session end and no queued reload goes out after it"
- AC10: "a live reload keeps the focus on a control that stays on the page"
- AC11 (web part): "a reorder frame reloads the column in the new order, once for two frames, without the marker"
- AC12: the marker checks in the reorder test and the reconnect test

App (`web/src/AppLive.test.tsx`):
- AC9 and AC13:
  - "a signed-in tab opens one live connection with the CSRF token of its session"
  - "no session, no live connection"
  - "a 4001 close hides the content at once, reads /me without the marker and purges on a 401"
  - "a 4001 close after a sign-in of B shows only B and opens a new connection for B"
  - "a close before the open checks the session with /me, and a valid session stays signed in"
  - "a refused handshake of an ended session purges the tab through the /me 401"
  - "a sign-out in this tab closes the live connection"

API (pytest, PostgreSQL 17 in testcontainers, a real Uvicorn server and a real WebSocket client):
- AC11: `api/tests/test_live_at96.py::test_reorder_reaches_a_second_board_subscriber`, `test_rejected_reorder_sends_no_frame`
- AC3: `api/tests/test_live_restart.py::test_restart_closes_reconnects_and_matches_the_saved_state`

Browser (`make e2e-dev`):
- AC13: `e2e/tests/at108-two-tabs.spec.ts`, `at108-account-switch.spec.ts` (both cases), `at108-session-expiry.spec.ts`, and `at108-screen-signed-out.spec.ts` (both orders, silent live mock). Repository checks in `tests/test_e2e_at108.py`: `test_focus_check_only_for_focus_cases`, `test_live_cases_check_before_any_focus`, `test_switch_has_no_old_read`, `test_focus_gap_is_named`, `test_round3_hold_query_phases_and_account`.
- AC14: `e2e/tests/live-board.spec.ts`. `tests/test_e2e_runner.py::test_tests_use_roles_and_no_sleep` covers it.
- AC15: `git diff --stat origin/main` and review of the documents.

## Adversarial cases (beyond the spec edge cases)
1. A frame with a `sub` of an old subscription after a renew changes nothing ("subscription.closed closes the subscription ...").
2. Malformed JSON, a JSON array and a frame without `type` change nothing ("an unknown sub ...").
3. A 4001 close event of a socket that the app already disposed reports nothing. Tests: "dispose closes the socket ..." and "a sign-out in this tab closes the live connection".
4. A rejected reorder sends no frame (`test_rejected_reorder_sends_no_frame`).
5. A steady stream of frames for one column queues at most one waiting unit ("a column waiting in the queue gets no second unit ...").
6. A live case that gives the background tab the focus before the clearing check fails the repository check (`test_live_cases_check_before_any_focus`).
7. Mutation runs: without the drag hold, and without the drop of queued reads at a 4001, the matching `BoardLive.test.tsx` tests fail.

## Edge cases
- Two frames of one move in one window: the move test.
- A filter change while a live unit waits: "a filter change drops a queued live reload, and the board loads the new filter".
- A refused handshake with a valid session: "a close before the open checks the session ...".

## Commands
- `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`
- `UV_NO_SYNC=1 PYTHONPATH=api/src make test`
- `UV_NO_SYNC=1 PYTHONPATH=api/src make security`
- `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`
- `UV_NO_SYNC=1 PYTHONPATH=api/src make e2e-dev`, then `make e2e-clean`

## Results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3522 passed. Vitest 720 passed in 34 files.
- `make e2e-dev`:
  - run 1 (`90cdf9b3a6d0`): 40 passed, 1 failed. The two-tab case armed its recorder while the focus refresh of tab one was in flight. That refresh painted the view of the still valid session before the logout. The case now waits for a stable view of tab one before the arm.
  - run 2 (`5083bc52d1b1`): 41 passed.
  - run 3 (`c9c01af2e2bd`): 41 passed.
- `make e2e-clean` leaves no container, network, volume, image tag or temporary folder.

## Round 2
Codex reviewed `6c49699`. Each fix has a test, and each finding has a generalising check. A mutation run reverts each fix alone, and the named tests then fail.

| Finding | Fix | Tests | Generalising check | Mutation run |
|---|---|---|---|---|
| 1 | A 4001 unmounts every screen before `/me` | "a 4001 stops a queued board read, and a same-user /me shows only a fresh board" | "after a 4001 on %s, no screen request goes out before /me answers", for six routes | 5 tests fail |
| 2, first part | A close before the first valid frame checks `/me` before the next retry | "a %i close before the first valid frame checks /me, and the retry waits for the answer" | The same test for 1006, 1008, 1011, 1012 and 4002, and "a %i close after a valid frame retries without a /me check" | 5 tests fail |
| 2, second part (PM-108 A) | The session-end signal over `BroadcastChannel` | "a tab that waits after a 4003 purges at once on the session signal of a sibling", "an account change posts the session signal ...", "%s only starts the purge and the /me read" | "a %s posts one content-free session signal", for a 4001, a `/me` 401, a `/me` 403, a screen 401 and a sign-out. E2E: `at108-evicted-tab.spec.ts` | 2 tests fail |
| 3 | The purge closes the create form and drops the filter options | "a purge with the create form and the filters open leaves no text of any read answer" | The same test reads every protected text of every read answer | 1 test fails |
| 4 | Every close drops the queued and held reloads of the connection | "a %i close drops a queued reload and a drag-held reload of the old connection" | The same test for 1006, 1012, 4002 and 4003 | 4 tests fail |
| 5 | The deferred load decides the held departures | "%s gives the departure notice once after the drop" | Four kinds of held work, with and without a deferred load | 2 tests fail |
| 6 | The measured range, and no notice for a card of an incomplete column | "a card pushed after the loaded range by a reorder gives no departure notice" | "task.left_board in a column of %i cards reloads the measured range", for 3, 50, 60 and 100 cards | 1 and 2 tests fail |
| 7 | Background work sets `aria-disabled`, not `disabled` | "a focused Move to button keeps the focus during a held live reload and after it". E2E: the held reload in `live-board.spec.ts` | "no board control becomes disabled during a %s", for a live reload, a focus load and a reconnect load | 4 tests fail |
| 8 | Only a valid frame resets the backoff and rearms the watchdog | "%s counts for nothing: no backoff reset and no watchdog rearm" | Five kinds of ignored input | 2 tests fail |
| 9 | The second account switch case records both tabs | `at108-account-switch.spec.ts`, the step "no frame of either tab after the switch showed data of A" | `tests/test_e2e_at108.py::test_every_live_case_records_and_checks_its_frames` | Review of the repository check |
| 11 | Each API test of the changelog has its own sentence | Review of `CHANGELOG.md` | `tests/test_packet_029_docs.py`: no sentence of more than 25 words and no semicolon in the documents of this packet | Review of the repository check |

Two older tests changed with finding 7. Each now expects an inactive control that keeps the focus:
- `Board.test.tsx`: "the move buttons stay disabled until the newest board answer arrives" now checks `aria-disabled` and a click that sends nothing.
- `BoardNarrow.test.tsx`: "Cancel during a pending background load after a failure gives focus to Refresh".

Finding 10 is a Follow-up in the PR draft (David).

### Round 2 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3536 passed. Vitest 773 passed in 34 files.
- `make e2e-dev`: runs D (`b355a2187fb9`) and E (`828308d8206e`) passed 42 tests each. Runs A and C failed first. The PR draft records the cause and the fix of each.
- `make e2e-clean` leaves nothing of a run.

## Round 3
Codex reviewed `36eeaf3`. Findings 1, 2, 3 and 5 share one root cause: work of an old connection, access state or session survives the change. One fix covers them: the request gate of the session and a token on every queued unit.

| Finding | Fix | Tests | Generalising check | Mutation run |
|---|---|---|---|---|
| 1 | A purge advances the access generation. A queued write does not start, and a late write answer reports nothing | "a create queued behind a held read does not go out after a view.refetch", "a reorder that answers after a purge announces nothing of the old card" | The matrix below | 2 tests fail |
| 2 | Every confirmed end closes the request gate in the same call | The matrix rows "401" and "sign-out" | The matrix below | 2 tests fail |
| 3 | A 4001 advances the epoch and purges the search memory and the browser state before `/me` | "after a 4001 and the same user, the search memory and the browser state are gone", "a late 401 of the old board after a same-user 4001 leaves the new session signed in" | The matrix row "4001" | 2 tests fail |
| 4 (PM-109 A) | A fresh document posts `session-changed` | "a fresh document posts session-changed once at its first confirmed user", "a fresh-tab sign-in of B clears the evicted, unfocused board of A". E2E: the second case of `at108-evicted-tab.spec.ts` | The matrix row "4001" for the receiver path | 1 test fails |
| 5 | The full load after `subscribed` carries both generations, also when a drag defers it | "a %s live full load does not run after a %s" | Queued and deferred, for a socket close and a purge | 2 tests fail |
| 6 | The `/me` check is not a wakeable wait | "online and visibilitychange during the /me check open no socket" | The same test checks both events | 1 test fails |
| 7 | Each departure candidate is checked through the paginated API | "a filter departure from a paginated column gives the notice after the check", "a move split over two windows gives no false departure notice" | "a card pushed after the loaded range by a reorder gives no departure notice" also runs the check | 2 tests fail |
| 8 | Positional reorder buttons use `aria-disabled`. A live purge skips the focus restoration | "a focused Up button keeps the focus when a live reorder makes its card first", "a purge that closes a focused create form moves the focus nowhere". E2E in Chromium: two steps of `live-board.spec.ts` | `BoardOrder.test.tsx` checks the positional state of the four end buttons | 1 test fails each |
| 9 | Fake timers at 299 ms and 300 ms. A real drop with a held write | "the debounce window ends exactly 300 ms after its first frame", "a drop sends its write first, and the held live reload goes after the write" | Not applicable | Not applicable |
| 10 | STE wording without "could" and "would" | Review of the documents | `tests/test_packet_029_docs.py` also finds "should", "may", "might", "would" and "could" | Review of the repository check |

The matrix of the common root cause, in `web/src/AppLive.test.tsx`:
- Test: "a %s drops the stale board units that are %s".
- The changes: a socket close, a purge, a 4001, a 401 and a sign-out.
- The units: a column reload, a live full load and a create. Each waits behind a held column read, queued or held by a drag.
- After each change, the column reload and the live full load never go out. The create goes out only after a socket close, because a socket close ends no session and no access.

Older tests that changed in round 3:
- `BoardOrder.test.tsx`: the end buttons are now inactive and focusable (`positional()`), not disabled.
- `BoardLive.test.tsx`: the departure tests stub the check reads, the task read and the column page of 200 cards.
- `AppLive.test.tsx`: the session-end posts are counted without the `session-changed` post of a fresh document.

### Round 3 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3536 passed. Vitest 800 passed in 34 files.
- `make e2e-dev`: runs C (`86842eef525b`) and D (`2a259526affc`) passed 43 tests each. Runs A and B failed first on test faults. The PR draft records each cause and fix.
- `make e2e-clean` leaves nothing of a run.

## Round 4
Codex reviewed `d8838dd`. This is the final round (David, PM-113 A). Each fix has a test, and a mutation run that reverts the fix fails the test.

| Finding | Fix | Tests | Mutation run |
|---|---|---|---|
| 1 | A loading tab drops a `/me` answer that predates a session signal and reads `/me` again | "a loading tab drops its first /me answer after the signal of %s", for a sign-out and an account switch. A mutation observer proves that no frame shows A | 2 tests fail |
| 3 | A running live unit checks its token before each request and after each answer | "a live column reload in flight at a socket close applies nothing of a complete answer", "a live column reload in flight at a socket close applies nothing", "a live full load in flight at a socket close applies nothing" | 2 tests fail. The paginated case tests the check before the request |
| 4 | A denied board read closes the create form and drops the filter options | "a denied board read closes the create form and drops the filter options, and keeps the message" | 1 test fails |
| 6, first part | Explicit `task.left_board` cards count outside the bound | "twelve task.left_board frames give the notice for all twelve" | 1 test fails |
| 7 | A queued column unit records the filter generation | "a queued column reload of an older filter does not run after the filter changes" | 1 test fails |

Findings 2 and 5 are Follow-ups (PM-113 A). The spec, "Risks and open items", lists them.

### Round 4 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3536 passed. Vitest 808 passed in 34 files.
- `make e2e-dev`: runs A (`ebca3dac45ce`) and B (`8bbf3485f018`) passed 43 tests each.
- `make e2e-clean` leaves nothing of a run.

## Round 5
Codex reviewed `3df2f47`. This is the final round (David, PM-114 A). Only blockers 1 and 2 are fixed.

| Finding | Fix | Tests | Mutation run |
|---|---|---|---|
| Blocker 1 | `requestJson` holds each answer of a request that started during a session doubt until `/me` confirms the shown user | "an evicted tab never shows the board answer of B under the user bar of A", "after a reconnect, the first valid frame settles the doubt" | Without the check in `requestJson`, 1 test fails. Without the doubt at a live close, 1 test fails |
| Blocker 1, generalising check | Every kind of board-data read passes through the gate | "during a session doubt, the answer of a %s waits for the /me check and is dropped", for a board load, a live column reload, Load more, the filter options and the create form | Without the check in `requestJson`, 5 tests fail |
| Blocker 2 | A live column reload that the API denies runs the board purge | "a live column reload answered %i runs the board purge", for 403 and 404 | 2 tests fail |

The generalising check found that the create form reads bypass the board queue. So the check moved from the board request gate to `requestJson`, the one function of every screen request.

One older test changed: the matrix "a %s drops the stale board units that are %s". After a socket close, its `/me` stub now answers with the same user. The doubt check reads `/me` there.

### Round 5 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3536 passed. Vitest 817 passed in 34 files.
- `make e2e-dev`: runs A (`aa0a9edaf313`) and B (`1ab0d723f005`) passed 43 tests each.
- `make e2e-clean` leaves nothing of a run.

## Round 6
Codex reviewed `e4cf9ca`. This is the last round (David, PM-115 A). Only blockers 1 and 2 are fixed.

| Finding | Fix | Tests | Mutation run |
|---|---|---|---|
| Blocker 1 | Only the first valid frame of a live connection ends a session doubt. Each held answer gets its own `/me` check | "after an eviction, a /me check of A does not end the doubt, and a later answer of B never shows under A", "the doubt of an eviction ends only at the first valid frame of a new socket" | With a `/me` check that ends the doubt, 2 tests fail |
| Blocker 2 | A screen 401 goes to the screen before any doubt check | "a screen 401 during a doubt purges at once when the /me check is %s", for a held and a failing check | Without the early 401, 2 tests fail |

Older tests that changed: four App tests counted the `/me` reads after a signal or a 4001. Each screen answer of the doubt now adds a `/me` check, so they check the first read and a lower bound. The fresh-tab test gives each later check its own answer of B.

### Round 6 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3536 passed. Vitest 821 passed in 34 files.
- `make e2e-dev`: runs C (`a775f848ab45`) and D (`9b564648f5cb`) passed 43 tests each. Run B failed the restored-tab case on a test race. The PR draft records the cause and the fix.
- `make e2e-clean` leaves nothing of a run.

## Round 7 (DEC-48, David, PM-117 A)
This round merges `main` at `e90e3b4` (packet 051) and simplifies the session handling. The server binding of DEC-48 refuses every read of another session. So the client session checks of rounds 2 to 6 go, with the tests that only tested them.

Removed tests and the reason:
- "a fresh document posts session-changed once at its first confirmed user": the fresh-document signal is gone.
- "a fresh-tab sign-in of B clears the evicted, unfocused board of A": the same reason. The E2E case now covers this path through a reconnect.
- "a loading tab drops its first /me answer after the signal of %s": the loading-tab rule is gone.
- "an evicted tab never shows the board answer of B under the user bar of A": the session doubt is gone. The server refuses the read of A.
- "after a reconnect, the first valid frame settles the doubt": the same reason.
- The round 6 test of the end of the doubt after an eviction: the same reason.
- "the doubt of an eviction ends only at the first valid frame of a new socket": the same reason.
- "during a session doubt, the answer of a %s waits for the /me check and is dropped" (`web/src/BoardLive.test.tsx`): the same reason.
- The rows "me 401" and "me 403" of "a %s posts the session signal": `/me` alone no longer posts the signal.

Adapted tests:
- "a session signal makes a tab of A read /me and show only B": a receiving tab posts nothing.
- "a screen 401 after an eviction purges at once when the /me read is %s": the old doubt test, kept for the 401 rule.
- The 4003 signal test and the `/me` counts of the 4001 and signal tests.
- `e2e/tests/live-board.spec.ts`: its in-page reads use `openJson`, so they carry the session token.
- `e2e/tests/at108-account-switch.spec.ts`: the first case keeps the strict frame check with live delivery. The second case uses a silent live mock. So its tab learns of the switch at its focus, and its old read of A gets `401 session_changed`, as in packet 051.
- `e2e/tests/at108-evicted-tab.spec.ts`: the second case sends `online` to the evicted tab. The reconnect gets 1008 on the `hello` of A, and `/me` of B runs the account-change purge.

New test:

| AC | Test | Mutation run |
|---|---|---|
| AC16 | "a %s with 401 session_changed purges the board, and /me of B runs the account-change purge", for a board read and a live column reload | Without the 401 route to the session end, 2 tests fail |

### Round 7 results
- `make lint`, `make security` and `make precommit` pass. The first `make lint` found one long line in `tests/test_e2e_at108.py`. The fix splits it.
- `make test`: pytest 3588 passed. Vitest 850 passed in 36 files. The web build and the no-eval check pass.
- `make e2e-dev`:
  - run A (`619a0416f0e1`): 40 passed, 3 failed. The live-board case read the teams and the task without the session token, so the server answered 401. The case now uses `openJson`. The merge lost the `shownText` import of the account-switch case. The session-expiry case saw two hot reloads of `Board.tsx`: a mutation run edited `web/src` during the run. The dev server serves the worktree, so no source file changes during a run now.
  - run B (`4fb19a083d37`): 43 passed (3.2 minutes).
  - run C (`e1d054c8c346`): 43 passed (2.9 minutes).
- `make e2e-clean` leaves nothing of a run.
- Net line change of the simplification in `web/src`: the branch footprint goes from net 3997 to net 3625 lines, that is 372 fewer. Source code has 174 fewer lines, and tests have 198 fewer.

## Round 8
Codex reviewed `d20eeb2`. David's decisions PM-117 A and PM-113 A stay binding. No session-doubt part comes back.

| Finding | Fix | Tests | Mutation run |
|---|---|---|---|
| 1 | `request()` in `web/src/useBoard.ts` reports a `401` to the app shell before it drops the answer of a stale unit | "a held live column reload that answers 401 session_changed after a socket close purges the board" | Without the report, 1 test fails |
| 1, generalising check | `guarded()` reports the `401` of a stale write before it drops the answer | "a create that answers 401 session_changed after a purge ends the session" | Without the report, 1 test fails |
| 2 | `read()` in `web/src/App.tsx` returns a promise that ends after the answer applies or fails. The live `check` returns it | "after a close before the first valid frame, no socket opens until /me answers" | With a `check` that returns nothing, 1 test fails |
| 3 | A denial in `apply()` advances the access generation | "a %s answered %i ends a queued Create, and the denial message stays", for a board read and a live column reload, each with 403 and 404 | Without the new generation, 4 tests fail |
| 4 | The spec marks the entries that DEC-48 closes in "Risks and open items" | `tests/test_packet_029_docs.py` | Not applicable |

The generalising check found no other site:
- `read()` in `useBoard.ts` reports a `401` before its filter generation check.
- The filter options loader reports a `401` before its own purge check. A stale `guarded()` answer now reports its `401` too.
- `useLiveBoard.ts` handles no request answers.
- `check` is the one path of the live client that waits for a `/me` read.

The first run of the Create case did not end. Its board stub answered `session_changed` also to the reads of B, so the session of B ended again and again. The stub now checks the token, as the server of DEC-48 does. It refuses only the Create of A, so only the fix can end the session.

Follow-up (David): Codex round 8, finding 1. A plain `401` shows the sign-in link without a `/me` read. This is the behaviour of packet 051.

### Round 8 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3587 passed and 1 failed. The failure was one sentence of 26 words in the new log entry. After the fix, `tests/test_packet_029_docs.py` passes, so pytest has 3588 passing tests. Vitest 857 passed in 36 files. The web build and the no-eval check pass.
- `make e2e-dev`: run A (`476b3a5d5dd1`) passed 43 tests (3.2 minutes). Run B (`66801e07e30b`) passed 43 tests (2.9 minutes).
- `make e2e-clean` leaves nothing of a run.

## Round 9
Codex reviewed `8105d42`. This is the last automatic round. David's decisions PM-117 A and PM-113 A stay binding.

| Codex item | Fix | Tests | Mutation run |
|---|---|---|---|
| 1 | A denial in `apply()` also clears the pending live work of the ended units. The connection generation stays | "after a column reload answered %i, a frame on the same socket reloads a column again", for 403 and 404 | Without the clearing, 2 tests fail |
| 2 | A column page of the departure check that answers 403 or 404 applies the board denial and stops the batch | "a departure check whose column page answers %i applies the board denial", for 403 and 404 | Without the denial, 2 tests fail |
| 3 | The departure lookups check the captured connection generation before each request and before the notice | "a socket close during a held departure lookup after a drop stops the lookups" | Without the generation check, 1 test fails |
| 4 | No code change. Two tests show the bounds of PM-113 A | "the departure check reads ten inferred candidates, not the eleventh", "the departure check reads five pages of a candidate, not the sixth" | With a bound of 11 candidates, 1 test fails. With a bound of 6 pages, 1 test fails |
| Wider check | `reloadColumn()` and Load more apply the board denial on a 403 or 404 | "a column read answered with %s %i applies the board denial", for a reorder and Load more, each with 403 and 404 | Without the denial in `reloadColumn()`, 4 tests fail. Without the denial of a Load more page, 2 tests fail |

Wider check, each column or board read in `useBoard.ts`:
- `load()`, the board read: it already applies the denial.
- `liveReload()`: `reloadColumn()` now applies the denial. Before, `liveReload()` applied it itself.
- `loadMore()`: a denied page now applies the denial. Its follow-up reload goes through `reloadColumn()`.
- `reorder()`: its follow-up reload goes through `reloadColumn()`.
- `move()`: its follow-up read is `load()`.
- `stillMatches()`: a denied column page now applies the denial. A denied task read still means that the card left (PM-113 A).
- `decideSaved()`: a task read, not a column read. A denied task read gives the saved notice without a task ID, as before.

Wider check, each loop of a live unit that sends more than one request:
- The page loop of `fetchRange()` in a live reload: `request()` checks the unit token, with its connection generation, before each page.
- The candidate loop and the page loop of the departure check: they now check the connection generation before each request.
- `heldLoad()`: a full load, then the departure check. The departure check now carries the captured connection generation.

One older test changed. Packet 017 showed a column message for a 403 or 404 of the reload after a reorder. These two rows now expect the board denial.

### Round 9 results
- `make lint`, `make security` and `make precommit` pass.
- `make test`: pytest 3588 passed. Vitest 865 passed and 1 failed. The failed test is a round 1 case: "a 4001 close after a sign-in of B shows only B ...". It waited for "Live" for more than one second.
- The cause is a race in the test. Under load, the board subscribes after the fake socket opens. `accept()` then confirms nothing. The new helper `acceptBoard()` waits for the board subscribe and confirms it.
- After the fix, the AppLive suite passes three times, and four parallel runs pass. Vitest then passes 866 tests in 36 files. The web build and the no-eval check pass.
- `make e2e-dev`: run A (`ece9f7313702`) passed 43 tests (3.1 minutes). Run B (`ecdb7449cdbc`) passed 43 tests (2.9 minutes).
- `make e2e-clean` leaves nothing of a run.
