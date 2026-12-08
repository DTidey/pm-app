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
- Expected outcome:
  - A real team change runs in a transaction that takes `disclosure_revision` exclusively as its first lock. It increments the revision once in that transaction.
  - A same-team body and a body without `team_id` keep the shared lock.
  - Every answer of the update stays as packet 019 built it.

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
- `update_task()` in `api/src/pm/modules/tasks/edit.py`: the restart in the access-change mode and the increment.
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
- The design comes from Decision 16 A and from the brief of this packet:
  1. A body that sets another team runs as an access change. `disclosure_revision` is then the first lock, `FOR UPDATE`. The project, column and task locks follow in the DEC-29.4 order.
  2. When the team really changes, the same transaction calls `bump_disclosure_revision()`.
  3. A body that names the current team, or a body without `team_id`, keeps the `FOR SHARE` path and bumps nothing.
- The server knows the current team only after the first lock. DEC-29.4 forbids a lock upgrade. The update therefore restarts once in the access-change mode when the body names another team. Refer to "Decision log".

## Proposed behavior / API
### Public interface
- No route, body, answer or header changes.
- `api/src/pm/modules/tasks/edit.py`:
  - `update_task()` runs one attempt in the shared mode. When the body names another team, that attempt raises `_AccessChangeNeeded` before any other lock. The transaction rolls back and writes nothing.
  - `update_task()` then runs the whole update once more with `access_change=True`. It never restarts a second time.
  - `_update()` holds one attempt. In the access-change mode, it calls `bump_disclosure_revision()` after the write when the team changes.

### Lock order (DEC-29.4)
A body without `team_id`, or with the current team (one transaction):
1. `disclosure_revision` `FOR SHARE`.
2. The fresh actor (no lock), then the first read of the task (no lock).
3. The project row `FOR SHARE`, for a project task.
4. The task row `FOR NO KEY UPDATE`.
5. The checks and the write. No increment.

A body with another team (two transactions):
1. The shared attempt: `disclosure_revision` `FOR SHARE`, the fresh actor and the first read of the task. The read shows another team, so the attempt rolls back. It takes no other lock and writes nothing.
2. The restart: `disclosure_revision` `FOR UPDATE`. This is the first statement of the new transaction, so there is no lock upgrade.
3. The fresh actor (no lock), then the first read of the task again (no lock).
4. The project row `FOR SHARE`, for a project task.
5. When the team still differs: the four column locks of the new team board, in key order.
6. The task row `FOR NO KEY UPDATE`.
7. Every check again, including the `If-Match` check. When the team still differs: the task update, the activity events, then `UPDATE disclosure_revision SET value = value + 1`. The transaction already holds this row, so the update takes no new lock.
8. When a concurrent change already made the team equal to the body: the same-team path in this transaction. No increment.

The shared attempt can use the unlocked first read. Every team change holds `disclosure_revision` `FOR UPDATE`. So no team change can commit while the shared attempt holds the row `FOR SHARE`.

### Ordering with other writes (AC-28)
- A same-team body or a body without `team_id` holds `disclosure_revision` `FOR SHARE`. It does not wait for other protected writes, and they do not wait for it.
- A protected write holds `disclosure_revision` `FOR SHARE`. A team change waits for its commit at the start of the restart. Then the team change reads the committed state.
- A protected write that starts while a team change holds the row waits for the commit of the team change. Then the write re-reads the actor and the task under the new team.
- For an operational task, a member of the old team who is not a member of the new team then gets `404`. This is the same answer as for a missing task (AC-17, POL-01).
- Two team changes, or a team change and another access change, never overlap.
- A write can commit between the shared attempt and the restart. The restart then reads the task again and checks `If-Match` again. A changed detail revision gives `409` with the current detail.

### Inputs / outputs
- Inputs: unchanged. `PATCH /api/v1/tasks/{task_id}` with `If-Match` and the fields `title`, `description` and `team_id`.
- Outputs: unchanged. `200` with the detail, `409 revision_conflict` for a stale `If-Match`, `428 if_match_required`, `403`, `404` and `422 invalid_reference` keep their packet 019 behavior. The update has no `412` answer on `main`.
- The disclosure revision increments by one exactly when the update commits a new `team_id`. No refused or rolled-back update increments it.

### Examples
```text
PATCH /api/v1/tasks/<Platform task> {"team_id": "<Data>"}            If-Match: "1" -> 200, revision + 1 (restart)
PATCH /api/v1/tasks/<Platform task> {"team_id": "<Platform>"}        If-Match: "1" -> 200, revision unchanged (FOR SHARE)
PATCH /api/v1/tasks/<Platform task> {"title": "New"}                 If-Match: "1" -> 200, revision unchanged (FOR SHARE)
PATCH /api/v1/tasks/<Platform task> {"team_id": "<retired Legacy>"}  If-Match: "1" -> 422, revision unchanged (restart)
```

## AC-25 rule 20 audit
Every `insert`, `update` and `delete` in `api/src/pm` on `project_access_grant`, `team_membership`, `team`, the `user` role and state columns, and `task.team_id` or `task.project_id`, and the result.

