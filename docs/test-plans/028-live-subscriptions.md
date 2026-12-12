# Test Plan: live-subscriptions

Path: `docs/test-plans/028-live-subscriptions.md`

Spec: `docs/specs/028-live-subscriptions.md`

## What changed
- New modules in `pm.live`: `topics`, `checks`, `fanout`, `subscribe`, `affected` and `access`.
- `pm.live.protocol`: the client messages, the subscription limit and the error codes.
- `pm.live.handoff.hand_off()`: an optional `Screen`, the access step after both locks.
- `pm.live.connection`: the queue holds the check and the subscription of each frame. The reader handles every client message.
- `pm.live.registry`: the topic index, the event fan-out and an async listen hook.
- `pm.live.hub`: the hub awaits the listen hooks before the backlog read.
- `pm.live.runtime` and `pm.main`: the access watcher runs with the other live tasks.
- `pm.policy.selectors.scope_visible()`: the read condition of a task scope.
- Round 2: new modules `pm.live.outqueue` and `pm.live.screen`. `Actor.restored_team_ids` and its use in the team grant condition. The hub cursor property. The subscription cutoff.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers, with the access fixture of packet 008. The application runs as the runtime role.
- `subscription_support.py` (New):
  - `running()` enters the API lifespan and starts a real Uvicorn server. It waits until the hub listens.
  - `subscribe()`, `subscribed()` and `unsubscribe()` send the client messages with a real `websockets` client.
  - `next_frame()` and `frames_for()` read frames and skip heartbeats.
  - `clean()` checks that no frame holds a forbidden key.
- `live_support.py` of packet 027 gives `serve()`, `live_client()`, `close_of()` and `only_connection()`.
- Some tests hold one step of the hand-off with a gate (`test_live_at102.py`). Each gate patches one name in the module that imports it.
- Some tests replace a database read with a failure or a delay. Each test names the function.
- Fixture users: `contributor` reads Research pipeline only through the Platform team grant. `stranger` is a Contributor with no team. `viewer` is a Portfolio viewer.
- Main has no grant route. The removal of the Platform membership removes the contributor's last route to Research pipeline. It takes the place of the grant removal in AT-88 and AT-102.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `test_live_subscribe.py`: `test_subscribe_each_topic`, `test_unsubscribe_stops_frames`, `test_malformed_message_closes` (12 cases), `test_duplicate_sub_closes`, `test_rate_limit_on_subscribe`, `test_suspended_in_snapshot_closes`. `test_live_topics.py`: `test_client_message_valid`, `test_client_message_refused` (7 cases) |
| AC2 | `test_live_subscribe.py`: `test_denial_is_not_found` (13 cases), `test_hidden_equals_missing`. `test_live_topics.py::test_parse_topic` (13 cases) |
| AC3 | `test_live_subscribe.py::test_subscription_limit` |
| AC4 | Round 3: `test_live_hub_start.py::test_subscribe_waits_for_first_cursor`. `test_live_frames.py`: `test_create_and_move_frames`, `test_reorder_frame_and_hidden_reorder`, `test_team_board_reorder_no_project_frame`, `test_notification_only_to_recipient`, `test_two_subscriptions_one_topic`. `test_live_at100.py::test_hidden_changes_are_invisible`. `test_live_topics.py`: `test_topic_index`, `test_event_frames_without_topic` |
| AC5 | Round 3: `test_live_queue_rules.py` (`test_denied_duplicate_keeps_order`, `test_denied_burst_over_ceiling`, `test_close_does_not_wait_for_screen`), `test_live_screen.py` (2 tests). Round 2: `test_live_handoff_bound.py::test_stalled_access_step_is_bounded`, `test_live_queue.py::test_hidden_burst_does_not_abort`, `test_live_queue.py::test_refetch_bound_to_subscription`, `test_live_at102.py::test_sign_out_first_stops_frame`, `test_live_at102.py::test_hand_off_first_sign_out_waits`. `test_live_frames.py::test_check_before_send_drops`. `test_live_checks.py`: `test_old_scope`, `test_board_and_inbox`, `test_inbox_with_task`, `test_scope_visible`. `test_live_at102.py`: `test_point1_hand_off_first`, `test_point1_revocation_first`, `test_point2_queued_events` |
| AC6 | `test_live_access_change.py`: `test_membership_removal_closes`, `test_remaining_route_keeps`, `test_downgrade_closes`, `test_suspension_closes_connection` |
| AC7 | Round 3: `test_live_queue_rules.py::test_refetch_has_topic_check`, `test_live_watch_order.py::test_refetch_only_for_inbox_before_change`. Round 2: `test_live_inbox_before.py`: `test_retirement_through_project_grant`, `test_two_changes_in_one_examination`. `test_live_access_change.py`: `test_team_change`, `test_project_task_team_change_keeps`, `test_membership_added_refetches_inbox`, `test_team_retired_refetches_inbox`, `test_no_refetch_without_difference` |
| AC8 | Round 2: `test_live_watch_order.py`: `test_registration_during_tick`, `test_stalled_read_closes_within_deadline`, `test_stalled_examination_closes_within_deadline`. `test_live_at102.py::test_point3_fan_out_stopped`. `test_live_access_watch.py`: `test_read_failure_fails_closed`, `test_examination_failure_fails_closed`, `test_change_during_subscribe` |
| AC9 | `test_live_reconnect_order.py::test_backlog_after_session_check`. `test_live_reconcile.py::test_listen_hook_before_catch_up` (the hook is now async) |
| AC10 | `test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` |
| AC11 | `test_live_access_change.py::test_operational_task_recipients`. Round 2: `test_live_watch_order.py::test_scope_frame_before_closure`. Round 3: `test_live_watch_order.py::test_move_between_read_and_examination` |
| AC12 | `test_live_subscribe.py::test_no_replay_after_access_loss`. Round 2: `test_live_cutoff.py::test_late_event_is_not_replayed`, `test_live_queue.py::test_cancelled_connection_leaves_no_subscription` |
| AC13 | Review of `CHANGELOG.md`, `log/changelog-2026-12-11.md`, this test plan and the PR draft |

