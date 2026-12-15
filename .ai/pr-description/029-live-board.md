## Summary
- Builds "029 Live project board (web)" of spec 025, "Build plan". The spec quotes the section and maps each line to an AC.
- Live client (`web/src/live.ts`): one WebSocket to `/api/v1/live` for each signed-in tab, for the whole session. `hello` with the CSRF token first, then one `subscribe` for each subscription, each with a new `sub` ID.
- State machine: `connecting`, `open`, `waiting` (a reconnect timer), `stopped` (a 4001, a disposal or `pagehide`). Each subscription is `pending`, `subscribed` or `closed`.
- Backoff (P, ARCHITECTURE.md 6.8, "1 to 30 seconds with jitter"). Retry k waits a random time between half and all of min(30 s, 2^k s), at least 1 second. The first valid frame resets k. `visibilitychange` to visible and `online` end a wait. A 60-second watchdog starts a reconnect.
- Close codes: 4001 stops the client and tells the app. 4003 reconnects only at the next visibility change. A close before the first valid frame asks the app for a `/me` check, and the retry waits for the answer. Other codes reconnect with backoff.
- Session end (AT-108, AC-29 rule 7, round 7 DEC-48): a 401, a 4001 and a session signal take the session-end path of packet 051. The screens close, the board data goes, and `/me` decides. A sign-out, an account switch and a session expiry clear every tab at once, with no focus.
- Every queued board unit carries a token with the access and connection generations. A stale unit sends and reports nothing.
- Session signal (round 2, PM-108 A): a tab that learns of a session end posts `session-end` on the `BroadcastChannel` `pm-session`. The signal holds no user data. Every other signed-in tab, also one evicted with 4003, takes the session-end path. A receiver does not post again.
- Round 7 (PM-117 A): the session gate, the session doubt, the fresh-document signal and the loading-tab rule are removed. The server binding of DEC-48 makes them unnecessary.
- Round 8: a stale board unit still reports its `401`. A board denial ends the queued units. The next live retry waits for the `/me` answer.
- Round 9: every column read of the current board applies the board denial on a 403 or 404. The departure lookups stop at a socket close.
- Board (`web/src/useLiveBoard.ts`, `web/src/useBoard.ts`): `column.changed` opens a 300 ms window (DEC-31.4). Then each named column gets one reload unit in the `useBoard()` queue, unless one already waits. Each unit uses the current filters of packet 024. During a drag, the units wait for the drop. A card that leaves the board gives a notice that names no task.
- Indicator (RT-02, KX-01): "Live", or "Reconnecting." with "Last update at HH:MM:SS.".
- AC-29 purge on `subscription.closed` and `view.refetch`:
  - queued and held reloads go, and the board answer goes
  - the create form with its project notes closes, and the filter options go
  - a drag ends with the lost-drag notice
  - the board loads again.
- Reconnect refetch (RT-07): the board loads again after every `subscribed`.
- Packet 034 Follow-up: the strict frame check in the two-tab, account-switch and expiry cases. The account switch also proves that the old page of A sends no read after the switch (the gap of packet 048). The screen 401 case keeps the focus check with a silent live mock.
- New Playwright case `live-board.spec.ts`. API tests for AT-96 and AT-132.
- No change in `api/src/`, no migration and no new dependency.

## Spec
- Spec: `docs/specs/029-live-board.md`
- Test plan: `docs/test-plans/029-live-board.md`
- PR draft path: `.ai/pr-description/029-live-board.md`
- Requirements covered:
  - RT-01, RT-02, RT-05, RT-07, KX-01 and KX-09 (C)
  - AC-27 rules 15 and 19, AC-29 rules 2-5 and 7 (C)
  - DEC-29.1, DEC-29.5, DEC-31.4, DEC-45.1, DEC-45.5, DEC-45.6, DEC-45.15 (R-014) and DEC-37.13 (N-017) (C)
  - ARCHITECTURE.md 6.6 and 6.8 (C / P: the backoff values stay P).
  - DEC-48 (C): round 7 relies on the session binding of packet 051.

