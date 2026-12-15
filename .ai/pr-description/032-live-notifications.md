## Summary
- Builds "032 Live notifications and the polling fallback" of spec 025, "Build plan". The spec quotes the section and maps each scope line, each AT and each gate to an AC.
- Publish check (no server change). Each write publishes `notifications.changed` through the event collector of `run_protected_write()`, in the transaction of the write:

| Write | Function | Payload |
|---|---|---|
| Assignee add | `_insert()` in `api/src/pm/modules/tasks/assignees.py` | the recipient, the task |
| Task create with assignees | `create_task()` in `api/src/pm/modules/tasks/service.py` | each notified person, the task |
| Mark read | `_mark()` in `api/src/pm/modules/notifications/marks.py` | the actor |
| Mark all read | the same `_mark()` | the actor |
| The 90-day purge | `api/src/pm/modules/notifications/purge.py` | the recipient |

- Client design:
  - `web/src/live.ts` accepts `notifications.changed` for an open `sub`.
  - New `web/src/useNotificationFeed.ts`. The App mounts one `NotificationFeed` under `LiveContext.Provider` (round 2). It gets the shared client with `useLiveClient()`, subscribes to `user:{me.id}` and calls `onReload`, which adds 1 to a signal of the App.
  - One App rule decides the inbox indicator and the feed (round 2). `inboxIndicator` (Contributors and administrators, inbox not denied) renders the indicator and opens the subscription. `inboxIndicatorShown` also needs that no resume hides the content, and polling needs it.
  - `InboxLink` reads the count again on each signal. `Inbox` calls the refresh of packet 031 (`reload()` of `useInbox`), which reads from the top and keys rows by ID. Round 4 (`web/src/inboxRange.ts`, PM-125 B): when a page loads, the client saves the first row after the loaded range. A refresh reads to that row with no page cap and shows every row above it.
  - A frame opens a 300 ms window that does not restart. `subscribed` (also after a reconnect) and `view.refetch` reload at once.
- Polling and visibility (round 2):
  - The feed polls only while the client state is not `open`, the indicator shows and the page is not hidden (spec 025 section f). A pending or refused user subscription on an open connection does not poll.
  - The feed keeps the time of the last reload of any kind in a ref. A poll runs only 60 seconds or more after it (DEC-45.7).
  - Three events restart the timer: a return to a visible tab, a drop of the connection and the end of a resume. Each reloads at once only after 60 seconds or more. Otherwise the next poll comes 60 seconds after the last reload.
  - When the connection opens, polling stops.
- Idle clock (RT-05, AT-66.4): the web client has no idle timer. The server moves `last_user_activity_at` only for an `interactive` request with `X-PM-Interaction: user`. Every feed request is `background` and sends no marker. `api/tests/test_inbox_poll_activity.py` sends the two poll requests and shows that the clock stays the same. Its control (the inbox read with the marker) moves the clock.
- AC-29 and DEC-48:
  - `subscription.closed {reason: access}` and `error {code: not_found}` call the existing inbox denial of packet 031 round 4. The count and the rows go at once, and the App reads `/me`. When `/me` answers, the feed subscribes again.
  - A `401` of a reload or a poll takes the packet 051 path. After `401 session_changed`, the App reads `/me` again. After `401 unauthenticated`, it purges and shows the sign-in link with no new `/me` read.
  - A 4001 close takes the packet 029 path and reads `/me`. No feed request goes out after any of these.
  - No new session logic.
- The E2E blocked case uses the Playwright clock (`BrowserContext.clock`). The production code has no test-only interval.

## Spec
- Spec: `docs/specs/032-live-notifications.md`
- Test plan: `docs/test-plans/032-live-notifications.md`
- PR draft path: `.ai/pr-description/032-live-notifications.md`
- Requirements covered:
  - RT-04, RT-05, RT-07, NT-01, NT-03 (C)
  - AC-21, AC-27 rule 13, AC-29 (C)
  - DEC-29.1, DEC-31.4, DEC-45.7, DEC-45.11, DEC-45 build-plan conditions 1 and 2, DEC-47.15 and DEC-48 (C).

