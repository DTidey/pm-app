# Drag a card to another column with a drop position

**Spec file:** `docs/specs/044-cross-column-drag.md`  
**Spec slug:** cross-column-drag  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-12

## Problem statement
- KX-04 (C, DEC-27): "A drag to another column places the card at the drop position on the board where the drag happened. On the other board, the card goes to the bottom of the destination column."
- On `main`, a drop in another column does nothing (`web/src/BoardColumn.tsx`). The move route has no drop position. Only Move to moves a card to another column.
- DEC-47.3 (C) decides the packet:
  - "A small packet builds a drag to another column with a drop position (KX-04, DEC-27)."
  - It comes before Increment 2 acceptance and packet 033 (DEC-47.14).
- DEC-47.18 (C) lists what this packet closes:
  - the KX-04 drag to another column with a drop position (DEC-27)
  - the project-board part of AT-95 bullet 3
  - the project-board drag part of AT-139 bullet 2
  - the "drag" of the Increment 2 row.
- Expected outcome:
  - On the project board, a user drags a card from one column and drops it at a position in another column.
  - The status change and the position change are one write in one transaction.
  - On the team board, the card goes to the bottom of its new column (DEC-27 clause 6).
  - While a sort is active, the card goes to the bottom of the new column on both boards (KX-04, KX-11).

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-04 | C (DEC-23, DEC-27) | 01-work-management.md, section 9.1 | "A drag to another column places the card at the drop position on the board where the drag happened. On the other board, the card goes to the bottom of the destination column." Also "While a board sort is active (KX-11), a drag to another column places the card at the bottom of the destination column on both boards." "The non-drag Move to control places the card at the bottom of the destination column" stays |
| KX-04 paging guarantees | C (DEC-04, DEC-40) | 01-work-management.md, section 9.1 | "The server decides card positions." "The user's own move can show at once as a visual move." This packet shows nothing before the server answers, as packet 013 does |
| KX-08 | C | 01-work-management.md, section 9.2 | "Dragging and Move to invoke one narrow workflow operation." One activity event. "On failure, restore the server state and announce the reason" |
| KX-09 | C | 01-work-management.md, section 9.2 | "Do not ... move cards underneath an ongoing drag." The board queue makes no change while a request runs. The phone column selector is not in this packet |
| KX-10 | C (DEC-23) | 01-work-management.md, section 9.3 | The neighbour model, "relative to its visible neighbours", and the answers when a named neighbour has left |
| KX-11 | C (DEC-24) | 01-work-management.md, section 9.3 | "While a sort is active, drag to reorder within a column is off." "Moving a card to another column still works while a sort is active. The card goes to the bottom of the destination column in the manual order on both boards (KX-04)" |
| CON-01, D-05 | C (DEC-05) | 01-work-management.md, ARCHITECTURE.md | The expected workflow and scope revisions. Only the workflow fields and the ranks change |
| ACT-01 | C | 01-work-management.md | One `task.workflow_changed` entry, as for Move to |
| RT-02 | C (DEC-31.4, DEC-37) | 01-work-management.md | "While the user drags a card, that card does not move until the drop ends." No live client is on the board yet. The queue rule applies |
| AC-08, AC-08 note 10, AC-18 | C | 03-access-control.md | The move authority. A team board drop also needs the team board, as a team board reorder |
| LIF-03 | C (DEC-37.3) | 01-work-management.md | "Change workflow state (drag, Move to)": Open only |
| DEC-27 clause 6 | C | 07-decision-register.md | "After a drag to another column, the card goes to the bottom of that column on the other board" |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | One lock order, no lock upgrade |
| DEC-37.9 | C | 07-decision-register.md | The write uses `run_protected_write()` |
| DEC-44.5 | C | 07-decision-register.md | "In manual order, a reorder stays available while filters are active. It places the card relative to its visible neighbours" |
| DEC-47.3, DEC-47.14, DEC-47.18 | C | 07-decision-register.md | The scope and the order of this packet |
| ARCHITECTURE.md 5.3 | C (DEC-31.4) / P | `docs/ARCHITECTURE.md` | The "Drag to another column" row of the placement table. The rank helpers, the respace and the repair (P) |
| Spec 025 section c | P | `docs/specs/025-live-updates-design.md` | The events of a move: two `column.changed {workflow}` and one `task.changed {workflow}` |