## Acceptance Criteria
- [x] AC1: The live client opens `/api/v1/live` with the subprotocol `pm.live.v1` and no token in the address. It sends `hello` with the CSRF token of the session first, then one `subscribe` for each open subscription, each with a new `sub` ID. A frame of an unknown `sub`, an unknown frame type and malformed JSON change nothing. They also reset no backoff and rearm no watchdog.
- [x] AC2: After a close other than 4001 and 4003, the client reconnects with exponential backoff and jitter, from 1 to 30 seconds. The first valid frame of a connection resets the backoff. A `visibilitychange` to visible or an `online` event ends a wait at once. 60 seconds without a valid frame closes the socket and starts a reconnect. A 4003 reconnects only at the next `visibilitychange` to visible or `online`. A close before the first valid frame asks the app to check the session with `GET /api/v1/me` without the marker. The next retry starts only after the answer. A wake event during the check opens no socket. `pagehide` closes the socket and stops the client.
- [x] AC3: After every `subscribed` of the board subscription, also after a reconnect, the board queues one background full load. After a long outage with many changes, the board then matches the saved state, and no change is applied from a replay. When the server restarts with open connections, the client reconnects and its board matches the saved state (AT-132). After a reconnect, a board that the user can no longer read shows the denial and no card of that project (AT-90).
- [x] AC4: The board shows "Live" while the client is open and the board subscription is confirmed. Otherwise it shows "Reconnecting." with "Last update at HH:MM:SS." after a first update. The indicator is not a live region.
- [x] AC5: Each `column.changed` adds its column to a 300 ms window. When the window ends, the board adds one reload unit for each column to the `useBoard()` queue. A column with a queued unit that has not started gets no second unit. A reload asks for the range that the column had before a `task.left_board` removal. The unit uses the filters, the sort and the Done scope that are current when it starts. A filter change drops a queued unit. A queued Load more after a live reload uses the fresh cursor. On the narrow view, the column selector counts follow the reload (KX-09).
- [x] AC6: While a drag runs, no live reload starts and no card moves. After the drop, the held reloads run after the drop write. `task.left_board` waits in the same way. When the drag also deferred a full load, that load decides the held departures.
- [x] AC7: A batch can end with a card that left a reloaded column and is on no column. The status line then shows the departure notice. The notice says "no longer match the filters" on a filtered board and "left this board" otherwise. It names no task. A card that moved to another column gives no notice, also when its two frames fall in two windows. A card that a reload pushed after the loaded range gives no notice. A card that left a paginated filtered column gives the notice. The client checks each card through the paginated API first. `task.left_board` removes the card and reloads its column. Every `task.left_board` card counts, outside the bound of the check.
- [x] AC8: `subscription.closed` and `view.refetch` purge the board at once. Queued, held and debounced reloads are dropped, and reads in flight are aborted. The columns, the cards and the saved-move link go. The create form with its project notes closes, and the loaded filter options go. A queued write does not start, and a write that answers after the purge reports nothing. A drag in progress ends with the lost-drag notice. Then a background full load runs. After a membership removal, the board shows the denial and no card of the project (AT-107, Increment 2 part). After `subscription.closed`, the board subscribes again after its next ok load. After `error`, it does not subscribe again on the same connection. A board read that the REST API denies (403 or 404) also closes the create form and drops the filter options. The denial message stays. A live column reload that the API denies (403 or 404) runs the same board purge. Round 9: every column read of the current board does the same. This covers a column page of the departure check, a Load more page and the column reload after a reorder. A denial also ends the queued units and clears their pending live work, so a later frame on the same connection reloads its column.
- [x] AC9: On a 4001 close, the client drops every queued refetch and stops. The app takes the session-end path of packet 051: the screens close, the session token clears and the browser state goes. Then it reads `GET /api/v1/me` without the marker. No session shows the sign-in link. Another user runs the account-change purge. The same user gets fresh screens. No request of an old screen goes out after the 4001. Every other close drops the queued and held reloads of the old connection and waits for the reconnect refetch.
- [x] AC10: The live notices use the polite status line. A live reload, a purge and a reconnect do not move the focus. A focused control that stays on the page keeps the focus, also while the reload is in flight. During background work, no board control becomes disabled. The controls get `aria-disabled` and ignore the action. A reorder button for a position that the card cannot take also uses `aria-disabled`. A live purge moves no focus.
- [x] AC11: An API test shows that a reorder sends `column.changed {change: order}` for the column to a second project-board subscriber, with no other key. A web test shows that this frame reloads that column, in the new order, without the marker (AT-96, live reorder part).
- [x] AC12: Every request that a live frame or a reconnect causes carries no `X-PM-Interaction` header (AT-66, client part).
- [x] AC13: The AT-108 cases two tabs, account switch and session expiry check every frame of every tab with the strict check. The tabs clear without a focus. In the account switch, the tab of A sends no read of the old page after the switch. Both account switch cases record their tabs. A tab evicted with 4003 clears with no focus after a sign-out in another tab. The screen 401 case runs with a silent live connection and keeps the focus check. Packet 034 AC1, AC4, AC5 and AC7 are then complete. `make e2e-dev` passes every test.
- [x] AC14: The Playwright case `live-board.spec.ts` shows a move and a reorder of user A on the board of user B without a reload. The board of B shows "Live".
- [x] AC15: No file in `api/src/`, no migration and no dependency changes. `CHANGELOG.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft describe the packet.
- [x] AC16: A tab can learn of a session end itself, through a 401, a 4001 or a sign-out. That tab posts the fixed signal `session-end` on the `BroadcastChannel` `pm-session`. The signal holds no user data. Every other signed-in tab, also one that waits after a 4003, takes the session-end path and reads `/me`. A receiving tab does not post again. A malformed message only starts the same path. A signed-out tab ignores the signal. Without `BroadcastChannel`, the app works as before. Round 7 (DEC-48): a board read or a column reload can get `401 session_changed`. It takes the same path. The `/me` answer of B then runs the account-change purge with no data of A left.
- [x] AC17: Every queued or deferred board unit carries its access generation and, for live work, its connection generation. Each change ends the units that it makes stale. The changes are a socket close, a purge, a board denial (403 or 404), a 4001, a 401 and a sign-out. A stale unit sends nothing, and its continuation reports nothing. A `401` answer of a stale unit still goes to the app shell (round 8). The departure lookups check the connection generation before each request and before the notice (round 9). A socket close ends only the live units. With no current session, the board sends nothing. A running live unit checks its token before each request and after each answer. A queued column unit also records the filter generation.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `lost()` in `web/src/live.ts`: the order "drop the queued work, then report the end" on a 4001
  - `liveSignals` and the session signal in `web/src/App.tsx`: both use `endSession()` of packet 051
  - `purge()` and `dropQueued()` in `web/src/useBoard.ts`: the new view generation stops queued reads and aborts reads in flight
  - the client acts only on known frame types and known `sub` IDs. No frame text reaches the page
  - the CSRF token travels only in the first message, never in the address.

## Validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make e2e-dev`, three runs, then `make e2e-clean`
- [x] `.github/scripts/validate_pr.py` with a local event file of this branch
- Results:
  - `make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3522 passed. Vitest 720 passed in 34 files (46 new: 18 in `live.test.ts`, 21 in `BoardLive.test.tsx`, 7 in `AppLive.test.tsx`). The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff format pass.
  - `make e2e-dev` run 1 (`90cdf9b3a6d0`): 40 passed, 1 failed. The two-tab case found a frame of tab one with data of A. The trace showed the cause: the focus refresh of tab one answered after the recorder was armed and before the logout committed. That frame belongs to the still valid session. Tab two read `/me` 11 ms after the logout, with no focus. The fix waits for a stable view of tab one before the arm (`waitForStableView()`).
  - `make e2e-dev` run 2 (`5083bc52d1b1`): 41 passed (2.8 minutes).
  - `make e2e-dev` run 3 (`c9c01af2e2bd`): 41 passed (2.6 minutes).
  - `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
  - Mutation checks: without the drag hold, and without the drop of queued reads at a 4001, the matching `BoardLive.test.tsx` tests fail.

