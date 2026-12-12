## Summary
- Packet 028 is the third build packet of the live updates design (spec 025, "Build plan" 028). DEC-45 ("all A", David Tidey, 2026-12-08) and ADR-0009 (Accepted) approve the design. DEC-47.15 moves the connected-client test of the purge invalidation here.
- Client messages after `hello` (`pm.live.subscribe`, `pm.live.protocol`):
  - `subscribe {sub, topic}` for `project-board:{id}`, `task:{id}` and `user:{id}`, and `unsubscribe {sub}`.
  - Each message passes `MessageGate` first. A malformed message or a duplicate open `sub` closes with 1008 `protocol`.
  - The check runs the REST read policy (`visible_projects()` with `project.board.read`, `visible_tasks()`, the own inbox with `inbox.use`) in `actor_snapshot()`.
  - Allowed: `subscribed {sub}`. Denied, missing, hidden or unknown: `error {sub, code: not_found}`. The 51st: `error {sub, code: limit}`.
- Event frames (`pm.live.fanout`, `pm.live.registry`), by topic:
  - board topics: `column.changed {sub, column, change}` and `task.left_board {sub, task_id}`
  - the task topic: `task.changed {sub, task_id, change}`
  - the own `user` topic: `notifications.changed {sub}`.
  - `access.changed` never becomes a frame.
- The check before send (`pm.live.handoff`, `pm.live.checks`):
  - `hand_off()` takes a `Screen`. After the `disclosure_revision` lock and the session step, it loads the actor and checks the batch with at most three queries.
  - A task frame passes when the recipient reads the task now or in its old scope (`scope_visible()`, New in `pm.policy.selectors`).
  - A frame that fails, or whose subscription object is no longer open, is dropped and counted in `frames_dropped`.
- The access watcher (`pm.live.access`, `pm.live.affected`):
  - It examines every subscription after `access.changed`, `disclosure_changed`, each `LISTEN` connect, a new revision in the 1-second read, and a subscribe with an older snapshot revision.
  - It uses one `actor_snapshot()` for each user. An unreadable subscription closes with `subscription.closed {sub, reason: access}`. A missing or suspended user closes with `session_ended`.
  - An inbox gets `view.refetch {sub}` only when a notification of the user changes readability between the state before and after. The state before comes from the payload keys.
  - When access is not confirmed within 4 seconds of the last confirmed check, every connection closes with 4002 `unavailable`. With the 1-second close budget, the closure is within 5 seconds.
- `LISTEN` reconnect order: the listen hooks are async, and the hub awaits them. The registry hook runs the reconciliation (1-second bound, fail closed) before the backlog read.
- A reader defect closes the connection with `unavailable` and logs the traceback.
- Round 3: three rules (R1 to R3 in the spec) cover every path of the live check. A pending item never closes the connection or changes the order of frames. Refer to "Round 3".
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
- [x] AC4: The hub events become the frames of the spec table, with the listed keys only (AT-100, AT-104 rank part). A subscribe waits for the first hub cursor.
- [x] AC5: `hand_off()` checks every event frame and every `view.refetch` after both locks, for the old and the new scope, within the send budget. A frame whose check or binding fails is dropped and counted. A pending item never closes the connection and never changes the order of frames (AT-102).
- [x] AC6: Membership removal and downgrade close the subscription within 5 seconds. Suspension closes the connection. A remaining route keeps it (AT-88).
- [x] AC7: The operational-task team change closes the old-team task subscription and sends `view.refetch` to the inbox. The refetch omits the entry. An unrelated connected user gets no frame. Both states use the same policy inputs. The refetch is bound to its subscription, gets its topic check and counts only the changes after its cutoff.
- [x] AC8: The 1-second revision read closes a subscription without the hub. No registration escapes an examination. Unconfirmed access closes every connection with `unavailable` within 5 seconds of the last confirmed state.
- [x] AC9: After a `LISTEN` reconnect, no backlog frame enters the queue of an ended session.
- [x] AC10: The notification purge reaches the connected recipient's `user` subscription, and the refetch omits the purged row (DEC-47.15).
- [x] AC11: Operational-task frames reach only team members and administrators. A former member gets exactly one scope frame, then the closure (AT-86, task-topic part).
- [x] AC12: No replay after a reconnect, also for an event that the hub reads late. The lost view gets `not_found` (AT-90, server part).
- [x] AC13: `CHANGELOG.md`, `log/changelog-2026-12-11.md`, `log/changelog-2026-12-12.md`, the test plan and this PR draft describe the change.

