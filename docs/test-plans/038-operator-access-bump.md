# Test Plan: operator-access-bump

Path: `docs/test-plans/038-operator-access-bump.md`

Spec: `docs/specs/038-operator-access-bump.md`

## What changed
- `api/src/pm/policy/write.py`: the new helper `lock_disclosure_revision()` holds the step 1 statement of `protected_write()`. `protected_write()` calls it.
- `api/src/pm/operator/access_change.py` (new): the `admin-bootstrap` and `dev-seed` transactions. Each one takes `disclosure_revision` `FOR UPDATE` first and writes. When it changed access, it calls `bump_disclosure_revision()` once with a new event collector and a `change` payload. Then it calls `publish()` of packet 026 as the last step.
- `api/src/pm/operator/demo_fixture.py`: `lock_demo_columns()` takes every demo column lock in key order. `dev-seed` calls it before any `user` row lock. The demo task insert no longer takes column locks.
- `api/src/pm/operator/__main__.py`: the two commands call the new module.
- `api/src/pm/auth/bootstrap.py`: `BootstrapOutcome.changes_access`. `bootstrap_administrator()` also returns the profile before the role change.
- `api/src/pm/operator/dev_seed.py`, `access_fixture.py` and `demo_fixture.py`: each step reports whether it changed a role, or inserted a membership or a grant.
- Round 2 merges `main` with packet 026 (PR #67).
- No route, answer, output line, exit status, web or migration change.

## How the tests run
- The tests run on PostgreSQL 17 in testcontainers (`make test`), in the identity database of the packet 007 tests.
- They run `python -m pm.operator` in-process with `main()`, with the migration (owner) URL. An async test runs `main()` in a thread, because `main()` calls `asyncio.run()`.
- The `statements` fixture records every SQL statement with the SQLAlchemy `before_cursor_execute` event on the `Engine` class.
- The `lock_steps` fixture uses the same event. It gives the DEC-29.4 step of every explicit lock statement, in run order:
  - step 1: a `FOR` clause on `disclosure_revision`
  - step 2: a `FOR` clause on `project`, or an `UPDATE` of it
  - step 3: `pg_advisory_xact_lock` with a column key
  - step 4: a `FOR` clause on `task`, or an `UPDATE` of it
  - step 5: every other `FOR` clause or `UPDATE`, for example on `user`
  - step 6: `pg_advisory_xact_lock` with the outbox key.
- The increment `UPDATE disclosure_revision` takes no new lock, so `lock_steps` leaves it out.
- Round 3: `lock_steps` also gives the key of each lock:
  - the advisory key for steps 3 and 6
  - the row IDs of a row lock, with the table name.
- For a `SELECT ... FOR` statement, the fixture runs the same `SELECT` again after the command, without the `FOR` clause. PostgreSQL locks the rows in the order that the statement returns them, after `ORDER BY`. So the IDs come back in lock order.
- `_first_locks()` keeps only the first lock of each key. A second statement on a held row, for example the role update, takes no new lock.
- The check: the steps only go forward. Inside one step and one table, the keys only go up. Python compares `uuid.UUID` values in the same order as the PostgreSQL `uuid` type.
- `test_dev_seed_user_locks_in_id_order` creates the 4 synthetic profiles before the seed, with IDs in the reverse of the fixture order.
- Round 4: `test_operator_lock_order` also checks the full sets. On an empty database, `dev-seed` takes all 14 column keys and no project or team lock. It also checks that the `user` lock statement holds `ORDER BY` on the ID and `FOR UPDATE`.
- Round 4: `test_dev_seed_restore_lock_order` runs `dev-seed` once. Then it deletes a membership, a user grant, a demo grant and a demo task, and runs `dev-seed` again. The second run must lock:
  - all 8 fixture projects at step 2, in ID order, before every column lock
  - all 14 column keys at step 3
  - the 4 synthetic users, then all 3 fixture teams, at step 5, in ID order
  - the team rows before the first insert of a membership, grant or task.
- The outbox has no foreign key, so `clean_identity` does not empty it. Each test reads only the outbox rows after the highest `pos` that it saw first. `_access_events()` also fails when a command writes any other event type.
- A concurrent protected write is a real `protected_write()` call for a Contributor profile in an open transaction. It holds `disclosure_revision` `FOR SHARE`.
- `_hold_first_bump()` patches `bump_disclosure_revision` in `access_change.py`. The first increment runs, then waits with its transaction open. At that point the command holds `disclosure_revision` `FOR UPDATE`, and it finished all its writes.
- `_wait_for_lock_wait()` waits until a backend of the test database waits for a lock (`pg_stat_activity`).
- The rollback tests call `admin_bootstrap()` and `dev_seed()` directly in a transaction. They check the increment and the outbox row inside it, and raise.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_operator_access.py`: `test_bootstrap_bumps_once` (`created`, `promoted`, with the exact `access.changed` payload), `test_bootstrap_no_bump` (`unchanged`, `refused_suspended`, other issuer, no outbox row) |
| AC2 | `api/tests/test_operator_access.py`: `test_dev_seed_bumps_once`, `test_dev_seed_rerun_no_bump`, `test_dev_seed_restore_bumps` (administrator role, owner role, membership, user grant, team grant, demo grant), `test_dev_seed_task_restore_no_bump`. Each case checks the revision and the `access.changed` rows |
| AC3 | `api/tests/test_operator_access.py`: `test_operator_lock_first` (both commands), `test_operator_lock_order` (both commands, steps and the order inside each step), `test_dev_seed_user_locks_in_id_order`, `test_dev_seed_restore_lock_order`, `test_protected_write_lock_statements` (`FOR SHARE`, `FOR UPDATE`) |
| AC4 | `api/tests/test_operator_access.py`: `test_bootstrap_rollback_no_bump`, `test_dev_seed_rollback_no_bump` |
| AC5 | `api/tests/test_operator_access.py`: `test_operator_waits_for_write` (both commands), `test_write_waits_for_operator` (both commands), `test_operators_never_overlap` |
| AC6 | `api/tests/test_operator_access.py::test_sessions_purge_no_bump`. Packet 007 `api/tests/test_operator.py`, not changed. Packet 012 `api/tests/test_demo_fixture.py::test_seed_is_idempotent`, with the new grant count and the column locks first |
| AC7 | Review of the spec inventory, the lock lists, the payloads, `CHANGELOG.md`, `log/changelog-2026-12-09.md` and the PR draft |

## Mapping to the acceptance tests in 06
- AT-106 (C, AC-28): `test_operator_waits_for_write`, `test_write_waits_for_operator` and `test_operators_never_overlap` are mechanism evidence only. No AT-106 scenario uses an operator command. By DEC-45.15, each AT-106 scenario is a gate of the increment that delivers its feature:
  - the project-link move: with the project-link packet (AC-15)
  - the bulk team change: Increment 3 acceptance
  - the owner-only RAG change: Increment 4 acceptance.
- N-002 (DEC-45.15): Increment 2 acceptance runs the lock-order tests for board column and task rows (packet 035). `test_operator_lock_order` adds the operator commands to this evidence. It does not replace packet 035.
- AT-78 (C, JOB-04): `test_bootstrap_bumps_once`, `test_dev_seed_bumps_once` and `test_dev_seed_restore_bumps` cover the revision increment for the "roles", "membership" and "grants" triggers of the operator commands. No report or export exists yet, so the download refusal is not tested.
- AT-110 (C / P, AC-16): the packet 007 tests in `api/tests/test_operator.py` pass without change. The operator tests of this packet cover these parts:
  - C part, the bootstrap makes an administrator: `test_bootstrap_bumps_once` (`created`) checks the increment and the `access.changed` row.
  - C part, a rerun changes no other user: `test_bootstrap_no_bump` (`unchanged`) checks that a rerun increments nothing.
  - P part, another issuer is refused: `test_bootstrap_no_bump` (other issuer) checks no lock, no increment and no outbox row.
- AT-111 (C / P, AC-16): the packet 007 tests pass without change. The operator tests of this packet cover these parts:
  - P part, the command refuses a suspended profile: `test_bootstrap_no_bump` (`refused_suspended`).
  - C part, the command restores administrator access for another person: `test_bootstrap_bumps_once` (`promoted`).
  - The suspension and the role downgrade are API writes. Packet 018 tests them.

## Test-first evidence
- Round 1: the new test file ran against `68e1719` with no code change. 16 of the 24 cases at that time failed:
  - both cases of `test_bootstrap_bumps_once`, `test_dev_seed_bumps_once` and the 5 cases of `test_dev_seed_restore_bumps`: no increment
  - both cases of `test_operator_lock_first`: the first statement was the profile insert
  - both cases of `test_operator_waits_for_write`: the command did not wait for the lock
  - the rollback tests and both cases of `test_write_waits_for_operator`: `pm.operator.access_change` did not exist.
- The other 8 cases passed before and after. They check behavior that must not change: no increment without an access change, the `protected_write()` statements and `sessions-purge`.
- `test_operators_never_overlap` came later, as the 25th case. It needs `pm.operator.access_change`, so it fails on `68e1719`.
- Round 2: on the merged branch, the round 1 operator code raised `TypeError` in both `bump_disclosure_revision()` calls.
- Round 2: `test_operator_lock_order` failed for `dev-seed` with the column locks after `seed_roles()`. The steps were `[1, 5, 5, 5, 5, 5, ...]` before the step 3 locks. It passes with the column locks first.

- Round 3: on `71a9e68`, `test_dev_seed_user_locks_in_id_order` failed. `seed_roles()` locked the 4 `user` rows in fixture order, so the IDs went down. It passes with `lock_profiles()`.

- Round 4: on `d0fb078`, `test_dev_seed_restore_lock_order` failed. The step 2 project locks were missing, because only the foreign key checks locked those rows. The stronger `test_operator_lock_order` passed there, because the column and `user` locks were already complete.
- Round 4: the harness replays each `SELECT ... FOR` after the command. So it also saw fixture projects that the same run inserted later. `_existing_rows()` now counts a project or team row only if it existed before the command.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_bootstrap_rollback_no_bump` and `test_dev_seed_rollback_no_bump`: the increment and the outbox row are visible inside the transaction. A failure after them rolls back the increment, the outbox row, the profiles and the fixture rows together.
2. `test_operators_never_overlap`: a second `admin-bootstrap` waits for the first one. It sees no uncommitted profile, then makes its own change. Each run increments once and writes one `access.changed` row.
3. `test_dev_seed_task_restore_no_bump`: a restored demo task with its history is not an access change, as for task create in the API.
4. `test_dev_seed_restore_bumps` (administrator role): only the seeded administrator changes. So the increment comes only from the bootstrap outcome `promoted`.
5. `test_dev_seed_restore_bumps` (owner role): the next run restores a manual role change of `owner`, with one increment. The restored state equals the seeded state.
6. `test_write_waits_for_operator`: a protected write that starts during the command reads the new role of its actor after the commit.
7. `test_operator_lock_first`: no statement of a command takes the row `FOR SHARE`. So there is no lock upgrade.
8. `test_operator_lock_order`: a `user` row lock before a column lock fails the test, and so does any lock after the outbox lock.
9. `test_dev_seed_user_locks_in_id_order`: synthetic profiles from earlier sign-ins have IDs in the reverse of the fixture order. The seed still locks them in ID order, gives the same results and increments once.
10. The seed and restore tests compare the payload with the literal `{"kind": "dev_seed"}`, not with the constant of the code under test.
11. `test_dev_seed_restore_lock_order`: a restore run references existing projects and teams. The command must lock their rows at their own step, not through the foreign key check of the insert.

## Commands
```bash
uv run pytest api/tests/test_operator_access.py api/tests/test_operator.py api/tests/test_demo_fixture.py -q
make lint
make test
make security
make precommit
```