### Round 2 validation (tip after round 2)
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3536 passed. Vitest 773 passed in 34 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`:
  - run A (`b15a5294c94c`): 39 passed, 3 failed. The three back-forward cache cases gave the reason `BroadcastChannelOnMessage`. The fix closes the session channel at `pagehide`.
  - run B (`d7d9bf8f9c0b`): 42 passed.
  - run C (`27169f560160`): 41 passed, 1 failed. Chromium never started the navigation of the eleventh board tab of the evicted-tab case. The case now fills the session limit with plain sockets.
  - run D (`b355a2187fb9`): 42 passed (2.8 minutes).
  - run E (`828308d8206e`): 42 passed (2.9 minutes).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- Mutation runs: each fix reverted alone makes its named tests fail. For finding 8, the mutation of the validity check fails the two cases that reach that check. The three other cases stop at the parser.

### Round 3 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3536 passed. Vitest 800 passed in 34 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`:
  - run A (`02fbdd6841d6`): 41 passed, 2 failed. `toBeEnabled()` reads `aria-disabled`, so the test now reads the native property. The account switch armed its recorder while tabs one and two still mounted again after the fresh document of tab three. The case now waits for stable views first.
  - run B (`837f0249a160`): 42 passed, 1 failed. The label "Title" also matched the Sort by select. The test now finds the field by its role.
  - run C (`86842eef525b`): 43 passed (2.9 minutes).
  - run D (`2a259526affc`): 43 passed (3.0 minutes).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- Mutation runs: each fix reverted alone makes its named tests fail. The first mutation of the purge focus fix passed, because the reload replaced the focused heading. The test now holds the reload and checks the focus while it waits.