## Validation
- Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src` of this worktree. The shared `.venv` did not change. `web/node_modules` came from `npm ci` in this worktree.
- Round 1 results, on `d26dd5c`:
  - `make lint` commands: ruff check, ruff format check, mypy (282 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
  - pytest: 3,228 passed, 0 skipped, no xfail. Docker ran every testcontainers test.
  - Vitest: 546 passed in 26 files. The web build and the no-eval check pass.
  - `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
  - `make precommit` commands: the ruff and ruff-format hooks pass.
  - `.github/scripts/validate_pr.py` passes on this PR draft.
- Round 1 fault checks: two faults went into the working tree, one at a time, and the matching test failed. Then the line came back, and `git diff` showed no change in the file. The test plan, "Fault checks", lists them.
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
- A change whose payload has no known keys gives no `view.refetch`. The closure does not depend on it.
- Packet 043 (project-link change, PR #80) is on main now. Its `access.changed` payload can need a new row in the spec table "The undo of the change". Until then, the examination only closes subscriptions for it.
- Codex round 2, finding 13 (not fixed in code): `task.left_board` has no field for the departing scope. No Increment 2 write publishes it. Packet 043, or the first packet that publishes it, defines the field.
- A stalled access step closes the connection with `unavailable`. Packet 033 measures the access step under load.
- Known limits of the race class. The real control for each is the check before send. The spec, "Risks and open items", gives each one:
  - a merge in place keeps the first position
  - a closure can act on a state that changes during the hub wait
  - a change without a hub cursor counts for every inbox
  - a folded refetch reloads the whole view.
- Codex review round 4, findings 3 to 5, are cases of the race class (David, PM-85 A):
  - The subscribe retry checks its deadline only after a stalled query returns. A retry can register after the 2-second budget.
  - The hand-off removes duplicate frames inside one batch only. A hidden frame can move a readable duplicate into the next batch. The client then gets one extra checked frame.
  - The closure timer starts when the watcher applies the closure, and it is not cancelled after the send. Earlier waits can take delivery past 5 seconds.
- Over the pending ceiling, a folded `view.refetch` keeps only the check of its topic. It then reveals that the topic changed, but not what changed. A burst of hidden events under the ceiling gives no frame.
- Codex delta review of `017333a` (David, PM-89 A). The queue is full, and a client changes a subscription. The refetch of the old subscription can then stay in the queue. A fold for the new subscription takes the queue one unit over the ceiling, and the connection closes as a slow client. No frame reaches a user without access. Follow-up: remove the new refetch before the close, and test a subscription that changes while the queue is full.

## Follow-ups
- ARCHITECTURE.md 6.1, 6.4 and 6.8: the proposed wording is in the spec, "Follow-ups".
- Packets 029, 030 and 032: the client handles `subscribed`, `error`, `subscription.closed` and `view.refetch`. Packet 032 adds the browser part of the purge invalidation.
- Packet 043: add its payload shape to the "undo of the change" table. Add the old project to its event payloads, and the departing scope of `task.left_board`.

## Round 2 (Codex review of `d26dd5c`)
Hermes judged findings 1 to 12 valid. Each code fix has a test that failed on `d26dd5c` first:
1. Registrations during a tick: each registration stays pending until an examination covers it. The tick copies the subscriptions after its read. Test: `test_registration_during_tick` (failed: no closure).
2. The state before a change: both states use the same policy inputs. `Actor.restored_team_ids` lets a retired team's grants count in the state before. All changes of an examination are undone together. Tests: `test_retirement_through_project_grant`, `test_two_changes_in_one_examination` (both failed: no `view.refetch`).
3. `view.refetch` is bound to its subscription object, and `subscription.closed` to the absence of a later subscription with its `sub`. Test: `test_refetch_bound_to_subscription` (failed: the refetch reached the new subscription).
4. The queue coalesces identical event frames of one subscription. Over the limit, the writer screens the queue first. The slow-client closure applies to the frames that passed a check and to the control frames. Test: `test_hidden_burst_does_not_abort` (failed: abort 1006).
5. The fail-closed deadline is absolute: 4 seconds after the start of the last confirmed tick. Every bound stops at it. Tests: `test_stalled_read_closes_within_deadline` (failed: 5.5 seconds), `test_stalled_examination_closes_within_deadline` (failed: 7.0 seconds).
6. The access step runs under the send budget, with `statement_timeout` as the database bound. On expiry the transaction rolls back and the connection closes with `unavailable`. Test: `test_stalled_access_step_is_bounded` (failed: 10.0 seconds).
7. The closures wait up to 2 seconds for the hub cursor. A closed subscription drains its queued frames, each with its check, before `subscription.closed`. Test: `test_scope_frame_before_closure` (failed: no scope frame).
8. Each subscription has a cutoff, the highest outbox position of its subscribe snapshot. The fan-out skips events at or before it. Test: `test_late_event_is_not_replayed` (failed: replay).
9. AT-92: `test_viewer_reorder_moves` (3 cases) and `test_ungranted_reads_unchanged`. These pass on `d26dd5c` too: the behaviour existed.
10. AT-102: two commit orders with read access intact replace `test_concurrent_sign_out`. Fault check: with no session check in `lock_session()`, `test_sign_out_first_stops_frame` failed. The line came back with no diff.
11. The connection removes its subscriptions in `finally`. Test: `test_cancelled_connection_leaves_no_subscription` (failed: the subscription stayed).
12. AT-100 makes one visible change in each run and compares the exact frames.

Generalising check: the spec section "Send-time binding and time bounds" lists every path that queues or sends a frame, and every timer. It found one more case: `subscription.closed` was bound to the `sub` text. Round 2 fixes it with finding 3.

Round 2 results, on `f2e50d4`:
- `make lint` commands: ruff check, ruff format check, mypy (290 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
- pytest: 3,244 passed, 0 skipped, no xfail. Docker ran every testcontainers test.
- Vitest: 546 passed in 26 files. The web build and the no-eval check pass.
- `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
- `make precommit` commands: the ruff and ruff-format hooks pass.
- `.github/scripts/validate_pr.py` passes on this PR draft.

## Round 3 (Codex review of `f2e50d4`)
Rounds 1 and 2 found new cases of one class of race. Round 3 states three rules in the spec, "Rules of the live check":
- R1: a decision uses inputs from one snapshot or one synchronous step. A value read before an `await` is immutable or checked again.
- R2: an item whose check is not complete never sends, closes, reorders or counts toward a slow-client closure.
- R3: every wait has an absolute bound, inside the fail-closed deadline on the watcher path.

The findings are cases of these rules. Each code fix has a test that failed on `f2e50d4` first:
1. R2: a `view.refetch` gets the check of its topic in the hand-off. Test: `test_refetch_has_topic_check` (failed: the refetch left after the downgrade).
2. R1: each `access.changed` keeps its outbox position. An inbox counts only the changes after its cutoff. Test: `test_refetch_only_for_inbox_before_change` (failed: the fresh inbox got a refetch).
3. R1: the hub wait target comes from each user's decision snapshot. Test: `test_move_between_read_and_examination` (failed: no scope frame before the closure).
4. R1: the screen copies the checks of each item before its query. A result applies only to an unchanged item. Test: `test_grown_checks_do_not_shift_results` (failed on the new signature. A direct run of the old function dropped the readable frame).
5. R2: a merge stays in place. Only ready items count toward the slow-client closure, against the P limit of 500 frames or 1 MiB. Over the pending ceiling, pending items fold into one checked `view.refetch`. No documented rule changes. Tests: `test_denied_duplicate_keeps_order` (failed: order `y`, `x`), `test_denied_burst_over_ceiling` (failed: abort 1006).
6. R1: a subscribe waits up to 5 seconds for the first hub cursor. Test: `test_subscribe_waits_for_first_cursor` (failed: the answer came before the cursor).
7. R3: a close request ends the wait for a screen. Test: `test_close_does_not_wait_for_screen` (failed: the close waited for the screen bound).
8. A binding drop of the screen is counted at once. Test: `test_binding_drops_counted_before_query` (failed on the new signature).
9. This summary and the other documents state the 4-second confirmation deadline and the 1-second close budget.

Generalising check: the spec lists every value read before an `await` and used after it, for each module of `api/src/pm/live/`. It found no further case. One guard is gone because the rules cover it: the open-subscription test in `LiveConnection.refetch()`.

Round 3 results, on `8eb5652` (the code of round 3. The docs commit after it changes Markdown only):
- `make lint` commands: ruff check, ruff format check, mypy (293 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
- pytest: 3,253 passed, 0 skipped, no xfail. Docker ran every testcontainers test.
- Vitest: 546 passed in 26 files. The web build and the no-eval check pass.
- `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
- `make precommit` commands: the ruff and ruff-format hooks pass.
- `.github/scripts/validate_pr.py` passes on this PR draft.

## Round 4 (Codex review of `d72910c`, David PM-85 A, last round)
Hermes judged findings 1 to 7 valid. Each code fix has a test that failed on `d72910c` first:
1. The examination reads the `access.changed` rows in each user snapshot, after the position up to which each inbox was examined. Test: `test_change_between_copy_and_snapshot` (failed: an inbox with no change got `view.refetch`).
2. After the subscribe snapshot, one synchronous step compares the hub cursor with the cutoff and registers. If the cursor passed it, the snapshot runs again, within a fixed bound, then the connection fails closed. Test: `test_event_during_subscribe_check` (failed: the cutoff was before the event, and no frame came).
3. A frame retains at most 64 checks, and the pending ceiling counts them. At the bound, a folded refetch keeps only its topic check. The access query runs in batches. Tests: `test_retained_checks_are_bounded` (failed: 192 checks), `test_checks_count_toward_ceiling` (failed), `test_permitted_in_batches`.
4. An item merges only into an item that already holds all its checks. The hand-off sends the first authorised one of identical frames in a batch. Tests: `test_hidden_first_duplicate_keeps_order` and `test_hidden_duplicate_queued_first` (both failed: order `k`, `y`).
5. When the hub is late, the watcher queues the committed scope events of a closing topic before the closure, each with its check. Test: `test_scope_event_when_hub_is_late` (failed: the closure came with no scope frame).
6. `subscription.closed` has a delivery deadline of 2 seconds, then the connection closes with `unavailable`. Test: `test_closure_deadline_fails_closed` (failed: no close while the hand-off waited on the session row).
7. The spec states the topic check of `view.refetch` in both sections. This summary splits the event list by topic.

Open Risks (David, PM-85 A): further race cases of this class are non-blocking. The real control is the check before send under both locks, with the fail-closed deadline. The spec, "Risks and open items", has a section "Open Risks".

Generalising check of `api/src/pm/live/`:
- Reads outside the decision snapshot: the revision read only starts an examination. The screen reads in its own transaction, but it only drops. The cursor checks are synchronous. No other case.
- Unbounded lists for each frame: the retained checks (now 64) and the queued scope events of a closure (200). The other lists are bounded by the subscriptions or the message rate.
- Queued controls without a deadline: `view.refetch` only. No rule sets one, and it is listed under Open Risks.

Changes to earlier tests: the subscribe race test accepts a denial after the retry, and the stalled examination tests patch `_Decision.examine`. The screen test grows a frame through a fold, the only way that a queued frame gains checks now.

Round 4 results, on `d1f7a52` (the code of round 4. The docs commit after it changes Markdown only):
- `make lint` commands: ruff check, ruff format check, mypy (295 files), import-linter (4 contracts kept), `tsc` and ESLint. All pass.
- pytest: 3,262 passed, 0 skipped, no xfail. Docker ran every testcontainers test.
- Vitest: 546 passed in 26 files. The web build and the no-eval check pass.
- `make security` commands: Bandit, pip-audit (no known vulnerabilities), `npm audit` in `web/` and `e2e/` (0 vulnerabilities).
- `make precommit` commands: the ruff and ruff-format hooks pass.
- `.github/scripts/validate_pr.py` passes on this PR draft.

## Hermes fix after round 4 (Codex review of `cbee8f0`, David PM-88 C)
Hermes fixed findings 1, 2 and 6 by hand. Each code fix has a test that failed on `cbee8f0` first:
1. The late-hub drain uses the validation and the safe parse of the hub fan-out (`safe_event_frames()`). A malformed row gives no frame and does not stop the drain. Test: `test_drain_skips_malformed_rows` (failed: a parse error stopped the drain).
2. The pending ceiling keeps a reserve of one topic-only `view.refetch` for each subscription. Ordinary items stop at the ceiling less the reserve. When a fold takes the queue over the ceiling, the pending refetches keep only their topic check, largest first. If the queue is still over the ceiling, the connection closes as a slow client. Tests: `test_fold_keeps_the_ceiling` (failed: 1,001 checks against 1,000), `test_fold_keeps_the_byte_ceiling` (failed: 2,097,242 bytes against 2,097,152).
6. The Open Risks list above matches the round 4 code. Findings 3 to 5 are in that list.

Generated with [Claude Code](https://claude.com/claude-code)