## Acceptance Criteria
- [x] AC1: No server code changes. Each write of the publish table publishes `notifications.changed` for its user in the transaction of the write. The named existing tests prove it, and they pass.
- [x] AC2: The App runs one notification feed for the signed-in session, under `LiveContext.Provider`. For a Contributor or an administrator with the inbox indicator, the feed subscribes to `user:{me.id}` through `useLiveClient()`. A Portfolio viewer, a signed-out tab and a denied inbox subscribe to nothing and poll nothing. A new session closes the old subscription and opens a new one. The unmount sends `unsubscribe`.
- [x] AC3: `web/src/live.ts` accepts `notifications.changed` for an open `sub` and passes it to the frame handler. A frame of an unknown `sub` changes nothing.
- [x] AC4: Each `notifications.changed` frame joins a 300 ms window that starts at the first frame and does not restart. When the window ends, the count reloads once, and an open inbox runs one refresh from the top. The count and the rows show the new data. This covers an assignment, a Mark read in another tab and the purge invalidation (AT-64.8, AT-64.10).
  - [ ] The browser part of AC4 for the purge invalidation (AT-64.8, AT-64.10, DEC-47.15): no browser end-to-end case runs the 90-day purge. PM-126 A accepts this gap. The evidence is the packet 028 server test and the Vitest case with an injected frame.
- [x] AC5: After each `subscribed`, also after a reconnect, the count and an open inbox reload once at once. `view.refetch` closes the window and reloads once at once, and a row that the reload does not return goes.
- [x] AC6: The feed polls only while the live connection is not open, the inbox indicator shows and the page is not hidden. Then the count and an open inbox reload at most every 60 seconds, counted from the last reload of any kind. A closed inbox sends no list request. A refresh of an unchanged inbox shows the same rows and sends the same number of list requests each time. An open connection with a pending or refused user subscription does not poll. A resume that hides the indicator stops polling until `/me` answers.
- [x] AC7: A hidden page sends no poll. When the polling conditions start to hold again, the feed reloads at once only when 60 seconds or more passed since the last reload. Otherwise the next poll comes 60 seconds after the last reload. Flips of the connection state never put two polls less than 60 seconds apart. When the connection opens, polling stops.
- [x] AC8: The reload of the inbox starts from the top. When a page loads, the inbox saves the first row after the loaded range. The reload reads with no page cap until it reaches that row. It reads to the end of the inbox when that row no longer exists. It shows every row above that row. A late notification below the loaded cutoff then shows, also after many newer rows (AT-64.13). No notification ID shows twice.
- [x] AC9: Every live reload, reconnect reload and poll request carries no `X-PM-Interaction` header. A pytest test proves that the two poll requests, the count and the inbox page without the marker, leave `last_user_activity_at` unchanged (AT-66.4).
- [x] AC10: `subscription.closed {reason: access}` and `error {code: not_found}` on the user topic clear the count and the inbox rows at once. The existing inbox denial does this, and it reads `/me` again. A `401` of a reload or a poll takes the packet 051 path. After `401 session_changed`, the App reads `/me` again. After `401 unauthenticated`, it purges and shows the sign-in link with no new `/me` read. A 4001 close takes the packet 029 path and reads `/me`. After each of these, no feed request goes out.
- [x] AC11: `e2e/tests/live-notifications.spec.ts` has two cases with two browser sessions:
  - Live: A assigns B. The open inbox and the count of B update without a reload (AT-64.1, AT-64.2). A Mark read in one tab of B lowers the count in another tab of B.
  - Blocked socket: the WebSocket of B is blocked. With the Playwright clock, the count and the inbox poll once each 60 seconds, without the marker (AT-64.3). A new notification shows within one interval (AT-64.4). When the socket returns, the subscription is confirmed. The list and the count reload exactly once (AT-64.6, AT-64.9). A new assignment arrives live (AT-64.5), and no row shows twice (AT-64.7).
  - `make e2e-dev` passes every test.