### Round 4 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3536 passed. Vitest 808 passed in 34 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`: run A (`ebca3dac45ce`) and run B (`8bbf3485f018`) passed 43 tests each (3.1 minutes each).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 5 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3536 passed. Vitest 817 passed in 34 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`: run A (`aa0a9edaf313`) and run B (`1ab0d723f005`) passed 43 tests each.
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 6 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3536 passed. Vitest 821 passed in 34 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`:
  - run A (`f17fdf27ef0b`): 43 passed.
  - run B (`a90bbdec2a06`): 42 passed, 1 failed. The restored-tab case started its recorder while tab one still mounted again. The case now waits for a stable view first.
  - run C (`a775f848ab45`): 43 passed (2.9 minutes).
  - run D (`9b564648f5cb`): 43 passed (3.0 minutes).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 7 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3588 passed. Vitest 850 passed in 36 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`:
  - run A (`619a0416f0e1`): 40 passed, 3 failed. Two failures came from the merge: token-less reads in `live-board.spec.ts` and a lost import. The third came from a mutation run that edited `web/src` during the run. The test plan records the details.
  - run B (`4fb19a083d37`): 43 passed (3.2 minutes).
  - run C (`e1d054c8c346`): 43 passed (2.9 minutes).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- Net line change of the simplification in `web/src`: net 3997 to net 3625 lines. That is 372 fewer, 174 in source code and 198 in tests.

### Round 8 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3587 passed and 1 failed, a sentence of 26 words in the new log entry. After the fix, the docs test passes (3588 in total). Vitest 857 passed in 36 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`: run A (`476b3a5d5dd1`) passed 43 tests (3.2 minutes). Run B (`66801e07e30b`) passed 43 tests (2.9 minutes).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 9 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3588 passed. Vitest 865 passed and 1 failed, a race in a round 1 test. The test plan records the cause and the fix.
- [x] After the test fix, Vitest passes 866 tests in 36 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`: run A (`ece9f7313702`) passed 43 tests (3.1 minutes). Run B (`ecdb7449cdbc`) passed 43 tests (2.9 minutes).
- [x] `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

## GitHub Checks
- `test` (workflow `CI`), the three `analyze` checks (workflow `CodeQL`) and `Validate PR title` (workflow `PR Title Check`) must pass.
- `E2E` does not run on pull requests (DEC-39). We recommend a manual `E2E` run on this branch before the merge (packet 048, "Follow-ups", option A).

## Changelog
- `CHANGELOG.md`, "Unreleased", "Added": the live project board.
- `log/changelog-2026-12-13.md`: the reasoning of the non-obvious decisions.

