# Add the live team board

**Spec file:** `docs/specs/081-live-team-board.md`  
**Spec slug:** live-team-board  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-22

## Problem statement

- Packets 075, 076 and 079 are the build packets I3-01 to I3-04 of `docs/specs/065-increment-3-design.md`. They added the team board read API, the screen, drag and the board position.
- The team board has no live updates. A change through a project board or a task page shows on the team board only after a reload.
- `parse_topic()` does not parse `team-board`. `_board()` in `api/src/pm/live/fanout.py` returns no team board frame.
- A team board mixes tasks of many projects. A watcher can read some of them and not others. The live path must not show a sign of a hidden task, also not through the queue decisions (AC-27 rule 14).
- This packet is the build packet I3-05 of spec 065: the live team board.
- Expected outcome: a Contributor member or an administrator sees each readable change on the team board within about 1 second. A watcher sees nothing of a task that the watcher cannot read.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-01 | C | `docs/requirements/01-work-management.md` | A change shows on the team board within about 1 second without a reload (DEC-17) |
| RT-02 | C | `docs/requirements/01-work-management.md` | The team board shows Live or Reconnecting. A purge during a drag cancels the drag, as on the project board |
| RT-05 | C | `docs/requirements/01-work-management.md` | The team board reloads are background requests. They never refresh the idle clock |
| RT-07 | C | `docs/requirements/01-work-management.md` | After each `subscribed`, the team board loads again. Nothing is replayed |
| AC-17 | C | `docs/requirements/03-access-control.md` | An operational task event on a team board goes only to members of the team and administrators |
| AC-18 | C | `docs/requirements/03-access-control.md` | The team board subscription needs `team.board.read`. A restricted project task event goes only to readers of its project |
| AC-27 rules 2, 5, 7, 8, 10, 12, 14, 18 and 20 | C | `docs/requirements/03-access-control.md` | The subscribe check, the check before send, the team board fan-out, the departure frame and the access re-check of team board subscriptions |
| AC-29 rules 2 and 3 | C | `docs/requirements/03-access-control.md` | A user who loses one project but keeps the team board gets `view.refetch` on that subscription. The client purges and reloads |
| DEC-45.6 | C | `docs/requirements/07-decision-register.md` | The team board topic carries `column.changed` and `task.left_board` only |
| DEC-45.14 | C | `docs/requirements/07-decision-register.md` | The topic `team-board:{team_id}` |
| DEC-45.15 | C | `docs/requirements/07-decision-register.md` | The team board parts of AT-92, AT-100, AT-104 and AT-107 come in Increment 3 |
| DEC-29.3 | C | `docs/requirements/07-decision-register.md` | Every team board frame passes the check before send under the `disclosure_revision` row lock |

Acceptance tests (06 and 03):

- AT-62 (team), and AT-65 and AT-66 (regression on a team board)
- AT-83 (team board subscription) and AT-84 (create, edit and move cases)
- AT-86 (team board departure) and AT-92 (team part)
- AT-100 (team run), AT-104 and AT-107 (team board part).

## Scope

In scope:

- `api/src/pm/live/topics.py`: the topic kind `team-board`.
- `api/src/pm/live/checks.py` and `set_checks.py`: the `team_board` part of `Check` and its policy check (`team.board.read`). The `off_team` part of a departure frame.
- `api/src/pm/live/fanout.py`: a frame for each board of the event's `boards` list. A team board frame checks the team board and the task.
- `api/src/pm/modules/tasks/edit.py` and `link.py`: `task.left_board` on the old team board after a team change, and on the team board after a project-link change.
- `api/src/pm/live/team_screen.py` (new), `hub.py`, `registry.py`, `main.py`: the screen of team board frames before they queue.
- `api/src/pm/live/outqueue.py`, `screen.py`, `connection.py`: the queue rules of screened frames and the screen under the row lock.
- `api/src/pm/live/team_affected.py` (new) and `access.py`: the access watcher for team board subscriptions.
- `web/src/useLiveBoard.ts` and `web/src/Board.tsx`: the team board subscribes to its topic.
- `e2e/tests/measure/at130.spec.ts`: B also watches the team board, so the AT-130 run includes the screen cost.
- Tests: pytest, Vitest and Playwright.

Out of scope / non-goals:

