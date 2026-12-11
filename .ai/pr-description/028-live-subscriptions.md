## Summary
- Packet 028 is the third build packet of the live updates design (spec 025, "Build plan" 028). DEC-45 ("all A", David Tidey, 2026-12-08) and ADR-0009 (Accepted) approve the design. DEC-47.15 moves the connected-client test of the purge invalidation here.
- Client messages after `hello` (`pm.live.subscribe`, `pm.live.protocol`):
  - `subscribe {sub, topic}` for `project-board:{id}`, `task:{id}` and `user:{id}`, and `unsubscribe {sub}`.
  - Each message passes `MessageGate` first. A malformed message or a duplicate open `sub` closes with 1008 `protocol`.
  - The check runs the REST read policy (`visible_projects()` with `project.board.read`, `visible_tasks()`, the own inbox with `inbox.use`) in `actor_snapshot()`.
  - Allowed: `subscribed {sub}`. Denied, missing, hidden or unknown: `error {sub, code: not_found}`. The 51st: `error {sub, code: limit}`.
- Event frames (`pm.live.fanout`, `pm.live.registry`): `column.changed {sub, column, change}` and `task.left_board {sub, task_id}` on board topics, `task.changed {sub, task_id, change}` on the task topic and `notifications.changed {sub}` on the own `user` topic. `access.changed` never becomes a frame.
- The check before send (`pm.live.handoff`, `pm.live.checks`):
  - `hand_off()` takes a `Screen`. After the `disclosure_revision` lock and the session step, it loads the actor and checks the batch with at most three queries.
  - A task frame passes when the recipient reads the task now or in its old scope (`scope_visible()`, New in `pm.policy.selectors`).
  - A frame that fails, or whose subscription object is no longer open, is dropped and counted in `frames_dropped`.
- The access watcher (`pm.live.access`, `pm.live.affected`):
  - It examines every subscription after `access.changed`, `disclosure_changed`, each `LISTEN` connect, a new revision in the 1-second read, and a subscribe with an older snapshot revision.
  - It uses one `actor_snapshot()` for each user. An unreadable subscription closes with `subscription.closed {sub, reason: access}`. A missing or suspended user closes with `session_ended`.
  - An inbox gets `view.refetch {sub}` only when a notification of the user changes readability between the state before and after. The state before comes from the payload keys.
  - When access cannot be confirmed for 3 seconds, every connection closes with 4002 `unavailable`.
- `LISTEN` reconnect order: the listen hooks are async, and the hub awaits them. The registry hook runs the reconciliation (1-second bound, fail closed) before the backlog read.
- A reader defect closes the connection with `unavailable` and logs the traceback.
- No migration, no new grant, no new dependency. `websockets` stays `17.4`.

## Spec
- Spec: `docs/specs/028-live-subscriptions.md`
- Test plan: `docs/test-plans/028-live-subscriptions.md`
- PR draft path: `.ai/pr-description/028-live-subscriptions.md`
- Requirements covered:
  - AC-27 rules 2 to 6, 8, 12 to 14 and 16 to 20 (C, the 5-second value P), AC-29 rule 2, AC-21, RT-07 (C)
  - DEC-45.6, DEC-45.12, DEC-45.15, DEC-45 build-plan conditions 2 and 4, DEC-47.15, DEC-29.3, DEC-37.14 (C)
  - AT-83 (board and task parts), AT-86 (operational-task part), AT-88, AT-90 (server part), AT-92 (viewer and project-board parts), AT-100 (Increment 2 part), AT-102, AT-104 (rank part).

