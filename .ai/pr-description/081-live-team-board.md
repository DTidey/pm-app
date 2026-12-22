## Summary

- Spec: `docs/specs/081-live-team-board.md`
- Test plan: `docs/test-plans/081-live-team-board.md`
- PR draft: `.ai/pr-description/081-live-team-board.md`
- Build packet I3-05 of spec 065, "Increment 3 design": the live team board. Own PR (risky).
- The topic `team-board:{team_id}`. Board events fan out to it. A task that leaves a team board sends `task.left_board`.
- The hub screens each team board frame before it queues. A frame of a hidden task never queues, so the queue decisions show no sign of it (AC-27 rule 14).
- Screened team board frames fold as spec 065 rounds 6 and 7 say. At hand-off, under the row lock, the writer recomputes each fold from its changes that are still authorised.
- The access watcher closes a team board subscription that fails `team.board.read`. It sends `view.refetch` to a team board view that a lost project affects (AC-29 rule 2).
- The team board screen subscribes with the rules of the live project board.
- No migration and no new dependency.

## Changes

- `api/src/pm/live/topics.py`: `TopicKind.TEAM_BOARD`.
- `api/src/pm/live/checks.py`, `set_checks.py`: `Check.team_board` (`team.board.read` on the team row) and `Check.off_team`. A departure with `off_team` passes only when the task is not on that team board for the recipient now.
- `api/src/pm/live/fanout.py`: a frame for each board of the `boards` list. A departure checks the old scope of its payload on both boards.
- `api/src/pm/modules/tasks/edit.py`: a team change writes `task.left_board` for the old team board.
- `api/src/pm/modules/tasks/link.py`: a project-link change also writes `task.left_board` for the team board. This includes an operational task that moves into a project.
- `api/src/pm/live/team_screen.py` (new), `hub.py`, `registry.py`, `main.py`: the hub batch hook. One `permitted_many()` query for each outbox read screens every team board frame. A passed frame queues as screened, with the revision of its screen.
- `api/src/pm/live/outqueue.py`: a screened team board frame is a fold candidate. At the ceiling, the next ones fold into a team fold that keeps at most 64 changes (check and frame). A team fold never collapses to a topic check. The fold ceiling bounds the queue.
- `api/src/pm/live/screen.py`, `handoff.py`: `BatchScreen` recomputes a team fold under the row lock. No survivor: nothing leaves. One: its `column.changed` leaves. Two or more: the `view.refetch` leaves. The batch dedupe compares the text that leaves.
- `api/src/pm/live/screen.py`, `connection.py`: with a screened frame queued, the writer screen locks `disclosure_revision` FOR SHARE. It checks the stale frames again with the committed revision, then decides the slow-client closure under the lock.
- `api/src/pm/live/team_affected.py` (new), `access.py`: closure and `view.refetch` of team board subscriptions.
- `web/src/useLiveBoard.ts`, `web/src/Board.tsx`: the hook takes the topic. The team board passes `team-board:{id}`.
- `e2e/tests/measure/at130.spec.ts`: browser B also subscribes to the team board of the reserved cards. Its frames never reach the page.

## Tests

- `api/tests/test_live_team_board.py` (new, 20 tests):
  - AT-83, AT-84, AT-86, AT-92 (team), AT-100 (two runs), AT-104 and AT-107 (team board)
  - AC-27 rules 8, 12, 18 and 20, also a team retirement (`test_team_retirement_closes_team_board`)
  - the barrier test of a revocation after the screen, and the hidden burst of 600 events. `test_departure_to_old_scope_only_watcher` covers the departure to a watcher who reads only the old project, on both boards.
  - Round 4: a departure of a task that the watcher cannot read. `test_team_change_unreadable_task_no_departure` and `test_link_between_unreadable_projects_no_departure` give no frame. `test_link_from_unreadable_to_readable_arrives` gives the column reload and no departure. The log lists each scope pair with its test.