API writes:

| Trigger | Write on `main` (file, function) | Bumps the revision |
|---|---|---|
| Responsible team of a task | `PATCH /api/v1/tasks/{task_id}`, `modules/tasks/edit.py`, `update_task` | No before this packet. Yes after this packet |
| Team membership add | `POST /api/v1/teams/{team_id}/memberships`, `modules/memberships/service.py`, `add_member` | Yes, `access_change=True` |
| Team membership remove | `DELETE /api/v1/teams/{team_id}/memberships/{user_id}`, `modules/memberships/service.py`, `remove_member` | Yes, `access_change=True` |
| Team retirement | `POST /api/v1/teams/{team_id}/retire`, `modules/teams/service.py`, `retire_team` | Yes, `access_change=True` |
| Application role | `PATCH /api/v1/users/{user_id}`, `modules/users/service.py`, `change_role` (through `auth/identity.py`, `set_role`) | Yes, `access_change=True` |
| Suspension and its lifting | `POST /api/v1/users/{user_id}/suspend` and `/reactivate`, `modules/users/service.py`, `suspend` and `reactivate` (through `auth/sessions.py`, `suspend_user` and `reactivate_user`) | Yes, `access_change=True` |

Operator writes. None of them takes the `disclosure_revision` lock or calls `bump_disclosure_revision()`. This packet does not change them:

| Trigger | Write on `main` (file, function) | Bumps the revision |
|---|---|---|
| Application role | `admin-bootstrap`: `auth/bootstrap.py`, `bootstrap_administrator` (outcome `promoted`, through `set_role`) | No. Gap |
| Application role | `dev-seed`: `operator/dev_seed.py`, `seed_roles` (through `set_role`) | No. Gap, development stack only |
| Project access grant add | `dev-seed`: `operator/access_fixture.py`, `_seed_grants` (user and team grants, also a missing grant on an existing project) | No. Gap, development stack only |
| Project access grant add | `dev-seed`: `operator/demo_fixture.py`, `_seed_projects` (team grants, also a missing grant on an existing project) | No. Gap, development stack only |
| Team membership add | `dev-seed`: `operator/access_fixture.py`, `_seed_teams` (restores a missing membership on an existing team) | No. Gap, development stack only |

Not built on `main`:
- the project link of a task (AC-15)
- grant removal, project visibility and owner changes
- task and project archive and restore
- custom fields and published text.

Writes that touch these tables but are not a trigger:
- `modules/teams/service.py`, `create_team` and `update_team`: a new team, and a name or description change.
- `operator/access_fixture.py`, `_seed_teams`: a new team, also a new retired team. An existing team keeps its `retired` value.
- `auth/identity.py`, `sign_in_profile` and `ensure_profile`: a new profile with the default role, or a name and email update. The role and state never change.
- `modules/tasks/service.py` `create_task`, `operator/demo_fixture.py` `_insert_task`: a new task with its team and project.
- `modules/tasks/service.py` `_apply_move`, `modules/tasks/reorder.py`, `modules/tasks/ranks.py` and `modules/tasks/assignees.py` `_touch`: workflow state, ranks and "last updated". They never change `team_id` or `project_id`.
- Project create (`modules/projects/service.py`, `create_project`, and both fixtures): a new project with its visibility and owner, and no grants through the API.