- I3-07 (comments screen), I3-08 (notifications, and the comment case of AT-84), I3-09 (bulk actions), custom fields and the worker.
- I3-22: AT-101 as written, with its project-link case and the N-005 reconnect case.
- Migrations and new dependencies.
- Changes to the requirement documents, the register or spec 065. "Follow-ups" lists the needed changes.
- AT-95.12 to AT-95.14 and AT-130.11 to AT-130.13. "Decision log" gives the reading of DEC-50.3 and DEC-50.4.

## Assumptions

- The project board keeps its live behaviour. One change applies to both boards: the `task.left_board` check carries the old scope (AC-27 rule 12, spec 065 section a). On the project board, a watcher who reads only the old project now also gets the departure.
- The REST team board read of packet 075 is the refetch after `view.refetch`, `subscribed` and `subscription.closed`.

## Proposed behavior / API

### Public interface

- Topic: `team-board:{team_id}`. The subscribe check is `team.board.read` on the team row: a Contributor member of a team that is not retired, or an administrator. Every other case gets `error {sub, code: not_found}`.
- Frames on the topic:
  - `column.changed {sub, column, change}` for each event whose `boards` list holds `team`.
  - `task.left_board {sub, task_id}` after a team change (old team board) and after a project-link change (the team board).
- No frame names a title, a value, a count, a rank, a revision or the destination project or team.

### The check of a team board frame

- `Check(team_board, task, old_scope)`: the recipient opens the team board, and reads the task now or in its old scope.
- A departure adds `off_team`: the task must not be on that team board for the recipient now. After a project-link move between two projects that the recipient reads, the card stays, and `column.changed` reloads its column.
- The old scope of a departure is the project link and the team of its payload, that is the place that the task left.

### The screen before the queue

- The hub awaits a batch hook for each outbox read, before the receivers get its events.
- The hook screens every team board frame of the read for every watcher of its topic. It runs one `permitted_many()` set query in one snapshot, with the actors as the first statement.
- The hub drops a frame that fails. It never queues, so it never counts toward a merge, a fold, a collapse or a slow-client closure.
- A frame that passes queues as screened. It keeps its task check and the `disclosure_revision` value of the screen snapshot. The value stays in the server.
- A subscription that opens during a screen query gets its own screen in the next round, at most three rounds. After the last round, a frame queues with its task check, as a project board frame does.
- A database error of the screen takes the hub reconnect path. The cursor did not move, so the read after the reconnect gives the same events again.

### The fold of team board frames

- A screened team board frame is a fold candidate. It counts toward the pending weight of the queue, as a pending frame does (`_pending_full()`).
- A team board frame never counts toward a slow-client closure. The fold ceiling bounds the queue instead.
- At the ceiling, the next team board frames of a subscription fold into one team fold. A team fold is one `view.refetch {sub}` that keeps the folded changes.
- A folded change is a check and a frame. The fold keeps at most 64 changes and never collapses to a topic check.
- When a further change does not fit, the fold marks this.
- A team fold and a project board refetch never join.
- When the fold takes the queue over the ceiling, the connection closes as a slow client (fail closed).

### The fold at hand-off

- The fold is not final when it is queued.
- At hand-off, under the `disclosure_revision` row lock, the check before send recomputes the fold from its changes that are still authorised.
- No authorised change: nothing leaves.
- One authorised change: that change leaves as its own `column.changed`, as it does without the burst.
- Two or more authorised changes: the `view.refetch` leaves.
- A fold that marked a change that did not fit leaves as the `view.refetch` when at least one kept change is authorised.
- The batch does not send a frame twice. It compares the text that leaves, so a fold that leaves as one change never hides a later `view.refetch`.

### The committed state

- The writer screen runs when the queue is over its limit and holds a pending frame.
- With a screened team board frame in the queue, it runs in a READ COMMITTED transaction. It locks `disclosure_revision` FOR SHARE, as the hand-off does.
- In that transaction, it reads the committed revision. It checks again every pending frame and every screened frame with an older revision, and drops those that fail.
- Only then does it decide the slow-client closure. It releases the lock after the decision.
- The hand-off checks every frame again under the row lock (DEC-29.3). A revocation after the screen therefore drops the frame.

### The access watcher

- A team board subscription closes with `subscription.closed {access}` when the user no longer passes `team.board.read`. An administrator keeps it.
- A team board subscription can stay readable. It then gets `view.refetch {sub}` only in one case. The access changes after its examined position must change what the user reads of the team's tasks.
- The watcher compares the readability of each place of the team's tasks. A place is a project that holds an unarchived task of the team, or the operational work of the team.
- The state before undoes the role, membership and retirement changes, as the inbox rule of packet 056 does. A change that names no ID, for example `dev-seed`, affects every team board view.
- Task moves are not undone here. They send their own frames.

