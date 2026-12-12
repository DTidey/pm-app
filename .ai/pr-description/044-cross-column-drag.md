## Summary
- Builds the drag of a card to another column with a drop position (KX-04, DEC-27), as DEC-47.3 decides. It comes before Increment 2 acceptance and packet 033 (DEC-47.14).
- It closes four items of DEC-47.18:
  - the KX-04 drag with a drop position
  - the project-board part of AT-95 bullet 3
  - the project-board drag part of AT-139 bullet 2
  - the "drag" of the Increment 2 row.
- API: `POST /api/v1/tasks/{task_id}/move` takes an optional `drop` object:
  - `{"board": "project" | "team", "before_id"?, "after_id"?, "to"?}`, with the validation of the reorder body.
  - The status change and the position change are one write in one transaction, with the CON-01 expected revisions.
  - Without `drop`, nothing changes: the bottom of the destination column on both boards (Move to).
- Placement:
  - The board where the drag happened: between the named neighbours that are still in the destination column, or at the named edge (KX-10 model).
  - The other board: the bottom of the destination column (DEC-27 clause 6).
  - A sorted drop sends no `drop`, so the card goes to the bottom on both boards (KX-04, KX-11). The server does not know the sort, because it lives in the page address only.
- Answers, as the reorder gives them:
  - One named neighbour left: the card goes next to the other one.
  - Every named neighbour left: `409 reorder_conflict` with the current card. An unreadable, archived or source-column neighbour counts as left.
  - A project board drop of an operational task: `409 reorder_conflict`. A team board drop without the team board: `403`.
  - A drop on a move to the current column, or a card as its own neighbour: `422`.
  - A stale revision: `409 revision_conflict`, as before.
- Effects: one `task.workflow_changed` activity entry and the events of a move (two `column.changed {workflow}`, one `task.changed {workflow}`). No new payload key. No migration.
- Locks (DEC-29.4):
  - After the column locks, one statement locks the moved task and every task of the destination column on the drop board, in ID order.
  - The respace and the repair can write any of these rows.
  - Each row is written once (round 2).
- The neighbour helpers of packet 017 move from `reorder.py` to `placement.py`, with no change of behaviour. `reorder.py` imports `service.py`, so the move cannot import `reorder.py`.
- Web (project board): `web/src/boardDrag.ts` owns the drag for every column.
  - A drop on a card of another column puts the card directly above that card. A drop on the column area goes below the last loaded card. An empty column sends no `drop`.
  - While sorted, cards stay draggable to another column, with no `drop`. A drop in the same column stays off, and the "drag to reorder is off" notice stays (KX-11, AT-139).
  - The drop runs in the one-request board queue, as Move to does. A refused drop announces its reason and reloads the board. Move to stays the non-drag alternative.
- The team board screen does not exist on `main`. The API takes a team board drop already, for Increment 3.
- Round 2 (Codex round 1):
  - Finding 1: a drop respaced a run of equal keys and then repaired the column. So it wrote some rows twice. `rank_plan.py` now plans both in memory, and `write_ranks()` writes each row once. The move UPDATE writes the moved row once. The reorder had the same double write and uses the same plan. Two new exact lock tests use two equal, overlong keys of two projects. They fail on the round 1 code.
  - Finding 2: the drag keeps the card, its column and its revisions from the drag start. A reload that moves the card or changes a revision cancels the drop with a notice.
  - Finding 3: the drag-end cleanup stays attached while the board is busy. A drop counts only when it carries the card drag data type `application/x-pm-card`.
  - Finding 4: after a saved drop or Move to, the reloaded board can lack the card. Then it shows the KX-08 saved message and an "Open <ID>" task link.
  - Finding 5: the concurrency test holds the first writer after its locks and proves with `pg_blocking_pids()` that the second writer waits.
  - Finding 6: the spec says that the card controls are disabled while the queue is busy, and that an open Create form can still queue.
  - Finding 7: two long sentences of this draft are split.
- Round 3 (Codex round 2):
  - Finding 1: a background load (window focus, the reload after a create) waits while a drag runs. It runs once after the drop, the drag end or the end of the columns (RT-02). A board read that answers `401`, `403` or `404` applies at once and ends the drag. The drag-start revision check stays.
  - Finding 2: a denied board read clears the saved notice, the task ID and the "Open <ID>" link (AC-29).
  - Finding 3: a saved move stays pending until a load of the current view completes. That load decides the saved message, also after a filter change.
  - Finding 4: a reorder counts the old key of the moved card for the repair trigger (packet 017 AC6). The extended repair test fails on the round 2 code.
  - Finding 5: the long lock step in the spec is split. A 25-word check ran over every added sentence.
  - Finding 6: the concurrency test matches the blocked PID and the lock key of the destination column. A `finally` block cancels and joins both writers.
  - Finding 7: the busy drag-end test checks that the drag state clears while busy. A later drop with the card data type sends nothing.
  - Finding 8: the move route documents both `422` formats, and the drop tests check both content types. The shared response is a follow-up.
  - Generalising check: the reload after a create also moved cards under a drag. It now waits too. The spec lists every board path during a drag or a pending move.

