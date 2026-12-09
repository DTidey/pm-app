# Make the operator writes that change access an access change

**Spec file:** `docs/specs/038-operator-access-bump.md`  
**Spec slug:** operator-access-bump  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-09

## Problem statement
- AC-25 rule 20 (C) lists the changes that must increment the disclosure revision in the same transaction. The list includes these changes:
  - a change of a user's application role (AC-01, AC-16)
  - an added or removed team membership (AC-16)
  - an added or removed project access grant, named or team (AC-03, AC-12).
- AC-28 (C) and DEC-29.4 (C): an access change takes the `disclosure_revision` row exclusively, as the first lock. So the server orders it with every protected write and every other access change.
- Packet 036 (PR #62) audited every write on `main` against rule 20. It found that the operator commands write roles, memberships and grants with no `disclosure_revision` lock and no increment.
- David answered question PM-15 on 2026-12-09 with "A": every operator write that changes access is an access change under AC-25 rule 20.
- Expected outcome:
  - `admin-bootstrap` and `dev-seed` take `disclosure_revision` `FOR UPDATE` as the first statement of their transaction.
  - Each of the two commands increments the revision exactly once in that transaction when it changes access.
  - That increment also writes one `access.changed` outbox row, as for the API access changes (packet 026).
  - A run that changes no access does not increment the revision and writes no outbox row.
  - The locks of each command only go forward through the DEC-29.4 steps.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-25 rule 20 | C (DEC-31.4, DEC-33, DEC-37.3) | 03-access-control.md, section 2.4 | The operator role changes, membership inserts and grant inserts increment the disclosure revision in their transaction |
| AC-28 rules 1 to 5 | C (DEC-37.3) | 03-access-control.md, section 2.8 | The server orders an operator access change with every protected write and every other access change |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | `disclosure_revision` is the first lock, `FOR UPDATE` at once. There is no lock upgrade. The locks only go forward through the steps, and the outbox lock is the last one |
| ARCHITECTURE.md 6.4, `access.changed` | P, and C for AC-27 rule 14 | ARCHITECTURE.md | Each increment publishes `access.changed` through the outbox of packet 026. The `admin-bootstrap` event names the affected user. The `dev-seed` event names no ID, so it is an organisation-wide change. The event stays inside the server |
| JOB-04 | C | ARCHITECTURE.md 7.5 | The counter increments for the "roles", "membership" and "grants" triggers of the operator commands |
| AC-16, section 2.7 | C | 03-access-control.md | `admin-bootstrap` keeps every outcome, exit status and audit row. It adds the lock and the increment only |
| LOCAL-01 | C (DEC-06) | ARCHITECTURE.md | `dev-seed` keeps its roles, fixtures and output. It adds the lock and the increment only |
| PM-15 A | C (David's answer 2026-12-09, to be recorded in 07) | Packet 036 PR draft, "Questions for David", question 1 | The whole scope of this packet |

AT mapping:
- AT-106 (C, AC-28): this packet adds mechanism evidence only. No AT-106 scenario uses an operator command. By DEC-45.15, each AT-106 scenario is a gate of the increment that delivers its feature:
  - the project-link move: with the project-link packet (AC-15)
  - the bulk team change: Increment 3 acceptance
  - the owner-only RAG change: Increment 4 acceptance.
- N-002 (DEC-45.15): Increment 2 acceptance runs the lock-order tests for board column and task rows (packet 035). The operator lock-order test of this packet adds evidence for the operator commands. It does not replace packet 035.
- AT-78 (C, JOB-04): the revision part of the "roles", "membership" and "grants" triggers for the operator commands. There is no report or export yet, so the download refusal part is not tested here.
- AT-110 and AT-111 (C / P, AC-16): the existing `admin-bootstrap` tests pass without change. The test plan names the part of each test that the operator tests cover.

## Scope
In scope:
- `api/src/pm/policy/write.py`: a new helper `lock_disclosure_revision()` that holds the step 1 statement of `protected_write()`. `protected_write()` calls it. Its behaviour does not change.
- A new module `api/src/pm/operator/access_change.py` with the two operator transactions. Each one takes the lock, does the write, calls `bump_disclosure_revision()` when access changed, and calls `publish()` of packet 026 as the last step.
- `api/src/pm/operator/demo_fixture.py`: the new `lock_demo_columns()` takes every demo column lock in key order. `dev-seed` calls it before any `user` row lock. The demo task insert no longer takes column locks itself.
- `api/src/pm/operator/locks.py` (round 4): `lock_existing_rows()` locks the existing rows of one table `FOR KEY SHARE`, in ID order, in one statement. `lock_fixture_projects()` (`demo_fixture.py`) and `lock_fixture_teams()` (`access_fixture.py`) call it.
- `api/src/pm/operator/__main__.py`: `admin-bootstrap` and `dev-seed` call the new module.
- `api/src/pm/auth/bootstrap.py`: the outcome tells whether it changed access. `bootstrap_administrator()` also returns the profile as it was before the role change. `promote_administrator()` holds the bootstrap rules for a locked profile.
- `api/src/pm/auth/identity.py`: `ensure_profile()` splits into `insert_profile()` and `lock_profiles()`, so `dev-seed` can lock all synthetic profiles in ID order.
- `api/src/pm/operator/dev_seed.py`, `access_fixture.py` and `demo_fixture.py`: each step reports whether it changed access. The membership and grant inserts count their new rows with `RETURNING`.
- Tests on PostgreSQL 17 in testcontainers.
- `CHANGELOG.md`, `log/changelog-2026-12-09.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Changes to the outbox, `NOTIFY disclosure_changed`, notifications and the live hub. This packet only calls the helpers of packet 026, as the API access changes do.
- Live events for the demo rows (`column.changed` and `task.changed`). `dev-seed` runs only in development, and no API write path changes.
- `sessions-purge`. Refer to "Operator write inventory".
- Any user-facing route, any web change and any database migration. The operator commands use the migration (owner) role, which can already update `disclosure_revision`.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. Refer to "Follow-ups".

## Assumptions
- A new profile with the default Portfolio viewer role is not an access change. Packet 036 classified `sign_in_profile` and `ensure_profile` this way. So `dev-seed` does not increment the revision only because it creates the `viewer` profile.
- A new profile that gets another role in the same transaction is an access change. This applies to the `created` outcome of `admin-bootstrap` and to a new `owner` or `contributor` profile of `dev-seed`. The committed result is the same as a sign-in and a later role change, and that role change increments the revision.
- A new team, a new project and a new task are not access changes. Packet 036 classified the API writes `create_team`, `create_project` and `create_task` this way, and they do not increment the revision. The operator fixtures follow the same rule.
- A membership or a grant that the fixture inserts is an access change. This includes a membership of a new team and a grant of a new project. AC-25 rule 20 lists "adding a team membership" and "adding a project access grant" with no exception.

## Operator write inventory
Every write of the three operator commands, and the result after this packet.

| Command | Write (file, function) | Access change (AC-25 rule 20) | Lock and increment |
|---|---|---|---|
| `admin-bootstrap` | `auth/bootstrap.py`, `bootstrap_administrator`: outcome `created` (new profile, then `set_role` to Service administrator) | Yes, a role | `FOR UPDATE` first. One increment |
| `admin-bootstrap` | the same function: outcome `promoted` (`set_role` to Service administrator) | Yes, a role | `FOR UPDATE` first. One increment |
| `admin-bootstrap` | the same function: outcome `unchanged` (the profile is already an administrator). Audit row only | No | `FOR UPDATE` first. No increment |
| `admin-bootstrap` | the same function: outcome `refused_suspended`. Audit row only | No | `FOR UPDATE` first. No increment |
| `dev-seed` | `operator/dev_seed.py`, `seed_roles`: the `admin` user through `promote_administrator`, after `lock_profiles` | Yes for `created` and `promoted` | One `FOR UPDATE` for the whole `dev-seed` transaction, first |
| `dev-seed` | the same function: `set_role` for `owner`, `contributor` and `viewer` when the role differs | Yes, a role | The same lock |
| `dev-seed` | the same function: `insert_profile` creates a profile with the default role, and `write_audit` | No | The same lock |
| `dev-seed` | `operator/access_fixture.py`, `_seed_teams`: team insert | No | The same lock |
| `dev-seed` | the same function: membership insert, also a restore on an existing team | Yes, a membership | The same lock |
| `dev-seed` | `operator/access_fixture.py`, `_seed_projects`: project insert | No | The same lock |
| `dev-seed` | `operator/access_fixture.py`, `_seed_grants`: user and team grant inserts, also a restore on an existing project | Yes, a grant | The same lock |
| `dev-seed` | `operator/demo_fixture.py`, `_seed_projects`: project insert | No | The same lock |
| `dev-seed` | the same function: team grant insert, also a restore on an existing project | Yes, a grant | The same lock |
| `dev-seed` | `operator/demo_fixture.py`, `_insert_task`: task insert with its team and project, and activity rows. `lock_demo_columns` takes the column locks before | No | The same lock |
| `sessions-purge` | `auth/sessions.py`, `purge_sessions`: delete every session and login request | No | No lock. No increment |

`dev-seed` increments the revision once in total when one or more of its writes in the "Yes" rows inserts a row or changes a role. It never increments more than once.

## `access.changed` payloads
Each increment calls `bump_disclosure_revision(connection, events, change)` of packet 026. It adds one `access.changed` event with `change` and sends `NOTIFY disclosure_changed`. `publish()` writes the event to the outbox before the commit.

| Command | `change` | Reason |
|---|---|---|
| `admin-bootstrap`, `promoted` | `kind`: `admin_bootstrap`, `user_id`: the profile, `from_role`: the old role, `to_role`: `service_administrator` | The same keys as a role change through the API (`users/service.py`). `kind` is the audit action, as spec 026 requires |
| `admin-bootstrap`, `created` | The same, with `from_role`: `null` | No profile existed before the transaction |
| `dev-seed` | `kind`: `dev_seed` only | One run can change many roles, memberships and grants, but has one increment. The allowed keys hold one value each. So the event names no ID. ARCHITECTURE.md 6.4 calls this an organisation-wide change, for all users |

`unchanged`, `refused_suspended`, a refused issuer, a `dev-seed` run with no access change and a rolled-back run write no outbox row.

`sessions-purge` stays outside this packet:
- AC-25 rule 20 and JOB-04 do not list sessions.
- The command changes no role, state, membership or grant. Users sign in again with the same access.

## Proposed behavior / API
### Public interface
- `pm.policy.write.lock_disclosure_revision(connection, *, exclusive)`: `SELECT value FROM disclosure_revision FOR UPDATE` when `exclusive` is true, `FOR SHARE` when it is false. `protected_write()` calls it as step 1. This is the only lock statement for the row.
- `pm.operator.access_change.admin_bootstrap(connection, issuer, subject, operator_account)`: the `admin-bootstrap` transaction body. It returns the `BootstrapOutcome`.
- `pm.operator.access_change.dev_seed(connection, issuer, operator_account)`: the `dev-seed` transaction body. It returns the lines of output for each user, the fixture and the demo.
- `pm.operator.demo_fixture.lock_demo_columns(connection)`: the column locks of every demo task, in key order. The caller of `seed_demo_fixture()` takes them first.
- `BootstrapOutcome.changes_access`: true for `created` and `promoted`.
- `bootstrap_administrator()` returns the outcome and the profile before the role change. `promote_administrator()` holds its rules for a profile that the caller already locked.
- `pm.auth.identity.insert_profile()` inserts a missing profile and locks no existing row. `lock_profiles()` locks the named profiles in one `SELECT ... ORDER BY id FOR UPDATE`. `ensure_profile()` calls both and keeps its behaviour.
- `seed_roles()` returns its results and a flag for a changed role. `seed_fixture()` and `seed_demo()` return their message and a flag for a new membership or grant.
- `seed_access_fixture()` and `seed_demo_fixture()` return a third count: the new membership and grant rows.
- The CLI does not change: same commands, same arguments, same output, same exit status.

### Lock order (DEC-29.4)
The lists name every lock of each command, in run order, with its DEC-29.4 step. A row lock is a `FOR` clause or an `UPDATE` of an existing row. A foreign key check of an insert takes `FOR KEY SHARE` on the referenced row. Each command locks every referenced existing row explicitly at its own step, before that check. So the check finds the row already held and takes no new lock. The steps only go forward. Inside each step, the locks follow ID or key order (ARCHITECTURE.md 4.5, "in ID order within each table").

`admin-bootstrap` (one transaction):

| Order | Lock | Step | Order inside the step |
|---|---|---|---|
| 1 | `disclosure_revision` `FOR UPDATE`, the first statement (`lock_disclosure_revision()`) | 1 | One row |
| 2 | The new `user` row, when `insert_profile()` inserts it. Then the `user` row `FOR UPDATE` (`lock_profiles()`) | 5 | One row |
| 3 | The role update (`set_role()`, for `created` and `promoted`) and the new `admin_audit` row. The transaction already holds the `user` row | 5 | Held, no new lock |
| 4 | `UPDATE disclosure_revision` for the increment. The transaction already holds the row | 1 (held) | Held, no new lock |
| 5 | The outbox advisory lock in `publish()`, and the new outbox row. Only when an event exists | 6 | One key |

`dev-seed` (one transaction):

| Order | Lock | Step | Order inside the step |
|---|---|---|---|
| 1 | `disclosure_revision` `FOR UPDATE`, the first statement (`lock_disclosure_revision()`) | 1 | One row |
| 2 | The existing fixture `project` rows, of the access fixture and the demo fixture, `FOR KEY SHARE` in one statement (`lock_fixture_projects()`) | 2 | ID order |
| 3 | Every board column lock of the 10 demo tasks (`lock_demo_columns()`) | 3 | Key order. `lock_columns()` sorts the keys |
| 4 | `seed_roles()`: a new `user` row for each missing synthetic profile (`insert_profile()`, `ON CONFLICT DO NOTHING`). An existing row gets no lock | 5 | New rows only |
| 5 | `seed_roles()`: all 4 synthetic `user` rows in one `SELECT ... ORDER BY id FOR UPDATE` (`lock_profiles()`) | 5 | ID order. PostgreSQL locks the rows after the sort |
| 6 | `seed_roles()`: the role updates (`set_role()`, `promote_administrator()`) and the new audit rows. The transaction already holds the `user` rows | 5 | Held, no new lock |
| 7 | The existing fixture `team` rows `FOR KEY SHARE` in one statement (`lock_fixture_teams()`) | 5 | ID order |
| 8 | `seed_fixture()`: new `team`, `team_membership`, `project` and `project_access_grant` rows | 5 | New rows only |
| 9 | `seed_demo()`: new `project` and `project_access_grant` rows, then each new `task` row and its new `activity` rows | 5 | New rows only |
| 10 | `UPDATE disclosure_revision` for the increment. The row is already held | 1 (held) | Held, no new lock |
| 11 | The outbox advisory lock in `publish()`, and the new outbox row. Only when an event exists | 6 | One key |

Multi-row lock sets of the two commands:
- `dev-seed`, step 2: the existing rows among the 8 fixture projects, in ID order. On an empty database the statement finds no row and locks nothing.
- `dev-seed`, step 3: the 14 distinct column locks of the demo tasks (6 team board columns and 8 project board columns), in key order.
- `dev-seed`, step 5: the 4 synthetic `user` rows, in ID order. Then the existing rows among the 3 fixture teams, in ID order.
- No other set. `admin-bootstrap` locks one `user` row. No command locks a task row (step 4).

Lock modes:
- `FOR KEY SHARE` is enough for the `project` and `team` rows. No later statement of the command updates or deletes them. So there is no lock upgrade.
- The `user` rows need `FOR UPDATE`, because `set_role()` updates them later.

### Foreign key references
The table lists every insert or update of the operator commands with a foreign key to an existing `project`, `team` or `user` row. It names the explicit lock before each write.

| Write (function) | Foreign keys | Referenced existing rows | Explicit lock before the write |
|---|---|---|---|
| `admin_audit` insert (`write_audit()`, both commands) | `target_user_id` | The target `user` row | `lock_profiles()`, step 5, `FOR UPDATE` |
| `user` update (`set_role()`, both commands) | None. It updates the held row | The `user` row | `lock_profiles()`, step 5, `FOR UPDATE` |
| `team` insert (`_seed_teams()`) | `created_by`, `updated_by` | The synthetic `admin` row | `lock_profiles()`, step 5 |
| `team_membership` insert (`_seed_teams()`) | `team_id`, `user_id`, `created_by` | An existing fixture team, synthetic users | `lock_fixture_teams()`, step 5, and `lock_profiles()`, step 5 |
| `project` insert (`_seed_projects()` of both fixtures) | `owner_id`, `created_by`, `updated_by` | Synthetic users | `lock_profiles()`, step 5 |
| `project_access_grant` insert (`_seed_grants()`, demo `_seed_projects()`) | `project_id`, `user_id`, `team_id`, `created_by` | An existing fixture project, an existing fixture team, synthetic users | `lock_fixture_projects()`, step 2, `lock_fixture_teams()` and `lock_profiles()`, step 5 |
| `task` insert (`_insert_task()`) | `team_id`, `project_id`, `created_by`, `updated_by` | An existing fixture team and demo project, the synthetic `admin` row | `lock_fixture_teams()`, `lock_fixture_projects()` and `lock_profiles()` |
| `activity` insert (`record_task_activity()`) | `actor_id`, `task_id`, `project_id` | The synthetic `admin` row, an existing demo project. The task is a new row | `lock_profiles()` and `lock_fixture_projects()` |

A new row of this transaction needs no lock. Other transactions cannot see it before the commit. This applies to a team, project or task that the same run inserts and then references.

Notes:
- `_insert_task()` reads the bottom rank of each column under the locks of order 3.
- Sign-in updates `user` rows with `FOR NO KEY UPDATE`. That mode does not conflict with `FOR KEY SHARE`.
### Ordering with other writes (AC-28)
- A protected write holds `disclosure_revision` `FOR SHARE`. An operator command waits for its commit at step 1. Then the command reads the committed state.
- A protected write or an API access change that starts during an operator command waits for its commit. Then the write re-reads the actor under the new role, memberships and grants.
- Two operator commands never overlap. An operator command and an API access change never overlap.
- The operator engine sets no lock timeout. The command waits at step 1 until the lock is free. It takes no lock before the first statement, so it cannot take part in a deadlock there.
- `publish()` sets a 2-second `lock_timeout` for the outbox lock (ARCHITECTURE.md 6.2). The operator commands do not retry. When the outbox lock times out, the command rolls back as a whole and fails. The operator runs it again.

### Inputs / outputs
- Inputs: unchanged.
- Outputs: unchanged. The output lines and the exit status of each command stay as on `main`.
- The disclosure revision increments by one exactly when the command commits an access change. That commit also writes one `access.changed` outbox row. A failed or rolled-back command does neither.

### Examples
```text
admin-bootstrap --subject new-person             -> created, revision + 1, access.changed {kind: admin_bootstrap, from_role: null}
admin-bootstrap --subject existing-viewer        -> promoted, revision + 1, access.changed {kind: admin_bootstrap, from_role: portfolio_viewer}
admin-bootstrap --subject existing-administrator -> unchanged, revision unchanged, no outbox row
admin-bootstrap --subject suspended-person       -> refused_suspended (exit 1), revision unchanged, no outbox row
dev-seed (empty database)                        -> revision + 1, access.changed {kind: dev_seed}
dev-seed (second run)                            -> every line "unchanged", revision unchanged, no outbox row
dev-seed (one grant deleted before the run)      -> revision + 1, access.changed {kind: dev_seed}, the grant is back
```

## Acceptance criteria
- AC1: `admin-bootstrap` increments the disclosure revision by exactly one for the outcomes `created` and `promoted`, in its transaction. It writes exactly one `access.changed` outbox row with the payload of "`access.changed` payloads". It does not increment the revision or write an outbox row for `unchanged`, `refused_suspended` or a refused issuer.
- AC2: `dev-seed` increments the disclosure revision by exactly one when it changes a role, or inserts a membership or a grant. It then writes exactly one `access.changed` outbox row with `kind` `dev_seed`. A rerun that changes nothing does neither. A run that restores only the administrator role, another role, a deleted membership or a deleted grant does both once. A run that inserts only rows that are not access changes, for example a deleted demo task, does neither.
- AC3: `admin-bootstrap` and `dev-seed` take `disclosure_revision` `FOR UPDATE` as the first statement of their transaction. There is no `FOR SHARE` on the row before it. The explicit locks of each command only go forward through the DEC-29.4 steps, as "Lock order (DEC-29.4)" lists. Inside each step, the locks of one table or of the column locks follow ID or key order. This includes synthetic profiles with IDs in any order. `dev-seed` locks the existing fixture projects at step 2 and the existing fixture teams at step 5, before any write that references them. In `dev-seed`, the column locks (step 3) come before every `user` row lock (step 5). The outbox lock (step 6) is the last lock. `protected_write()` keeps its lock statements, through `lock_disclosure_revision()`.
- AC4: A failure after the increment rolls back the operator write, the increment and the `access.changed` row together.
- AC5: A concurrent protected write that holds `disclosure_revision` `FOR SHARE` makes each operator command wait. The command then succeeds and increments the revision once. A protected write that starts while an operator command holds the row waits for its commit. No deadlock occurs.
- AC6: The output, exit status, audit rows and data of `admin-bootstrap`, `dev-seed` and `sessions-purge` do not change. `sessions-purge` takes no `disclosure_revision` lock and does not increment the revision.
- AC7: The spec lists every operator write and its lock and increment rule. `CHANGELOG.md`, `log/changelog-2026-12-09.md`, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact: the change closes an AC-28 ordering gap. A protected write can no longer run against the old role, memberships or grants while an operator command commits a change. No new access. No answer changes.
- Input handling or injection risk: none. No new input. The statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none. The commands use the same migration role URL.
- Data exposure or privacy impact: none. The revision value is not in any answer or output line.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No dependency changes.
- Availability: an operator command holds the `disclosure_revision` row exclusively for its whole transaction. Every protected write waits for that time. `admin-bootstrap` is short. `dev-seed` runs only in development (LOCAL-01). ARCHITECTURE.md 4.5 accepts this wait for access changes (DEC-37.15).
- Security notes for reviewers and testers. Check these points:
  - The lock is the first statement of each operator transaction.
  - The increment comes after the writes, in the same transaction.
  - The `access.changed` payloads hold IDs, roles and the `kind` only. They never leave the server (AC-27 rule 14).
  - A run that changes no access does not increment.
  - The audit rows of `admin-bootstrap` and `dev-seed` do not change.

## Edge cases
- `admin-bootstrap` of an existing administrator: audit row `unchanged`, no increment, the lock is still taken.
- `admin-bootstrap` of a suspended profile: exit status 1, audit row `refused_suspended`, no increment.
- `admin-bootstrap` with another issuer: exit status 2 before any database statement. No lock, no increment.
- `dev-seed` outside development or with another issuer: exit status 1 or 2 before any database statement. No lock, no increment.
- `dev-seed` after a manual role change of `owner` to Portfolio viewer: the run restores the Contributor role and increments once.
- `dev-seed` after a manual role change of the seeded administrator only: the bootstrap outcome is `promoted`. The run restores the role and increments once.
- `dev-seed` after a deleted membership or grant: the run restores the row and increments once.
- `dev-seed` with a deleted demo task only: the run restores the task with its history and does not increment.

## Test guidance
- AC1 -> `api/tests/test_operator_access.py`: `test_bootstrap_bumps_once` (`created`, `promoted`), `test_bootstrap_no_bump` (`unchanged`, `refused_suspended`, other issuer)
- AC2 -> `test_dev_seed_bumps_once`, `test_dev_seed_rerun_no_bump`, `test_dev_seed_restore_bumps` (administrator role, owner role, membership, user grant, team grant, demo grant), `test_dev_seed_task_restore_no_bump`
- AC3 -> `test_operator_lock_first` (both commands), `test_operator_lock_order` (both commands), `test_dev_seed_user_locks_in_id_order`, `test_dev_seed_restore_lock_order`, `test_protected_write_lock_statements`
- AC4 -> `test_bootstrap_rollback_no_bump`, `test_dev_seed_rollback_no_bump`
- AC5 -> `test_operator_waits_for_write` (both commands), `test_write_waits_for_operator` (both commands), `test_operators_never_overlap`
- AC6 -> `test_sessions_purge_no_bump`, packet 007 `api/tests/test_operator.py`, packet 012 `api/tests/test_demo_fixture.py`
- AC7 -> review of the documents

## Open risks
- `write_audit()` (`api/src/pm/auth/bootstrap.py:70`) sends the entry to the `pm.audit` logger before the commit. A failure later in the transaction, for example in `publish()`, can then leave an off-host entry for a change that rolled back. The API writes of `teams/service.py`, `memberships/service.py` and `users/service.py` use the same pattern. This packet does not change `write_audit()`.

## Follow-ups
- Send the off-host audit entry after the commit, for every caller of `write_audit()`.
- 07-decision-register: record David's answer PM-15 A of 2026-12-09.
- ARCHITECTURE.md 4.5, "Lock order": record that the operator commands take `disclosure_revision` `FOR UPDATE` first, and that `dev-seed` takes the demo column locks before the `user` rows. Refer to "Lock order (DEC-29.4)".
- ARCHITECTURE.md 6.4 and spec 026, "Publishing writes": add the operator rows and the `dev_seed` payload of "`access.changed` payloads".
- Packet 028 (hub): an `access.changed` event with `kind` `dev_seed` names no ID. The hub must treat it as a change of the whole access state.
- ARCHITECTURE.md 7.5: the "roles", "membership" and "grants" triggers now have an operator implementation. The test that enumerates every mutation of the list is not built yet.

## Decision log
- 2026-12-09: the lock and the increment live in a new operator module, not in `bootstrap_administrator()`. `dev-seed` calls `bootstrap_administrator()` inside its own transaction. With an increment inside the function, one `dev-seed` run gives two increments.
- 2026-12-09: `lock_disclosure_revision()` comes out of `protected_write()`. The operator commands have no actor, so they cannot call `protected_write()`. The new helper keeps one lock statement for the row, not a second mechanism.
- 2026-12-09: each operator transaction takes `FOR UPDATE` before it knows whether it changes access. It cannot take `FOR SHARE` first and upgrade later (DEC-29.4). The users service of packet 018 does the same for a request that changes nothing.
- 2026-12-09: the membership and grant inserts use `RETURNING` to count new rows. The async `rowcount` is not reliable after `ON CONFLICT DO NOTHING` (packet 008 note in `_seed_teams`).
- 2026-12-09: the operator commands do not retry. `run_protected_write()` retries a deadlock or a lock timeout. The operator engine sets no lock timeout, and the first lock of the command cannot take part in a deadlock.
- 2026-12-09 (round 2, merge of packet 026): each increment passes a new `OutboxEvents` collector and a `change` payload, and the command calls `publish()` before the commit. This is the code path of `run_protected_write()`, without an actor. No second mechanism.
- 2026-12-09 (round 2): one `dev-seed` run has one increment, so it has one `access.changed` event. The allowed keys of the event hold one value each. So the event carries `kind` `dev_seed` only, and names no ID.
- 2026-12-09 (round 2, review finding): `dev-seed` took `user` row locks (step 5) before the demo column locks (step 3). The round 1 spec called this a safe exception. DEC-29.4 allows no exception. `dev-seed` now takes every demo column lock right after `disclosure_revision`, and `_insert_task()` no longer locks columns. The demo task IDs, teams, projects and states are fixed, so the column keys are known at the start.
- 2026-12-09 (round 2): `dev-seed` locks the columns of all 10 demo tasks, also on a rerun that inserts no task. An advisory lock changes no data, and `dev-seed` already holds `disclosure_revision` exclusively.
- 2026-12-09 (round 3, review finding): `seed_roles()` locked each synthetic `user` row in fixture order. Profiles from earlier sign-ins can have IDs in any order, so the step 5 locks were not in ID order. `seed_roles()` now inserts the missing profiles first, then locks all 4 rows in one `SELECT ... ORDER BY id FOR UPDATE`, then applies the roles.
- 2026-12-09 (round 3): `ensure_profile()` becomes `insert_profile()` and `lock_profiles()`, and keeps its behaviour. `bootstrap_administrator()` keeps its behaviour, and `promote_administrator()` holds its rules for a profile that the caller already locked. So `seed_roles()` and `admin-bootstrap` use one set of bootstrap rules, and one lock statement for `user` rows.
- 2026-12-09 (round 4, review finding): a restored grant, membership or demo task took `FOR KEY SHARE` on an existing project or team row through its foreign key. That happened at step 5, after the column locks. Project rows belong to step 2. `dev-seed` now locks the existing fixture projects at step 2 and the existing fixture teams at step 5, before any write that references them.
- 2026-12-09 (round 4): `lock_existing_rows()` takes the table as an argument, so the operator module needs no table import. The fixture modules hold the reviewed table imports of the import-linter contract. They call the helper with their fixed IDs.
