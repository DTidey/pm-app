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
  - New hook `web/src/useNotificationFeed.ts`. The App runs one feed for the session, while the user bar shows the inbox indicator (Contributors and administrators, inbox not denied). It subscribes to `user:{me.id}` through `useLiveClient()` and returns a reload signal.
  - `InboxLink` reads the count again on each signal. `Inbox` calls the refresh of packet 031 (`reload()` of `useInbox`), which reads from the top and keys rows by ID.
  - A frame opens a 300 ms window that does not restart. `subscribed` (also after a reconnect) and `view.refetch` reload at once.
- Polling and visibility:
  - The feed is live when the connection is `open` and the user subscription is confirmed. So an `error {code: limit}` also polls.
  - Not live, indicator visible, page not hidden: the count and an open inbox reload every 60 seconds (DEC-45.7).
  - A hidden page stops the interval. When it shows again, one reload runs at once and the interval starts again. When the feed is live again, the interval stops.
- Idle clock (RT-05, AT-66.4): the web client has no idle timer. The server moves `last_user_activity_at` only for an `interactive` request with `X-PM-Interaction: user`. Every feed request is `background` and sends no marker. `api/tests/test_inbox_poll_activity.py` sends the two poll requests and shows that the clock stays the same. Its control (the inbox read with the marker) moves the clock.
- AC-29 and DEC-48:
  - `subscription.closed {reason: access}` and `error {code: not_found}` call the existing inbox denial of packet 031 round 4. The count and the rows go at once, and the App reads `/me`. When `/me` answers, the feed subscribes again.
  - A `401` of a reload or a poll takes the packet 051 path. A 4001 close takes the packet 029 path. No feed request goes out after either.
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
- [x] AC2: The App runs one notification feed for the signed-in session. For a Contributor or an administrator with the inbox indicator, the feed subscribes to `user:{me.id}` through `useLiveClient()`. A Portfolio viewer, a signed-out tab and a denied inbox subscribe to nothing and poll nothing. A new session closes the old subscription and opens a new one. The unmount sends `unsubscribe`.
- [x] AC3: `web/src/live.ts` accepts `notifications.changed` for an open `sub` and passes it to the frame handler. A frame of an unknown `sub` changes nothing.
- [x] AC4: Each `notifications.changed` frame joins a 300 ms window that starts at the first frame and does not restart. When the window ends, the count reloads once, and an open inbox runs one refresh from the top. The count and the rows show the new data. This covers an assignment, a Mark read in another tab and the purge invalidation (AT-64.8, AT-64.10).
- [x] AC5: After each `subscribed`, also after a reconnect, the count and an open inbox reload once at once. `view.refetch` closes the window and reloads once at once, and a row that the reload does not return goes.
- [x] AC6: The feed can be not live while the page is not hidden. Then the count and an open inbox reload every 60 seconds and not more often. A closed inbox sends no list request. An `error {code: limit}` on the user topic counts as not live.
- [x] AC7: A hidden page sends no poll. When the page shows again while the feed is not live, one reload runs at once, and the interval starts again. When the feed becomes live, polling stops.
- [x] AC8: The reload of the inbox starts from the top and replaces the list. A late notification that commits below the loaded cutoff shows after the reload (AT-64.13). No notification ID shows twice after a reload, a reconnect or a poll.
- [x] AC9: Every live reload, reconnect reload and poll request carries no `X-PM-Interaction` header. A pytest test proves that the two poll requests, the count and the inbox page without the marker, leave `last_user_activity_at` unchanged (AT-66.4).
- [x] AC10: `subscription.closed {reason: access}` and `error {code: not_found}` on the user topic clear the count and the inbox rows at once. The existing inbox denial does this, and it reads `/me` again. A `401` of a reload or a poll takes the packet 051 session-end path. A 4001 close takes the packet 029 path. After either, no feed request goes out.
- [x] AC11: `e2e/tests/live-notifications.spec.ts` has two cases with two browser sessions:
  - Live: A assigns B. The open inbox and the count of B update without a reload (AT-64.1, AT-64.2). A Mark read in one tab of B lowers the count in another tab of B.
  - Blocked socket: the WebSocket of B is blocked. With the Playwright clock, the count and the inbox poll once each 60 seconds, without the marker (AT-64.3). A new notification shows within one interval (AT-64.4). When the socket returns, the subscription is confirmed. The list and the count reload once (AT-64.6, AT-64.9). A new assignment arrives live (AT-64.5), and no row shows twice (AT-64.7).
  - `make e2e-dev` passes every test.
- [x] AC12: No migration, no dependency and no file in `api/src/` changes. `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft describe the packet.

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
  - load: at most two background requests each 60 seconds for each visible tab while the connection is down. A hidden tab sends none.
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
- Packet 033: measure the time from an assignment to the count of the recipient. Run the manual sessions.
- Docs sync: ARCHITECTURE.md 6.6, the polling rule. "Not live" includes an unconfirmed user subscription.
- Docs sync: `docs/acceptance/increment-2-catalogue.md`, the evidence of the 12 cases of packet 032.

## Open Risks
- The E2E polling case uses the Playwright clock, not 60 real seconds. The clock runs the same interval of the client.
- An inconsistent server, which denies the user topic while `/me` gives the inbox role, can repeat the denial and the `/me` read. Each round waits for a `/me` answer. The rules of packet 028 make this case impossible today.