### Web

- `useLiveBoard()` takes the topic. The project board passes `project-board:{id}`. The team board passes `team-board:{id}`.
- The rules of the project board apply:
  - the 300 ms column window
  - the reload after each `subscribed`
  - the purge on `view.refetch` and `subscription.closed`
  - reloads without the activity marker.

## Acceptance criteria

- AC1: `team-board:{team_id}` parses. A Contributor member and an administrator subscribe. A Portfolio viewer, a non-member, a retired team for a Contributor and a missing team get the missing-record answer (AT-83, AC-18, AC-27 rule 2).
- AC2: A create, an edit and a move of a readable task reach the team board as `column.changed`. Each arrives within about 1 second, with identifiers only (AT-84, AT-62, RT-01, AT-104).
- AC3: A team board watcher who cannot read a restricted project gets no frame and no `view.refetch` for its tasks. A run with 50 such changes and a reconnect gives the same frames as a run without them (AT-84, AT-100, AC-27 rules 7 and 14).
- AC4: An operational task event goes only to members of the team and administrators. A member who leaves gets no later frame of it (AC-27 rule 8, AT-86).
- AC5: A team change sends `task.left_board` on the old team board and `column.changed` on the new one. After a project-link change, a watcher who reads only the old scope gets `task.left_board` on the project board and the team board. A watcher who still reads the task gets `column.changed` and no departure (AT-86, AC-27 rule 12).
- AC6: A member without access gets no frame for a reorder of hidden cards. An insert and a move of a hidden card to the top or bottom send no frame either. A readable reorder sends `column.changed {order}` (AT-92 team part, AT-104).
- AC7: A membership removal and a team retirement close the team board subscription with `subscription.closed {access}`. An administrator keeps it (AC-27 rules 18 and 20).
- AC8: A user loses one project but keeps the team board, and the team board holds a task of that project. Each tab with that team board open gets `view.refetch`. A team board without such a task gets no `view.refetch` (AT-107 team board part, AC-29 rule 2).
- AC9: A team board frame that fails the screen never queues. A revocation between the screen and the hand-off drops the frame. One readable frame gives the same frames alone and after a hidden burst over the queue limit (spec 065 section a).
- AC10: The fold follows spec 065, rounds 6 and 7. A readable burst of 1,000 team board frames to one held watcher folds into one `view.refetch`, with no slow-client closure. A revocation after the fold and before delivery gives the same frame as the single change alone. A revocation, then one readable frame, gives the same result with and without an earlier screened burst, with the access watcher paused.
- AC11: The team board screen subscribes to `team-board:{team_id}`. A frame reloads the column once, without the activity marker. `task.left_board` removes the card. `view.refetch` purges. A reconnect loads the board again (Vitest: AT-62, AT-65, AT-66, AT-86, AT-107).
- AC12: In the browser, user B sees the create, the edit and the move of user A on the team board live. B sees nothing of the restricted tasks. B loses the card after its link to a restricted project (Playwright).
- AC13: The AT-130 tool adds a team board subscription of B. One `make measure-at130` run reports the latency with the screen cost and the host load.
- AC14: Every team board frame passes the session row lock at hand-off. A session that ends after the frame queued stops the frame (SES-01, DEC-45.8).

## Security considerations

- Auth/authz impact: the subscribe check and the check before send use the policy functions of the REST read (`team.board.read`, `visible_tasks()`, `scope_visible()`). The screen before the queue adds a check. It never replaces the check before send.
- Input handling or injection risk: the topic text passes `parse_topic()`. Only the canonical lower-case UUID form parses. The screen queries use bound parameters.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - A frame names a column, a change type or a task ID only. A departure names only the task, never the destination.
  - A hidden task never queues, so the queue decisions show no sign of it (AC-27 rule 14).
  - The screen revision stays in the server.
  - The departure check `off_team` reads the responsible team of the task. The frame does not carry it.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - The project-board `task.left_board` check now accepts the old scope. A watcher who reads only the old project gets the departure (AC-27 rule 12).
  - The access watcher sends `view.refetch` on a team board only to an affected view (AC-29 rule 2).

## Edge cases