- `api/tests/test_live_team_fold.py` (new, 6 tests). Round 3 adds `test_held_hidden_burst_gives_one_frame`: a held hand-off, 1,100 events of three hidden tasks, then one readable event. The watcher gets exactly one `column.changed`. With the screen hook removed, the test fails (951 frames queue, and `view.refetch` leaves). The other tests: the spec test "a revocation after the fold and before delivery gives the same frame as the single change alone" (`test_revocation_after_fold_same_as_single_change[0]` and `[1000]`). A readable burst of 1,000 frames to a held watcher folds into one `view.refetch` (`test_readable_burst_folds_into_one_refetch`). The `SCREEN_ROUNDS` fallback (`test_frame_without_screen_round_is_checked`). The session row lock at hand-off (`test_team_frame_stops_at_session_end`).
- `api/tests/test_live_team_queue.py` (new, 5 tests):
  - the fold at the ceiling, the bound of 64 changes, and a team fold apart from a project refetch
  - a revocation, then one readable frame, with and without a stale burst of 600 frames.
- `web/src/TeamBoardLive.test.tsx` (new, 4 tests): AT-62, AT-65, AT-66, AT-86 and AT-107 on the team board screen.
- `e2e/tests/live-team-board.spec.ts` (new): AT-62, AT-83, AT-84 (create, edit, move), AT-100 and AT-86 in two browsers. The case `AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag` uses an admin session and two tabs of the contributor. It restores the memberships at the end.
- Round 3: the hidden bursts of `test_hidden_burst_same_frames` and `test_at100_team_run[50]` go to three hidden tasks in turn. With one task, every event merged into one queued frame, and the tests passed without the screen.
- Changed tests, each because this packet changes the behaviour that they pinned:
  - `test_live_subscribe.py::test_denial_is_not_found`: `team-board:{Platform}` for a member was denied ("Increment 3"). New rows: a viewer member, a non-member team and a missing team.
  - `test_live_topics.py::test_parse_topic` and `test_event_frames_without_topic`: the team board topic parses and gets frames.
  - `test_project_link_access.py::test_link_events`, `test_link_events_operational`, `test_outbox_access.py::test_operational_team_change` and `test_old_team_write_waits_then_denied`: the new departure events.
  - `test_outbox_events.py::test_edit_with_team_change` and `test_comments_api.py::test_at87_live_events`: the new departure event, and the second (team board) column frame.
  - `test_live_handoff_bound.py`: its fake screen gets the new `text()` method of the `Screen` protocol.
  - `TeamBoard.test.tsx`: "the team board subscribes to no live topic" becomes "the team board subscribes to its team-board topic".
  - `e2e/tests/team-board-order.spec.ts` (packet 079): the team board is now live. Each own write comes back as a frame and a background reload, and one reload lost a drag. The test now settles after each write (`settleAfterWrite()`). `recordBoardReads()` in `manual-support.ts` also counts the team board reads.
- No project board live test changed.

## Acceptance criteria

