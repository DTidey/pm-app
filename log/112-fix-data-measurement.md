# Packet 112: Increment 3 fixture data and measurement

## 2026-12-25: Where the FIX-01 Increment 3 data lives

- DEC-50.2 makes the access fixture and the demo fixture the small profile until FIX-01 exists. Both live in `api/src/pm/operator/`.
- The Increment 3 data extends them in two new modules next to them: `increment3_data.py` (pure rows) and `increment3_fixture.py` (the writer). The writer needs the access and demo rows first.
- `dev-seed` does not call the writer. Reasons:
  - The e2e smoke test starts from the `dev-seed` state. Many specs count demo cards, columns and fields (for example `team-board-order.spec.ts`, `manual-m3-narrow.spec.ts`, `field-admin.spec.ts`). Extra fields, cards and comments change those counts.
  - Spec 065 does not ask for a `dev-seed` change. A later packet can wire it after the catalogue (I3-21) chooses its data.
- The PR draft names this choice for the approver.

## 2026-12-25: The N-021 people

- Packet 094 added the 21 people as a test helper with random UUIDv7 IDs. The brief says "do not duplicate, extend".
- The people move to `pm.operator.fields_people` with fixed IDs. `person_support.seed_people()` calls it, so the packet 094 tests keep one definition.
- The memberships stay. Person 1 is in Platform, Data and Legacy. The other odd people are in Platform.
- `created_by` is the person itself when the tests call it. It is the admin in the Increment 3 fixture.
- The Increment 3 fixture adds a separate suspended person. The 21 people stay enabled, so the AT-122 counts do not change.

## 2026-12-25: The values bypass ACT-01 value entries

- The fixture merges values into existing demo tasks with one `UPDATE` each. It writes no `task.custom_values_changed` entry and does not raise `detail_revision`.
- The values are the starting state of the fixture, as if the tasks were created with them. The demo fixture writes its tasks the same way.

## 2026-12-25: FIX-02 field data

- Spec 065 names 50 organisation task fields, 30 project fields on the largest board and one select field with 100 options. It names "skewed data and dense custom fields", without numbers.
- The densities are workload assumptions, as FIX-02 allows. Spec 112, "Generated field data", lists them.
- The dense Priority field has a value on every task, so the CF-10 conversion of it locks all 50,000 tasks. That is the case that spec 065 asks to measure.
- The values are JSON text in the `COPY`, as the activity details already are. The task `custom_values` column joins the task row, and `field_definition` loads after `project`.
- The generator version is 5. The pinned digest of seed 46 at divisor 10 changes.

## 2026-12-25: The measurement method

- The board reads go to the application in process through ASGI, as `measure live` does. A miss therefore cannot come from the network.
- The CF-10 part inserts a `field_change` row in `dispatched` with a made-up job ID and calls `run_execution()`. The job has no foreign key to the Procrastinate job, so no worker process is needed. The claim, the fencing check and the transaction are the production code.
- Round 2 replaces the probe target. Section "Round 2" gives the reason.
- The `EXISTS` case "no readable ID" pads the unreadable IDs with new random IDs up to 50,000. No ID matches, so PostgreSQL checks every ID.

## 2026-12-25: The full test run

- The first full `make test` had 2 failures:
  - `test_lock_inventory.py::test_every_lock_site_is_listed`: the four lock sites of `increment3_fixture.py` were not listed. They are now on the path "increment3 fixture", with tests in `test_increment3_fixture.py`. Spec 035 is not edited: no packet after 041 edited it, and the inventory test is the current list.
  - `test_import_boundary.py::test_contracts_kept`: the test removes `PYTHONPATH`, so `lint-imports` reads `pm` through the shared `.venv` of the main checkout. That code has no `fields_people.py` or `increment3_fixture.py`, so the two new ignores match nothing. `make lint` with this worktree on `PYTHONPATH` keeps all 4 contracts. In CI the package is this branch, so the test passes there.
- `make test` stops after pytest, so the web steps ran by hand afterwards.

## 2026-12-25: Round 2

Review of 9cb8c8e: changes requested.

- Lock mode (finding 1). The review says the job takes `FOR KEY SHARE`. That is not the case:
  - `with_for_update(key_share=True)` without `read=True` compiles to `FOR NO KEY UPDATE` in SQLAlchemy 2.1. A compile of the same statement shows it.
  - Spec 065 section g, step 7, names `FOR NO KEY UPDATE` too.
  - The step sampler of round 2 saw the job query with `FOR NO KEY UPDATE` in its text.
  - The test plan keeps the lock mode and gives this evidence.
- The review is right that round 1 did not prove the step list or the lock window. Round 2 adds read-only step timing:
  - `measure/cf10.py` samples `pg_stat_activity` and `pg_blocking_pids()` from a second connection every 20 ms.
  - The first try cut the query text at 120 characters before `FOR NO KEY UPDATE`, so it found no job. The check now uses `strpos()` on the whole text.
- Probe target. Round 1 used the highest ID and said "the last row that the job locks". Round 2 uses the lowest ID:
  - PostgreSQL applies ORDER BY before the locking clause, so the lock step locks the lowest ID first.
  - The value `UPDATE` locks every affected row again, so the target does not depend on that order after the `UPDATE` starts.
- Round 2 measured all numbers again on a fresh container, in one run.
- The probes run on the event loop of the job. The mapping of 50,000 rows holds that loop, so no probe started before 0.603 s. The test plan says so.
- FIX-01 (finding 2): a restored field ("Legacy reference") with the audit rows of the retire and restore routes. The bullet check found one more gap: differing manual orders. "Write the visitor guide" is now first on the Platform team board.
- The tool now refuses a database without the field data. It counts field notices and matching cards.
- It sorts the fields by display order and uses the reference date of the load for the date range.
- `dev-seed` stays unchanged. The PR draft asks David about it.

## 2026-12-25: Round 3

Review of 46b2f0c: approve with nits.

- The field definitions, the picker people, the suspended person and their memberships took the database clock. A field then looked older than its audit rows. All of them now take a time from the reference time.
- `seed_picker_people()` gets an optional `joined` time. The packet 094 tests do not pass it, so their rows keep the database time, as the access fixture users do.
- The test plan names the times that stay with the database clock, and why.
- The CF-10 probe figures are per-probe waits at fixed offsets, not a 95% value. The test plan says so. The numbers of round 2 stay. No new measurement run.
- The round 2 change of `__main__.py` printed no failure line, because one replacement did not match. Round 3 adds the line and a test for it.
