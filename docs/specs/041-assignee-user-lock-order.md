# Assignee add: lock the user rows in ID order (PM-40 A)

**Spec file:** `docs/specs/041-assignee-user-lock-order.md`  
**Spec slug:** assignee-user-lock-order  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-10

## Problem statement
- Packet 035 (PR #72) found a lock-order gap in the assignee add (`add_assignee()` in `api/src/pm/modules/tasks/assignees.py`).
- The add inserts one `task_assignment` row. The insert checks two foreign keys to `user`:
  - `user_id`, the assignee
  - `created_by`, the actor.
- PostgreSQL runs the two checks in constraint trigger order. Each check takes `FOR KEY SHARE` on its `user` row. So the two rows are not locked in ID order.
- ARCHITECTURE.md 4.5 (C, DEC-29.4), step 5, asks for "other rows ... in ID order within each table".
- David decided PM-40 A and PM-44 A on 2026-12-10. A separate small fix packet closes the gap. This is that packet.
- Packet 035 also left an open risk for `dev-seed` (Codex finding 3, round 4). The packet 038 tests keep only the first lock of each row and assert no modes. PM-44 A gives this follow-up to the same fix packet.
- Goal:
  - The assignee add locks the actor and the assignee `user` rows in ascending ID order, before the insert.
  - `dev-seed` runs through `LockRecorder`, with the modes and the upgrade check.
- Expected outcome: the full DEC-29.4 check of the assignee add passes. The API answer, the events and the notification do not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The assignee add takes its step 5 `user` locks in ID order. The `dev-seed` tests prove the modes and the absence of upgrades |
| N-002 | C (DEC-30.1) | 06-delivery-and-acceptance.md, GATE-I2 | Closes the one gap of the packet 035 lock-order evidence |
| AC-28 | C (DEC-37.3) | 03-access-control.md, section 2.8 | A concurrency test shows that an add and an operator command that locks the same `user` row are ordered at step 1 |
| TK-03, TK-03.P | C | 01-work-management.md | No change. The add keeps its rules, answer, events and notification |
| PM-40 A, PM-44 A | Decided by David, 2026-12-10 | Packet 035 spec, "Known gap: assignee add" and "Follow-ups" | This packet is the fix packet that they name |

AT mapping:
- AT-106 (C, AC-28): this packet adds lock-order evidence for the assignee add only. The AT-106 scenarios stay with their increments (DEC-45.15).

## Scope
In scope:
- The fix in `add_assignee()`: one `SELECT ... ORDER BY id FOR KEY SHARE` on the actor and the assignee `user` rows, right before the `task_assignment` insert.
- The full lock record of the assignee add in both ID orders of actor and assignee, and for an actor who assigns themself.
- A concurrency test with barriers and holds, not sleeps.
- `dev-seed`, the first seed and a restore run, through `LockRecorder`.
- A short note in the packet 035 spec and PR draft that this packet closes the gap.

Out of scope / non-goals:
- Migrations, other write paths, the live hub, the outbox, web code.
- Documents under `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. "Follow-ups" lists them.
- The packet 035 open risks other than the assignee add gap and the `dev-seed` modes.
- A change of `dev-seed` application code. The tests found no problem there.

## Assumptions
- The tests run on PostgreSQL 17 in testcontainers with the `pgrowlocks` recorder of packet 035.
- PostgreSQL locks the rows of `SELECT ... FOR KEY SHARE` in the order of the top-level `ORDER BY`.
- A foreign key check on a row that the transaction already holds `FOR KEY SHARE` takes no new lock.
- The runtime role has `UPDATE` on `"user"` (migration 0002). PostgreSQL needs it for a `FOR KEY SHARE` clause. No grant changes.

## Proposed behavior / API
### Public interface
- `api/src/pm/modules/tasks/assignees.py`:
  - new private helper `_lock_users(connection, user_ids)`. It runs `SELECT "user".id FROM "user" WHERE "user".id IN (...) ORDER BY "user".id FOR KEY SHARE`.
  - `_insert()` calls it with the actor and the assignee IDs, before the `task_assignment` insert. When the actor is the assignee, the set holds one ID, so it locks one row.
- No route, answer, status code, event, notification, migration or web change.

### Lock order of the assignee add
| Step | Lock | Mode |
|---|---|---|
| 1 | `disclosure_revision` | `FOR SHARE` |
| 2 | the project | `FOR SHARE` |
| 4 | the task | `FOR NO KEY UPDATE` |
| 5 | the actor and the assignee `user` rows, in one statement, in ascending ID order | `FOR KEY SHARE` |
| 6 | the outbox lock | advisory, exclusive |

- The insert, the `task` update, the activity row and the notification check foreign keys to rows that the transaction already holds. They take no new lock.
- An add that inserts nothing takes no `user` lock:
  - an ineligible person or an unknown user ID (`422`, rollback)
  - a person who is an assignee already (no change, no event).

### Assignee remove
- The remove path inserts no `task_assignment` row and does not call `_lock_users()`.
- The DELETE of the `task_assignment` row takes no lock on the referenced `user` rows.
- Its only `user` lock is the actor row, from the foreign key checks of the `task` update and the activity insert. One row has no order to fix. `test_assignee_remove` (packet 035) records it.

### Other `user` locks
- `FOR KEY SHARE` conflicts only with `FOR UPDATE`, a key change and a DELETE.
- Two writes take a `user` row in a stronger mode:
  - `lock_profiles()` (`FOR UPDATE`). Only the operator commands `admin-bootstrap` and `dev-seed` call it.
  - the user writes of `users/service.py` (`FOR NO KEY UPDATE`, a role change, a suspension or a reactivation). This mode does not conflict with `FOR KEY SHARE`.
- Both are access changes. They take `disclosure_revision` `FOR UPDATE` first, so they are ordered with every assignee add at step 1.

### `dev-seed`
- The recorder runs `dev_seed()` on the owner role, as the operator command does.
- First seed on an empty database: every profile, project, team and task is a new row of the transaction. The exact records:
  1. `disclosure_revision` `FOR UPDATE`
  3. the 14 demo column locks, in key order
  6. the outbox lock.
- Restore run, after the damage of the packet 038 restore test and two role changes. The exact records:
  1. `disclosure_revision` `FOR UPDATE`
  2. the 8 fixture projects `FOR KEY SHARE`, in ID order
  3. the 14 demo column locks, in key order
  5. the 4 synthetic profiles `FOR UPDATE`, then the 3 fixture teams `FOR KEY SHARE`, each in ID order
  6. the outbox lock.
- The role writes and the foreign key checks of the restored rows upgrade no lock.

## Acceptance criteria
- AC1: The assignee add locks the actor and assignee `user` rows in ascending ID order. The recorder shows them at step 5, `FOR KEY SHARE`, after the task row and before the outbox lock. This holds when the actor has the lower ID and when the actor has the higher ID. An actor who assigns themself locks one `user` row. The full DEC-29.4 check passes: the exact lock records, no upgrade and no statement with no fixed order.
- AC2: An assignee add that inserts no row takes no `user` lock. The cases are an ineligible person, an unknown user ID and a person who is an assignee already. The answers do not change: `422` and a rollback, or no change.
- AC3: Concurrency tests with barriers and holds, not sleeps, in both request orders:
  - Two assignee adds with opposite actor and assignee IDs meet at a barrier before their `user` locks. Both succeed. No database error reaches the retry check. Each task has its one new assignee.
  - An assignee add and `admin-bootstrap` of the assignee, which takes the assignee row `FOR UPDATE`. The second write waits for a lock, then runs. No database error reaches the retry check. The assignee is an assignee and an administrator, and the revision went up by one.
- AC4: `dev-seed` runs through `LockRecorder`, for the first seed and for a restore run. Each test compares the exact lock records with their first modes, as in "`dev-seed`". The full DEC-29.4 check passes, so no row lock is upgraded.
- AC5: The API answer, the events and the notification of the assignee add do not change. The existing assignee tests pass without change. No migration, route or web file changes.
- AC6: The packet 035 spec and PR draft say that packet 041 closes the gap. The lock inventory lists the new lock site. `CHANGELOG.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft describe the packet. The PR draft lists the docs sync under "Follow-ups".

## Security considerations
- Auth/authz impact: none. The authorization and eligibility checks run before the new lock, as before. The fix makes the add follow the DEC-29.4 order that protects AC-28 authority.
- Input handling or injection risk: none. The new statement is a SQLAlchemy Core `SELECT` with bound parameters. The IDs are the actor ID and the assignee ID. The assignee ID comes from the request body field `AssigneeAdd.user_id`. The schema checks that it is a UUID (round 3, Codex nit 3).
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The statement returns only IDs, and the code discards them.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: no grant changes. The runtime role already has `UPDATE` on `"user"`, which PostgreSQL needs for `FOR KEY SHARE`. The add takes the lock only after the eligibility check, so a `422` takes no `user` lock.

## Edge cases
- The actor assigns themself: the set holds one ID. One `user` row is locked.
- The assignee is an assignee already: no insert, so no `user` lock.
- An ineligible person or an unknown user ID: `422` before the lock.
- A concurrent add of the same person to the same task: the task row lock serialises the two adds at step 4. The second one finds the row and inserts nothing.
- A concurrent operator command on the assignee row: it waits for, or holds, `disclosure_revision` `FOR UPDATE` first.

## Test guidance
- AC1 -> `test_assignee_add` (3 cases: actor with the lower ID, actor with the higher ID, self)
- AC2 -> `test_assignee_add_without_insert_locks_no_user` (3 cases: ineligible, unknown, existing)
- AC3 -> `test_opposite_assignee_adds` (2 orders), `test_assignee_add_against_bootstrap` (2 orders). 5 runs in a row
- AC4 -> `test_dev_seed_seed_lock_modes`, `test_dev_seed_restore_lock_modes`
- AC5 -> the existing assignee tests (`test_task_assignees_api.py` and the notification and live tests), review of the diff
- AC6 -> `test_every_lock_site_is_listed`, `test_every_path_has_tests`, review of the documents
- Adversarial cases beyond the edge cases and the criteria (round 2, Codex finding 1): `test_assignee_add_operational_task`, `test_assignee_add_forbidden_actor_locks_no_user`, `test_assignee_add_failure_after_insert_releases_user_locks`. The test plan describes them

## Open risks
- The concurrency tests prove the absence of a deadlock for their interleavings only. The per-path order test is the general argument.
- The opposite adds took no conflicting locks before the fix either. `FOR KEY SHARE` locks do not conflict with each other. So the concurrency tests pass on `bc9727c` too. The recorder test is the evidence that fails before the fix.
- The recorder does not attribute each lock to a statement (Codex finding 1, round 2). So the test does not prove that one statement takes both `user` locks.
  - The `actor-higher-id` case catches a fix that locks only the actor.
  - The lock recorder is best effort. A further recorder pattern is not a blocker (David).
- These packet 035 open risks stay open:
  - the recorder suffix check
  - the concurrency hold
  - the static inventory limits
  - round 4 findings 1, 3, 4 and 5.

## Follow-ups
- Next docs sync:
  - ARCHITECTURE.md 4.5: record that the assignee add takes its step 5 `user` locks in ID order (packet 041). Possibly name the foreign key checks as step 5 locks.
  - 07-decision-register.md: record PM-40 A, PM-43 A and PM-44 A, and that packet 041 closes the gap.
  - 06-delivery-and-acceptance.md and `docs/reviews/gate-i2-evidence.md`: the N-002 Increment 2 evidence has no open gap.

## Decision log
- 2026-12-10: the lock goes into `_insert()`, right before the insert. Reason: only an add that inserts a row checks the foreign keys. A `422` or an existing assignee then takes no lock, as before.
- 2026-12-10: the mode is `FOR KEY SHARE`. Reason: the foreign key checks take this mode. A stronger mode conflicts with the role and suspension writes for no benefit.
- 2026-12-10: the helper stays in `assignees.py`. Reason: `pm.operator.locks.lock_existing_rows()` does the same, but a module service must not import the operator package.
- 2026-12-10: the `dev-seed` tests call `dev_seed()` in one transaction of the owner role. Reason: `main()` creates its own engine, which the recorder cannot attach to. The packet 038 tests already cover `main()`.
- 2026-12-10, round 2: three adversarial tests go beyond the edge cases (Codex finding 1). The edge cases stay as they are, so the two lists do not repeat each other.
- 2026-12-10, round 2: the bootstrap concurrency test waits for a backend that the first write blocks, through `pg_blocking_pids()` (Codex finding 2). Reason: the change is small and stays in the test file.
- 2026-12-10, round 2: `lock_support.py` does not change. The missing lock attribution is an open risk (Codex finding 1, David: the recorder is best effort).