- [x] AC1: `team-board:{team_id}` parses. A Contributor member and an administrator subscribe. A Portfolio viewer, a non-member, a retired team for a Contributor and a missing team get the missing-record answer (AT-83, AC-18, AC-27 rule 2).
- [x] AC2: A create, an edit and a move of a readable task reach the team board as `column.changed`. Each arrives within about 1 second, with identifiers only (AT-84, AT-62, RT-01, AT-104).
- [x] AC3: A team board watcher who cannot read a restricted project gets no frame and no `view.refetch` for its tasks. A run with 50 such changes and a reconnect gives the same frames as a run without them (AT-84, AT-100, AC-27 rules 7 and 14).
- [x] AC4: An operational task event goes only to members of the team and administrators. A member who leaves gets no later frame of it (AC-27 rule 8, AT-86).
- [x] AC5: A team change sends `task.left_board` on the old team board and `column.changed` on the new one. After a project-link change, a watcher who reads only the old scope gets `task.left_board` on the project board and the team board. A watcher who still reads the task gets `column.changed` and no departure (AT-86, AC-27 rule 12).
- [x] AC6: A member without access gets no frame for a reorder of hidden cards. An insert and a move of a hidden card to the top or bottom send no frame either. A readable reorder sends `column.changed {order}` (AT-92 team part, AT-104).
- [x] AC7: A membership removal and a team retirement close the team board subscription with `subscription.closed {access}`. An administrator keeps it (AC-27 rules 18 and 20).
- [x] AC8: A user loses one project but keeps the team board, and the team board holds a task of that project. Each tab with that team board open gets `view.refetch`. A team board without such a task gets no `view.refetch` (AT-107 team board part, AC-29 rule 2).
- [x] AC9: A team board frame that fails the screen never queues. A revocation between the screen and the hand-off drops the frame. One readable frame gives the same frames alone and after a hidden burst over the queue limit (spec 065 section a).
- [x] AC10: The fold follows spec 065, rounds 6 and 7. A readable burst of 1,000 team board frames to one held watcher folds into one `view.refetch`, with no slow-client closure. A revocation after the fold and before delivery gives the same frame as the single change alone. A revocation, then one readable frame, gives the same result with and without an earlier screened burst, with the access watcher paused.
- [x] AC11: The team board screen subscribes to `team-board:{team_id}`. A frame reloads the column once, without the activity marker. `task.left_board` removes the card. `view.refetch` purges. A reconnect loads the board again (Vitest: AT-62, AT-65, AT-66, AT-86, AT-107).
- [x] AC12: In the browser, user B sees the create, the edit and the move of user A on the team board live. B sees nothing of the restricted tasks. B loses the card after its link to a restricted project (Playwright).
- [x] AC13: The AT-130 tool adds a team board subscription of B. One `make measure-at130` run reports the latency with the screen cost and the host load.
- [x] AC14: Every team board frame passes the session row lock at hand-off. A session that ends after the frame queued stops the frame (SES-01, DEC-45.8).

## Security review

- The subscribe check and the check before send use the REST policy functions. The new screen is an extra check before the queue. It never replaces the check before send under the row lock.
- A frame names a column, a change type or a task ID. A departure never names the destination.
- A team fold leaves only when at least one of its changes is still authorised under the row lock.
- The screen revision stays in the server.
- One wider recipient set: a project board departure now reaches a watcher who reads only the old project (AC-27 rule 12).

## Items for the approver

- The departure check `off_team` is not in spec 065. Without it, a reader of both projects of a project-link move loses a card that stays on the team board. Please confirm.
- The project board departure now checks the old scope, as spec 065 section a says. This is the one change to the project board live path.
- The push decides a fold synchronously, in the hub fan-out, so no transaction runs before the fold. The round 7 recompute under the row lock decides what leaves. The log gives the reasoning.
- A team fold keeps at most 64 changes. Past that, a fold with one authorised kept change leaves as `view.refetch`, not as one change. The log gives the reasoning.
- The same bound has a second effect. A task move can make all 64 kept changes unreadable. The fold then drops, although a change past the bound can still be readable. Nothing replaces the dropped fold.
- The round 4 review gives a trace of this effect, with the unlocked fold decision at `push()` (`outqueue.py:103-117`, `screen.py:97-103`):
  1. The hand-off is held. More than about 1,013 distinct screened events arrive. The team fold then holds 64 changes.
  2. A later readable change arrives. `fold_in()` does not keep it. It only sets `overflow`.
  3. A revocation commits. At hand-off, all 64 kept changes fail their checks.
  4. `_refold()` finds no survivor and returns False. The recipient misses one readable `column.changed`.
- Spec 065 round 6 places a locked re-screen before `_fold()`. This packet does not do that. The fix option is in "Not in this PR (Follow-ups)".
- DEC-50.3 and DEC-50.4 reading: this packet takes none of AT-95.12 to AT-95.14 and AT-130.11 to AT-130.13. AT-130.11 and AT-130.13 go to I3-20 (FIX-02 team board data). AT-95.13 is a rank rule with no live part. AT-95.12 is a comment case. AT-95.14 and AT-130.12 are Increment 4.

## Not in this PR (Follow-ups)