- [x] AC12: No migration, no dependency and no file in `api/src/` changes. `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft describe the packet.

## Review
- Round 2: Codex reviewed `c75516f`. Hermes found all seven findings valid and fixed them in new commits:
  - Finding 1: the polling input is the client state `open` only. The limit case is a Follow-up.
  - Finding 2: one kept time of the last reload governs every poll, across visibility, connection and resume changes.
  - Finding 3: one App rule decides the inbox indicator and the feed. A resume stops polling until `/me` answers.
  - Finding 4: the inbox refresh reads past the old bottom row.
  - Finding 5: the feed is a component under `LiveContext.Provider` and uses `useLiveClient()`.
  - Finding 6: AC10 describes both `401` outcomes of packet 051. No code change.
  - Finding 7: the Playwright case counts exactly one reload after `subscribed`. The Vitest reconnect case fakes the timers before the disconnect.
  - Mutation runs and the generalising check are in the test plan, "Round 2".
- Round 3: Codex reviewed `2c19549`. Hermes found six findings valid. Five are fixed in new commits, and one is a recorded gap:
  - Finding 1: the page cap of the refresh applies only when the old bottom row is absent.
  - Finding 2: the refresh keeps the user range. Three unchanged refreshes of a 50-row inbox send 2 list requests each and show the same rows. Load more then skips and repeats no row.
  - Finding 3: the browser end-to-end check of the purge is a gap. A running Playwright test cannot age a row or start the purge in the E2E harness. That needs a new channel, a test-only route or a dependency. The test plan, "Round 3", explains it.
  - Finding 4: the timing tests use their own 60 seconds. The Playwright case checks 59,999 ms and 60,000 ms after the last poll.
  - Finding 5: the tests check both `401` reasons and the `/me` reads.
  - Finding 6: the changelog and this draft describe the round 2 polling rules.
  - Mutation runs and the generalising check of every path that sets the inbox rows are in the test plan, "Round 3".
- Round 4: Codex reviewed `bb05248`. David answered PM-125 B and PM-126 A on 2026-12-15. This round only does these changes:
  - Findings 1 and 2: one range rule replaces the round 2 and 3 range rules. The load saves the first row after the loaded range, and a refresh reads to it with no page cap.
  - Finding 5: the poll timer checks the connection and the tab again before it sends.
  - Finding 7: this draft and the spec state the real request count of a poll.
  - PM-126 A: the browser end-to-end check of the purge is an accepted gap. The browser part of AC4 is not ticked.
  - Findings 3 and 6 are Follow-ups.
- Round 5: Codex reviewed `8f56b5d`. David answered PM-127 A on 2026-12-15. This round only does these changes:
  - Finding 1: a poll that the fire-time check skips checks again after 1 second, so polling goes on while the socket stays down.
  - Finding 2: the count and the inbox check the guard of a poll when their requests start.
  - Finding 4: the request count covers a refresh that reads to the end of the inbox.
  - Finding 5: AC8 describes the round 4 rule.
  - Finding 3 and further poll-timing edge cases are Follow-ups.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `web/src/useNotificationFeed.ts`: only `notifications.changed` of the own `sub` starts a reload. No frame data reaches a view.
  - the access closure removes the count and the rows at once, through the existing inbox denial (AC-29)
  - no feed request carries the marker, so polls cannot keep an idle session alive (RT-05)
  - load: while the connection is not open, each visible tab polls at most every 60 seconds. A poll sends one count request. With the inbox open, it also sends ceil((n + k + 1) / 50) list requests, with n loaded rows and k new rows. When the saved row no longer exists, the refresh reads to the end of the inbox: ceil(N / 50) list requests for N rows. A hidden tab sends none.
- Disposition: low risk. No server code, no route, no grant, no migration and no dependency changes.

## Validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3610 passed (4 new in `test_inbox_poll_activity.py`). Vitest 933 passed in 40 files (22 new in `NotificationLive.test.tsx`, 1 new in `live.test.ts`). The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`, then `make e2e-clean`:
  - run 1 (`bc83ecd65017`): 42 passed, 4 failed. Both new cases passed. Four AT-108 cases failed because the new project names held a task title, which the viewer must not see. The project names now hold a label only.
  - run 2 (`1c10214ff74a`): 46 passed (3.4 minutes). The first full `make test` then found two fixed waits in the new file, which `tests/test_e2e_runner.py` forbids. The file now uses an API read and no per-test timeout.
  - run 3 (`67dd1b440282`): 46 passed (3.4 minutes). The two new cases took 6.6 and 5.0 seconds.
  - `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 2 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3610 passed. Vitest 941 passed in 40 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`, then `make e2e-clean`:
  - run A (`a470a7280ed2`) and run B (`c18383148e93`): 46 passed each.
  - run C (`8e05f8aeda96`, the committed tip): 46 passed (3.3 minutes). The two new cases took 6.5 and 4.6 seconds.
  - `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- The first round 2 `make test` found one packet 029 test that expects the board subscription first. The feed now mounts after the screen, so the order stays as before.

### Round 3 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3610 passed. Vitest 948 passed in 41 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`, then `make e2e-clean`:
  - runs `8a35eef09230` and `7936d0174851`: 45 passed, 1 failed. The new 59,999 ms check took the request time as the poll time. The Playwright clock fires the timer inside `runFor`, but React sends the request after it.
  - run `ea64c3cde9d4` (the e2e file of the tip): 46 passed (3.5 minutes). The blocked case took 16.1 seconds.
  - `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 4 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3610 passed. Vitest 951 passed in 41 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev` (`003333fbe2fd`): 46 passed (3.5 minutes). Then `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

### Round 5 validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3610 passed. Vitest 953 passed in 41 files. The web build and the no-eval check pass. The first run found one CHANGELOG sentence of 27 words (`tests/test_packet_029_docs.py`). The fixed sentence passes.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev` (`ad1430d9d2cb`): 46 passed (3.5 minutes). Then `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.

## Catalogue cases
The test plan maps the 12 atomic cases of packet 032 (AT-64.1 to AT-64.10, AT-64.13 and AT-66.4) to tests. AT-64.8 and AT-64.10 use the server test of packet 028 and add the client part.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.
- [x] `log/changelog-2026-12-15.md` records the reasoning.

## Follow-ups
- Docs sync (spec 025 section f, ARCHITECTURE.md 6.6): decide the gap of an open connection with a refused user subscription, for example `error {code: limit}`. The client then gets no live notification and does not poll. This packet follows spec 025 as written.
- Packet 033: measure the time from an assignment to the count of the recipient. Run the manual sessions.
- Docs sync: ARCHITECTURE.md 6.6, the polling rule. The 60 seconds count from the last reload of any kind.
- A poll page that is already in flight when the tab hides or the connection opens can still read its next page.
- A later test-harness packet adds the browser end-to-end check of the 90-day purge (AT-64.8, AT-64.10, DEC-47.15).
- Finding 3: in the Unread filter, Mark read can remove the row that Load more continues from.
- Finding 6: when Load more reads rows that a refresh already shows, the merge keeps the shown order of the overlap.
- Other inbox-range edge cases that show no data of another user are Follow-ups.
- Codex round 5 finding 3: the first `subscribed` reload can end before the first inbox load. This is an accepted Follow-up.
- Further poll-timing edge cases that only send an extra request and cannot show data of another user are Follow-ups.
- Docs sync: `docs/acceptance/increment-2-catalogue.md`, the evidence of the 12 cases of packet 032.
- Poll timing while the connection opens and drops again is best-effort. A poll moves the 60-second clock before its request checks run (`useNotificationFeed.ts`). When the connection opens for a short time and then drops before `subscribed`, the next read can wait up to about 120 seconds. The delay shows no data of another user. A later fix moves the clock only when a request starts.
- Docs fix: the request-count formula of the spec is `max(1, ceil(N/50))`, with N the current position of the saved row.
- Docs fix: the test plan still names the old 50-row test. It must name the round 4 test of the saved row.

## Open Risks
- The E2E polling case uses the Playwright clock, not 60 real seconds. The clock runs the same interval of the client.
- An inconsistent server, which denies the user topic while `/me` gives the inbox role, can repeat the denial and the `/me` read. Each round waits for a `/me` answer. The rules of packet 028 make this case impossible today.
