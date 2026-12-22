# Packet 081: live team board

## 2026-12-22: the screen before the queue

- Spec 065 section a asks that a team board frame is screened before it queues, with one set query for each outbox read.
- The hub receivers are synchronous. So the hub gets an async batch hook (`LiveHub.add_batch_hook()`). It awaits the hook with the admissible events of each read, before the receivers.
- `TeamBoardScreen.prepare()` screens every team board frame for every watcher in one `actors_snapshot()`. The actors are the first statement (packet 039). The snapshot also reads the revision.
- A subscription can open while the screen query runs. Its snapshot cutoff can be before events of the current read. So the screen runs again for the new pairs, at most three rounds. After that, a frame queues with its task check, as a project board frame does. The check before send still applies.
- A database error of the hook propagates out of `_read()`. The hub reconnects, and the cursor did not move, so it reads the same events again. That fails closed: no frame leaves without its screen.

## 2026-12-22: no fold for a screened frame

- Round 2 replaces this entry. The section "round 2: the fold of team board frames" gives the current rule.

- `OutQueue.push()` folded any item with checks once the pending weight was full. A screened item is not pending, so the condition is now `item.pending`. Project board items are always pending at push, so their path is the same.
- A screened team board frame therefore never folds and never collapses to a topic check. The round 6 and round 7 rules of spec 065 (recompute the fold at hand-off) have nothing to recompute. Each authorised change leaves as its own `column.changed`.
- A screened frame counts as ready. A real slow client still closes. But a screened frame can be stale after a revocation. So a push returns True while a screened frame is queued (`revisioned > 0`), and the writer decides. `over_limit()` is true whenever `ready_over_limit()` is, so the writer always screens first.

## 2026-12-22: the committed state

- `screen_queue()` runs under the `disclosure_revision` row lock (FOR SHARE, READ COMMITTED, DEC-37.14) when the queue holds a screened frame.
- It reads the committed revision, checks again the pending frames and the screened frames with an older revision, drops the failures, then calls `decide`. `LiveConnection._decide_slow_client()` is the decision. The lock ends after it.
- Without a screened frame, the screen runs as before, with no lock. The decision is the same call.

## 2026-12-22: the departure check `off_team`

- Spec 065: the frame goes to each subscriber who reads the task in its old or new scope.
- After a project-link move from A to B on the same team, a watcher who reads both keeps the card on the team board. `column.changed {scope}` reloads its column.
- The web client removes a departed card even from the reload (`useBoard.ts`, `ctx.live.left`). A departure to that watcher hides a card that stays.
- So a team board departure has `off_team`: it passes only when the task is not readable now on that team board. After a team change the task is on another team, so every old-scope reader gets it.

## 2026-12-22: the access watcher

- Closure: `topic_check()` of a team board is `Check(team_board=...)`. `permitted_many()` reads the team rows once and authorises `team.board.read` for each actor.
- `view.refetch` (AC-29 rule 2): `team_affected.py` compares the readability of the places of the team's tasks before and after the changes. A place is a project of an unarchived task of the team, or the operational work.
- The state before reuses `_starts()` and `_Before.undo()` of the inbox rule (packet 056). Task moves are not undone: their frames cover them. A change with no ID (`dev-seed`) affects every view.

## 2026-12-22: project board change

- The `task.left_board` check now carries the old scope on both boards. On the project board, a watcher who reads only the old project now gets the departure. Before, the check needed the task to be readable now, so that watcher kept a stale card. Spec 065 section a names this ("the `Check` of the frame carries the old scope, that is the old team or the old project").
- No existing project board live test changed for it.

## 2026-12-22: DEC-50.3 and DEC-50.4

- DEC-50.3 places the team board and two-board samples of AT-130 in Increment 3. DEC-50.4 places the comment and team-change parts of AT-95 in Increment 3. Neither names a build packet.
- AT-130.11 and AT-130.13 need the FIX-02 team board data, which I3-20 adds. AT-95.13 is a rank rule with no live part. AT-95.12 is a comment case. AT-95.14 and AT-130.12 are Increment 4.
- This packet takes none of the six cases.