AT mapping:
- AT-95 bullet 3 (C): the project-board drag. AT-95 also asks for a drag on a team board. That drag waits for the team board screen (Increment 3). The API takes a team board drop already.
- AT-139 bullet 2 (C): the project-board drag part. "A drag to another column must place the card at the bottom of the destination column on that board."
- AT-139 bullet 3 (C): the drag part. "On the other board where the task appears, the card must go to the bottom of the destination column (DEC-27)."
- AT-31 (C, Increment 2 part): Move to stays the keyboard and simple-pointer alternative to the drag.

## Scope
In scope:
- `POST /api/v1/tasks/{task_id}/move`: an optional `drop` object in the body.
- `api/src/pm/modules/tasks/placement.py`: the neighbour model of packet 017, moved out of `reorder.py`, so the move and the reorder share it.
- `api/src/pm/modules/tasks/rank_plan.py` (round 2): the respace and the repair of a placement, planned in memory. The move and the reorder write each row once.
- The web project board: a drop in another column (`web/src/boardDrag.ts`).
- Tests, the test plan, `CHANGELOG.md`, `log/changelog-2026-12-12.md` and the PR draft.

Out of scope / non-goals:
- The team board screen and the team board parts of AT-95 and AT-139 (Increment 3). No team board screen exists on `main`.
- The KX-09 column selector for phones. Touch drag on phones.
- Live delivery changes. The write uses the existing event types and payload keys. No change to `api/src/pm/live/`.
- A drag-and-drop library. ARCHITECTURE.md 3.3 names dnd-kit as P. This packet uses the HTML drag events, as packet 017 does. Refer to "Decision log".
- A migration. The write uses the existing columns.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`. Refer to "Follow-ups".

## Assumptions
- The server does not know the board sort. KX-11 keeps the sort in the page address only. So the client sends no drop position while a sort is active. The server then applies the KX-04 rule for Move to: the bottom on both boards.
- "Drag to reorder within a column is off" (KX-11) applies to a drop in the same column only. KX-11, KX-04, AT-139 bullet 2 and ARCHITECTURE.md 5.3 ("Moves to another column stay available") require the drag to another column while sorted. So cards stay draggable while sorted.
- A drop position names cards that the client loaded and showed (KX-10, DEC-44.5). Cards that are not loaded keep their place.

## Proposed behavior / API
### Public interface
- `POST /api/v1/tasks/{task_id}/move`, body:
  - `status`, `expected_workflow_revision` and `expected_scope_revision`, as before.
  - `drop` (optional): `{"board": "project" | "team", "before_id"?, "after_id"?, "to"?}`.
  - `before_id` is the card directly above the moved card after the drop. `after_id` is the card directly below it. `to` is `top` or `bottom` of the whole destination column.
  - `drop` uses the validation of the reorder body (`check_placement()` in `schemas.py`). It names one or two different neighbours, or one edge, never both. Other fields get `422`.
- Without `drop`, the move is unchanged: the bottom of the destination column on every board where the task appears (KX-04, Move to).
- `api/src/pm/modules/tasks/schemas.py`: `TaskDrop`, `TaskMove.drop` and `check_placement()`.
- `api/src/pm/modules/tasks/placement.py`: `board_column()` and `authorize_team_board()`, moved from `reorder.py`, and `plan_placement()`.
- `api/src/pm/modules/tasks/ranks.py`: `column_keys()` reads the whole column once. `write_ranks()` writes each changed row once.

### Placement
| Case | Board where the drag happened | Other board |
|---|---|---|
| Drop with neighbours (manual order) | Between the named neighbours that are still in the destination column (KX-10) | Bottom of the destination column (DEC-27 clause 6) |
| Drop with `to` | Top or bottom of the whole destination column | Bottom of the destination column |
| No `drop`: Move to, a sorted drop, a drop in an empty column | Bottom of the destination column | Bottom of the destination column (KX-04) |

- One named neighbour left the destination column: the card goes next to the other one (KX-10).
- Every named neighbour left: `409 reorder_conflict` with the current card. Nothing changes (KX-10).
- A neighbour counts as left when it is not in the destination column of that board, the actor cannot read it, or it is archived. The answer is the same as for a missing card (AC-08 note 12, P).
- The respace of equal keys and the inline rank repair keep the packet 017 rules (ARCHITECTURE.md 5.3, P). Round 2: `plan_placement()` computes both in memory from one read of the column.

### Checks and answers
In this order, inside one `run_protected_write()` transaction:
1. A card named as its own neighbour: `422 invalid_reference`, before the transaction.
2. A task that the actor cannot read: `404`.
3. Stale revisions or a changed scope: `409 revision_conflict` with the current card.
4. No move authority (AC-08, LIF-03): `403`.
5. A task of a retired team that leaves Done: `409 team_retired` (packet 023).
6. A drop on a move to the current column: `422 invalid_reference`. A drop in the same column is a reorder.
7. A project board drop for an operational task: `409 reorder_conflict`, as the reorder answers.
8. A team board drop without the team board (AC-08 note 10, AC-18): `403`, as the reorder answers.
9. Every named neighbour left: `409 reorder_conflict`.

### Lock order (DEC-29.4)
1. `disclosure_revision` `FOR SHARE` (the write helper).
2. The project row `FOR SHARE`.
3. The column locks of the old and the new state on every board of the task, in key order. This is the same set as a move.
4. With `drop`, one statement locks the moved task and every task of the destination column on the drop board. It locks them in ID order, `FOR NO KEY UPDATE` (`lock_task_rows()`). The respace and the repair can write any of these rows.
5. The task row `FOR NO KEY UPDATE` (`_lock_task()`). With `drop`, step 4 holds this lock already, so nothing is upgraded.
6. A move out of Done: the team row `FOR SHARE` (packet 023).
7. The activity insert, then the outbox lock.

Each row is updated once (round 2, Codex finding 1):
- PostgreSQL runs the foreign key checks of an UPDATE again when the same transaction wrote the old row version.
- These checks lock the project, team and user rows of that task with `KEY SHARE`. In a team column, a task of another project then locks its project after the task rows. DEC-29.4 forbids that order.
- So `plan_placement()` plans the respace and the repair in memory. `write_ranks()` writes each other changed row once, in ID order.
- Round 3 (Codex finding 4): a reorder reads the moved card with the column. Its old key counts for the repair trigger, as packet 017 AC6 requires. A drop has no old key in the destination column.
- The move UPDATE writes the moved row once, with its new key. The reorder writes the moved row in the same `write_ranks()` call.

### Effects
- `workflow_state`, `workflow_revision + 1`, `state_entered_at`, `updated_at` and `updated_by` change, as for Move to.
- `project_board_rank` and `team_board_rank` change as the placement table says. Other cards of the destination column on the drop board can get new keys from a respace or a repair. Their order does not change.
- `detail_revision` and `scope_revision` stay (CON-01).
- One activity entry `task.workflow_changed` with `{"from_state", "to_state"}` (KX-08, ACT-01).

### Events (spec 025 section c)
The events of a move, in this order:
1. `column.changed` with the old column and `change: "workflow"`, for the boards of the task.
2. `column.changed` with the new column and `change: "workflow"`.
3. `task.changed` with `change: "workflow"` and `fields: ["status"]`.

No event holds a rank or a neighbour. A refused drop adds no event. No new payload key.

### Web (project board)
- `web/src/boardDrag.ts` owns the drag for every column. A column takes a drop on a card and on its area outside the cards.
- A drop on a card of another column puts the card directly above that card: `before_id` is the card above it, `after_id` is that card.
- A drop on the column area below the cards puts the card directly below the last loaded card: `before_id` only.
- A drop in an empty column sends no `drop`.
- While a sort is active, a drop in another column sends no `drop`. A drop in the same column sends nothing. The board keeps "Sorted by <field> — drag to reorder is off".
- A drop in the same column in manual order stays the packet 017 reorder.
- The drop calls the same queued `move` unit as Move to. While any board request runs or waits, no drag starts and no drop is taken. Move to, the reorder actions, Load more and Refresh are disabled.
- An open Create form can still submit while the queue is busy. Its request waits in the same queue (packet 017). Packet 045 owns `TaskForm.tsx`, so this packet does not change it.
- Round 2 (Codex finding 2): the drag captures the card, its column and its workflow and scope revisions when it starts. At the drop, the card must still be in that column with the same revisions. Otherwise the drop sends nothing, and the board says "This card changed during the drag. Drag it again."
- Round 2 (Codex finding 3): the drag-end cleanup stays active while the queue is busy. A drop counts only when it carries the data type of a card drag of this board (`application/x-pm-card`). A file or text dragged from elsewhere moves nothing.
- Round 2 (Codex finding 4, KX-08): after a saved move, the reloaded board can lack the card. Examples are a card below the loaded page or outside the filter. Then the board says "<ID> moved to <column>. The board does not show it now." It also shows the link "Open <ID>" to the task page. The link has the same form as the card titles. Drop and Move to share this rule.
- Round 3 (Codex finding 1, RT-02): a background load waits while a drag runs. The background loads are the window focus reload and the reload after a create. The load runs once after the drop, the drag end or the end of the columns.
- Round 3 (Codex finding 1, AC-29): a board read that answers `401`, `403` or `404` applies at once, also during a drag. The columns go, so the drag ends. The deferred load is dropped.
- Round 3 (Codex finding 2): a denied board read also clears the saved notice, its task ID and the "Open <ID>" link.
- Round 3 (Codex finding 3, KX-08): a saved move stays pending until a load of the current view completes. A filter change can drop the follow-up read of the move. The read of the new filter then decides the saved message and the link.
- Round 4 (Codex finding 1, KX-08 "permitted task link"): for a card that the board does not show, the board first reads the task. The read runs in the current queue unit, so no other board request is in flight. Only a `200` answer gives the task ID and the "Open <ID>" link. A `403` or `404` gives "The move is saved. The board does not show the task now." with no ID and no link. A `401` ends the session. A card on the board needs no read.
- Round 5 (Codex finding 1, AC20): after a successful move, the notice is "The move is saved." with no task ID. The notice names the task only when the reloaded board shows the card or the task read answers `200`.
- Round 5 (Codex finding 2): the task read uses the abort signal of the view reads. A view change aborts it and frees the board queue. A `401` from any board queue read ends the session at once, also after a view change.
- Round 4 (Codex finding 2): every view change starts a new view generation by one rule. The view changes are a filter change, a sort change and a Done scope change. The change aborts the reads in flight, and an old answer changes nothing. So an old read never decides the saved notice of the new view.
- Round 4 (generalising check): a reorder whose column reload no longer shows the card keeps no task ID in its notice. The notice is "The reorder is saved. The board does not show the task now."
- After the answer, the board reloads from the server. A refused move announces its reason and the reload restores the server state:
  - `reorder_conflict`: "The cards of that column changed. The board is reloaded."
  - the other answers keep the Move to messages.
- A Portfolio viewer gets no draggable card. Move to stays for every writer.

### Inputs / outputs
- Inputs: the task ID, the destination, the expected revisions and the optional drop position.
- Outputs: the task card, as before.
- Error handling: `403`, `404`, `409 revision_conflict`, `409 team_retired`, `409 reorder_conflict`, `422`, `503 write_conflict_retry`.

### Examples
```text
POST /api/v1/tasks/<A>/move {"status": "in_progress", "expected_workflow_revision": 1,
  "expected_scope_revision": 1, "drop": {"board": "project", "before_id": "<X>", "after_id": "<Y>"}}
  -> 200. Project board In Progress: X, A, Y. Team board In Progress: ..., A
