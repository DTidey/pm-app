## Summary
- Builds "029 Live project board (web)" of spec 025, "Build plan". The spec quotes the section and maps each line to an AC.
- Live client (`web/src/live.ts`): one WebSocket to `/api/v1/live` for each signed-in tab, for the whole session. `hello` with the CSRF token first, then one `subscribe` for each subscription, each with a new `sub` ID.
- State machine: `connecting`, `open`, `waiting` (a reconnect timer), `stopped` (a 4001, a disposal or `pagehide`). Each subscription is `pending`, `subscribed` or `closed`.
- Backoff (P, ARCHITECTURE.md 6.8, "1 to 30 seconds with jitter"). Retry k waits a random time between half and all of min(30 s, 2^k s), at least 1 second. The first frame resets k. `visibilitychange` to visible and `online` end a wait. A 60-second watchdog starts a reconnect.
- Close codes: 4001 stops the client and tells the app. 4003 reconnects only at the next visibility change. A close before the open asks the app for a `/me` check. Other codes reconnect with backoff.
- Session end (AT-108, AC-29 rule 7): a 4001 drops every queued reload. Then the app takes the resume path of packet 034: the hide before the next paint, then `/me`. A sign-out, an account switch and a session expiry clear every tab at once, with no focus.
- Board (`web/src/useLiveBoard.ts`, `web/src/useBoard.ts`): `column.changed` opens a 300 ms window (DEC-31.4). Then each named column gets one reload unit in the `useBoard()` queue, unless one already waits. Each unit uses the current filters of packet 024. During a drag, the units wait for the drop. A card that leaves the board gives a notice that names no task.
- Indicator (RT-02, KX-01): "Live", or "Reconnecting." with "Last update at HH:MM:SS.".
- AC-29 purge on `subscription.closed` and `view.refetch`:
  - queued and held reloads go, and the board answer goes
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

## Acceptance Criteria
- [x] AC1: The live client opens `/api/v1/live` with the subprotocol `pm.live.v1` and no token in the address. It sends `hello` with the CSRF token of the session first, then one `subscribe` for each open subscription, each with a new `sub` ID. A frame of an unknown `sub`, an unknown frame type and malformed JSON change nothing.
- [x] AC2: After a close other than 4001 and 4003, the client reconnects with exponential backoff and jitter, from 1 to 30 seconds. The first frame of a connection resets the backoff. A `visibilitychange` to visible or an `online` event ends a wait at once. 60 seconds without a frame closes the socket and starts a reconnect. A 4003 reconnects only at the next `visibilitychange` to visible or `online`. A close before the open asks the app to check the session with `GET /api/v1/me` without the marker. `pagehide` closes the socket and stops the client.
- [x] AC3: After every `subscribed` of the board subscription, also after a reconnect, the board queues one background full load. After a long outage with many changes, the board then matches the saved state, and no change is applied from a replay. When the server restarts with open connections, the client reconnects and its board matches the saved state (AT-132). After a reconnect, a board that the user can no longer read shows the denial and no card of that project (AT-90).
- [x] AC4: The board shows "Live" while the client is open and the board subscription is confirmed. Otherwise it shows "Reconnecting." with "Last update at HH:MM:SS." after a first update. The indicator is not a live region.
- [x] AC5: Each `column.changed` adds its column to a 300 ms window. When the window ends, the board adds one reload unit for each column to the `useBoard()` queue. A column with a queued unit that has not started gets no second unit. The unit uses the filters, the sort and the Done scope that are current when it starts. A filter change drops a queued unit. A queued Load more after a live reload uses the fresh cursor. On the narrow view, the column selector counts follow the reload (KX-09).
- [x] AC6: While a drag runs, no live reload starts and no card moves. After the drop, the held reloads run after the drop write. `task.left_board` waits in the same way.
- [x] AC7: A batch can end with a card that left a reloaded column and is on no column. The status line then shows the departure notice. The notice says "no longer match the filters" on a filtered board and "left this board" otherwise. It names no task. A card that moved to another reloaded column gives no notice. `task.left_board` removes the card and reloads its column.
- [x] AC8: `subscription.closed` and `view.refetch` purge the board at once. Queued, held and debounced reloads are dropped, and reads in flight are aborted. The columns, the cards and the saved-move link go. A drag in progress ends with the lost-drag notice. Then a background full load runs. After a membership removal, the board shows the denial and no card of the project (AT-107, Increment 2 part). After `subscription.closed`, the board subscribes again after its next ok load. After `error`, it does not subscribe again on the same connection.
- [x] AC9: On a 4001 close, the client drops every queued refetch and stops. The app hides the signed-in content before the next paint and reads `GET /api/v1/me` without the marker. A 401 purges the tab and shows the sign-in link. Another user purges and shows that user. No live reload and no queued board read goes out after the 4001. Any other close drops the queued reloads of the old connection and waits for the reconnect refetch.
- [x] AC10: The live notices use the polite status line. A live reload, a purge and a reconnect do not move the focus. A focused control that stays on the page keeps the focus.
- [x] AC11: An API test shows that a reorder sends `column.changed {change: order}` for the column to a second project-board subscriber, with no other key. A web test shows that this frame reloads that column, in the new order, without the marker (AT-96, live reorder part).
- [x] AC12: Every request that a live frame or a reconnect causes carries no `X-PM-Interaction` header (AT-66, client part).
- [x] AC13: The AT-108 cases two tabs, account switch and session expiry check every frame of every tab with the strict check. The tabs clear without a focus. In the account switch, the tab of A sends no read of the old page after the switch. The screen 401 case runs with a silent live connection and keeps the focus check. Packet 034 AC1, AC4, AC5 and AC7 are then complete. `make e2e-dev` passes every test.
- [x] AC14: The Playwright case `live-board.spec.ts` shows a move and a reorder of user A on the board of user B without a reload. The board of B shows "Live".
- [x] AC15: No file in `api/src/`, no migration and no dependency changes. `CHANGELOG.md`, `log/changelog-2026-12-13.md`, the test plan and the PR draft describe the packet.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `lost()` in `web/src/live.ts`: the order "drop the queued work, then report the end" on a 4001
  - `liveSignals` in `web/src/App.tsx`: the hide before the next paint and the `/me` path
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

## Parallel packets
- Other packets can run beside this one. The packet that merges second merges `main` and keeps both changelog entries.

## Open Risks
- A focused card that a live reload removes loses the focus to the page body. The spec allows no focus move. Packet 033 examines it in the manual sessions.
- A `/me` read that fails after a 4001 leaves the tab hidden until the next focus, as the resume path of packet 034 does. The client of that session stays stopped until the session key changes.
- Each board open reads the board twice: the mount load and the load after `subscribed`. The second read closes the gap between the first read and the subscribe snapshot.
- The screen 401 case keeps the focus check with a silent live mock. This models a network that blocks WebSocket, not the normal path.
