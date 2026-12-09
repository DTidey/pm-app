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
  - A run that changes no access does not increment the revision.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-25 rule 20 | C (DEC-31.4, DEC-33, DEC-37.3) | 03-access-control.md, section 2.4 | The operator role changes, membership inserts and grant inserts increment the disclosure revision in their transaction |
| AC-28 rules 1 to 5 | C (DEC-37.3) | 03-access-control.md, section 2.8 | The server orders an operator access change with every protected write and every other access change |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | `disclosure_revision` is the first lock, `FOR UPDATE` at once. There is no lock upgrade |
| JOB-04 | C | ARCHITECTURE.md 7.5 | The counter increments for the "roles", "membership" and "grants" triggers of the operator commands |
| AC-16, section 2.7 | C | 03-access-control.md | `admin-bootstrap` keeps every outcome, exit status and audit row. It adds the lock and the increment only |
| LOCAL-01 | C (DEC-06) | ARCHITECTURE.md | `dev-seed` keeps its roles, fixtures and output. It adds the lock and the increment only |
| PM-15 A | C (David's answer 2026-12-09, to be recorded in 07) | Packet 036 PR draft, "Questions for David", question 1 | The whole scope of this packet |

AT mapping:
- AT-106 (C, AC-28): this packet adds the operator access changes to the AT-106 mechanism evidence. AT-106 as a whole still waits for Increment 2 acceptance (DEC-37.9).
- AT-78 (C, JOB-04): the revision part of the "roles", "membership" and "grants" triggers for the operator commands. There is no report or export yet, so the download refusal part is not tested here.
- AT-110 and AT-111 (C, AC-16): the existing `admin-bootstrap` tests pass without change.

## Scope
In scope:
- `api/src/pm/policy/write.py`: a new helper `lock_disclosure_revision()` that holds the step 1 statement of `protected_write()`. `protected_write()` calls it. Its behaviour does not change.
- A new module `api/src/pm/operator/access_change.py` with the two operator transactions. Each one takes the lock, does the write and calls `bump_disclosure_revision()` when access changed.
- `api/src/pm/operator/__main__.py`: `admin-bootstrap` and `dev-seed` call the new module.
- `api/src/pm/auth/bootstrap.py`: the outcome tells whether it changed access.
- `api/src/pm/operator/dev_seed.py`, `access_fixture.py` and `demo_fixture.py`: each step reports whether it changed access. The membership and grant inserts count their new rows with `RETURNING`.
- Tests on PostgreSQL 17 in testcontainers.
- `CHANGELOG.md`, `log/changelog-2026-12-09.md`, the test plan and the PR draft.

Out of scope / non-goals:
- The `access.changed` outbox event, `NOTIFY disclosure_changed`, notifications and the live hub (packet 026 and later).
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
| `dev-seed` | `operator/dev_seed.py`, `seed_roles`: the `admin` user through `bootstrap_administrator` | Yes for `created` and `promoted` | One `FOR UPDATE` for the whole `dev-seed` transaction, first |
| `dev-seed` | the same function: `set_role` for `owner`, `contributor` and `viewer` when the role differs | Yes, a role | The same lock |
| `dev-seed` | the same function: `ensure_profile` creates a profile with the default role, and `write_audit` | No | The same lock |
| `dev-seed` | `operator/access_fixture.py`, `_seed_teams`: team insert | No | The same lock |
| `dev-seed` | the same function: membership insert, also a restore on an existing team | Yes, a membership | The same lock |
| `dev-seed` | `operator/access_fixture.py`, `_seed_projects`: project insert | No | The same lock |
| `dev-seed` | `operator/access_fixture.py`, `_seed_grants`: user and team grant inserts, also a restore on an existing project | Yes, a grant | The same lock |
| `dev-seed` | `operator/demo_fixture.py`, `_seed_projects`: project insert | No | The same lock |
| `dev-seed` | the same function: team grant insert, also a restore on an existing project | Yes, a grant | The same lock |
| `dev-seed` | `operator/demo_fixture.py`, `_insert_task`: task insert with its team and project, column locks and activity rows | No | The same lock |
| `sessions-purge` | `auth/sessions.py`, `purge_sessions`: delete every session and login request | No | No lock. No increment |

`dev-seed` increments the revision once in total when one or more of its writes in the "Yes" rows inserts a row or changes a role. It never increments more than once.

`sessions-purge` stays outside this packet:
- AC-25 rule 20 and JOB-04 do not list sessions.
- The command changes no role, state, membership or grant. Users sign in again with the same access.

## Proposed behavior / API
### Public interface
- `pm.policy.write.lock_disclosure_revision(connection, *, exclusive)`: `SELECT value FROM disclosure_revision FOR UPDATE` when `exclusive` is true, `FOR SHARE` when it is false. `protected_write()` calls it as step 1. This is the only lock statement for the row.
- `pm.operator.access_change.admin_bootstrap(connection, issuer, subject, operator_account)`: the `admin-bootstrap` transaction body. It returns the `BootstrapOutcome`.
- `pm.operator.access_change.dev_seed(connection, issuer, operator_account)`: the `dev-seed` transaction body. It returns the lines of output for each user, the fixture and the demo.
- `BootstrapOutcome.changes_access`: true for `created` and `promoted`.
- `seed_roles()` returns its results and a flag for a changed role. `seed_fixture()` and `seed_demo()` return their message and a flag for a new membership or grant.
- `seed_access_fixture()` and `seed_demo_fixture()` return a third count: the new membership and grant rows.
- The CLI does not change: same commands, same arguments, same output, same exit status.

### Lock order (DEC-29.4)
`admin-bootstrap` (one transaction):
1. `disclosure_revision` `FOR UPDATE`, the first statement.
2. The profile insert, if necessary, and the `user` row `FOR UPDATE` (step 5, other rows).
3. The role update, if necessary, and the audit row.
4. `UPDATE disclosure_revision SET value = value + 1` for `created` and `promoted`. The transaction already holds the row, so the update takes no new lock.

`dev-seed` (one transaction):
1. `disclosure_revision` `FOR UPDATE`, the first statement.
2. `seed_roles()`, `seed_fixture()` and `seed_demo()`, as on `main`.
3. One `UPDATE disclosure_revision SET value = value + 1` when one step changed access.

`dev-seed` locks `user` rows in `seed_roles()` before the demo fixture takes column locks. This order was on `main` before this packet. It goes back from step 5 to step 3 of DEC-29.4. It cannot deadlock:
- Every transaction that takes column locks is a protected write. It holds `disclosure_revision` `FOR SHARE` first.
- `dev-seed` holds `disclosure_revision` `FOR UPDATE` for the whole transaction. So no protected write runs at the same time.
- Sign-in locks `user` rows, but it takes no other lock of the order.

### Ordering with other writes (AC-28)
- A protected write holds `disclosure_revision` `FOR SHARE`. An operator command waits for its commit at step 1. Then the command reads the committed state.
- A protected write or an API access change that starts during an operator command waits for its commit. Then the write re-reads the actor under the new role, memberships and grants.
- Two operator commands never overlap. An operator command and an API access change never overlap.
- The operator engine sets no lock timeout. The command waits until the lock is free. It does not retry, because it takes no lock before the first statement and a deadlock is not possible.

### Inputs / outputs
- Inputs: unchanged.
- Outputs: unchanged. The output lines and the exit status of each command stay as on `main`.
- The disclosure revision increments by one exactly when the command commits an access change. A failed or rolled-back command does not increment it.

### Examples
```text
admin-bootstrap --subject new-person             -> created, revision + 1
admin-bootstrap --subject existing-viewer        -> promoted, revision + 1
admin-bootstrap --subject existing-administrator -> unchanged, revision unchanged
admin-bootstrap --subject suspended-person       -> refused_suspended (exit 1), revision unchanged
dev-seed (empty database)                        -> revision + 1
dev-seed (second run)                            -> every line "unchanged", revision unchanged
dev-seed (one grant deleted before the run)      -> revision + 1, the grant is back
```

## Acceptance criteria
- AC1: `admin-bootstrap` increments the disclosure revision by exactly one for the outcomes `created` and `promoted`, in its transaction. It does not increment it for `unchanged`, `refused_suspended` or a refused issuer.
- AC2: `dev-seed` increments the disclosure revision by exactly one when it changes a role, or inserts a membership or a grant. A rerun that changes nothing does not increment it. A run that restores only a deleted membership or grant increments it by one. A run that inserts only rows that are not access changes, for example a deleted demo task, does not increment it.
- AC3: `admin-bootstrap` and `dev-seed` take `disclosure_revision` `FOR UPDATE` as the first statement of their transaction. There is no `FOR SHARE` on the row before it. `protected_write()` keeps its lock statements, through `lock_disclosure_revision()`.
- AC4: A failure after the increment rolls back the operator write and the increment together.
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
  - A run that changes no access does not increment.
  - The audit rows of `admin-bootstrap` and `dev-seed` do not change.

## Edge cases
- `admin-bootstrap` of an existing administrator: audit row `unchanged`, no increment, the lock is still taken.
- `admin-bootstrap` of a suspended profile: exit status 1, audit row `refused_suspended`, no increment.
- `admin-bootstrap` with another issuer: exit status 2 before any database statement. No lock, no increment.
- `dev-seed` outside development or with another issuer: exit status 1 or 2 before any database statement. No lock, no increment.
- `dev-seed` after a manual role change of `owner` to Portfolio viewer: the run restores the Contributor role and increments once.
- `dev-seed` after a deleted membership or grant: the run restores the row and increments once.
- `dev-seed` with a deleted demo task only: the run restores the task with its history and does not increment.

## Test guidance
- AC1 -> `api/tests/test_operator_access.py`: `test_bootstrap_bumps_once` (`created`, `promoted`), `test_bootstrap_no_bump` (`unchanged`, `refused_suspended`, other issuer)
- AC2 -> `test_dev_seed_bumps_once`, `test_dev_seed_rerun_no_bump`, `test_dev_seed_restore_bumps` (role, membership, user grant, team grant, demo grant), `test_dev_seed_task_restore_no_bump`
- AC3 -> `test_operator_lock_first` (both commands), `test_protected_write_lock_statements`
- AC4 -> `test_bootstrap_rollback_no_bump`, `test_dev_seed_rollback_no_bump`
- AC5 -> `test_operator_waits_for_write` (both commands), `test_write_waits_for_operator` (both commands), `test_operators_never_overlap`
- AC6 -> `test_sessions_purge_no_bump`, packet 007 `api/tests/test_operator.py`, packet 012 `api/tests/test_demo_fixture.py`
- AC7 -> review of the documents

## Follow-ups
- Packet 026: after it merges, each operator increment must also write `access.changed`. The two calls of `bump_disclosure_revision()` in `operator/access_change.py` change with the new signature. Hermes merges `main` into this branch and sends a short round for that.
- 07-decision-register: record David's answer PM-15 A of 2026-12-09.
- ARCHITECTURE.md 4.5, "Lock order": record that the operator commands take `disclosure_revision` `FOR UPDATE` first, and the `dev-seed` exception from step 5 back to step 3. Refer to "Lock order (DEC-29.4)".
- ARCHITECTURE.md 7.5: the "roles", "membership" and "grants" triggers now have an operator implementation. The test that enumerates every mutation of the list is not built yet.

## Decision log
- 2026-12-09: the lock and the increment live in a new operator module, not in `bootstrap_administrator()`. `dev-seed` calls `bootstrap_administrator()` inside its own transaction. An increment inside the function would give two increments in one `dev-seed` run.
- 2026-12-09: `lock_disclosure_revision()` comes out of `protected_write()`. The operator commands have no actor, so they cannot call `protected_write()`. The new helper keeps one lock statement for the row, not a second mechanism.
- 2026-12-09: each operator transaction takes `FOR UPDATE` before it knows whether it changes access. It cannot take `FOR SHARE` first and upgrade later (DEC-29.4). The users service of packet 018 does the same for a request that changes nothing.
- 2026-12-09: the membership and grant inserts use `RETURNING` to count new rows. The async `rowcount` is not reliable after `ON CONFLICT DO NOTHING` (packet 008 note in `_seed_teams`).
- 2026-12-09: the operator commands do not retry. `run_protected_write()` retries a deadlock or a lock timeout. The operator engine sets no lock timeout, and the first lock of the command cannot take part in a deadlock.