## Follow-ups
- Packet 030: subscribe to `task:{id}` with `useLiveClient()` and the same `subscribe()` interface. The task page can load again after `subscribed`, as the board does. A 4001 already hides the task page.
- Packet 032: subscribe to `user:{id}`. The client state is the "live connection is not open" input of the polling rule. A `visibilitychange` already ends a reconnect wait.
- Packet 033: measure AT-62 and AT-96 (AT-130). Run the manual screen-reader sessions with live changes during a drag. Examine the focus when a live reload removes the focused card.
- ARCHITECTURE.md 6.6 and 6.8: the proposed wording in the spec, "Follow-ups".
- Packet 034: record in its test plan that packet 029 completes AC1, AC4, AC5 and AC7.
- Round 2, finding 10 (David: not required): a Playwright case that restarts the hub with a real browser session. Today the API test and the web test of AC3 cover the parts.
- Round 3 fixed the round 2 edge cases: the fresh-tab sign-in, the positional reorder buttons and the move split over two windows.
- Round 3, new edge cases of the same kinds, not fixed:
  - Closed by DEC-48 (round 7): each fresh document posted `session-changed`, and its siblings mounted again. Round 7 removes that signal.
  - A departure check that reaches the limit of 10 cards or 5 pages gives no notice.
  - Closed by DEC-48 (round 7): the task page and My tasks had no request gate. Every read of them now carries the session token of packet 051.
- The fresh-tab account switch is in an E2E case: the second case of `at108-evicted-tab.spec.ts`.
- The 4003-waiting tab is in an E2E case: `at108-evicted-tab.spec.ts`.
- Round 4 (David, PM-113 A), Follow-ups that the final round does not fix:
  - Finding 2: closed by DEC-48 (round 7). The server refuses each read of the old session with `401 session_changed`, also for the same user. The session-end path then opens fresh screens.
  - Finding 5: the board reload after a drop between columns can hide a departure notice that the drag held.
  - Round 2, finding 10: a Playwright case that restarts the hub with a real browser session.
  - Round 3, finding 6, second part: the departure check does not continue in later batches beyond its bound (accepted, PM-113 A).
  - Closed by DEC-48 (round 7): the sibling mounts of a fresh document and the missing request gate of the task page and My tasks.
  - A `/me` read that fails after a 4001 leaves the tab on "Loading." until the next focus or visibility change.
- Round 5 (David, PM-114 A), non-blocking findings that the final round does not fix:
  - Finding 3: a filter options read has no abort signal, and its automatic load counts as user work, which disables the board controls.
  - Finding 4: after Cancel gives the focus to Create task, a live purge removes that button and moves the focus to the board heading.
  - Finding 5: two successive one-card departures give the same text, so the second gives no new announcement.
  - Finding 6: the 60-second watchdog starts at `open`, so a stalled handshake can stay in "connecting" past the deadline.
  - Finding 7: the API restart test can assert the 1012 of Uvicorn, and read the saved board with the cookie of the reconnected session.
  - Finding 8: the evicted-tab E2E cases can assert the 4003 itself, and that the board stays disconnected through the sign-out or switch.
  - Finding 9: the account-switch frame checks can include the board text filter of A.
- Round 5, new edge cases of the same kind, not fixed:
  - Closed by DEC-48 (round 7): the session doubt is removed. A board read during a reconnect waits for no `/me` read, and no held answer fails closed.
- Round 6 (David, PM-115 A), open items:
  - Closed by DEC-48 (round 7): the session token check of each `/me` check. The server now compares the token of every read.
  - Closed by DEC-48 (round 7): the extra `/me` read of each screen answer of an evicted tab.
- Round 8 (David), Follow-up:
  - Codex round 8, finding 1: a plain `401`, not `session_changed`, shows the sign-in link without a `/me` read. This is the behaviour of packet 051. It misses only a sign-in in another tab at the same moment, and no data of another user shows.
- Round 10 (David, PM-122 A), Follow-ups:
  - Codex round 10, blocker 2: in `web/src/useFilterOptions.ts`, a 403 or 404 of `/board/people` shows a filter error without a board purge, as on `main`.
  - Codex round 10, drag tests: the drag tests in `web/src/AppLive.test.tsx` start while a column read still loads.
  - Late async answers after a connection or access change are Follow-ups when they cannot show data of another user (DEC-48 server check).

## Parallel packets
- Other packets can run beside this one. The packet that merges second merges `main` and keeps both changelog entries.

