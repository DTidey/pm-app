# Shorten the CF-10 job transaction

**Spec file:** `docs/specs/114-cf10-field-change-job.md`  
**Spec slug:** cf10-field-change-job  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-25

## Problem statement

- Packet 112 measured the CF-10 job on the FIX-02 scale fixture. A conversion over 50,000 tasks ran 7,958 ms from the start to the commit.
- Edits of the affected tasks wait for this whole window. The write target is 95% within 1,000 ms (C, 04 section 5, "Write response").
- The two long steps were the value `UPDATE` (4.06 s) and the activity entries (3.07 s). The lock step with the mapping took 0.56 s.
- Packet 112 did not find the cause of the slow `UPDATE`.
- David approved this follow-up. It must stay inside the one transaction.
- Goal:
  - Find the cause of each long step with query plans on a throwaway database.
  - Make the job transaction shorter without a change of what it does or of its outcome.
  - Measure again with `make measure-fields` and record the result against 1,000 ms.
- Affected area: `record_task_activities()` in `api/src/pm/modules/activity/service.py`, a new test file, and the packet documents.
- Expected outcome: a shorter lock window with the same values, activity entries, outbox rows and live event. A proposal for David for each further step that needs an index, a migration or a DEC.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-10 | C | `docs/requirements/01-work-management.md` | Not changed. One transaction, all old or all new values, no batching |
| CF-12, ACT-01 | C | `docs/requirements/01-work-management.md` | Not changed. One `task.custom_values_changed` entry for each changed task, with the same content. One statement writes all entries |
| Write response | C | `docs/requirements/04-non-functional-and-operations.md` section 5 | Measured again. The edit wait is shorter. The packet records pass or miss against 1,000 ms |
| ARCHITECTURE.md 5.2 | P | `docs/ARCHITECTURE.md` | Not changed. "At 50,000 tasks this takes seconds." The packet gives the measured time |
| DEC-29.4, spec 065 section g | C / New | `docs/requirements/07-decision-register.md`, `docs/specs/065-increment-3-design.md` | Not changed. The claim, the fencing check, the budget, the lock mode and the lock order stay |
| DEC-52.14 | C | `docs/requirements/07-decision-register.md` | Not changed. One grouped outbox event for the whole job |

## Scope

In scope:

- Plans with `EXPLAIN (ANALYZE, BUFFERS, WAL)` of the lock step, the value `UPDATE` and the activity entries, on a throwaway test container with FIX-02.
- Timings with each candidate cause isolated, in a transaction that rolls back.
- `record_task_activities()` writes all entries with one `INSERT ... SELECT` over `unnest()` of arrays.
- Tests that compare the new statement with the former form row by row, and tests of the job's activity content.
- `make measure-fields` before and after, on the same day and host.

Out of scope (stop and report, a decision for David):

- A migration, or a new, changed or dropped index.
- A change of the lock mode or the lock order.
- Batches or several transactions. CF-10 allows batching only after a measurement, and "all old or all new values" needs a DEC for any split.
- A new dependency. Any requirement, ADR or DEC change.

## Assumptions

- The measurement method of packet 112 applies without change. `api/tests/measure/cf10.py` does not change.
- The job runs `record_task_activities()` only. No other caller exists on main.
- SQLAlchemy serializes JSONB with `json.dumps` (no engine `json_serializer`). So details sent as `json.dumps` text and cast to `jsonb` store the same value.

## Design

### Cause (evidence in the test plan)

- Activity entries: psycopg `executemany` sent one single-row `INSERT` for each entry. That is 50,000 statements. The record of packet 112 called them "batches", which was not correct.
- Value `UPDATE`: it is already one set-based statement. Its time is the write of 50,000 new row versions and their index entries.
  - `custom_values` is in the GIN index `ix_task_custom_values`, so no update can be HOT. Every row version gets an entry in all five task indexes.
  - The GIN index costs about 1.1 s. Its pending-list clean-up runs inside the `UPDATE` and is about 0.7 s of that.
  - The three other btree indexes cost about 0.45 s.
  - Triggers: the task table has only the internal foreign key triggers. They do not fire for this `UPDATE`.