## 2026-12-22: the e2e runs

- Run 1 (`02d51a0f5f39`) passed, but the new spec was in no Playwright project. The project `live-team-board` now holds it.
- Run 2 (`0c4b3cf441ac`) failed in two places:
  - `live-team-board.spec.ts`: the Platform board already held 70 To Do cards from earlier projects. A new card enters at the bottom, past the first page of 50. The spec now checks the column count, then moves the card to the top through the API.
  - `team-board-order.spec.ts` (packet 079): the own reorder now comes back as a frame. Its background reload started as the next drag began, and the drag sent no request. The spec now settles after each write with `settleAfterWrite()` of the project board drag tests.

## 2026-12-22: AT-130 measurement with a team board watcher

- One run: `flock /dev/shm/pm-e2e.lock make measure-at130`, run ID `7ca9c2857d97`, on the code of this packet before the e2e spec fixes. The fixes changed no application code.
- Host load average: 11.22 (1 minute) at the start, 5.23 at the end, on 4 CPUs. Other jobs ran on the host.
- Browser B had the added team board subscription on each of its 6 connections. It got 52 team board frames.
- Live interval, whole sample: n 200, p50 681.4 ms, p95 1,128.4 ms, maximum 4,658.7 ms, 0 misses.
- Without the 10 reconnect changes: n 190, p50 374.9 ms, p95 921.7 ms, maximum 1,128.4 ms.
- Save time: p95 112.0 ms. Without the injected delays: p95 78.9 ms.
- Acknowledgement in A to the first event frame of B (the hub, the screen and the hand-off): p95 19.4 ms, maximum 199.3 ms. The record of 2026-12-16 (`e301154a975c`, no team board) has p95 9.9 ms, maximum 108.2 ms.
- First event frame to the paint in B: p95 926.2 ms. The 2026-12-16 record has 579.4 ms.
- The runner found one problem: "a delayed-response change did not paint before its acknowledgement". 2 of the 4 delayed-response changes painted after the 750 ms delay. The sample is therefore invalid, with no verdict.
- Reading: the server part (acknowledgement to frame) stays under 20 ms at p95. The extra time is between the frame and the paint, in the browser, under a load near 11. The run does not separate the screen cost from the host load. A run on a quiet host is needed for a verdict. The brief allowed one run.

## 2026-12-22: round 2, the fold of team board frames

- The review asked for the fold of spec 065, rounds 6 and 7. The round 1 rule ("never fold") closed a readable burst over 500 frames as a slow client.
- `Queued.foldable`: a pending item, or a screened team board frame (it has a screen revision). The pending counters (`pending_items`, `pending_count`, `pending_bytes`) now count every fold candidate. For project board items, `foldable` equals `pending`, so their path does not change.
- A team board frame therefore counts toward `_pending_full()` and never toward `ready_over_limit()`. A readable burst folds. It does not close the connection.
- `_fold()` of a team board frame builds or extends a team fold. A team fold is a `view.refetch` item with `entries`: the folded changes, each a check and a frame text.
- A team fold keeps at most 64 changes (`MAX_CHECKS_PER_FRAME`). It never collapses to a topic check (spec 065: "a team board item never falls back to a topic check"). A change past the bound sets `overflow`.
- A team fold weighs one frame. Its entries count in its cost, 64 bytes each. So a fold never pushes the weight over the ceiling on its own.
- A team fold and a refetch of checks never join. The recompute needs the changes, and the access watcher's `view.refetch` carries a topic check.

## 2026-12-22: round 2, the recompute at hand-off