## Acceptance tests (06-delivery-and-acceptance, 03-access-control)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-83 (C) | Board and task parts. The project page part is Increment 4. The team board part is Increment 3 | `test_denial_is_not_found` (viewer cases), `test_hidden_equals_missing` |
| AT-86 (C) | The operational-task part: task-topic delivery and the recipient limits (DEC-45 condition 4). The team board departure part is Increment 3 | `test_operational_task_recipients`, `test_old_scope` |
| AT-88 (C / P) | Membership removal, downgrade and suspension, the remaining route and the New team-change case. Grant removal waits for the Increment 4 grant routes | `test_membership_removal_closes`, `test_downgrade_closes`, `test_suspension_closes_connection`, `test_remaining_route_keeps`, `test_team_change` |
| AT-90 (C) | Server part: no replay, the lost view is not found. The client part is packet 029 | `test_no_replay_after_access_loss` |
| AT-92 (C / P) | The viewer and project-board parts (DEC-45.15). The team board part is Increment 3. Move to top and the column move were tested before | `test_denial_is_not_found` (viewer cases), `test_reorder_frame_and_hidden_reorder`. Round 2: `test_viewer_reorder_moves` (3 cases), `test_ungranted_reads_unchanged` |
| AT-100 (C) | The Increment 2 part (DEC-45.15): a project-board and a task-page watcher of project P, 50 changes to R tasks. The team board run is Increment 3 | `test_hidden_changes_are_invisible` |
| AT-102 (C / P) | The three points, with a real WebSocket, and the concurrent sign-out case | `test_point1_hand_off_first`, `test_point1_revocation_first`, `test_point2_queued_events`, `test_point3_fan_out_stopped`, `test_sign_out_first_stops_frame`, `test_hand_off_first_sign_out_waits` |
| AT-104 (C) | Only the rank part: a reorder frame holds no rank (DEC-45.15). The whole test is Increment 3 | `test_reorder_frame_and_hidden_reorder` |

## Fault checks (mutation)
Each check changed one line in the working tree, ran the test and restored the line. `git diff` then showed no change in the file.

| Fault | Test | With the fault | With the code |
|---|---|---|---|
| `AccessWatcher` does not register `on_subscribed` | `test_change_during_subscribe` | Fails: no closure within 5 seconds | Passes |
| The registry listen hook only sets the reconciliation event (the packet 027 form) | `test_backlog_after_session_check` | Fails: 200 backlog frames entered the queue of the ended session | Passes: none entered |

## Adversarial cases beyond the spec edge cases
- `test_hidden_equals_missing`: the denial of a hidden task and of a missing task are the same bytes.
- `test_denial_is_not_found`: an upper-case UUID, a malformed UUID, a team board topic, a project topic and `portfolio` all get `not_found`, and the connection stays open.
- `test_client_message_refused`: deep nesting, a lone surrogate in `sub`, a `null` topic and an unhashable `type` never raise.
- `test_check_before_send_drops`: a frame of an old subscription with a reused `sub` is dropped.
- `test_change_during_subscribe`: an access change commits between the subscribe check and the registration.
- `test_sign_out_first_stops_frame` (round 2): the sign-out commits with no `session_ended`, while read access stays.
- `test_suspended_in_snapshot_closes`: a user suspended without a revoked session closes at the next subscribe.
- `test_purge_reaches_connected_inbox`: a purged row of a task that the recipient cannot read sends no frame.
- `test_no_refetch_without_difference`: a role change that keeps every task readable sends no `view.refetch`.