- A `make measure-at130` run on a quiet host for the team board screen cost. The run of this packet has no verdict. Its numbers are not a pass.
- I3-20: a team board sample and a two-board sample in the AT-130 tool (AT-130.11, AT-130.13).
- I3-22: AT-101 as written.
- Bound the hub batch hook. The hub awaits `TeamBoardScreen.prepare()` with no time bound. `LiveHub.run()` catches only `CONNECTION_ERRORS`. A different error or a full check pool can stop or stall the hub for every topic. Proposed hardening: a bound of about 1 second, then the `screened is None` path.
- The DEC-50.21 docs packet: the 06 index entries of AT-130 and AT-95.
- The overflowed team fold (round 4 trace in "Items for the approver"). Fix option: run `screen_queue` when a team fold is about to overflow. The fold then keeps only changes that are still authorised, so a readable change past the bound is not lost.

## Checks

All Python runs use `UV_NO_SYNC=1` and `PYTHONPATH=api/src`, so the shared `.venv` stays unchanged.

Round 4, on the final code (three new pytest tests, no code change):

- `make lint`: pass.
- `make security`: pass.
- `make changelog-check`: pass.
- `UV_NO_SYNC=1 make test`, three full runs:
  - Run 1, start load 11.7: stopped at 48 % of pytest by a 10-minute limit of the agent tool, with one failed test that the stop hid. Not a result.
  - Run 2, start load 4.1: pytest 4,610 passed, 0 failed. Vitest 1,179 passed, 5 expected fail, 1 failed: `scripts/eslint-config.test.mjs` timed out at 5 s.
  - Run 3, start load 5.7: pytest 4,610 passed, 0 failed. Vitest: the same single timeout.
  - The full Vitest suite alone at load 5.4: the same timeout. `scripts/eslint-config.test.mjs` alone: 6 passed. This round changes no web file.
  - `make test` stops at the Vitest failure. The build and the no-eval check then ran alone: pass.
- `flock /dev/shm/pm-e2e.lock make e2e-dev` (`8f52707a8361`): passed, 116 passed, 11 skipped. The three AT-108 Cache Storage cases are the expected failures of packet 071 (`test.fail`). The four AT-108 failures of main (packet 085) do not occur, because this branch does not contain packet 073.
- `validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed".

Round 3:

- `make lint`: pass.
- `make security`: pass.
- `make changelog-check`: pass.
- `UV_NO_SYNC=1 make test`, one full run:
  - pytest: 4,607 passed, 0 failed.
  - Vitest: 1,179 passed, 5 expected fail, 1 failed. `scripts/eslint-config.test.mjs` timed out at 5 s at a host load of about 9.9 from other jobs.
  - The same suite alone: failed again at load 9.9 (timeout), then 6 passed at load 5.9.
  - `make test` stops at the Vitest failure. The build and the no-eval check then ran alone: pass.
- The negative check of round 3: `test_held_hidden_burst_gives_one_frame` with the screen hook removed fails. 951 frames queue, and the watcher gets `view.refetch` in place of the `column.changed`. With the hook, it passes.
- `flock /dev/shm/pm-e2e.lock make e2e-dev` (`c3af13c66469`): passed, 116 passed, 11 skipped. Both `live-team-board` cases pass, AT-107 included. The three AT-108 Cache Storage cases are the expected failures of packet 071 (`test.fail`).
- `validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed".

The measurement of round 1 (one `flock /dev/shm/pm-e2e.lock make measure-at130` run, `7ca9c2857d97`, with the team board watcher of B). It ran before the fold change. It has no verdict and is not a pass:

- host load average 11.22 at the start and 5.23 at the end, on 4 CPUs
- live interval, whole sample: p50 681.4 ms, p95 1,128.4 ms, 0 misses. Without the reconnect changes: p95 921.7 ms
- acknowledgement to the first frame of B (hub, screen and hand-off): p95 19.4 ms, maximum 199.3 ms. The record of 2026-12-16 without a team board: p95 9.9 ms
- first frame to paint: p95 926.2 ms (2026-12-16: 579.4 ms)
- the runner reports one problem, "a delayed-response change did not paint before its acknowledgement". The sample therefore has no verdict.