## Open Risks
- A focused card that a live reload removes loses the focus to the page body. The spec allows no focus move. Packet 033 examines it in the manual sessions.
- A `/me` read that fails after a 4001 leaves the tab on "Loading." until the next focus or visibility change.
- Each board open reads the board twice: the mount load and the load after `subscribed`. The second read closes the gap between the first read and the subscribe snapshot.
- The screen 401 case keeps the focus check with a silent live mock. This models a network that blocks WebSocket, not the normal path.

## Round 2
Codex reviewed `6c49699` and requested changes. Findings 1 to 9 and 11 are fixed. Finding 10 is a Follow-up (David).
- Finding 1: a 4001 unmounts every screen before `/me`. A queued read never goes out, and a same-user `/me` gives fresh screens. Generalising check: six routes, no screen request before `/me` answers.
- Finding 2, first part: a close before the first valid frame checks `/me` before the next retry. Generalising check: five close codes before and after a valid frame.
- Finding 2, second part (PM-108 A): the session signal over `BroadcastChannel`. Tests with a fake channel cover a tab that waits after 4003, an account change and malformed messages. Generalising check: every kind of confirmed end posts one content-free signal. E2E: `at108-evicted-tab.spec.ts`.
- Finding 3: the purge closes the create form and drops the filter options. Generalising check: no protected text of any read answer stays.
- Finding 4: every close drops the queued and held reloads. Generalising check: four close codes, for a queued and a held reload.
- Finding 5: the deferred load decides the held departures. Generalising check: four kinds of held work.
- Finding 6: the measured range, and no notice for a card of an incomplete column. Generalising check: four column sizes.
- Finding 7: background work sets `aria-disabled`, and the handlers ignore the action. E2E: the focus during a held reload in Chromium. Generalising check: no control becomes disabled during three kinds of background work.
- Finding 8: only a valid frame resets the backoff and rearms the watchdog. Generalising check: five kinds of ignored input.
- Finding 9: the second account switch case records both tabs. Generalising check: every case of a live AT-108 file records and checks its frames.
- Finding 11: one sentence for each API test in the changelog. Generalising check: `tests/test_packet_029_docs.py`.
- Mutation runs: each fix reverted alone makes its named tests fail.

## Round 3
Codex reviewed `36eeaf3` and requested changes. David decided PM-109 A for finding 4. Findings 1 to 10 are fixed.
- Common root cause of findings 1, 2, 3 and 5: work of an old connection, access state or session survived the change. Fix: one request gate, closed in the call that confirms the end, and one token on every queued unit.
- Generalising check: "a %s drops the stale board units that are %s". It runs five changes against three units, queued and held by a drag.
- Finding 1: a purge cancels queued writes, and a late write answer reports nothing.
- Finding 2: every confirmed end closes the gate before React commits.
- Finding 3: a 4001 advances the epoch and purges the search memory and the browser state before `/me`.
- Finding 4 (PM-109 A): the fresh-tab `session-changed` signal. Vitest and E2E cover an evicted, unfocused tab of A.
- Finding 5: the full load after `subscribed` carries both generations, also when a drag defers it.
- Finding 6: the `/me` check after a close is not a wakeable wait.
- Finding 7: the client checks each departure through the paginated API.
- Finding 8: positional reorder buttons use `aria-disabled`, and a live purge moves no focus. Both are checked in Chromium.
- Finding 9: the 299 ms and 300 ms boundaries with fake timers, and a real drop with a held write.
- Finding 10: STE wording. `tests/test_packet_029_docs.py` now also finds the possibility modals.
- Mutation runs: each fix reverted alone makes its named tests fail. The test plan, "Round 3", lists them.

## Round 4 (final, David, PM-113 A)
Codex reviewed `d8838dd` and requested changes. David narrowed the final round to five fixes.
- Finding 1: a loading tab drops a `/me` answer that predates a session signal, and reads `/me` again. No frame shows A.
- Finding 3: a running live unit checks its token before each request and after each answer. A reload in flight at a socket close applies nothing.
- Finding 4: a denied board read (403 or 404) closes the create form and drops the filter options. The denial message stays.
- Finding 6, first part: every explicit `task.left_board` gets its notice, outside the bound of the check.
- Finding 7: a queued column unit records the filter generation, and a filter change drops it.
- Decision (PM-113 A, RT-02): the departure check is bounded to 10 cards and 5 pages of 200 cards for each reload. Beyond the bound, the client can skip the filter-leave notice of an inferred departure.
- Findings 2 and 5 are Follow-ups.
- Mutation runs: each fix reverted alone makes its named tests fail.