## Not covered here
- The web client (packets 029, 030 and 032).
- The time and the load of the examination and the access step (packet 033).
- The grant removal cases of AT-88 and AT-102. Main has no grant route (Increment 4).

## Round 2 (Codex review of `d26dd5c`)
Each new test ran first against the code of `d26dd5c`, with no code change. Then the code changed, and the test passed.

| Finding | Test | On `d26dd5c` | After the fix |
|---|---|---|---|
| 1 | `test_live_watch_order.py::test_registration_during_tick` | Failed: no closure within 5 seconds | Passes |
| 2 | `test_live_inbox_before.py::test_retirement_through_project_grant` | Failed: no `view.refetch` | Passes, and the refetch omits the row |
| 2 | `test_live_inbox_before.py::test_two_changes_in_one_examination` | Failed: no `view.refetch` | Passes, and the refetch omits the row |
| 3 | `test_live_queue.py::test_refetch_bound_to_subscription` | Failed: `view.refetch` reached the new subscription | Passes: only `subscribed` |
| 4 | `test_live_queue.py::test_hidden_burst_does_not_abort` | Failed: the connection aborted (1006) | Passes: the other subscription gets its frame |
| 5 | `test_live_watch_order.py::test_stalled_read_closes_within_deadline` | Failed: closed after 5.5 seconds | Passes: within 5 seconds |
| 5 | `test_live_watch_order.py::test_stalled_examination_closes_within_deadline` | Failed: closed after 7.0 seconds | Passes: within 5 seconds |
| 6 | `test_live_handoff_bound.py::test_stalled_access_step_is_bounded` | Failed: the hand-off took 10.0 seconds | Passes: within the budget, no writer lock, no frame |
| 7 | `test_live_watch_order.py::test_scope_frame_before_closure` | Failed: the closure came with no scope frame | Passes: one `task.changed`, then the closure |
| 8 | `test_live_cutoff.py::test_late_event_is_not_replayed` | Failed: the late event reached the new subscription | Passes |
| 11 | `test_live_queue.py::test_cancelled_connection_leaves_no_subscription` | Failed: the subscription stayed in the index | Passes |

Test-only findings. These tests pass on `d26dd5c` too, because the behaviour existed. They close coverage gaps:
- Finding 9 (AT-92, R-005): `test_live_at92.py::test_viewer_reorder_moves` (Move to bottom, Move up, Move down) and `test_live_at92.py::test_ungranted_reads_unchanged`.
- Finding 10 (AT-102): `test_live_at102.py::test_sign_out_first_stops_frame` and `test_live_at102.py::test_hand_off_first_sign_out_waits` replace `test_concurrent_sign_out`. Both keep read access. The first loses `session_ended` and slows the reconciliation, so only the session step can stop the frame. The second waits until the sign-out waits on a lock. Both read the transport writes.
- Finding 12 (AT-100): `test_live_at100.py::test_hidden_changes_are_invisible` now makes one visible change in each run and compares the exact frames.

Fault check of finding 10: `lock_session()` returned a fixed time left, with no session check. `test_sign_out_first_stops_frame` then failed: the frame left and the connection stayed open. The line came back, and `git diff` showed no change in the file.

Changes to earlier tests:
- `test_live_at102.py::test_point2_queued_events`: the three identical frames now coalesce, except into the frame that the held hand-off took. The test accepts 1 to 3 dropped frames.
- `test_live_at102.py`: the gate after the check patches `pm.live.screen.permitted_for`, its new place.
- `test_live_access_watch.py::test_change_during_subscribe`: `subscribe_allowed()` returns the revision and the cutoff.
- `test_live_topics.py::test_topic_index`: the hook gets the subscription.
- `test_live_protocol.py`: the queue limits come from `pm.live.outqueue`.

Generalising check: the spec, "Send-time binding and time bounds", lists every path that queues or sends a frame, and every timer. It found one more case of the same kind: `subscription.closed` was bound to the `sub` text. It is now bound to the absence of a later subscription with the same `sub`.

## Round 3 (Codex review of `f2e50d4`)
Each new test ran first against the code of `f2e50d4`, with no code change. Then the code changed, and the test passed.

