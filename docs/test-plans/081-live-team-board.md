# Test Plan: live-team-board

Spec: `docs/specs/081-live-team-board.md`

## What changed

- The topic `team-board:{team_id}` and its subscribe check (`team.board.read`).
- The fan-out of board events to the team board topic, with a team board check.
- `task.left_board` on the old team board after a team change, and on the team board after a project-link change. The departure check `off_team`.
- The hub screen of team board frames before they queue.
- The fold of screened team board frames, and its recompute at hand-off under the row lock (spec 065, rounds 6 and 7).
- The writer screen under the `disclosure_revision` row lock before a slow-client closure.
- The access watcher: closure and `view.refetch` for team board subscriptions.
- The team board screen subscribes to its topic.
- The AT-130 tool adds a team board subscription of browser B.

## Acceptance tests (06 and 03)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-62 (team) | A change through another view shows on the team board live | pytest, Vitest, Playwright | `test_at84_create_edit_move`. "a team board frame reloads the column once, without the activity marker". `live-team-board.spec.ts` |
| AT-65 (team board regression) | A reconnect loads the team board again, nothing replayed | Vitest | "a reconnect subscribes to the team board again and loads it without the marker" |
| AT-66 (team board regression) | Live reloads never refresh the idle clock | Vitest | "a team board frame reloads the column once, without the activity marker", "a reconnect subscribes to the team board again ..." (no `X-PM-Interaction` header) |
| AT-83 (team board) | A Portfolio viewer's team board subscription gets the missing-record answer | pytest | `test_at83_team_board_subscription`, `test_live_subscribe.py::test_denial_is_not_found` (viewer, non-member and missing team cases) |
| AT-84 (create, edit and move) | A member without a grant gets no event of an R task. A granted watcher gets each change | pytest, Playwright | `test_at84_create_edit_move`, `test_at100_team_run[50]`. Playwright steps "A creates a task ...", "A edits the title ...", "A moves the task ...", "A changes tasks of the restricted project ..." |
| AT-86 (team board departure) | Operational events go to members and administrators. A team change sends the departure to the old board. No destination label | pytest, Vitest, Playwright | `test_operational_task_recipients`, `test_at86_team_change_departure`, `test_at86_attach_to_restricted_project`, `test_link_between_readable_projects_keeps`, `test_team_change_unreadable_task_no_departure`, `test_link_between_unreadable_projects_no_departure`, `test_link_from_unreadable_to_readable_arrives`. "task.left_board removes the card from the team board". Playwright step "A links the task to the restricted project ..." |
| AT-92 (team part) | A Contributor without access gets no live event about a hidden reorder | pytest | `test_at92_team_reorder` |
| AT-100 (team run) | Two runs, one with 50 R changes, with a reconnect: the same frames. No sequence, count, value or revision | pytest, Playwright | `test_at100_team_run[0]`, `test_at100_team_run[50]`. Playwright step "A changes tasks of the restricted project ..." |
| AT-104 | Hidden inserts, reorders and moves to the top and bottom send no frame. No rank in a frame | pytest | `test_at92_team_reorder`, `test_at84_create_edit_move` (`clean()`) |
| AT-107 (team board part) | A lost project, the team board kept: each tab gets `view.refetch`. An unaffected view gets none. The client purges | pytest, Vitest, Playwright | `test_at107_lost_project_refetches`, `test_unaffected_team_board_no_refetch`. "view.refetch purges the team board and keeps only what the reload returns". Playwright "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag" |

The Playwright AT-107 case runs on the Data team board. The admin adds the contributor to Data and creates two Research pipeline tasks there. Tab one holds a drag of one card. Tab two shows the editor of the other task. The admin then removes the contributor from Platform. Both tabs drop the Research pipeline data, the drop moves nothing, and the readable card stays. The case restores the memberships at the end.

## Acceptance criteria coverage

- AC1: `test_at83_team_board_subscription`. `test_live_subscribe.py::test_denial_is_not_found` (three new team board rows). `test_live_topics.py::test_parse_topic` (the team board row now parses).
- AC2: `test_at84_create_edit_move`.
- AC3: `test_at100_team_run[0]` and `test_at100_team_run[50]`. The 50 changes go to three hidden tasks of one column in turn, so they do not merge in the queue.
- AC4: `test_operational_task_recipients`.
- AC5:
  - `test_departure_to_old_scope_only_watcher`: a person grant to the old project only. The project board and the team board each give `task.left_board`. A reader of both projects gets no departure on the team board.
  - `test_at86_team_change_departure`, `test_at86_attach_to_restricted_project`, `test_link_between_readable_projects_keeps`.
  - `test_team_change_unreadable_task_no_departure`: a team change of a Private budget task. The contributor reads the task in neither scope and gets no frame. The administrator gets the departure.
  - `test_link_between_unreadable_projects_no_departure`: a link from Private budget to Finance review. The contributor reads neither project and gets no frame. The administrator gets the column reload.
  - `test_link_from_unreadable_to_readable_arrives`: a link from Private budget to Intranet refresh. The contributor gets the column reload and no `task.left_board`.
  - `test_project_link_access.py::test_link_events` and `test_link_events_operational`: the new team board departure rows.
  - `test_outbox_access.py::test_operational_team_change`: the new old-team departure row.