- Lock step: about 0.38 s on the server, for the row locks. The Python mapping takes 15 ms.
  - The server time (0.38 s) and the Python mapping (15 ms) leave about 0.2 s of the 0.56 to 0.59 s step unexplained.
  - That time is likely the transfer of 50,000 rows and the `list(...)` materialisation in `_apply_values()`.
  - This packet did not isolate or change that time. It did not measure whether it blocks the event loop of the worker.

### Change

- `record_task_activities()` builds one `INSERT INTO activity (...) SELECT` with `unnest()` of four arrays:
  - the IDs
  - the task IDs
  - the project IDs
  - the details as JSON text.
  - The actor, the action and the audience are bound once.
  - The IDs are UUIDv7 values from Python, in entry order, as before.
  - `occurred_at` keeps its default `now()`, so it is the time of the transaction, as before.
  - No entry: no statement, as before.
- The job keeps its steps and their order:
  1. the claim and the fencing check
  2. the locks of DEC-29.4
  3. the value `UPDATE` and the activity entries
  4. the definition and the outbox rows.
- The Python mapping, the value `UPDATE` and the lock step do not change. A mapping in SQL saves at most 15 ms and adds a second form of each mapping rule.

### Proposals for David (not made)

- The packet records each proposal with its measured gain in the test plan and in the PR draft. Each needs an index change, a migration or a DEC.

## Acceptance criteria

- AC1: `record_task_activities()` writes every entry with one `INSERT ... SELECT` statement. For the same entries it stores the same rows as the former `executemany` form: actor, action, audience, task, project, details and `occurred_at`. The IDs are UUIDv7 and rise in entry order. No entry sends no statement.
- AC2: The CF-10 job keeps its outcome and its protocol. The values and the activity content do not change. The outbox rows, the grouped event, the claim, the fencing check, the budget, the lock mode and the lock order do not change. The existing tests of packets 110, 112 and 113 pass unchanged.
- AC3: The test plan records the cause of each long step. It gives plan lines and numbers from `EXPLAIN (ANALYZE, BUFFERS, WAL)` and timings of each isolated candidate. The source is a throwaway test container with FIX-02, never `pm_app_dev` or `pm_app_demo`.
- AC4: The test plan records `make measure-fields` before and after on the same host: the job time, each step and the edit probe waits. It states pass or miss against 1,000 ms.
- AC5: Each further step that needs an index change, a migration or a DEC is a proposal with its measured gain. This packet does not make it.

## Security considerations

- Auth/authz impact: none. The job runs as the runtime role, which already has `INSERT` on `activity`.
- Input handling or injection risk: none. The statement has fixed text. All values are bound parameters.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The activity rows keep the same safe identifiers (ACT-01, CF-12). Long text records an edit without the text, as before.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the measurements and plans ran on throwaway test containers only.

## Edge cases

- A task with no project: the project ID array holds a SQL null for it.
- A mapping to empty: the details hold a JSON null `after`, as before.
- Long text: the details hold `"edited": true` and no text, as before.
- The same task in two entries: two rows, as before.

## Test guidance

- AC1 -> `test_same_rows_as_the_former_form`, `test_no_entry_writes_nothing`, `test_many_entries_one_statement`
- AC2 -> `test_job_entries_number_to_text`, `test_job_entries_project_single_to_multi`, `test_job_entries_removal_to_empty`, the unchanged tests of packets 110, 112 and 113, `test_lock_inventory.py`
- AC3 -> review of the plans and timings in the test plan
- AC4 -> review of the measurement record in the test plan
- AC5 -> review of the proposals in the test plan and the PR draft

## Decision log

- 2026-12-25: the activity entries change to one statement. They are the largest step that the packet can shorten inside its limits.
- 2026-12-25: the value `UPDATE` stays as it is. It is already one set-based statement. Its time is index maintenance and the write of the row versions. Only an index change shortens it.
- 2026-12-25: the mapping stays in Python. It takes 15 ms, and one form of each mapping rule is easier to keep correct.
- 2026-12-25: a larger `gin_pending_list_limit` for the job is not used. It moves the clean-up to a later writer, which can be a user edit, and slows GIN searches.