| Finding | Test | On `f2e50d4` | After the fix |
|---|---|---|---|
| 1 | `test_live_queue_rules.py::test_refetch_has_topic_check` | Failed: the `view.refetch` left after the downgrade | Passes: dropped and counted |
| 2 | `test_live_watch_order.py::test_refetch_only_for_inbox_before_change` | Failed: the fresh inbox also got `view.refetch` | Passes: only the earlier inbox |
| 3 | `test_live_watch_order.py::test_move_between_read_and_examination` | Failed: the closure came with no scope frame | Passes: one `task.changed`, then the closure |
| 4 | `test_live_screen.py::test_grown_checks_do_not_shift_results` | Failed (the new call signature). A direct run of the old `screen_queue()` dropped the readable frame | Passes: no drop, the grown frame stays pending |
| 5a | `test_live_queue_rules.py::test_denied_duplicate_keeps_order` | Failed: the frames left as `y`, `x` | Passes: `x`, `y` in both runs |
| 5b | `test_live_queue_rules.py::test_denied_burst_over_ceiling` | Failed: the connection aborted (1006) | Passes: open, and both subscriptions get the next frame |
| 6 | `test_live_hub_start.py::test_subscribe_waits_for_first_cursor` | Failed: `subscribed` came before the hub had a cursor | Passes: the answer comes after the cursor, and later changes arrive |
| 7 | `test_live_queue_rules.py::test_close_does_not_wait_for_screen` | Failed: the close waited for the screen bound | Passes: within 0.5 seconds |
| 8 | `test_live_screen.py::test_binding_drops_counted_before_query` | Failed (the new call signature) | Passes: the binding drop is counted before the query fails |

Finding 9 changes documents only.

Run on `8eb5652`: pytest 3,253 passed, 0 skipped, with Docker for every testcontainers test. Vitest 546 passed.

Changes to earlier tests:
- `test_live_at102.py::test_point3_fan_out_stopped`: a subscribe now waits for the first hub cursor. The test stops the fan-out after the subscribe: the hub read waits on a gate.
- `test_live_watch_order.py`, `test_live_inbox_before.py` and `test_live_access_watch.py`: `_read_revision()` returns the revision only.

Rules check: the spec, "Rules of the live check", maps every path to R1, R2 and R3. It also lists every value read before an `await` and used after it. The review found no case beyond the findings. One guard became redundant and is gone: the open-subscription test in `LiveConnection.refetch()`. The send-time binding does the same test.

## Round 4 (Codex review of `d72910c`, David PM-85 A)
Each new test ran first against the code of `d72910c`, with no code change. Then the code changed, and the test passed.

| Finding | Test | On `d72910c` | After the fix |
|---|---|---|---|
| 1 | `test_live_round4.py::test_change_between_copy_and_snapshot` | Failed: an inbox with no change got `view.refetch` | Passes: no frame |
| 2 | `test_live_round4.py::test_event_during_subscribe_check` | Failed: the cutoff was before the event, and no frame came | Passes: the snapshot ran again |
| 3 | `test_live_queue_bounds.py::test_retained_checks_are_bounded` | Failed: one frame kept 192 checks | Passes: the topic check only |
| 3 | `test_live_queue_bounds.py::test_checks_count_toward_ceiling` | Failed: the checks did not count | Passes |
| 4 | `test_live_queue_bounds.py::test_hidden_first_duplicate_keeps_order` | Failed: order `k`, `y` | Passes: `y`, `k` with and without the hidden event |
| 4 | `test_live_round4.py::test_hidden_duplicate_queued_first` | Failed: order `k`, `y` | Passes |
| 5 | `test_live_round4.py::test_scope_event_when_hub_is_late` | Failed: the closure came with no scope frame | Passes: one `task.changed`, then the closure |
| 6 | `test_live_round4.py::test_closure_deadline_fails_closed` | Failed: no close while the hand-off waited on the session row | Passes: 4002 within 5 seconds |

`test_live_checks.py::test_permitted_in_batches` (finding 3) also passes on `d72910c`: one query of 1,200 IDs works. It shows that the batches give the same results.

Changes to earlier tests:
- `test_live_access_watch.py::test_change_during_subscribe`: the retry of finding 2 now sees the change, so the answer can be the denial.
- `test_live_access_watch.py::test_examination_failure_fails_closed` and `test_live_watch_order.py::test_stalled_examination_closes_within_deadline` patch `_Decision.examine`.
- `test_live_screen.py::test_grown_checks_do_not_shift_results`: only a fold grows the checks of a queued frame now, so the test grows one through a fold.
- `test_live_handoff_bound.py`: its screen has the new `sent()` method.

Run on `d1f7a52`: pytest 3,262 passed, 0 skipped, with Docker for every testcontainers test. Vitest 546 passed.
