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
| AC4 | `test_live_frames.py`: `test_create_and_move_frames`, `test_reorder_frame_and_hidden_reorder`, `test_team_board_reorder_no_project_frame`, `test_notification_only_to_recipient`, `test_two_subscriptions_one_topic`. `test_live_at100.py::test_hidden_changes_are_invisible`. `test_live_topics.py`: `test_topic_index`, `test_event_frames_without_topic` |
| AC5 | `test_live_frames.py::test_check_before_send_drops`. `test_live_checks.py`: `test_old_scope`, `test_board_and_inbox`, `test_inbox_with_task`, `test_scope_visible`. `test_live_at102.py`: `test_point1_hand_off_first`, `test_point1_revocation_first`, `test_point2_queued_events`, `test_concurrent_sign_out` |
| AC6 | `test_live_access_change.py`: `test_membership_removal_closes`, `test_remaining_route_keeps`, `test_downgrade_closes`, `test_suspension_closes_connection` |
| AC7 | `test_live_access_change.py`: `test_team_change`, `test_project_task_team_change_keeps`, `test_membership_added_refetches_inbox`, `test_team_retired_refetches_inbox`, `test_no_refetch_without_difference` |
| AC8 | `test_live_at102.py::test_point3_fan_out_stopped`. `test_live_access_watch.py`: `test_read_failure_fails_closed`, `test_examination_failure_fails_closed`, `test_change_during_subscribe` |
| AC9 | `test_live_reconnect_order.py::test_backlog_after_session_check`. `test_live_reconcile.py::test_listen_hook_before_catch_up` (the hook is now async) |
| AC10 | `test_live_purge_invalidation.py::test_purge_reaches_connected_inbox` |
| AC11 | `test_live_access_change.py::test_operational_task_recipients` |
| AC12 | `test_live_subscribe.py::test_no_replay_after_access_loss` |
| AC13 | Review of `CHANGELOG.md`, `log/changelog-2026-12-11.md`, this test plan and the PR draft |

## Acceptance tests (06-delivery-and-acceptance, 03-access-control)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-83 (C) | Board and task parts. The project page part is Increment 4. The team board part is Increment 3 | `test_denial_is_not_found` (viewer cases), `test_hidden_equals_missing` |
| AT-86 (C) | The operational-task part: task-topic delivery and the recipient limits (DEC-45 condition 4). The team board departure part is Increment 3 | `test_operational_task_recipients`, `test_old_scope` |
| AT-88 (C / P) | Membership removal, downgrade and suspension, the remaining route and the New team-change case. Grant removal waits for the Increment 4 grant routes | `test_membership_removal_closes`, `test_downgrade_closes`, `test_suspension_closes_connection`, `test_remaining_route_keeps`, `test_team_change` |
| AT-90 (C) | Server part: no replay, the lost view is not found. The client part is packet 029 | `test_no_replay_after_access_loss` |
| AT-92 (C / P) | The viewer and project-board parts (DEC-45.15). The team board part is Increment 3. The REST denials of the viewer part are earlier tests | `test_denial_is_not_found` (viewer cases), `test_reorder_frame_and_hidden_reorder` |
| AT-100 (C) | The Increment 2 part (DEC-45.15): a project-board and a task-page watcher of project P, 50 changes to R tasks. The team board run is Increment 3 | `test_hidden_changes_are_invisible` |
| AT-102 (C / P) | The three points, with a real WebSocket, and the concurrent sign-out case | `test_point1_hand_off_first`, `test_point1_revocation_first`, `test_point2_queued_events`, `test_point3_fan_out_stopped`, `test_concurrent_sign_out` |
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
- `test_concurrent_sign_out`: the sign-out and the revocation commit together while frames wait.
- `test_suspended_in_snapshot_closes`: a user suspended without a revoked session closes at the next subscribe.
- `test_purge_reaches_connected_inbox`: a purged row of a task that the recipient cannot read sends no frame.
- `test_no_refetch_without_difference`: a role change that keeps every task readable sends no `view.refetch`.

## Not covered here
- The web client (packets 029, 030 and 032).
- The time and the load of the examination and the access step (packet 033).
- The grant removal cases of AT-88 and AT-102. Main has no grant route (Increment 4).