- `BatchScreen.permitted()` runs under both locks of the hand-off. For a team fold, it keeps the folded changes whose check passes.
- None: the frame drops. One, without `overflow`: `text()` gives that change's frame, so it leaves as its own `column.changed`. Two or more: the `view.refetch` leaves.
- `hand_off()` sends `screen.text(index, frame)`. The `Screen` protocol gets `text()`. `_AllowAll` and the fake screen of `test_live_handoff_bound.py` return the frame.
- A bug found by the round 7 test: the batch dedupe used the queued key. A fold that left as one change recorded the `view.refetch` key. The watcher's `view.refetch` later in the same batch then dropped as a duplicate. The dedupe now uses the key of the text that leaves.
- With `overflow` and exactly one kept change authorised, the fold leaves as `view.refetch`. The extra changes passed the screen, but their state now is unknown. A single `column.changed` can then miss a change.
- The refetch shows no hidden event. A kept change becomes unauthorised only through an access change that alters what the user reads on this team board. The access watcher then sends `view.refetch` to that view anyway (AC-29 rule 2).

## 2026-12-22: round 2, the order of the fold and the screen

- Spec 065, round 6, asks for a screen under the row lock before `_pending_full()`, `_fold()` or `_collapse_refetches()` acts.
- The push runs in the synchronous hub fan-out. No transaction can run there.
- Round 7 makes the fold not final. The recompute under the row lock at hand-off decides what leaves. A fold decided on a stale count therefore never sends a frame that a committed revocation forbids.
- The writer screen still runs under the lock before a slow-client closure. Team board frames no longer count toward that closure.
- This reading needs no DEC: rounds 6 and 7 hold together with the code on main.

## 2026-12-22: round 2, the bound of the queue

- Round 1 let `push()` return True for any queue with a screened frame. The review asked for a bound.
- Round 2 removes that rule. `push()` returns `not ready_over_limit()` again.
- Team board frames count toward the fold ceiling. Past it, each further frame folds into the team fold of its subscription, which keeps at most 64 changes. When a fold takes the queue over the ceiling, `push()` returns False and the connection closes (fail closed).
- So the queue holds at most the ceiling weight plus one team fold for each subscription (at most 50). `test_team_fold_is_bounded` shows it.
- `over_limit()` now needs a pending item. Without one, a writer screen decides nothing. Team board frames alone over 500 then go to the hand-off. Before, the writer loop screened again and again.

## 2026-12-22: round 2, the generalising check of spec 065 section a

Each rule of section a that names I3-05 or a "Test (I3-05)", and its test:

- The topic and its subscribe check (AC-27 rule 2): `test_at83_team_board_subscription`, `test_live_subscribe.py::test_denial_is_not_found`.
- The team board topic carries `column.changed` and `task.left_board` (DEC-45.6): `test_at84_create_edit_move`, `test_at86_team_change_departure`.
- `_board()` emits a frame for each board of the `boards` list: `test_live_topics.py::test_event_frames_without_topic`, `test_at84_create_edit_move`.
- AC-27 rule 7 (restricted project task): `test_at100_team_run[50]`, `test_at92_team_reorder`.
- AC-27 rule 8 (operational task): `test_operational_task_recipients`.
- AC-27 rule 12, the team change: `test_at86_team_change_departure`.
- AC-27 rule 12, the project-link change for a watcher of the old project: `test_departure_to_old_scope_only_watcher` (added in round 2).
- AC-27 rule 12, an operational task into a restricted project: `test_at86_attach_to_restricted_project`.
- The `Check` carries the old scope, and the frame names only the task: `test_departure_to_old_scope_only_watcher`, `test_at86_team_change_departure`.
- AC-29 rule 2 (a lost project, the team board kept): `test_at107_lost_project_refetches`, `test_unaffected_team_board_no_refetch`.
- AC-27 rules 18 and 20 (`AccessWatcher` closure, an administrator keeps it): `test_membership_removal_closes_team_board`, `test_operational_task_recipients`.
- DEC-29.1 (300 ms debounce, `useLiveBoard.ts` takes a board kind): `TeamBoardLive.test.tsx`, "a team board frame reloads the column once".
- RT-05 (no activity marker): `TeamBoardLive.test.tsx`, two tests.
- SES-01 and DEC-45.8 (session row lock at hand-off): no team board test in round 1. Round 2 adds `test_team_frame_stops_at_session_end`.
- The screen before the queue, one set query for each read: `test_hidden_burst_same_frames[600]`, `test_revocation_after_screen_drops_frame`.
- No topic check fallback, the 64-check bound: `test_team_fold_is_bounded`.
- Stale screens and the committed state: `test_revocation_then_readable_frame[600]`.
- Round 6, a fold counts only screened candidates: `test_team_frames_fold_at_ceiling`, `test_readable_burst_folds_into_one_refetch`.
- Round 7, "a revocation after the fold and before delivery gives the same frame as the single change alone": `test_revocation_after_fold_same_as_single_change[0]` and `[1000]` (added in round 2).
- "A revocation, then one readable frame ... with AccessWatcher paused": `test_revocation_then_readable_frame[0]` and `[600]`. No watcher runs in that test.
- "50 grouped changes to hidden tasks of one column send no frame and no view.refetch": `test_at100_team_run[50]`.
- "A revocation between enqueue and hand-off drops the frame": `test_revocation_after_fold_same_as_single_change[1000]` (the queued Research frames drop) and `test_revocation_after_screen_drops_frame`.
- "One readable column.changed, alone and with a hidden burst over the queue limit": `test_hidden_burst_same_frames[0]` and `[600]`.
- The `SCREEN_ROUNDS` fallback: `test_frame_without_screen_round_is_checked` (added in round 2).
- Risks: the fan-out and screen cost with the AT-130 tool. One run in round 1, with no verdict. A quiet-host run is a follow-up.
- No rule is left without a test.

