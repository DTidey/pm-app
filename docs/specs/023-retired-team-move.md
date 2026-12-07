# Refuse a move out of Done for a task of a retired team

**Spec file:** `docs/specs/023-retired-team-move.md`  
**Spec slug:** retired-team-move  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-07

## Problem statement
- Packet 018 Follow-ups and packet 019 Follow-ups record a gap: a task move does not check whether the responsible team is retired.
- Today `task.move` moves a Done task of a retired team back to To Do, In Progress or Blocked. The task then is outstanding work of a retired team.
- DEC-41.1 refuses retirement while a team has outstanding work. A move out of Done after retirement makes this rule false afterwards.
- David's decision 2026-12-07 (DEC-43, recorded in 07 by the docs packet docs-019-sync):
  - The service refuses a move of a task out of Done when the responsible team of the task is retired.
  - The answer is `409` with the existing problem type `team_retired`.
  - A reorder inside Done stays allowed.
- Expected outcome: the move route refuses the move under the lock of the move, and the board shows a plain message. The card stays in Done.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-43 | C (David's decision 2026-12-07, recorded by docs-019-sync) | 07-decision-register.md | The whole decision: `409 team_retired` for a move out of Done, reorder inside Done allowed |
| Section 5.1, retired team rule | P part: "blocks new assignments" | 01-work-management.md | A retired team gets no reopened work through a move |
| DEC-41.1 | C | 07-decision-register.md, 01-work-management.md section 5.1 | The precondition of retirement (no outstanding task) stays true after retirement |
| DEC-32.1, DEC-33 | C | 07-decision-register.md | Retirement is an access change. The check uses its committed state |
| Section 3.1, DEC-04 | C, narrowed by DEC-43 | 01-work-management.md | "Reopening Done" stays allowed for a task of an active team. DEC-43 adds the exception for a retired team |
| KX-08 | C | 01-work-management.md | The narrow move rechecks state in its transaction. On failure, the board restores the server state and announces the reason |
| KX-10 | C | 01-work-management.md | A reorder inside Done does not change. A reorder never changes the column |
| CON-01, D-05 | C | ARCHITECTURE.md, 01-work-management.md | The revision check stays first among the state checks |
| AC-28, DEC-29.4 | C | 03-access-control.md, 07-decision-register.md | The check runs in the write transaction, after the locks, in the existing lock order |
| POL-01 | C | ARCHITECTURE.md | An invisible task gets the same `404` as a missing task, before any state check |

AT mapping:
- AT-13 (C, narrowed by DEC-43): a task of an active team still reopens Done.
- AT-28 (C): the stale check stays first.
- AT-38 (C, part): a viewer gets no task record.
- No AT names the retired-team rule yet. Refer to "Follow-ups".

## Scope
In scope:
- The server check in `POST /api/v1/tasks/{task_id}/move`.
- A review of every write that can change the column of a task. Refer to "Entry points".
- The board message for the refusal.
- Tests, README, CHANGELOG, the log entry, the test plan and the PR draft.

Out of scope / non-goals:
- A restore action for a retired team (DEC-41.3: none).
- Edits, team changes or assignee changes on a task of a retired team. They stay as packet 019 built them.
- Bulk reassignment (BK-02, Increment 3).
- Database migrations. The check reads the existing `team.retired` column. No migration is necessary.
- Admin screens.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. Refer to "Follow-ups".
- The team board. It is not built yet.

## Assumptions
- The docs packet docs-019-sync records DEC-43 in 07 and the matching revision marks in 01 section 3.1 and 06 AT-13. This packet cites DEC-43 by that number.
- A retired team has no unarchived task outside Done (DEC-41.1). A task of a retired team that is not Done is therefore archived. An archived task gets `403` before the new check.
- The board does not know whether a team is retired. The card has the team ID and name only. The server check is the control. The board does not disable controls.

## Proposed behavior / API
### Entry points
The writes that can change the column (`workflow_state`) of a task, and the result of the review:

| Entry point | Changes the column | Result |
|---|---|---|
| `POST /api/v1/tasks/{task_id}/move` (`move_task`) | Yes | The new check applies |
| `POST /api/v1/tasks/{task_id}/reorder` (`reorder_task`) | No. A reorder in another column than the current one gives `409 reorder_conflict` | No change. A reorder inside Done stays allowed |
| `PATCH /api/v1/tasks/{task_id}` (`update_task`) | No. A team change keeps the column | No change |
| `POST /api/v1/tasks` (`create_task`) | New tasks start in To Do. A retired team gives `422 invalid_reference` | No change |
| Assignee routes | No | No change |
| Bulk actions | Not built (BK-01, BK-02) | Not applicable |

The web board sends moves only through "Move to". A drag reorders inside one column only. A drop in another column does nothing.

### Public interface
- `api/src/pm/modules/tasks/service.py`: new `_refuse_retired_reopen()`, called by `move_task()`.
- `api/src/pm/common/problems.py`: new `MOVE_CONFLICT_RESPONSE` for OpenAPI. The `TEAM_RETIRED` body does not change.
- `api/src/pm/modules/tasks/router.py`: the move route lists `409` with the examples `revision_conflict` and `team_retired`.
- `web/src/useBoard.ts`: the move failure message for `team_retired`.

### Check order of the move
The move keeps its order and adds one check at the end:
1. CSRF and session checks (`403 csrf_rejected`, `401`).
2. The task is missing or invisible to the fresh actor: `404 not_found`. This runs on the first read and again on the task row lock.
3. Stale revisions, or a scope change after the first read: `409 revision_conflict` with `current`.
4. The policy denies `task.move` (role, archived task, closed or archived project, operational task without membership): `403 forbidden`.
5. New: the task is in Done, the target is not Done, and the responsible team is retired: `409 team_retired`.
6. A move to the current state changes nothing and gives `200`.

Reason for this order:
- Steps 2 and 4 come first, so a user who cannot see or move the task learns nothing about the team.
- Step 3 stays before step 4, as in packet 012. A user who gets `revision_conflict` reads the current card, which the user can already see.

### Lock order (DEC-29.4)
- The move takes these locks, in order:
  1. `disclosure_revision` FOR SHARE
  2. the project row FOR SHARE
  3. the source and destination column locks
  4. the task row FOR NO KEY UPDATE.
- The new check then reads the team row FOR SHARE. This is step 5 of the lock order, after the task row. No lock is upgraded.
- A retirement takes `disclosure_revision` FOR UPDATE, then the team row FOR NO KEY UPDATE.
- The two writes are therefore ordered by `disclosure_revision`:
  - A retirement that commits first: the move waits, then reads `retired = true` and gives `409 team_retired`.
  - A move that commits first: the retirement waits, then counts the reopened task as outstanding work and gives `409 team_has_outstanding_work`.
- The team row lock FOR SHARE also conflicts with the FOR NO KEY UPDATE lock of the retirement. So the check does not depend on the `disclosure_revision` rule alone.

### Inputs / outputs
- Inputs: unchanged. `{"status", "expected_workflow_revision", "expected_scope_revision"}`.
- Outputs:
  - Refusal: `409` with `application/problem+json` and the fixed body `{"type": "team_retired", "title": "The team is retired.", "status": 409}`. No `current`.
  - The task row, its revisions, its ranks and the activity do not change.
- Web:
  - The board shows the alert "The team of this task is retired, so the task stays in Done. The board is reloaded."
  - The board reloads through the packet 017 board queue. The card stays in Done.
  - When the reload fails, the alert shows the first sentence only, as for the other move failures.

### Examples
```text
POST /api/v1/tasks/<Done task of retired Data>/move {"status": "todo", ...}      (owner)      -> 409 {"type": "team_retired", ...}
POST /api/v1/tasks/<Done task of retired Data>/move {"status": "done", ...}      (owner)      -> 200, nothing changes
POST /api/v1/tasks/<Done task of retired Data>/reorder {"column": "done", "to": "top"}         -> 200
POST /api/v1/tasks/<Done task in Private budget>/move {"status": "todo", ...}    (contributor) -> 404 {"type": "not_found", ...}
```

## Acceptance criteria
- AC1: A task of a retired team moves from Done to To Do, In Progress or Blocked. The answer is `409` with the fixed `team_retired` body. This applies to project tasks and operational tasks, for the owner and an administrator. The task row and the activity do not change. OpenAPI lists `team_retired` for the move route.
- AC2: A reorder inside Done of a task of a retired team succeeds. A move from Done to Done gives `200` and changes nothing.
- AC3: A Done task of an active team still moves to every other state.
- AC4: A user who cannot see the task gets the same `404` status, body and headers as for a missing task. This covers a Contributor without project access, a Portfolio viewer and a former member of a retired team with an operational task.
- AC5: The check order is the order in "Check order of the move". A stale revision gives `revision_conflict`. An archived task or a closed project gives `403`. Each comes before `team_retired`.
- AC6: The check runs under the locks of the move. A move that waits for a concurrent retirement gives `409 team_retired`. A retirement that waits for a concurrent move out of Done gives `409 team_has_outstanding_work`, and the team stays active.
- AC7: The board shows the plain `team_retired` message, reloads through the board queue and keeps the card in Done. A failed reload keeps the message without the reload sentence.
- AC8: No other write changes the column of a task. "Entry points" lists each one. The reorder and the edit do not change.
- AC9: README, `CHANGELOG.md`, `log/changelog-2026-12-07.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact: a new refusal after the existing checks. No new access. The `404` and `403` answers come first, so the `409` discloses the team state only to a user who can already move the task.
- Input handling or injection risk: none. No new input. The query uses SQLAlchemy Core with bound values.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the `team_retired` body is fixed. It does not name the team. An actor who can move the task can already read the team name on the card.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No dependency changes.
- Security notes for reviewers/testers: check that the team row read runs after the task row lock and inside `run_protected_write()`. The write inventory test (packet 018) still covers the route.

## Edge cases
- A move from Done to Done: `200`, nothing changes, no team read.
- A move into Done of a task of a retired team: not possible through the API (DEC-41.1). An archived task gets `403`. A row written outside the API is not in Done, so the new check does not apply. Finishing work stays allowed.
- An archived Done task of a retired team: `403`, as before.
- A task of a retired team in a Completed, Cancelled or archived project: `403`, as before.
- A stale client: `409 revision_conflict` first. After the reload, the next attempt gives `409 team_retired`.
- An operational task of a retired team: only an administrator reads it (DEC-32.1). Former members get `404`.

## Test guidance
- AC1 -> `test_task_move_retired.py`: `test_out_of_done_refused`, `test_operational_out_of_done`, `test_openapi_move_conflicts`
- AC2 -> `test_reorder_and_same_state_allowed`
- AC3 -> `test_active_team_unaffected`, packet 012 `test_any_state_to_any_other`
- AC4 -> `test_invisible_task_same_as_missing`, `test_operational_out_of_done`
- AC5 -> `test_check_order`
- AC6 -> `test_move_after_concurrent_retirement`, `test_retirement_after_concurrent_move`
- AC7 -> `web/src/Board.test.tsx`: the two packet 023 tests
- AC8 -> packet 017 `test_intended_column`, packet 019 `test_edit_task_of_retired_team`, `test_write_inventory.py`
- AC9 -> review of the documents

## Follow-ups
- 07-decision-register: record DEC-43 (docs-019-sync does this). Merge this packet after docs-019-sync, or together with it.
- 01-work-management, section 3.1 (C, DEC-04): add a revision mark. "Reopening Done" is not allowed for a task of a retired team (DEC-43).
- 06-delivery-and-acceptance, AT-13 (C): add the DEC-43 exception, or add a new AT for the retired-team refusal.
- ARCHITECTURE.md 10.2: record `team_retired` as an answer of the move route.
- Task restore (AC-14, D-04, Increment 4): a restore of an archived outstanding task of a retired team makes outstanding work for a retired team. The restore packet must decide this case.
- BK-02 (Increment 3): bulk moves must apply the same rule for each selected task.
- The team board (Increment 3) uses the same move route, so it gets the rule with no change.

## Decision log
- 2026-12-07: `409 team_retired`, not the `403` that packet 019 Follow-ups recommended. David's decision (DEC-43). The refusal comes from the state of the team, not from the authority of the actor.
- 2026-12-07: the new check is the last check before the write. `404` and `403` come first, so the answer discloses nothing to a user who cannot see or move the task.
- 2026-12-07: the check reads the team row FOR SHARE after the task row lock. This is step 5 of DEC-29.4. The `disclosure_revision` lock already orders the move with a retirement. The row lock makes the dependency explicit.
- 2026-12-07: the rule refuses only a move out of Done. A move into Done finishes work, which DEC-41.1 asks for. A move from Done to Done changes nothing.
- 2026-12-07: the packet disables no web control. The card does not hold the retired state, and a new field is outside the scope of this packet.
