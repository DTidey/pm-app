# Test Plan: team-board-refetch

Path: `docs/test-plans/164-team-board-refetch.md`

## What changed

- Rule 1: a team board frame that a screen denies gives one standalone `view.refetch {sub}`. The refetch replaces every queued frame and fold of that subscription.
- A check that fails only in its `off_team` part is not a denial.
- A team fold that took more changes than it keeps, with no kept change that passes, is a denial.
- A board whose topic check fails has no denial. No refetch is queued.
- Only a frame that passed the hub screen counts.
- Rule 2: the team places of the access watcher also hold the projects of team board departures after the subscribe cutoff.

## Acceptance tests (06 and 03)

| Acceptance test | Tests |
|---|---|
| AT-107 (C, AC-29 rule 2, DEC-45.15): a watcher who loses cards gets `view.refetch` | Every test of `test_team_board_refetch.py` and `test_team_board_refetch_queue.py`. The test names start with `test_ac10_at107_` |
| AT-107, "a watcher who keeps them gets nothing" | `test_ac10_at107_archive_then_grant_loss_refetches` (the owner), `test_ac10_at107_board_without_cards_no_refetch`, `test_ac10_at107_archive_before_open_no_refetch`, `test_ac10_at107_archive_then_restore_no_refetch` |
| AT-107 exception of spec 164 (an extra refetch in the race window) | No test asserts the extra refetch. `test_revocation_after_screen_drops_frame` and `test_revocation_after_fold_same_as_single_change` hold the hand-off, so both refetch paths meet in the queue and exactly one refetch leaves |

## Acceptance criteria coverage

The tests are in `api/tests/`. `test_team_board_refetch.py` runs the routes, the hub and the watcher against PostgreSQL. `test_team_board_refetch_queue.py` runs the queue, the screens and the connection with fixed check results and no database.

- AC1: `test_team_board_refetch.py::test_ac10_at107_archive_then_grant_loss_refetches[single]` and `[bulk]`.
- AC2: `test_team_board_refetch.py::test_ac10_at107_departure_in_later_hub_batch_refetches`.
- AC3: `test_team_board_refetch.py::test_ac10_at107_archive_then_restricted_refetches`.
- AC4: `test_team_board_refetch.py::test_ac10_at107_denied_at_hand_off_refetches[single]` and `[bulk]`, `test_team_board_refetch_queue.py::test_ac10_at107_denied_at_hand_off_drops_every_frame_of_the_board`.
- AC5: `test_team_board_refetch_queue.py::test_ac10_at107_fold_with_one_survivor_refetches_only`.
- AC6: `test_team_board_refetch_queue.py::test_ac10_at107_overflow_fold_all_denied_refetches`, `test_ac10_at107_overflow_fold_off_team_only_refetches`.
- AC7: `test_team_board_refetch_queue.py::test_ac10_at107_merge_during_screen_keeps_change`.
- AC8: `test_team_board_refetch.py::test_ac10_at107_archive_before_open_no_refetch`.
- AC9: `test_team_board_refetch.py::test_ac10_at107_board_without_cards_no_refetch`.
- AC10: `test_team_board_refetch.py::test_ac10_at107_archive_then_restore_no_refetch`, `test_team_board_refetch_queue.py::test_ac10_at107_off_team_only_no_refetch`.
- AC11: `test_team_board_refetch_queue.py::test_ac10_at107_one_refetch_never_folded`, `test_ac10_at107_one_refetch_at_ceiling_through_enqueue`, `test_ac10_at107_other_subscription_untouched`, `test_ac10_at107_board_loss_gives_no_refetch_loop`, `test_ac10_at107_unscreened_frame_gives_no_refetch`.
- AC12: the packet 158 AC10 tests in `test_project_grants_access.py`, unchanged. `make test` runs them.

## Adversarial cases

1. A denied frame of another board, and of a closing board, leaves this board alone. A closing board gets no refetch (`test_ac10_at107_other_subscription_untouched`).
2. The user loses the whole board. The topic check of the board fails, so the frame drops and no refetch is queued. The test checks the empty queue after one hand-off (`test_ac10_at107_board_loss_gives_no_refetch_loop`).
3. The kept changes of an overflowing fold fail only in `off_team`. The fold still gives the refetch, because its unkept changes can be readable (`test_ac10_at107_overflow_fold_off_team_only_refetches`).
4. A readable change merges into a fold during the query of the over-limit screen (`test_ac10_at107_merge_during_screen_keeps_change`).
5. A team frame that queued without a hub screen fails its check. It gives no refetch, so a hidden burst stays unseen (`test_ac10_at107_unscreened_frame_gives_no_refetch`).

## Changed existing tests

Each changed test asserts one exact outcome.

- `test_live_dropped_frame.py::test_queue_screen_drop_closes_the_subscription` patches `_results`, the new per-check result helper, in place of `_passes`.
- `test_live_team_board.py::test_revocation_after_screen_drops_frame`: the hand-off is held until the screened frame and the watcher refetch are both queued. Then exactly one `view.refetch` leaves.
- `test_live_team_fold.py::test_revocation_after_fold_same_as_single_change`: the hand-off is held until the watcher refetch is queued. `[0]` gives `column.changed`, then `view.refetch`. `[1000]` gives exactly one `view.refetch` (AC5).
- `test_live_team_queue.py::test_revocation_then_readable_frame_supersedes` (new, appended): the packet 081 I3-05 case on a real connection with the production callbacks. `[0]` keeps the readable frame. `[600]` leaves exactly one standalone refetch.
- `test_team_board_refetch_queue.py`: the `_Rules` fake models the old scope of a check. The task part passes when the task is readable now or in its old scope.

## Determinism

- The tests hold the hub read, one hub batch or the hand-off lock with events. `api/tests/handoff_hold_support.py` holds the hand-off. They wait on the watcher position and the queue state with `until()`. No test uses a fixed sleep to order events.
- `frames_for()` collects frames for a fixed time after the release. That time only bounds the wait for frames that must not come.

## Commands

```bash
uv run pytest api/tests/test_team_board_refetch.py api/tests/test_team_board_refetch_queue.py -q
make lint
make test
make security
```
