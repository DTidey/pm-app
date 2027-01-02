# Test Plan: contributors-only-purge

Path: `docs/test-plans/170-contributors-only-purge.md`

## What changed

- `_bump()` names the field in `field.contributors_only_changed` for a project or risk/issue field.
- `FIELD_KINDS` holds the mark kind. `_shows()` has a `TopicKind.PROJECT` branch. `_Field` has the record type.
- The examination runs the field rule on open project pages, after the project page rule.
- The project page rule of packet 165 no longer treats a task field mark change as a whole-state change.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns AT-107 (viewer project page repeat) and part of AC-29 to I4-16a.
- `docs/acceptance/increment-4-catalogue.md` gives I4-16a the child cases AT-107.31, AT-107.32, AT-107.34 and AT-107.35.
- All tests are in `api/tests/test_contributors_only_purge.py`, unless the table names another file.

| Child case or rule | Test |
|---|---|
| AT-107.31 | `test_at107_project_field_mark_refetches_viewer_page` |
| AT-107.31 (risk/issue view) | `test_at107_project_risk_field_mark_refetches_its_project_page`, `test_at107_organisation_risk_field_mark_refetches_every_page` |
| AT-107.32 (API part) | `test_at107_32_refetch_holds_no_marked_value` |
| AT-107.34 | `test_at107_34_viewer_without_page_gets_nothing` |
| AT-107.35 | `test_task_field_mark_names_no_field_and_sends_nothing` |
| AC-25 rule 20 | `test_at107_project_field_mark_refetches_viewer_page`, `test_task_field_mark_names_no_field_and_sends_nothing` |
| AC-29 rule 2 (unaffected views) | `test_administrator_page_gets_no_mark_control`, the Contributor part of `test_at107_project_field_mark_refetches_viewer_page` |
| Spec 147 section f (record type) | `test_record_field_never_on_task_pages_or_boards` |
| AC-25 rule 6 (no frame for an unreadable field) | `test_marked_field_retire_restore_spares_viewer`, `test_every_kind_spares_unreadable_field` |
| Spec edge cases (one frame for two changes) | `api/tests/test_contributors_only_examination.py`: `test_downgrade_and_mark_in_one_examination_give_one_frame`, `test_transfer_and_retirement_in_one_examination_give_one_frame`, `test_mark_set_and_cleared_in_one_examination_give_one_frame` |
| AC-25 rules 6 and 8, AC-29 rule 2 (mark at the change) | `test_contributors_only_examination.py`: `test_retire_then_mark_in_one_examination_give_one_frame`, `test_every_pair_in_one_examination`. `test_unmarked_field_retire_restore_refetches_viewer` |
| Outbox payload contract (round 4) | `test_access_changed_payload_keys_pinned`, `test_retire_restore_payload_holds_mark` (marked and unmarked) |
| AC-25 rule 8 (regression) | `api/tests/test_field_purge_examination.py::test_contributors_only_change_sends_no_control` |

- AT-107.32 (WEB part) and AT-107.33 wait for I4-16b.

## Adversarial cases

- `test_mark_before_subscribe_sends_nothing`: a mark change before the subscribe was already decided.
- `test_unchanged_mark_sends_nothing`: an edit that names the current mark value writes no `access.changed`.
- `test_other_project_risk_field_spares_the_page`: a project custom risk/issue field of another project.
- `test_administrator_page_gets_no_mark_control`: an administrator reads the field with or without the mark.
- `test_every_kind_spares_unreadable_field`: one case for each kind of `FIELD_KINDS`, on a field that the viewer cannot read.
- `test_every_pair_in_one_examination`: every ordered pair of retire, restore, mark and unmark, for a field that starts shown or hidden. The log holds the table.
- `test_at107_34_viewer_without_page_gets_nothing`: the viewer subscribes to a task page and a board and gets `not_found` (AC-02). A Contributor connection with a task page and a board gets nothing.

## Method

- Each test opens real live connections to a running app on PostgreSQL 17 in testcontainers.
- A positive case waits for the frame with `next_frame()`.
- Most negative cases collect frames for 2.5 seconds, the bound of the earlier field purge tests. The examination runs within the 5-second bound of AC-27 rule 18.
- Four negative cases have a positive control (round 4): `test_other_project_risk_field_spares_the_page`, `test_mark_before_subscribe_sends_nothing`, `test_unchanged_mark_sends_nothing` and `test_every_kind_spares_unreadable_field`.
  - Each one waits until the watcher examined the page up to the last outbox row (`fields_seen`). Then it reads the `LiveConnection.refetch()` calls.
  - When the change writes no `access.changed`, a task field mark makes the watcher examine. A task field mark affects no project page.
  - With the round 2 skip removed, these cases fail within 7 seconds.
- `test_at107_34_viewer_without_page_gets_nothing` also has a connection with the page open. Its frame proves that the examination ran.
- `test_contributors_only_examination.py` holds the access watcher. While held, `AccessWatcher.tick()` confirms without an examination. Both changes commit, then the test releases the watcher. It waits on an event and on frames, not on a fixed sleep.
  - The out queue merges an identical pending refetch. So these tests also count the `LiveConnection.refetch()` calls.
  - A revert of the rule order or of the dedupe in `_field_refetches()` makes the downgrade test and the transfer test fail. We ran both reverts.
  - The pair test waits until the watcher decided the page up to the last outbox row (`fields_examined_up_to`). Then it reads the refetch count.
  - With the round 2 code (the mark at the examination), 4 cases fail:
    - retire then mark, for both record types
    - the shown retire-mark pair
    - the hidden retire-unmark pair.

## Regression

- `api/tests/test_field_purge_examination.py`, `test_live_project_page.py`, `test_project_owner_access.py`, `test_live_round4.py`, `test_live_watch_order.py`, `test_fields_api.py`, `test_field_definitions_records.py`, `test_live_project_frames.py`, `test_live_at101.py` and `test_team_board_refetch.py`.
- The full `make test`.