## Acceptance Criteria
- [x] AC1: `subscribe` and `unsubscribe` work for the three topics, with the REST policy in an actor-first snapshot. Malformed messages and a duplicate open `sub` close with `protocol`. `MessageGate` applies to every message.
- [x] AC2: A denial gets `error {sub, code: not_found}`, the same bytes as for a missing record (AT-83, AT-92 viewer part).
- [x] AC3: The 51st open subscription gets `error {sub, code: limit}`. After an unsubscribe a new one succeeds.
- [x] AC4: The hub events become the frames of the spec table, with the listed keys only (AT-100, AT-104 rank part).
- [x] AC5: `hand_off()` checks every event frame after both locks, for the old and the new scope. A failed or closed frame is dropped and counted (AT-102).
- [x] AC6: Membership removal and downgrade close the subscription within 5 seconds. Suspension closes the connection. A remaining route keeps it (AT-88).
- [x] AC7: The operational-task team change closes the old-team task subscription and sends `view.refetch` to the inbox. The refetch omits the entry. An unrelated connected user gets no frame.
- [x] AC8: The 1-second revision read closes a subscription without the hub. Unconfirmed access for 3 seconds closes every connection with `unavailable`.
- [x] AC9: After a `LISTEN` reconnect, no backlog frame enters the queue of an ended session.
- [x] AC10: The notification purge reaches the connected recipient's `user` subscription, and the refetch omits the purged row (DEC-47.15).
- [x] AC11: Operational-task frames reach only team members and administrators (AT-86, task-topic part).
- [x] AC12: No replay after a reconnect, and the lost view gets `not_found` (AT-90, server part).
- [x] AC13: `CHANGELOG.md`, `log/changelog-2026-12-11.md`, the test plan and this PR draft describe the change.

## Validation
- Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src` of this worktree. The shared `.venv` did not change. `web/node_modules` came from `npm ci` in this worktree.
- Results on the tip of this branch:
  - `make lint` commands: ruff check, ruff format check, mypy (282 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
  - pytest: 3,228 passed, 0 skipped, no xfail. Docker ran every testcontainers test.
  - Vitest: 546 passed in 26 files. The web build and the no-eval check pass.
  - `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
  - `make precommit` commands: the ruff and ruff-format hooks pass.
  - `.github/scripts/validate_pr.py` passes on this PR draft.
- Fault checks: two faults went into the working tree, one at a time, and the matching test failed. Then the line came back, and `git diff` showed no change in the file. The test plan, "Fault checks", lists them.
- Baseline: 3,140 tests passed on `main` with packet 031 merged (packet 027 PR draft). Packet 028 adds the tests of the test plan.

## Security Review
- Auth/authz: subscriptions are protected reads with the REST policy functions (AC-27 rule 2). Every event frame is checked against committed access in the hand-off transaction (rule 5). The subscription alone is not authority.
- Non-disclosure: one denial answer for missing, hidden, denied and unknown topics (rule 4). Controls go only to affected views (AC-29 rule 2). No revision, `pos`, count or `access.changed` leaves the server (rule 14).
- Input handling: size and rate limits on every message, exact keys, a `sub` pattern and canonical UUIDs. Statements use SQLAlchemy Core with bound values.
- Secrets: none new. Logs hold user IDs, topic kinds and reasons only (OPS-04).
- Database privileges: none new. No migration.
- Availability: the examination reads every subscribed user after each access change. It fails closed when PostgreSQL does not answer. Packet 033 measures the cost.
- Dependencies: none new.
- Disposition: no open security finding.

## Open Risks
- The examination cost grows with the subscribed users. Packet 033 measures it with the access-change wait (DEC-37.15).
- The state before a change comes from the payload and the current state. Two changes of one user in one run can give one extra or one missing `view.refetch`. The closure does not depend on it.
- Packet 043 (project-link change) runs in parallel. Its `access.changed` payload can need a new row in the spec table "The state before the change". Until then, the examination only closes subscriptions for it. The old scope of a project-link change also needs the old project in the event payloads.
- A slow access step under load gives new transactions without progress, as a slow session step does (spec 027).
- The coalescing of identical queued frames (spec 025, section d, New) is not built.

## Follow-ups
- ARCHITECTURE.md 6.1, 6.4 and 6.8: the proposed wording is in the spec, "Follow-ups".
- Packets 029, 030 and 032: the client handles `subscribed`, `error`, `subscription.closed` and `view.refetch`. Packet 032 adds the browser part of the purge invalidation.
- Packet 043: add its payload shape to the "state before the change" table, and the old project to its event payloads.

Generated with [Claude Code](https://claude.com/claude-code)