## Merge with main
- Packet 045 (PR #82) merged to `main` as `54fca68`. This branch merges `origin/main` in one merge commit, with no rebase.
- Conflict: `log/changelog-2026-12-12.md`. Both packets appended sections. The resolution keeps the packet 045 sections first, then the packet 044 sections.
- Git merged these files by itself, with no conflict:
  - `CHANGELOG.md`: the packet 045 entry comes before the packet 044 entry.
  - `api/src/pm/modules/tasks/schemas.py` and `service.py`: the packet 045 create with assignees and the packet 044 move with `drop` both stay. Both run in `run_protected_write()` with the DEC-29.4 lock order.
  - `api/tests/test_lock_inventory.py` and `test_lock_order_board.py`: the entries and tests of both packets stay. Packet 045 adds create sites only, so the drop paths need no new entry.
  - `web/src/boardApi.ts`: the additions of both packets stay.
- One test failed after the merge. The packet 045 Create task form reads the project and the eligible people. The packet 044 test "the refresh after a create waits for the drag end" had no stubs for these reads. A separate commit adds `taskFormRoutes()` from packet 045. No behaviour changes.
- Checks after the merge:
  - `make lint` passes: ruff, ruff format (542 files), mypy strict (312 files), import-linter (4 contracts kept), tsc and ESLint.
  - `make test`: pytest 3432 passed, 0 skipped. Vitest 630 passed in 29 files. The web build and the no-eval check pass.
  - `make security` and `make precommit` pass.

## Review round 5
- David chose one final round for the four Codex round 4 findings.
- Finding 1: after a successful move the notice is "The move is saved." with no task ID. It names the task only when the board shows the card or the task read answers `200`. A `403` or `404` keeps the ID out.
- Finding 2: the task read uses the abort signal of the view reads. A view change aborts it and frees the board queue. A late `401` after a view change still ends the session.
- Finding 3: the AC6 precedence test fails two checks at once. It expects `revision_conflict`, which AC6 gives first.
- Finding 4: the test plan now says that the concurrency test polls `pg_locks`.
- The five new web tests fail on the round 4 code. Two packet 013 tests now expect the generic notice before the reload.

## Review round 4
- David chose to fix all four Codex round 3 findings in this round.
- Finding 1: the reloaded board can lack the moved card. Then its task ID and the "Open <ID>" link show only after a task read answers `200`. The read runs in the current board queue unit. A `403` or `404` gives "The move is saved. The board does not show the task now." with no ID and no link. A `401` ends the session.
- Finding 2: every view change (filter, sort or Done scope) starts a new view generation by one rule. An old read never decides the saved notice of the new view.
- Finding 3: the move route `422` names the generated `HTTPValidationError` schema again, next to the `detail` example and the problem body.
- Finding 4: the RT-02 risk below describes the deferred focus reload and the remaining live-update work.
- Generalising check:
  - A reorder whose column reload no longer shows the card keeps no task ID in its notice.
  - The "Task <ID> created." notice keeps its ID: the user created the task through this board a moment ago. Packet 045 owns `TaskForm.tsx`.
  - Every board read that a view change must drop uses the view generation. These are the board loads, the column pages, the column reload after a reorder and the task read. The filter option reads do not depend on the view.
  - The other routes with a route-level `422` are a follow-up in `pm.common.problems`.
- The seven new web tests of findings 1 and 2 fail on the round 3 code.

## Spec
- Spec: `docs/specs/044-cross-column-drag.md`
- Test plan: `docs/test-plans/044-cross-column-drag.md`
- PR draft path: `.ai/pr-description/044-cross-column-drag.md`
- Requirements covered:
  - KX-04 (with the paging guarantees), KX-08, KX-09 (drag part), KX-10, KX-11, CON-01, ACT-01, RT-02 and LIF-03 (C)
  - AC-08, AC-08 note 10 and AC-18 (C)
  - DEC-27 clause 6, DEC-29.4, DEC-37.9, DEC-44.5, DEC-47.3, DEC-47.14 and DEC-47.18 (C)
  - ARCHITECTURE.md 5.3 and spec 025 section c.
- Acceptance tests: AT-95 bullet 3 (project-board drag), AT-139 bullets 2 and 3 (project-board drag part), AT-31 (Move to stays).

## Acceptance Criteria
- [x] AC1: KX-04 and DEC-27. A drop with neighbours or an edge places the card there on the project board, and at the bottom on the team board. The order stays after a reload.
- [x] AC2: KX-04 and DEC-27. A team board drop places the card there, and at the bottom on the project board.
- [x] AC3: KX-04, KX-11 and AT-139. A move without a drop position goes to the bottom in the manual order on both boards. Clearing the sort shows the card at the bottom.
- [x] AC4: KX-08, CON-01 and ACT-01. One write. Only the workflow fields and the two ranks change. One `task.workflow_changed` entry.
- [x] AC5: Spec 025 section c. The events of a move, in order. A refused drop writes no event.
- [x] AC6: KX-10. One neighbour left: next to the other. Every neighbour left: `409 reorder_conflict`, nothing changes. Unreadable, archived and source-column neighbours count as left. A stale revision gives `409 revision_conflict` first.
- [x] AC7: AC-08, AC-17, AC-18 and LIF-03. `404` without access, `403` for an archived task, a Closed project or a team board drop without the team board. `409` for a project board drop of an operational task. `422` for malformed bodies, a self neighbour and a drop in the current column.
- [x] AC8: DEC-29.4. The exact lock list with no upgrade, also with a respace and a repair. Each row is written once, also in a reorder. The lock inventory lists the new site.
- [x] AC9: DEC-29.4. A drop and a reorder in the same destination column run in both orders. The second provably waits. No deadlock and no retry.
- [x] AC10: KX-04 and DEC-27 (web). The drop sends `before_id` and `after_id` of its position. The column area sends `before_id` of the last loaded card. An empty column sends no `drop`.
- [x] AC11: KX-11 and AT-139 (web). While sorted, a drop in another column sends no `drop`, and a drop in the same column sends nothing.
- [x] AC12: The one-request queue (web). Nothing moves during a drop. No second drop. No drop without an ongoing drag. A viewer cannot drag.
- [x] AC13: KX-08 (web). A refused drop announces its reason, and the board reload restores the server state.
- [x] AC14: `CHANGELOG.md`, the log entry, the test plan and this draft describe the change.
- [x] AC15: CON-01 and KX-08 (web). A drop sends nothing when a reload moved the card or changed a revision during the drag. A notice shows.
- [x] AC16: The one-request queue (web). A drag cancelled while busy leaves no drag behind. A drop without the card drag data type sends nothing.
- [x] AC17: KX-08 (web). A moved card that the reloaded board hides gets the saved message and a task link.
- [x] AC18: RT-02 and AC-29 (web). A background load during a drag waits and runs once after it. A denied read during a drag applies at once and ends the drag.
- [x] AC19: AC-29 and KX-08 (web). A denied read clears the saved notice, the task ID and the link. A filter change during the follow-up read keeps the move pending until the new view decides.
- [x] AC20: KX-08 (web). The saved task ID and link show only after a task read in the board queue answers `200`. A `403` or `404` gives the notice without them. A `401` ends the session.
- [x] AC21: AC19 for every view change (web). A sort change and a Done scope change drop an old board read as a filter change does.
- [x] AC22: OpenAPI. The move route `422` keeps the generated `HTTPValidationError` schema.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed (a team board drop also needs the team board, as a team board reorder)
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The drop checks run after `authorize(..., Action.TASK_MOVE, ...)` (`service._checked_drop()`), so a denied caller never gets the `409 reorder_conflict` body.
  - A team board drop calls `authorize_team_board()`, as a team board reorder does.
  - An unreadable neighbour gives the same `409` body as a missing card, with no sign of the hidden card.
  - Every row that the respace or the repair writes is in the step 4 statement (`lock_task_rows()`).
  - No response, event or error holds a rank.

## Validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format (542 files), mypy strict (312 files), import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: After the merge with main: pytest 3432 passed, 0 skipped, in 14 minutes (the Docker and testcontainers tests ran on PostgreSQL 17). Vitest 630 passed in 29 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security`: Bandit clean, pip-audit no known vulnerabilities, npm audit 0 vulnerabilities in `web/` and `e2e/`.
- [x] `UV_NO_SYNC=1 make precommit`: ruff and ruff-format hooks pass.
- [x] `.github/scripts/validate_pr.py` passes with this draft as the PR body.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Further timing cases in the saved notice and link logic for a card that the board does not show are follow-ups. The server move transaction is the access control.
- Brief reading. The brief said "No drag while a sort is active ... as today". KX-11, KX-04, AT-139 bullet 2 and ARCHITECTURE.md 5.3 require the drag to another column while sorted. The packet keeps only the drag within a column off while sorted. The spec decision log records this reading.
- The sorted rule depends on the client. A client that sends a drop position while sorted gets that position. This exposes nothing: a manual-order drag gives the same result.
- The drop names loaded cards only. A drop below the last loaded card of a long column goes directly after that card (KX-10, "relative to its visible neighbours").
- RT-02 ("that card does not move until the drop ends"): since round 3, two reloads wait during a drag. They are the focus reload and the reload after a create. They run once after the drag ends. A denial still applies at once. Live updates come with the live board client (packets 029 and 030). That client must defer its column reloads during a drag in the same way. Until then, the drag-start revision check is the second guard.
- An open Create form can still submit while the board queue is busy. Its request waits in the queue. Packet 045 owns `TaskForm.tsx`.
- Packets 045 and 046 run in parallel. This packet changes none of their files and adds no migration.
- Follow-ups in the spec:
  - ARCHITECTURE.md 5.3: the move route with `drop`.
  - ARCHITECTURE.md 3.3 and 9.2: the HTML drag events. dnd-kit is P.
  - ARCHITECTURE.md 4.5 and spec 035: three new write paths.
  - Spec 017 and the 06 result notes.