POST /api/v1/tasks/<A>/move {"status": "in_progress", ..., "drop": {"board": "project", "before_id": "<gone>"}}
  -> 409 reorder_conflict
POST /api/v1/tasks/<X>/move {"status": "in_progress", ..., "drop": {"board": "project", "to": "top"}}
  (X is in In Progress) -> 422 invalid_reference
```

## Acceptance criteria
- AC1: KX-04 and DEC-27. A drop with neighbours or an edge places the card there on the project board. On the team board, the card goes to the bottom of the destination column. The order stays after a reload.
- AC2: KX-04 and DEC-27. A team board drop places the card there on the team board, and at the bottom of the destination column on the project board.
- AC3: KX-04, KX-11 and AT-139. A move without a drop position places the card at the bottom of the destination column in the manual order on both boards. The sorted board shows the sort, and the manual order shows the card at the bottom.
- AC4: KX-08, CON-01 and ACT-01. A drop is one write. Only the workflow fields and the two ranks of the task change. The detail and scope revisions stay. The write records one `task.workflow_changed` entry.
- AC5: Spec 025 section c. A drop writes the events of a move in their order. A refused drop writes no event.
- AC6: KX-10. One neighbour that left: the card goes next to the other one. Every neighbour left: `409 reorder_conflict` with the current card, and nothing changes. An unreadable, archived or source-column neighbour counts as left, with the same answer as a missing card. A stale revision gives `409 revision_conflict` first.
- AC7: AC-08, AC-17, AC-18 and LIF-03. A reader without access and a Portfolio viewer get `404`. An archived task or a Closed project gets `403`. A team board drop without the team board gets `403`. A project board drop of an operational task gets `409 reorder_conflict`. A drop on a move to the current column, a card as its own neighbour and malformed drop bodies get `422`. Nothing changes.
- AC8: DEC-29.4. The drop takes the locks of "Lock order" with no lock upgrade, also with a respace and a repair of the destination column. Each row is written once, so no project or team row lock follows the task rows. This also applies to a reorder. The lock inventory lists the new site.
- AC9: DEC-29.4. A drop and a reorder in the same destination column run in both orders. The first holds the column lock, and the second provably waits for it. Both finish with no deadlock and no retry, with the serial result.
- AC10: KX-04 and DEC-27 (web). A drop on a card of another column sends the move with `before_id` and `after_id` of that position. A drop on the column area sends `before_id` of the last loaded card. A drop in an empty column sends no `drop`. The board then reloads.
- AC11: KX-11 and AT-139 (web). While a sort is active, a drop in another column sends the move without `drop`, and a drop in the same column sends nothing.
- AC12: The one-request board queue (web). While a drop runs, nothing moves on screen, no card is draggable, and a second drop sends nothing. A drop without an ongoing drag, and a card that left the board during the drag, send nothing. A Portfolio viewer cannot drag.
- AC13: KX-08 (web). A refused drop announces its reason, and the board reload restores the server state.
- AC14: `CHANGELOG.md`, the log entry, the test plan and the PR draft describe the change.
- AC15: CON-01 and KX-08 (web, round 2). A drop sends nothing when a reload during the drag moved the card or changed its workflow or scope revision. The board shows a notice.
- AC16: The one-request board queue (web, round 2). A drag cancelled while the queue is busy leaves no drag behind. A drop without the card drag data type sends nothing.
- AC17: KX-08 (web, round 2). After a saved drop or Move to, the reloaded board can lack the card. Then the board shows the saved message and a link to the task page.
- AC18: RT-02 and AC-29 (web, round 3). A background load during a drag waits and runs once after the drag ends. A denied board read during a drag applies at once and ends the drag.
- AC19: AC-29 and KX-08 (web, round 3). A denied board read clears the saved notice, the task ID and the link. A filter change during the follow-up read of a move keeps the move pending until the new view decides.
- AC20: KX-08 (web, round 4). The saved task ID and link show only after a task read in the board queue answers `200`. A `403` or `404` gives the saved notice without the ID and the link. A `401` ends the session. A card on the board gets no task read.
- AC21: AC19 for every view change (web, round 4). A sort change and a Done scope change drop an old board read as a filter change does. An old read never decides the saved notice.
- AC22: OpenAPI (round 4). The `422` entry of the move route keeps the generated `HTTPValidationError` schema next to the problem body.

## Board paths during a drag or a pending move (round 3)
This list answers the generalising check of Codex round 2. Each path can change the columns or the saved notice.

| Path | During a drag | While a move answer or its reload is pending |
|---|---|---|
| Window focus reload | Waits, then runs once after the drag ends | Waits in the queue. Its load decides a pending saved message |
| Reload after a create | Waits, then runs once after the drag ends | Waits in the queue. Its load decides a pending saved message |
| Refresh | No click is possible during a native drag. In a test, it runs. A denial ends the drag. An answer with new revisions cancels the drop | Disabled while busy |
| Filter, sort or Done scope change | No change is possible during a native drag | Round 4: each starts a new view generation. It aborts the reads in flight, and the read of the new view decides the saved message |
| Task read before the saved link | Runs only after a move, so no drag is active | Runs in the queue unit of the deciding load. A view change during the read hands the decision to the new view |
| Load more | No click is possible during a native drag | Disabled while busy |
| Column reload after a reorder | Runs only after a write, so no drag is active | Part of the reorder unit |
| A denied read (`401`, `403`, `404`) | Applies at once and ends the drag | Clears the pending saved message, the notice and the link |
| Live updates | The board has no live client yet (packets 029 and 030) | The same |

## Security considerations
- Auth/authz impact:
  - No new route and no new action. The drop runs inside the move authority (AC-08, LIF-03), after the read check and the revision check.
  - A team board drop also needs the team board, as a team board reorder (AC-08 note 10, AC-18).
  - A denied caller gets the move answers. The `409 reorder_conflict` body comes only after the authority check passed.
- Input handling or injection risk: the body is a strict Pydantic model. Extra fields get `422`. The statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - A neighbour that the actor cannot read gets the same answer as a missing card. The answer never names it (AC-08 note 12).
  - No response, event or error holds a rank (ARCHITECTURE.md 5.3).
  - The events hold identifiers only.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Availability: a drop locks the task rows of one destination column for one short transaction, as a reorder does. The column lock already serialises every rank writer of that column.
- Security notes for reviewers and testers:
  - Check that the drop checks run after `authorize(..., Action.TASK_MOVE, ...)`.
  - Check that every row that the respace or the repair writes is in the step 4 statement, and that each row is written once.
  - Check that the web drop sends the revisions of the drag start, never the revisions of a later reload (CON-01).

## Edge cases
- A drop at the top or bottom edge of the destination column: `to` or one neighbour.
- A drop in an empty column: no `drop`, so the bottom on both boards.
- A destination column with cards that are not loaded: the drop names loaded cards only. A drop below the last loaded card goes directly after it, not after the unloaded cards.
- Neighbours out of order (a stale view): the card goes directly after `before_id`, as in a reorder.
- A neighbour that moved to another column, or that the actor lost access to: it counts as left.
- A drop of a Done task of a retired team to another column: `409 team_retired` (packet 023).
- A drop to Done while Done shows the 30-day window: the position uses the visible neighbours.
- A drop while a filter is active: the position uses the visible neighbours (DEC-44.5).
- A reload during the drag that changes the card: the drop sends nothing and shows a notice.
- A file or text dropped from outside the board: nothing happens.
- A moved card that lands outside the loaded page or the filter: the saved message and a task link.

## Test guidance
- AC1 -> `api/tests/test_task_drop_api.py`: `test_drop_between_neighbours`, `test_drop_forms`, `test_drop_survives_reload`
- AC2 -> `test_task_drop_api.py`: `test_team_board_drop`
- AC3 -> `test_task_drop_api.py`: `test_sorted_drop_goes_to_bottom`
- AC4 -> `test_task_drop_api.py`: `test_drop_is_one_narrow_write`
- AC5 -> `test_task_drop_api.py`: `test_drop_events`
- AC6 -> `test_task_drop_api.py`: `test_one_neighbour_left`, `test_every_neighbour_left`, `test_unreadable_neighbour_counts_as_left`, `test_neighbour_outside_destination_counts_as_left`, `test_stale_revision_with_drop`
- AC7 -> `test_task_drop_api.py`: `test_denied_drop_is_not_found`, `test_drop_refused_by_lifecycle`, `test_team_board_drop_needs_membership`, `test_operational_task_on_project_board`, `test_drop_in_current_column_and_self`, `test_adversarial_drop_bodies`, `test_adversarial_same_neighbours`. `api/tests/test_task_move_retired.py`: `test_openapi_move_conflicts`, `test_openapi_move_validation_formats`
- AC8 -> `api/tests/test_task_reorder_api.py`: `test_one_long_key_starts_repair`, `test_drop_from_long_key_does_not_repair_destination`. `api/tests/test_lock_order_board.py`: `test_move_drop`, `test_move_drop_respace`, `test_move_drop_repair`, `test_move_drop_respace_and_repair`, `test_reorder_respace_and_repair`. `api/tests/test_rank_plan.py`. `api/tests/test_lock_inventory.py`
- AC9 -> `api/tests/test_lock_order_concurrency.py`: `test_drop_against_reorder_in_destination`
- AC10 -> `web/src/BoardDrop.test.tsx`: `a drop of %s sends the move with its drop position`, `a drop in an empty column sends the move without a drop position`
- AC11 -> `web/src/BoardDrop.test.tsx`: `a sorted drop in another column sends no drop position`. `web/src/BoardOrder.test.tsx`: `Sort by updates the address, reloads, and turns reordering off`
- AC12 -> `web/src/BoardDrop.test.tsx`: `a pending drop keeps the board still and blocks other drops`, `a drop without an ongoing drag sends nothing`, `a card that left the board during the drag is not moved`, `a Portfolio viewer cannot drag to another column`
- AC13 -> `web/src/BoardDrop.test.tsx`: `a drop answered with %i %s restores the board`
- AC14 -> review of the documents
- AC15 -> `web/src/BoardDrop.test.tsx`: `a drop after a reload with a newer revision sends nothing`, `a drop after a scope change sends nothing`
- AC16 -> `web/src/BoardDrop.test.tsx`: `a drag cancelled during a reload leaves no drag behind`, `an external drop during an unfinished drag sends nothing`
- AC17 -> `web/src/BoardDrop.test.tsx`: `a drop outside the loaded page shows the saved message and a task link`, `Move to into a paged column shows the saved message and a task link`, `a moved card that the board shows gets no task link`
- AC18 -> `web/src/BoardDrop.test.tsx`: `a focus reload during a drag waits until the drag ends`, `a deferred focus reload runs once after the drag ends`, `a denial during a drag clears the board and the drag`, `the refresh after a create waits for the drag end`
- AC19 -> `web/src/BoardDrop.test.tsx`: `a denial after a hidden-card move clears the saved notice and link`, `a background denial clears the saved notice and link`, `a filter change during the follow-up read keeps the saved message`, `a filter change that still shows the moved card gives no link`
- AC20 -> `web/src/BoardDrop.test.tsx`: `the task ID stays hidden until the task read answers 200`, `the task ID never shows when the task read answers %i` (404, 403), `a view change cancels the task read and the queue moves on`, `a late 401 on the task read after a view change ends the session`, `the saved link follows a task read that answers 200`, `a task read answered with %i gives the notice without the ID` (404, 403), `a task read answered with 401 ends the session`, `the task read runs in the board queue`, `a moved card that the board shows gets no task link`, `a reorder whose card leaves the column names no task`
- AC21 -> `web/src/BoardDrop.test.tsx`: `a sort change during the follow-up read drops the old answer`, `a Done scope change during the follow-up read drops the old answer`, `a filter change during the follow-up read keeps the saved message`
- AC22 -> `api/tests/test_task_move_retired.py`: `test_openapi_move_validation_formats`

## Follow-ups
- ARCHITECTURE.md 5.3, the P bullet on the status change. Proposed wording: "P: The status change is the move route of section 10.2. Without a drop position, it places the card at the bottom of the destination column on every board where the task appears. Packet 044 adds the optional `drop` object of a drag to another column. It uses the neighbour model of the reorder endpoint."
- ARCHITECTURE.md 3.3 and 9.2 (P, dnd-kit). Proposed wording: "P: The project board uses the HTML drag events (packets 017 and 044). A later decision chooses whether a library such as dnd-kit replaces them, for example for touch drag."
- ARCHITECTURE.md 4.5 and spec 035, "Write paths": add three paths with the lock list of this spec. The paths are "move with a drop position", "move drop respace" and "move drop repair".
- Spec 017, "Follow-ups": the drag to another column with a drop position is built (packet 044).
- 06-delivery-and-acceptance: result notes. Proposed wording: "Result (2026-12-12): packet 044 passes the project-board drag of AT-95 bullet 3 and AT-139 bullets 2 and 3. Its API and web tests show it."
- Increment 3: the team board screen uses `boardDrag.ts` and `"board": "team"`. The API takes a team board drop already.
- The KX-09 column selector for phones waits for this packet.
- `api/src/pm/common/problems.py` (round 3, Codex finding 8): `INVALID_REFERENCE_RESPONSE` names only the problem body for `422`. Every route with a body also answers the FastAPI `detail` list as `application/json`. This packet documents both formats on the move route only. Proposed: add the `application/json` example to the shared response in a later packet.
- Round 4 (Codex finding 3): every route with a route-level `422` loses the generated `HTTPValidationError` schema in OpenAPI. The move route names it again. Proposed: the shared response in `pm.common.problems` names the schema too, in the same later packet.
- Round 4 (generalising check): the "Task <ID> created." notice after a create keeps its ID. The user created that task in this project a moment ago, through the board. `TaskForm.tsx` belongs to packet 045, so this packet does not change it.

## Risks and open items
- The server does not know the sort, so the sorted rule depends on the client. A client that sends a drop position while sorted gets the drop position. This is safe: the user can do the same with a manual-order drag. The board sends none while sorted (AC11).
- The position names loaded cards only. A drop below the last loaded card of a long column goes directly after that card. This follows KX-10 ("relative to its visible neighbours").
- A background load waits during a drag (AC18). A Refresh during a drag is not possible in a browser. If a read still changes the dragged card, the drop sends nothing and shows a notice (AC15). RT-02 ("that card does not move until the drop ends") becomes a live rule when the board gets its live client (packets 029 and 030).
- Packets 045 and 046 run in parallel. This packet changes no file of those packets.

## Decision log
- 2026-12-12: the drop position is an optional object in the move body, not a new route. KX-08 requires "one narrow workflow operation" for dragging and Move to.
- 2026-12-12: the drop reuses the reorder neighbour model, its validation and its answers. KX-10 defines those answers, and one model keeps one behaviour.
- 2026-12-12: cards stay draggable while sorted, and only a drop in the same column is off. KX-11, KX-04, AT-139 bullet 2 and ARCHITECTURE.md 5.3 require the drag to another column while sorted. The packet brief said "No drag while a sort is active ... as today". This packet reads it as the drag within a column, because the brief also closes the AT-139 drag.
- 2026-12-12: the client sends no drop position while sorted. The sort lives in the page address only (KX-11), so the server cannot know it.
- 2026-12-12: the neighbour helpers moved from `reorder.py` to `placement.py`. `reorder.py` imports `service.py`, so the move service cannot import `reorder.py` without an import cycle.
- 2026-12-12: the repair returns the moved key and the move writes it once. A second UPDATE of the same row in one transaction runs the foreign key checks again (PostgreSQL `RI_FKey_fk_upd_check_required`). They take `KEY SHARE` locks on the team and user rows that the lock list does not need.
- 2026-12-12 (round 2, Codex finding 1): the respace and the repair still wrote some neighbour rows twice. The placement now plans both in memory (`rank_plan.py`) and writes each row once. The reorder had the same double write, found by the generalising check, and uses the same plan. The new exact lock tests fail on the round 1 code.
- 2026-12-12 (round 2, Codex finding 2): the drag keeps the card that it saw at the start. Reading the card again at the drop sent newer revisions for a stale action (CON-01).
- 2026-12-12 (round 2, Codex finding 3): a card drag carries its own data type. A stale drag state alone then cannot turn a foreign drop into a move.
- 2026-12-12 (round 2, Codex finding 4): the saved message and link follow KX-08 for every move. The check runs on the reloaded board answer, which the server pages and filters.
- 2026-12-12 (round 2, Codex finding 5): the concurrency test holds the first writer after its locks and checks `pg_blocking_pids`. The barrier alone did not prove the lock order of each run.
- 2026-12-12 (round 3, Codex finding 1): a background load waits for the drag end. A denial still applies at once. The revision check of the drag start stays as the second guard.
- 2026-12-12 (round 3): Refresh is not deferred. It is a user action, and no click is possible during a native drag.
- 2026-12-12 (round 3, Codex finding 2): a denied board read clears the saved notice and the link. The link names a task that the user possibly cannot read any more (AC-29).
- 2026-12-12 (round 3, Codex finding 3): the pending move lives in the board queue state. The first load of the current view decides the saved message, so a filter change cannot lose it.
- 2026-12-12 (round 3, Codex finding 4): the moved card's old key counts for the repair trigger of a reorder. `column_keys()` now reads the whole column with the moved card. It has one caller, `plan_placement()`.
- 2026-12-12 (round 3, Codex finding 6): the concurrency test finds the waiting backend by the advisory lock key of the destination column. It matches the blocker by its PID.
- 2026-12-12 (round 3, Codex finding 8): the move route documents both `422` formats in its own route entry. The shared response in `pm.common.problems` is a follow-up.
- 2026-12-12 (round 4, Codex finding 1): a card can be missing from the board. Then the board reads the task before it shows the ID and the link. A board answer alone cannot prove that the task is still permitted. The read runs in the queue unit of the deciding load, as KX-08 asks for a "permitted task link".
- 2026-12-12 (round 4, Codex finding 2): one rule for every view change. The filter generation of packet 024 is now the view generation.
- 2026-12-12 (round 5, Codex findings 1 and 2): the move notice waits for the access decision before it names the task. The task read is a view read with the view abort signal. David chose this as the final round. Further timing cases are follow-ups.
- 2026-12-12 (round 4, Codex finding 3): the route entry names `HTTPValidationError` by reference. FastAPI does not merge a route-level `422` with its generated entry.
- 2026-12-12: the HTML drag events, no library. The brief forbids a new dependency, and packet 017 uses the same events.