## Acceptance criteria
- AC1: An update that changes the responsible team increments the disclosure revision by exactly one, in the transaction of the update. A failure after the write rolls back the task change and the increment together. A team change that commits between the shared attempt and the restart gives one increment in total.
- AC2: An update without `team_id`, and an update whose `team_id` is the current team, do not increment the disclosure revision. A refused team change (`403`, `404`, `409`, `422`, `428`) does not increment it.
- AC3: An update without `team_id`, or with the current team, takes `disclosure_revision` `FOR SHARE` only, in one transaction. It does not wait for a concurrent protected write, and no protected write waits for it. An update with another team rolls back its shared attempt before any other lock. Then it restarts once with `disclosure_revision` `FOR UPDATE` first, and the project, column and task locks in the DEC-29.4 order.
- AC4: A team change waits for a running protected write, also a write on another task, then succeeds. A protected write that starts during a team change waits for it. Then the server checks that write under the new team. No deadlock occurs.
- AC5: Take an operational task and a member of the old team who is not a member of the new team. After the change, this member cannot read the task. A write by that member that starts during or after the change gets the same `404` as for a missing task, and changes nothing.
- AC6: Every packet 019 answer of the update stays the same. This includes `409` for a stale `If-Match`, `428`, `422 invalid_reference` for a retired or unknown team and `404` for an invisible task. The restart checks `If-Match` again. The packet 019 tests pass without change.
- AC7: The spec lists the result of the AC-25 rule 20 audit for every API and operator write on `main`. `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact: the change closes an ordering gap of AC-28. A write by an old-team member can no longer run against the old team while a team change commits. No new access. No answer changes.
- Input handling or injection risk: none. No new input. The statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The revision value is not in any answer.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No dependency changes.
- Availability: a real team change holds the `disclosure_revision` row exclusively for the length of the restart. Every other protected write waits for that time. ARCHITECTURE.md 4.5 accepts this trade-off for access changes (DEC-37.15). A same-team body takes the shared lock only.
- Security notes for reviewers and testers. Check these points:
  - The shared attempt raises before any lock after `disclosure_revision` and writes nothing.
  - The restart runs every check again, and it runs at most once.
  - The increment comes after every check.
  - No lock on `disclosure_revision` comes before the `FOR UPDATE` in the restart transaction.

## Edge cases
- A body with `team_id` equal to the current team: `200`, nothing changes, no increment, `FOR SHARE` only.
- A body with `team_id` and a stale `If-Match`: the restart gives `409`, no increment.
- A body with a retired or unknown `team_id`: the restart gives `422 invalid_reference`, no increment.
- An operational task and an actor who is not a member of the destination team: the restart gives `403`, no increment.
- An invisible task: the shared attempt gives `404` before any restart.
- A body with `team_id` and a title: one task update, two activity events, one increment.
- A team change of the same task that commits between the shared attempt and the restart:
  - The restart reads the new team. When it equals the body, the restart takes the same-team path.
  - The racing change also raised the detail revision. So an old `If-Match` gives `409`, and a current one gives `200` with no increment.
- A text edit that commits between the shared attempt and the restart: the restart gives `409`, no increment.
- Two concurrent team changes of one task: the second restart waits for the first. Then its `If-Match` is stale: `409`, one increment in total.

## Test guidance
- AC1 -> `api/tests/test_task_team_access.py`: `test_team_change_bumps_once`, `test_team_change_rollback_keeps_revision`, `test_restart_race`
- AC2 -> `test_no_bump_without_change` (no `team_id`, same team), `test_refused_team_change_no_bump` (`403`, `404`, `409`, `422`, `428`)
- AC3 -> `test_team_body_lock_order`, `test_text_edit_keeps_share_lock` (no `team_id`, same team), `test_same_team_does_not_block`
- AC4 -> `test_team_change_waits_for_write`, `test_write_waits_for_team_change`, `test_concurrent_team_changes`
- AC5 -> `test_old_member_loses_read`, `test_old_member_write_during_change`
- AC6 -> `test_restart_race` (`If-Match` again), packet 019 `test_task_edit_api.py`, `test_task_edit_concurrency.py`, `test_task_edit_denials.py`, `test_write_inventory.py`
- AC7 -> review of the documents

## Follow-ups
- Operator writes without an increment. A later packet must make each one an access change, or record why an operator write is outside AC-25 rule 20:
  - `admin-bootstrap`: `auth/bootstrap.py`, `bootstrap_administrator`, a role promotion
  - `dev-seed`: `operator/dev_seed.py`, `seed_roles`, role changes
  - `dev-seed`: `operator/access_fixture.py`, `_seed_grants`, project grant inserts
  - `dev-seed`: `operator/demo_fixture.py`, `_seed_projects`, project grant inserts
  - `dev-seed`: `operator/access_fixture.py`, `_seed_teams`, membership restores on existing teams.
- `modules/users/service.py`, `_write`: some requests change nothing. Examples are the same role, a suspension of a suspended user and a reactivation of an enabled user. They still take `disclosure_revision` `FOR UPDATE`. It bumps nothing. This packet does not change it.
- Packet 026: `bump_disclosure_revision()` becomes the `policy.bump_disclosure(tx)` of ARCHITECTURE.md 7.5. It then also writes `access.changed` and issues `NOTIFY disclosure_changed`. The team change gets these with no change in `edit.py`.
- ARCHITECTURE.md 4.5, "Write helper": record the restart of a task update with another team, with `access_change=True`, and the increment.
- ARCHITECTURE.md 7.5: the "task scope" trigger now has an implementation for the team part. The test that enumerates every mutation of the list is not built yet.
- 07-decision-register: the packet 025 DEC docs packet records Decision 16 A and the same-team rule of this packet.
- AC-15 (project link): the packet that builds the project-link change must also run as an access change and increment the revision.

## Decision log
- 2026-12-08 (round 1): the access-change mode depended on the request body only. Superseded in round 2.
- 2026-12-08 (round 2, review finding): David's brief keeps the `FOR SHARE` path for a same-team body. The update now runs a shared attempt first. When the first read shows another team, the attempt rolls back, and the update restarts once with `access_change=True`. There is no lock upgrade, and a same-team body never takes the exclusive lock.
- 2026-12-08: the shared attempt decides on the unlocked first read, before any other lock. A team change cannot commit while the attempt holds `disclosure_revision` `FOR SHARE`, so this read shows the committed team. The attempt therefore takes no project, column or task lock that it then gives back.
- 2026-12-08: the restart runs the whole update again, with every check. A change between the two transactions then gives the same answers as a change before the request.
- 2026-12-08: the increment comes after every check and after the task write. A refused update raises an error before it, so the transaction rolls back with no increment.
- 2026-12-08: no web change. The web form sends `team_id` only when the team differs.