## 2026-12-22: round 3, the hidden bursts merged

- The review found that `test_hidden_burst_same_frames[600]` and `test_at100_team_run[50]` used one hidden task. Every event had the same `sub`, text and check. `OutQueue._merge(subset=True)` merged them into one queued frame, so the tests passed without `TeamBoardScreen`.
- Both tests now cycle over three hidden tasks of one column.
- New: `test_held_hidden_burst_gives_one_frame` in `test_live_team_fold.py`. It holds the hand-off with the row lock and sends 1,100 events of three hidden tasks, then one readable event.
- With the screen, at most one frame queues, and the watcher gets exactly one `column.changed`.
- Without the screen (the hub batch hook removed for one run), the test fails. 951 frames queue, the burst folds, and the watcher gets `view.refetch` in place of the `column.changed`.
- After that run, the test file went back to its committed text, and the test passes again.

## 2026-12-22: round 3, the generalising check of bursts, folds and ceilings

Each test, its events and the check that the events do not merge:

- `test_live_team_fold.py::test_revocation_after_fold_same_as_single_change[1000]`: three Research tasks in turn. It asserts one fold with three changes.
- `test_live_team_fold.py::test_readable_burst_folds_into_one_refetch`: three tasks in turn. It now asserts a queue under 1,000 frames and one fold with two changes. The third task merges into its own last frame.
- `test_live_team_fold.py::test_held_hidden_burst_gives_one_frame`: three hidden tasks in turn. It asserts at most one queued frame.
- `test_live_team_fold.py::test_frame_without_screen_round_is_checked` and `test_team_frame_stops_at_session_end`: one or two events, no burst.
- `test_live_team_queue.py::test_team_frames_fold_at_ceiling`, `test_team_fold_is_bounded` and `test_team_fold_keeps_apart_from_project_refetch`: a new task ID for each frame. They assert the queue length and the fold.
- `test_live_team_queue.py::test_revocation_then_readable_frame[600]`: a distinct text for each frame. It now asserts 601 queued frames before the screen.
- `test_live_team_board.py::test_hidden_burst_same_frames[600]`: three hidden tasks in turn. The writer is not held, so a queue length is not cheap to read. The held test covers the queue.
- `test_live_team_board.py::test_at100_team_run[50]`: three hidden tasks of one column in turn.
- `test_live_team_board.py::test_at92_team_reorder`: four hidden changes, no burst.

## 2026-12-22: round 3, AT-107 in the browser and the team retirement