## Round 5 (final, David, PM-114 A)
Codex reviewed `3df2f47`. Blockers 1 and 2 are fixed. Findings 3 to 9 are Follow-ups.
- Blocker 1: a 4003 eviction, every live close and a session signal open a session doubt. `requestJson` holds each answer of a request that started during the doubt until `/me` confirms the shown user. Another user runs the account-change purge, and the answer is dropped. The first valid live frame also ends the doubt.
- The generalising test runs five kinds of read: a board load, a live column reload, Load more, the filter options and the create form. It found that the create form reads bypass the board queue. So the check lives in `requestJson`, the one function of every screen request.
- Blocker 2: a live column reload that the API denies (403 or 404) runs the board purge. The cards, the project name, the create form and the filter options go.
- Mutation runs: each fix reverted alone makes its named tests fail.

## Round 6 (last, David, PM-115 A)
Codex reviewed `e4cf9ca`. Blockers 1 and 2 are fixed. The other points are Follow-ups.
- Blocker 1: a `/me` check never ends a session doubt. Only the first valid frame of a live connection after `hello` ends it. Until then, each held answer gets its own, fresh `/me` check.
- Blocker 2: a 401 of a screen request goes to the screen before any doubt check, so the session-end purge always runs.
- Mutation runs: each fix reverted alone makes 2 tests fail.

## Round 7 (DEC-48, David, PM-117 A)
Packet 051 merged as `e90e3b4`. This round merges `main` and simplifies the session handling of this packet. It adds no feature.

The rule:
- A `401` of any reason, a `4001` close and a content-free signal of another tab take the session-end path of packet 051.
- The path closes the screens, purges the board data and reads `/me`.
- The `/me` answer decides. The same user reopens. Another user runs the account-change purge. No session shows the sign-in link.
- A `4003` eviction keeps its existing state and reconnects as before, with no `/me` gate.

Removed machinery and the reason:
- The request gate of the session (`web/src/sessionGate.ts`, round 3). The session token of packet 051 does its job. With no current session, the board sends nothing.
- The session doubt and the `/me` check of each board, column and filter answer (rounds 5 and 6). The server refuses every read of another session with `401 session_changed`.
- The fresh-document `session-changed` signal (round 3, PM-109 A). It made every signed-in sibling tab mount again at each new tab. An evicted tab now learns of a switch at its next read or reconnect.
- The loading-tab rule (round 4) and the 403 rule for `/me`. A late answer of an older session carries the old token, and the server refuses its reads.
- The tests that only tested this machinery. The test plan lists them.

Kept:
- the live board, the debounce, the drag hold and the AC-29 purge
- the generation checks of live reloads and filters (rounds 3 and 4, findings 3 and 7)
- the 403 and 404 purge of board and column reads
- the bounded departure check (PM-113 A) and the `task.left_board` notices
- the 4001 handling and the content-free `session-end` signal. The signal still speeds up the purge of a tab without a live connection. A receiving tab does not post again.

Cross-tab findings of rounds 2 to 6, closed by DEC-48:
- Round 3, finding 4 (fresh-tab sign-in of B, PM-109 A): closed by DEC-48. The E2E case now reaches the account-change purge through a reconnect.
- Round 4, finding 1 (loading tab): closed by DEC-48.
- Round 4, finding 2 (same-user sign-in after a 4003): closed by DEC-48.
- Round 5, blocker 1 (an evicted tab shows a board answer of B): closed by DEC-48. The new Vitest case shows the server path.
- Round 6, blockers 1 and 2 (the end of a doubt, a 401 during a doubt): closed by DEC-48. The 401 rule stays, with its test.
- Round 6, the session token in each `/me` check: closed by DEC-48.
- The sibling mounts of a fresh document and the extra `/me` reads of an evicted tab: closed by DEC-48.

New test: "a %s with 401 session_changed purges the board ...", for a board read and a live column reload. Without the 401 route of the board to the session end, both cases fail.

