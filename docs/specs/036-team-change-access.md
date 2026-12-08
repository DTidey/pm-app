# Make a responsible-team change an access change

**Spec file:** `docs/specs/036-team-change-access.md`  
**Spec slug:** team-change-access  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-08

## Problem statement
- AC-25 rule 20 (C) lists this trigger of the disclosure revision: "changing a task's scope: its project link (AC-15) or its responsible team (AC-17)".
- The trigger must increment the revision in the same transaction.
- AC-17 (C): only Contributor members of the responsible team and service administrators read an operational task. A team change therefore removes read access from the members of the old team.
- AC-28 (C) rules 3 and 4: the server orders a concurrent access change with every protected write. A write is never checked against a replaced policy.
- The gap on `main`, found in the packet 025 review:
  - `update_task()` in `api/src/pm/modules/tasks/edit.py` runs `run_protected_write()` in the default mode. The `disclosure_revision` row is taken `FOR SHARE` only.
  - The update never calls `bump_disclosure_revision()`.
  - A team change is therefore not ordered against a write by a member of the old team through the `disclosure_revision` row. The revision does not change, so a report or a live check cannot see the access change.
- David's decision 2026-12-08 (Decision 16 A in the packet 025 spec, PR #60): ship this fix now, before the live build packets. The packet 025 DEC docs packet records the answer later.
- Expected outcome: a team change takes `disclosure_revision` exclusively as its first lock and increments it once, in the transaction of the change. Every other answer of the update stays as packet 019 built it.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-25 rule 20 | C (DEC-31.4, DEC-37.3) | 03-access-control.md, section 2.4 | A responsible-team change increments the disclosure revision in its transaction |
| AC-17 | C (DEC-01) | 03-access-control.md | Old-team members lose read access to an operational task. The re-team rule (destination membership or administrator) does not change |
| AC-28 rules 1 to 5 | C (DEC-37.3) | 03-access-control.md, section 2.8 | The server orders a team change and a concurrent protected write. It checks the later write under the new team |
| DEC-29.3 | C | 07-decision-register.md | The `disclosure_revision` row lock orders the access change. The live check before send (not built yet) depends on this lock |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | One lock order. `disclosure_revision` first, `FOR UPDATE` at once, no lock upgrade |
| JOB-04 | C | ARCHITECTURE.md 7.5 | The counter increments for the "task scope" trigger |
| Decision 16 A | C (David's decision 2026-12-08, to be recorded by the packet 025 DEC docs packet) | Packet 025 spec on PR #60 | The whole design of this packet. Refer to "Proposed behavior / API" |
| KX-07, D-05, CON-01 | C | 01-work-management.md, ARCHITECTURE.md | The `If-Match` check, the `409` answer and the revision increments do not change |

AT mapping:
- AT-106 (C, AC-28): this packet adds the team change to the AT-106 mechanism evidence. AT-106 as a whole still waits for Increment 2 acceptance (DEC-37.9).
- AT-78 (C, JOB-04): the revision part of the "task scope" trigger. There is no report or export yet, so the download refusal part is not tested here.
- AT-28 (C): a stale `If-Match` still gives `409` with the current detail.

## Scope
In scope:
- `update_task()` in `api/src/pm/modules/tasks/edit.py`: the access-change mode and the increment.
- An audit of every write on `main` that is in the AC-25 rule 20 list. Refer to "AC-25 rule 20 audit".
- Tests on PostgreSQL 17 in testcontainers.
- `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft.

Out of scope / non-goals:
- The `access.changed` outbox event, `NOTIFY disclosure_changed` and the live hub (packet 026 and later).
- The project-link change (AC-15). No route on `main` changes the project link.
- The other gaps of the audit. Refer to "Follow-ups".
- Web changes. The web form already sends `team_id` only when the team differs. No answer changes.
- Database migrations. The runtime role already has `UPDATE` on `disclosure_revision` (revision `0004`).
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. Refer to "Follow-ups".

## Assumptions
- The quoted packet 025 design text (Decision 16 A) is the source of the design:
  1. When the request body sets `team_id`, `update_task()` runs `run_protected_write()` with `access_change=True`. The project, column and task locks follow in the DEC-29.4 order.
  2. When the team really changes, the same transaction calls `bump_disclosure_revision()`. A body that names the current team changes nothing and bumps nothing.
- The server knows the current team only after the first lock. Refer to "Decision log" for the lock mode of a body that names the current team.

## Proposed behavior / API
### Public interface
- No route, body, answer or header changes.
- `api/src/pm/modules/tasks/edit.py`: `update_task()` passes `access_change=True` when `team_id` is in the body, and calls `bump_disclosure_revision()` after the write when the team changes.

### Lock order (DEC-29.4)
A request body with `team_id`:
1. `disclosure_revision` `FOR UPDATE`. This is the first statement of the transaction. No `FOR SHARE` lock on this row comes before it, so there is no lock upgrade.
2. The fresh actor (no lock).
3. The project row `FOR SHARE`, for a project task.
4. When the team really changes: the four column locks of the new team board, in key order.
5. The task row `FOR NO KEY UPDATE`.
6. When the team really changes and every check passes: the task update, the activity events, then `UPDATE disclosure_revision SET value = value + 1`. The transaction already holds this row, so the update takes no new lock.

A request body without `team_id` keeps the packet 019 order with `disclosure_revision` `FOR SHARE`. It never increments the revision.

### Ordering with other writes (AC-28)
- A protected write holds `disclosure_revision` `FOR SHARE`. A team change that starts later waits for its commit. Then the team change reads the committed state.
- A protected write that starts while a team change holds the row waits for the commit of the team change. Then the write re-reads the actor and the task under the new team.
- For an operational task, a member of the old team who is not a member of the new team then gets `404`. This is the same answer as for a missing task (AC-17, POL-01).
- Two team changes, or a team change and another access change, never overlap.

### Inputs / outputs
- Inputs: unchanged. `PATCH /api/v1/tasks/{task_id}` with `If-Match` and the fields `title`, `description` and `team_id`.
- Outputs: unchanged. `200` with the detail, `409 revision_conflict` for a stale `If-Match`, `428 if_match_required`, `403`, `404` and `422 invalid_reference` keep their packet 019 behavior. The update has no `412` answer on `main`.
- The disclosure revision increments by one exactly when the update commits a new `team_id`. No refused or rolled-back update increments it.

### Examples
```text
PATCH /api/v1/tasks/<Platform task> {"team_id": "<Data>"}            If-Match: "1" -> 200, revision + 1
PATCH /api/v1/tasks/<Platform task> {"team_id": "<Platform>"}        If-Match: "1" -> 200, revision unchanged
PATCH /api/v1/tasks/<Platform task> {"title": "New"}                 If-Match: "1" -> 200, revision unchanged
PATCH /api/v1/tasks/<Platform task> {"team_id": "<retired Legacy>"}  If-Match: "1" -> 422, revision unchanged
```

## AC-25 rule 20 audit
The writes on `main` that change a trigger of the AC-25 rule 20 list, and the result:

| Trigger | Write on `main` | Bumps the revision |
|---|---|---|
| Responsible team of a task | `PATCH /api/v1/tasks/{task_id}` (`update_task`) | No before this packet. Yes after this packet |
| Project link of a task | No write (AC-15 not built) | Not applicable |
| Team membership add or remove | `POST` and `DELETE /api/v1/teams/{team_id}/memberships` (`memberships/service.py`) | Yes, `access_change=True` |
| Team retirement | `POST /api/v1/teams/{team_id}/retire` (`retire_team`) | Yes, `access_change=True` |
| Application role | `PATCH /api/v1/users/{user_id}` (`change_role`) | Yes, `access_change=True` |
| Suspension and its lifting | `POST /api/v1/users/{user_id}/suspend` and `/reactivate` | Yes, `access_change=True` |
| Application role | Operator command `admin-bootstrap` (`bootstrap_administrator`, outcome `promoted`) | No. Gap, refer to "Follow-ups" |
| Application role | Operator command `dev-seed` (`seed_roles`) | No. Gap, refer to "Follow-ups". Development stack only |
| Project access grants, project visibility, project owner | No write (project create only, with no grants) | Not applicable |
| Task or project archive and restore | No write | Not applicable |
| Custom fields and published text | Not built | Not applicable |

Some writes are not in the list and do not bump. They are project create, task create, task move, task reorder, assignee add and remove, team create and team rename. A new project or task is not a change of access state. A first sign-in creates a profile with the default role. This is not a role change.

## Acceptance criteria
- AC1: An update that changes the responsible team increments the disclosure revision by exactly one, in the transaction of the update. A failure after the write rolls back the task change and the increment together.
- AC2: An update without `team_id`, and an update whose `team_id` is the current team, do not increment the disclosure revision. A refused team change (`403`, `404`, `409`, `422`, `428`) does not increment it.
- AC3: An update with `team_id` takes `disclosure_revision` `FOR UPDATE` as its first statement, with no `FOR SHARE` lock on that row. The project, column and task locks follow in the DEC-29.4 order. An update without `team_id` keeps the `FOR SHARE` lock.
- AC4: A team change waits for a running protected write, also a write on another task, then succeeds. A protected write that starts during a team change waits for it. Then the server checks that write under the new team. No deadlock occurs.
- AC5: Take an operational task and a member of the old team who is not a member of the new team. After the change, this member cannot read the task. A write by that member that starts during or after the change gets the same `404` as for a missing task, and changes nothing.
- AC6: Every packet 019 answer of the update stays the same. This includes `409` for a stale `If-Match`, `428`, `422 invalid_reference` for a retired or unknown team and `404` for an invisible task. The packet 019 tests pass without change.
- AC7: The spec lists the result of the AC-25 rule 20 audit for every write on `main`. `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact: the change closes an ordering gap of AC-28. A write by an old-team member can no longer run against the old team while a team change commits. No new access. No answer changes.
- Input handling or injection risk: none. No new input. The statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The revision value is not in any answer.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No dependency changes.
- Availability: a request body with `team_id` holds the `disclosure_revision` row exclusively for the length of the update. Every other protected write waits for that time. ARCHITECTURE.md 4.5 accepts this trade-off for access changes (DEC-37.15). The web form sends `team_id` only for a real change.
- Security notes for reviewers and testers. Check these points:
  - `access_change` depends only on the body.
  - The increment comes after every check.
  - No lock on `disclosure_revision` comes before the `FOR UPDATE`.

## Edge cases
- A body with `team_id` equal to the current team: `200`, nothing changes, no increment. The row lock is still `FOR UPDATE`. Refer to "Decision log".
- A body with `team_id` and a stale `If-Match`: `409`, no increment.
- A body with a retired or unknown `team_id`: `422 invalid_reference`, no increment.
- An operational task and an actor who is not a member of the destination team: `403`, no increment.
- A body with `team_id` and a title: one task update, two activity events, one increment.
- A concurrent team change of the same task by two actors: the second waits for the first. Then its first read sees the new team, and its `If-Match` is stale: `409`, one increment in total.

## Test guidance
- AC1 -> `api/tests/test_task_team_access.py`: `test_team_change_bumps_once`, `test_team_change_rollback_keeps_revision`
- AC2 -> `test_no_bump_without_change` (no `team_id`, same team), `test_refused_team_change_no_bump` (`403`, `409`, `422`, `428`)
- AC3 -> `test_team_body_lock_order`, `test_text_edit_keeps_share_lock`
- AC4 -> `test_team_change_waits_for_write`, `test_write_waits_for_team_change`, `test_concurrent_team_changes`
- AC5 -> `test_old_member_loses_read`, `test_old_member_write_during_change`
- AC6 -> packet 019 `test_task_edit_api.py`, `test_task_edit_concurrency.py`, `test_task_edit_denials.py`, `test_write_inventory.py`
- AC7 -> review of the documents

## Follow-ups
- Operator command `admin-bootstrap`: a promotion (outcome `promoted`) changes a role without an increment and without the exclusive `disclosure_revision` lock. AC-25 rule 20 lists every role change. A later packet must make it an access change. Refer to "Questions for David" in the PR draft.
- Operator command `dev-seed`: the same gap for the synthetic users of the development stack. The same later packet can fix it.
- Packet 026: `bump_disclosure_revision()` becomes the `policy.bump_disclosure(tx)` of ARCHITECTURE.md 7.5. It then also writes `access.changed` and issues `NOTIFY disclosure_changed`. The team change gets these with no change in `edit.py`.
- ARCHITECTURE.md 4.5, "Write helper": record that a task update with `team_id` runs with `access_change=True` and increments the revision when the team changes.
- ARCHITECTURE.md 7.5: the "task scope" trigger now has an implementation for the team part. The test that enumerates every mutation of the list is not built yet.
- 07-decision-register: the packet 025 DEC docs packet records Decision 16 A.
- AC-15 (project link): the packet that builds the project-link change must also run with `access_change=True` and increment the revision.

## Decision log
- 2026-12-08: the access-change mode depends on the request body only. The current team is known only after the first lock. A later `FOR UPDATE` after a `FOR SHARE` lock is a lock upgrade, which DEC-29.4 forbids. This follows the packet 025 design text and the precedent of `users/service.py`, where a request that changes nothing also takes the exclusive lock.
- 2026-12-08: the increment comes after every check and after the task write. A refused update raises an error before it, so the transaction rolls back with no increment.
- 2026-12-08: no web change. The web form sends `team_id` only when the team differs, so the exclusive lock applies in practice only to a real team change.
