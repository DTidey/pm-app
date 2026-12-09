# Test Plan: operator-access-bump

Path: `docs/test-plans/038-operator-access-bump.md`

Spec: `docs/specs/038-operator-access-bump.md`

## What changed
- `api/src/pm/policy/write.py`: the new helper `lock_disclosure_revision()` holds the step 1 statement of `protected_write()`. `protected_write()` calls it.
- `api/src/pm/operator/access_change.py` (new): the `admin-bootstrap` and `dev-seed` transactions. Each one takes `disclosure_revision` `FOR UPDATE` first, writes, and calls `bump_disclosure_revision()` once when it changed access.
- `api/src/pm/operator/__main__.py`: the two commands call the new module.
- `api/src/pm/auth/bootstrap.py`: `BootstrapOutcome.changes_access`.
- `api/src/pm/operator/dev_seed.py`, `access_fixture.py` and `demo_fixture.py`: each step reports whether it changed a role, or inserted a membership or a grant.
- No route, answer, output line, exit status, web or migration change.

## How the tests run
- The tests run on PostgreSQL 17 in testcontainers (`make test`), in the identity database of the packet 007 tests.
- They run `python -m pm.operator` in-process with `main()`, with the migration (owner) URL. An async test runs `main()` in a thread, because `main()` calls `asyncio.run()`.
- The `statements` fixture records every SQL statement with the SQLAlchemy `before_cursor_execute` event on the `Engine` class.
- A concurrent protected write is a real `protected_write()` call for a Contributor profile in an open transaction. It holds `disclosure_revision` `FOR SHARE`.
- `_hold_first_bump()` patches `bump_disclosure_revision` in `access_change.py`. The first increment runs, then waits with its transaction open. So the command holds `disclosure_revision` `FOR UPDATE` and has written everything.
- `_wait_for_lock_wait()` waits until a backend of the test database waits for a lock (`pg_stat_activity`).
- The rollback tests call `admin_bootstrap()` and `dev_seed()` directly in a transaction, check the increment inside it, and raise.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_operator_access.py`: `test_bootstrap_bumps_once` (`created`, `promoted`), `test_bootstrap_no_bump` (`unchanged`, `refused_suspended`, other issuer) |
| AC2 | `api/tests/test_operator_access.py`: `test_dev_seed_bumps_once`, `test_dev_seed_rerun_no_bump`, `test_dev_seed_restore_bumps` (role, membership, user grant, team grant, demo grant), `test_dev_seed_task_restore_no_bump` |
| AC3 | `api/tests/test_operator_access.py`: `test_operator_lock_first` (both commands), `test_protected_write_lock_statements` (`FOR SHARE`, `FOR UPDATE`) |
| AC4 | `api/tests/test_operator_access.py`: `test_bootstrap_rollback_no_bump`, `test_dev_seed_rollback_no_bump` |
| AC5 | `api/tests/test_operator_access.py`: `test_operator_waits_for_write` (both commands), `test_write_waits_for_operator` (both commands), `test_operators_never_overlap` |
| AC6 | `api/tests/test_operator_access.py::test_sessions_purge_no_bump`. Packet 007 `api/tests/test_operator.py`, not changed. Packet 012 `api/tests/test_demo_fixture.py::test_seed_is_idempotent`, with the new grant count |
| AC7 | Review of the spec inventory, `CHANGELOG.md`, `log/changelog-2026-12-09.md` and the PR draft |

## Mapping to the acceptance tests in 06
- AT-106 (C, AC-28): `test_operator_waits_for_write`, `test_write_waits_for_operator` and `test_operators_never_overlap` add the operator access changes to the mechanism evidence. AT-106 as a whole stays an Increment 2 gate (DEC-37.9).
- AT-78 (C, JOB-04): `test_bootstrap_bumps_once`, `test_dev_seed_bumps_once` and `test_dev_seed_restore_bumps` cover the revision increment for the "roles", "membership" and "grants" triggers of the operator commands. No report or export exists yet, so the download refusal is not tested.
- AT-110 and AT-111 (C, AC-16): the packet 007 tests in `api/tests/test_operator.py` pass without change.

## Test-first evidence
- The new test file ran against `68e1719` with no code change. 16 of the 24 cases at that time failed:
  - both cases of `test_bootstrap_bumps_once`, `test_dev_seed_bumps_once` and the 5 cases of `test_dev_seed_restore_bumps`: no increment
  - both cases of `test_operator_lock_first`: the first statement was the profile insert
  - both cases of `test_operator_waits_for_write`: the command did not wait for the lock
  - the rollback tests and both cases of `test_write_waits_for_operator`: `pm.operator.access_change` did not exist.
- The other 8 cases passed before and after. They check behavior that must not change: no increment without an access change, the `protected_write()` statements and `sessions-purge`.
- `test_operators_never_overlap` came later, as the 25th case. It needs `pm.operator.access_change`, so it fails on `68e1719`.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_bootstrap_rollback_no_bump` and `test_dev_seed_rollback_no_bump`: the increment is visible inside the transaction. A failure after it rolls back the increment, the profiles and the fixture rows together.
2. `test_operators_never_overlap`: a second `admin-bootstrap` waits for the first one. It sees no uncommitted profile, then makes its own change. Each run increments once.
3. `test_dev_seed_task_restore_no_bump`: a restored demo task with its history is not an access change, as for task create in the API.
4. `test_dev_seed_restore_bumps` (role): a manual role change of `owner` is undone by the next run, with one increment. The restored state equals the seeded state.
5. `test_write_waits_for_operator`: a protected write that starts during the command reads the new role of its actor after the commit.
6. `test_operator_lock_first`: no statement of a command takes the row `FOR SHARE`. So there is no lock upgrade.

## Commands
```bash
uv run pytest api/tests/test_operator_access.py api/tests/test_operator.py api/tests/test_demo_fixture.py -q
make lint
make test
make security
make precommit
```