E2E changes:
- `at108-account-switch.spec.ts`: the first case keeps the strict frame check with live delivery. The second case uses a silent live mock, so its old read of A still gets `401 session_changed` from the server, as in packet 051.
- `at108-evicted-tab.spec.ts`: the second case sends `online` to the evicted tab. The reconnect gets 1008 on the `hello` of A, and `/me` of B runs the account-change purge.
- `live-board.spec.ts`: its in-page reads use `openJson` of packet 051, so they carry the session token.

## Round 8 (Codex review of `d20eeb2`)
David's decisions PM-117 A and PM-113 A stay binding. No session-doubt part comes back. Findings 1 to 4 are fixed.
- Finding 1: `request()` in `web/src/useBoard.ts` reports a `401` to the app shell before it drops the answer of a stale unit. Test: a held live column reload answers `401 session_changed` after a socket close. The board purges, and the tab reads `/me`.
- Finding 1, generalising check: `guarded()` reports the `401` of a stale write too. Test: a Create answers `401 session_changed` after a purge.
- Finding 2: `read()` in `web/src/App.tsx` returns a promise that ends after the answer applies or fails. The live `check` returns it, so the next retry waits for `/me` (AC2).
- Finding 3: a denial in `apply()` advances the access generation. A queued Create does not start, and the denial message stays. Tests: a board read and a live column reload, each with 403 and 404.
- Finding 4: the spec marks the entries that DEC-48 closes in "Risks and open items".
- Generalising check, sites without a change:
  - `read()` in `useBoard.ts` reports a `401` before its filter generation check.
  - The filter options loader reports a `401` before its purge check.
  - `useLiveBoard.ts` handles no request answers.
  - `check` is the one path of the live client that waits for a `/me` read.
- Each fix reverted alone makes its named tests fail.

## Round 9 (Codex review of `8105d42`, last automatic round)
David's decisions PM-117 A and PM-113 A stay binding. No session-doubt part comes back. Codex items 1 to 4 are fixed.
- Codex item 1: a denial now also clears the pending live work of the ended units. A later frame on the same connection reloads its column again. Tests: 403 and 404.
- Codex item 2: a column page of the departure check that answers 403 or 404 applies the board denial and stops the batch. A denied task read still means that the card left (PM-113 A).
- Codex item 3: the departure lookups check the captured connection generation before each request and before the notice. Test: a drop with a deferred focus refresh and held live work, then a socket close during the first lookup.
- Codex item 4: two tests show the bounds of PM-113 A, ten candidates and five pages.
- Wider check, fixed: `reloadColumn()` applies the board denial, so the reload after Load more and after a reorder does too. A denied Load more page also applies it.
- Wider check, already correct: `load()`, the move reload and the page loop of a live reload. `request()` checks the unit token before each page.
- Wider check, unchanged on purpose: `decideSaved()` reads a task, not a column. A denied task read gives the saved notice without a task ID.
- Behaviour change of packet 017: a 403 or 404 of the reload after a reorder now shows the board denial, not a column message. Two rows of `web/src/BoardOrder.test.tsx` changed.
- Each fix reverted alone makes its named tests fail.
- A `make test` run found a race in an older App test. The helper `acceptBoard()` now confirms a board subscribe that comes after the open.

## Round 10 (Codex review of `c96aba1`, David, PM-122 A)
This is the last, narrow round. Only blocker 1 is fixed. The other points are Follow-ups.
- Codex round 10, blocker 1: `stillMatches()` checks the connection again after a column page answers. A late 403 or 404 of a closed connection then applies no denial, and the reload of the new connection still runs.
- Test: "a late denial of a departure lookup after a reconnect keeps the reload of the new socket". Without the check, the test fails.
- `UV_NO_SYNC=1 make lint`, `make security` and `make precommit` pass.
- `UV_NO_SYNC=1 make test`: pytest 3588 passed. Vitest 867 passed in 36 files. The web build and the no-eval check pass.
- `make e2e-dev` (`62c524f20ed9`): 43 passed (2.8 minutes). `make e2e-clean` leaves nothing of a run.
- `.github/scripts/validate_pr.py` passes with a local event file of this branch.