- AC6: `test_at92_team_reorder`.
- AC7: `test_membership_removal_closes_team_board`, `test_team_retirement_closes_team_board` (AC-27 rule 20: a retirement closes the Contributor subscription, the administrator keeps it).
- AC8: `test_at107_lost_project_refetches`, `test_unaffected_team_board_no_refetch`.
- AC9:
  - `test_revocation_after_screen_drops_frame`: a barrier holds the hub after the screen. The revocation commits. The frame never leaves.
  - `test_hidden_burst_same_frames[0]` and `[600]`: 600 committed events of three hidden tasks in turn, then one readable event. The same frames, and no slow-client closure.
  - `test_held_hidden_burst_gives_one_frame`: the hand-off is held, then 1,100 events of three hidden tasks and one readable event arrive. Exactly one `column.changed`, no `view.refetch`, no slow-client closure. With the screen hook removed, the same test fails: 951 frames queue, and the watcher gets `view.refetch` in place of the `column.changed`.
  - `test_frame_without_screen_round_is_checked`: with `SCREEN_ROUNDS` at 0, the frame queues with its task check. The check before send drops the hidden frame.
- AC10:
  - `test_revocation_after_fold_same_as_single_change[0]` and `[1000]`: the spec test of round 7. A barrier holds the hand-off with the row lock. The revocation commits after the fold. Both runs give the same frames.
  - `test_readable_burst_folds_into_one_refetch`: 1,000 readable frames to a held watcher. One `view.refetch`, no slow-client closure.
  - `test_revocation_then_readable_frame[0]` and `[600]`: no access watcher runs in this test.
  - `test_team_frames_fold_at_ceiling`, `test_team_fold_is_bounded`, `test_team_fold_keeps_apart_from_project_refetch`.
- AC11: `TeamBoardLive.test.tsx` (four tests). `TeamBoard.test.tsx` "the team board subscribes to its team-board topic, and the project board to its own".
- AC12: `e2e/tests/live-team-board.spec.ts`.
- AC13: one `flock /dev/shm/pm-e2e.lock make measure-at130` run. `log/081-live-team-board.md` records the numbers and the host load.
- AC14: `test_team_frame_stops_at_session_end`.

## Adversarial cases

- A project-link move between two readable projects: the card must stay (`test_link_between_readable_projects_keeps`).
- A departure of a task that the watcher reads in neither scope, for a team change and for a project-link move (`test_team_change_unreadable_task_no_departure`, `test_link_between_unreadable_projects_no_departure`).
- A project-link move from an unreadable project to a readable one: the card arrives with no departure (`test_link_from_unreadable_to_readable_arrives`).
- A revocation that commits after the screen and before the hand-off (`test_revocation_after_screen_drops_frame`).
- A hidden burst of 600 events that crosses the queue limit (`test_hidden_burst_same_frames[600]`).
- A held hidden burst of 1,100 events over the fold ceiling (`test_held_hidden_burst_gives_one_frame`).
- A team retirement with an open team board (`test_team_retirement_closes_team_board`).
- Stale screened frames over the queue limit at a revocation (`test_revocation_then_readable_frame[600]`).
- A member who leaves the team, then a new operational task of that team (`test_operational_task_recipients`).
- A second tab of the same user after a lost project (`test_at107_lost_project_refetches`).
- A fold that leaves as one change, followed by the `view.refetch` of the access watcher in the same batch (`test_revocation_after_fold_same_as_single_change[1000]`).
- A session that ends after the frame queued (`test_team_frame_stops_at_session_end`).

## Changed existing tests

- `test_live_subscribe.py::test_denial_is_not_found`: the row "team-board of a member, Increment 3" denied the topic. Packet 081 opens it. The new rows deny a viewer member, a non-member team and a missing team.
- `test_live_topics.py::test_parse_topic`: `team-board:{id}` now parses.
- `test_live_topics.py::test_event_frames_without_topic`: an operational task now has a team board frame and still no project board frame.
- `test_project_link_access.py::test_link_events`: the departure names the team board too.
- `test_project_link_access.py::test_link_events_operational`: an attachment now writes a departure on the team board.
- `test_outbox_access.py::test_operational_team_change` and `test_old_team_write_waits_then_denied`: a team change now writes a departure on the old team board first.
- `TeamBoard.test.tsx`: "the team board subscribes to no live topic" becomes "the team board subscribes to its team-board topic".
- `test_outbox_events.py::test_edit_with_team_change`: the departure from the old team board comes before the scope events.
- `test_comments_api.py::test_at87_live_events`: a `column.changed` event now renders a project board frame and a team board frame.
- `e2e/tests/team-board-order.spec.ts`: the team board is live, so each own write comes back as a frame and a background reload. The test settles after each write before the next drag, as the project board drag tests do (`settleAfterWrite()`).
- `e2e/tests/manual-support.ts`: `recordBoardReads()` also counts the team board reads.
- `test_live_handoff_bound.py`: its fake screen gets the new `text()` method of the `Screen` protocol.

## Edge cases

- A subscription that opens during the screen query: the next screen round covers it. After the last round, the frame queues with its task check (`test_frame_without_screen_round_is_checked`).
- A screen query that fails: the hub reconnect path. No dedicated test.

## Notes

- Every pytest run uses `PYTHONPATH=api/src`, so the shared `.venv` is not changed.