- The round 2 follow-up said that the AT-107 browser case needs an administrator session. `USERS.admin` exists, so the case is now in `live-team-board.spec.ts`.
- Grant management comes in Increment 4. So the case removes the contributor from Platform, the team with the grant to Research pipeline. The contributor keeps the Data team board, which the admin opens to it first.
- The case checks the drag cancel through what the user can see: the card leaves, the drop sends no move request, and the task stays in To Do.
- The lost-drag notice depends on the board result at the drag end (`useLostDragNotice()`), so the case does not assert it.
- The case restores the Platform and Data memberships in a `finally` block, because later projects sign in as the contributor on Platform.
- New pytest: `test_team_retirement_closes_team_board` (AC-27 rule 20). The administrator keeps the subscription on the retired team (DEC-32.1).

## 2026-12-22: round 3, open points for the approver

- Follow-up: the hub awaits `TeamBoardScreen.prepare()` with no time bound. `LiveHub.run()` catches only `CONNECTION_ERRORS`. A different error, or a full check pool, can stop or stall the hub for every topic. Proposed hardening: a bound of about 1 second, then the `screened is None` path.
- Approver item: a team fold keeps at most 64 changes. A task move can make all 64 kept changes unreadable. The fold then drops, although a change past the bound can still be readable. Nothing replaces it. This sits next to the item on a fold past the bound with one survivor.

## 2026-12-22: round 4, departures of unreadable tasks

The review found no test for a departure of a task that the watcher cannot read. The generalising check lists each departure test of the three new pytest files by scope pair. R is readable, U is unreadable, old scope first.

Team change (Platform to Data, same project link):

- R, R: `test_at86_team_change_departure`, the administrator on both boards.
- R, U: `test_at86_team_change_departure`, the contributor, who is not a member of Data.
- U, R: not possible. A team change keeps the project link, and the project decides readability. A watcher who cannot read the task in the old scope cannot read it in the new scope.
- U, U: new, `test_team_change_unreadable_task_no_departure`. A Private budget task moves from Platform to Data. The contributor gets no frame. The administrator gets the departure, so the event did reach the hub.

Project-link move (same team board):

- R, R: `test_link_between_readable_projects_keeps`. Also the administrator in `test_departure_to_old_scope_only_watcher` and the owner in `test_at86_attach_to_restricted_project`.
- R, U: `test_at86_attach_to_restricted_project` and `test_departure_to_old_scope_only_watcher`, the contributor.
- U, R: new, `test_link_from_unreadable_to_readable_arrives`. Private budget to Intranet refresh. The departure check fails (the task is not readable in the old scope, and it stays on the board). The column reload passes.
- U, U: new, `test_link_between_unreadable_projects_no_departure`. Private budget to Finance review. The contributor gets no frame. The administrator gets the column reload.

`test_live_team_fold.py` and `test_live_team_queue.py` have no departure test. The three new tests pass on the current code. No code change.

## 2026-12-22: round 4, the overflowed team fold

- The review traced a second effect of the unlocked fold decision at `push()` (`outqueue.py:103-117`, `screen.py:97-103`).
- The hand-off is held. After more than about 1,013 distinct screened events, the team fold holds 64 changes.
- A later readable change arrives. `fold_in()` does not keep it. It only sets `overflow`.
- A revocation then makes all 64 kept changes fail. `_refold()` finds no survivor and returns False. The recipient misses one readable `column.changed`.
- Spec 065 round 6 places a locked re-screen before `_fold()`. This packet does not do that.
- No code change in this round. The PR draft adds the trace to the approver item. Follow-up fix option: run `screen_queue` when a team fold is about to overflow.

## 2026-12-22: round 4, the checks

- `scripts/eslint-config.test.mjs` times out at 5 s inside the full Vitest suite, in two full `make test` runs and one Vitest run, at loads from 5.4 to 6.2. Alone, it passes. This round changes no web file. The PR draft gives each run with its load.
- The `make changelog-check` run of this round ran without `UV_NO_SYNC=1`. It re-pointed `pm_app.pth` of the shared `.venv` to this worktree. The value before is not known, so this round does not restore it.