- A task moves between two projects that the watcher reads: the card stays, and the column reloads.
- An operational task moves into a restricted project: a member without a grant gets the departure, a granted member keeps the card.
- A subscription opens while the screen query runs: the next screen round covers it.
- A screen query fails: the hub reconnects and reads the same events again.
- A revocation commits after the screen and before the hand-off: the hand-off drops the frame.
- A burst of hidden events crosses the queue limit: no frame queues, so no closure and no `view.refetch`.
- A readable burst crosses the fold ceiling: the next frames fold. The hand-off sends the fold as one change or as `view.refetch`.
- A frame identical to the last queued frame of its subscription merges into it. It does not reach the fold.
- An administrator watches a retired team board: the subscription opens (DEC-32.1).

## Test guidance

- AC1 -> `test_at83_team_board_subscription`, `test_live_subscribe.py::test_denial_is_not_found`, `test_live_topics.py::test_parse_topic`
- AC2 -> `test_at84_create_edit_move`
- AC3 -> `test_at100_team_run[0]`, `test_at100_team_run[50]`
- AC4 -> `test_operational_task_recipients`
- AC5 -> `test_departure_to_old_scope_only_watcher`, `test_at86_team_change_departure`, `test_at86_attach_to_restricted_project`, `test_link_between_readable_projects_keeps`, `test_project_link_access.py::test_link_events`, `test_project_link_access.py::test_link_events_operational`, `test_outbox_access.py::test_operational_team_change`, `test_outbox_access.py::test_old_team_write_waits_then_denied`
- AC6 -> `test_at92_team_reorder`
- AC7 -> `test_membership_removal_closes_team_board`, `test_team_retirement_closes_team_board`
- AC8 -> `test_at107_lost_project_refetches`, `test_unaffected_team_board_no_refetch`, Playwright "AT-107: a lost project purges the team board and the editor in both tabs, and cancels the drag"
- AC9 -> `test_revocation_after_screen_drops_frame`, `test_hidden_burst_same_frames[0]`, `test_hidden_burst_same_frames[600]`, `test_held_hidden_burst_gives_one_frame`, `test_frame_without_screen_round_is_checked`
- AC10 -> `test_revocation_after_fold_same_as_single_change[0]` and `[1000]`, `test_readable_burst_folds_into_one_refetch`, `test_revocation_then_readable_frame[0]` and `[600]`, `test_team_frames_fold_at_ceiling`, `test_team_fold_is_bounded`, `test_team_fold_keeps_apart_from_project_refetch`
- AC11 -> `TeamBoardLive.test.tsx`, `TeamBoard.test.tsx` ("the team board subscribes to its team-board topic")
- AC12 -> `e2e/tests/live-team-board.spec.ts`
- AC13 -> one `flock /dev/shm/pm-e2e.lock make measure-at130` run, recorded in `log/081-live-team-board.md`
- AC14 -> `test_team_frame_stops_at_session_end`

## Follow-ups

- The DEC-50.21 docs packet: the 06 index of AT-130 and AT-95 (DEC-50.3, DEC-50.4).
- I3-20: a team board sample and a two-board sample in the AT-130 tool (AT-130.11, AT-130.13), with the FIX-02 team board data.
- I3-22: AT-101 as written. This packet adds the team board departure with the old scope, which AT-101 uses.
- A `make measure-at130` run on a quiet host for the team board screen cost. The run of this packet has no verdict.

## Decision log

- 2026-12-22 (round 2): The fold follows spec 065, rounds 6 and 7. A screened team board frame is a fold candidate, and the hand-off recomputes the fold. The push decides the fold synchronously, in the hub fan-out, so no transaction runs before it. The recompute under the row lock at hand-off decides what leaves, as round 7 asks.
- 2026-12-22: The departure check `off_team`. Spec 065 sends `task.left_board` to each subscriber who reads the task in its old or new scope. A reader of the new scope keeps the card on the same team board. A departure to that reader removes a card that stays. `off_team` limits the departure to the watchers for whom the card is gone.
- 2026-12-22: DEC-50.3 and DEC-50.4 reading. They place AT-130.11 and AT-130.13 (team board and two-board samples) and the AT-95 team-change part in Increment 3. They name no build packet. AT-130.11 and AT-130.13 need the FIX-02 team board data of I3-20, so I3-20 takes them. AT-95.13 is the bottom-of-column rule of a team change, a rank rule of I3-01 and I3-03 with no live part. AT-95.12 is the comment part (I3-06, I3-07). AT-95.14 and AT-130.12 are Increment 4. This packet takes none of the six cases. It measures the fan-out and screen cost with the AT-130 tool, as spec 065 asks.
