# Test Plan: cf10-field-change-job

**Spec:** `docs/specs/114-cf10-field-change-job.md`

## What changed

- `api/src/pm/modules/activity/service.py`: `record_task_activities()` writes all entries with one `INSERT ... SELECT` over `unnest()`. Before, psycopg `executemany` sent one single-row `INSERT` for each entry.
- `api/tests/test_field_change_activity.py`: the new tests of this packet.
- No other code changes. The job steps, their order and the measurement tool stay as they are.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-58 | One transaction changes every value. Each changed task gets one entry with the same content as before | `test_job_entries_number_to_text`, `test_job_entries_project_single_to_multi`, `test_job_entries_removal_to_empty`. Packet 110 maps AT-58 to `test_at58_conversions_keep_values`, `test_at58_single_to_multi_select`, `test_at58_other_changes_rejected`, `test_at58_option_removal_maps_to_target`, `test_multi_select_removal`, `test_option_removal_requests` and `test_adversarial_edit_while_waiting` |
| AT-60 | Each changed task gets one entry with the before and after values. Long text records an edit without the text | `test_job_entries_removal_to_empty`, `test_job_entries_number_to_text`, `test_same_rows_as_the_former_form` (long text form). Packet 110 maps AT-60 to `test_at58_option_removal_maps_to_target` and `test_at58_conversions_keep_values` |
| AT-120 | The CF-10 job obeys LIF-03 as before | `test_lif03_archived_project_while_waiting`, `test_authority` (packet 110) |

## Acceptance criteria coverage

| AC | Tests or evidence |
|---|---|
| AC1 | `test_same_rows_as_the_former_form`, `test_no_entry_writes_nothing`, `test_many_entries_one_statement` |
| AC2 | `test_job_entries_number_to_text`, `test_job_entries_project_single_to_multi`, `test_job_entries_removal_to_empty`, the unchanged tests of packets 110, 112 and 113, `test_lock_inventory.py` |
| AC3 | "Cause: plans and isolated timings" below |
| AC4 | "Measurement record" below |
| AC5 | "Proposals for David" below |

## Tests

- `test_same_rows_as_the_former_form`: the same four entries go through the former `executemany` form and through the new statement, each in a transaction that rolls back.
  - The rows match in actor, action, audience, task, project, details and `occurred_at = now()`.
  - The IDs are UUIDv7 and rise in entry order.
  - The former form is one `executemany` call. The new form is one `INSERT ... SELECT` with `unnest`.
- `test_job_entries_number_to_text`: an organisation number field with 12 and 0.5 becomes text. Each entry holds `scope_project_id` null and the exact numeric text before and after.

## Adversarial cases

- `test_same_rows_as_the_former_form`: the details hold unicode, double quotes, a backslash, a JSON null, a list, a fraction, a large negative integer and the long text form. One entry has no project. One task has two entries.
- `test_no_entry_writes_nothing`: no entry sends no statement.
- `test_many_entries_one_statement`: 2,500 entries are one statement, not an `executemany` call, and every row is there once, in order.
- `test_job_entries_project_single_to_multi`: a project field keeps its project as the scope. The entry holds the option before and the list after.
- `test_job_entries_removal_to_empty`: a multi-select removal to empty records a JSON null after, not a missing key and not an empty list. A value with another option records the shorter list.

Run against the `service.py` of main (`db2de8c`), only the statement-shape asserts of the first and third tests fail. The row equality and the three job content tests pass on both. So the stored content does not change.

- The row equality of `test_same_rows_as_the_former_form` is the AC1 evidence.
- The three `test_job_entries_*` tests are regression guards. They pass on main and on this packet, so they do not tell the two forms apart.

## Cause: plans and isolated timings

### Method

- A new PostgreSQL 17.12 test container with TLS, at Alembic head `0015`, with FIX-02 at full size (seed 46). It never used `pm_app_dev` or `pm_app_demo`.
- A lab script replayed the job steps with the production functions on the owner role:
  - the lock step of `_apply_values()`, the mapping, `_update_values()` and `_record()`
  - the conversion of Priority, single-select to multi-select, on 50,000 tasks.
- Each scenario ran after a `CHECKPOINT`, in a transaction that rolled back. A `VACUUM (ANALYZE)` of `task` and `activity` followed it.
- `auto_explain` logged each plan with `ANALYZE`, `BUFFERS`, `WAL`, timing and triggers. The timings in the isolation table come from runs without `auto_explain`.
- Table facts: 50,000 tasks, 1,273 bytes for each row on average. `custom_values` holds 16.1 keys and 791 bytes on average, 6,125 bytes at most. The task table has only the internal foreign key triggers.

### Plan lines

Lock step, `SELECT ... ORDER BY id FOR NO KEY UPDATE`, 420 ms:

- `LockRows (actual time=0.030..380.713 rows=50000)`, `WAL: records=50000 fpi=7137 bytes=58022549`
- `Index Scan using task_pkey on task (actual time=0.024..83.955 rows=50000)`, `Filter: (custom_values ? 'f_81z509'::text)`

Value `UPDATE` over `unnest()`, 2,910 ms:

- `Update on task (actual time=2909.807..2909.810)`, `Buffers: shared hit=1918204 read=8883 dirtied=18030 written=16955`
- `WAL: records=673000 fpi=5436 bytes=170856472`. That is 13.5 WAL records for each row.
- `Merge Join (actual time=17.886..229.811 rows=50000)`, with `Sort Method: external merge Disk: 4560kB` on the `unnest()` side.
- So the join takes 230 ms. The `Update` node itself takes about 2,680 ms: the new row versions and their index entries.

Activity entries before this packet:

- 50,000 plans of `INSERT INTO activity (...) VALUES ($1::UUID, ..., $7::JSONB)`, one row each. Their sum was 4,330 ms with the instrumentation.
- Each plan held three foreign key triggers (`activity_actor_id_fkey`, `activity_task_id_fkey`, `activity_project_id_fkey`) and about 3 WAL records.

Activity entries after this packet, one statement:

- `Insert on activity (actual time=285.177..285.178)`, `WAL: records=150382 fpi=2001 bytes=33603784`
- `ProjectSet (actual time=0.004..6.792 rows=50000)`
- `Trigger for constraint activity_actor_id_fkey: time=760.530 calls=50000`, `activity_task_id_fkey: time=945.479`, `activity_project_id_fkey: time=632.792`. The instrumentation inflates these trigger times. Without it, the triggers cost about 0.5 s (next table).

### Isolated candidates

Each row removes one candidate inside the rolled-back transaction. The times are seconds.

| Scenario | Lock step | Value `UPDATE` | Activity, former form | WAL MB |
|---|---|---|---|---|
| Base (5 runs) | 0.48 to 0.64 | 2.77 to 2.91 | 3.41 to 3.63 | 256.7 |
| No GIN index `ix_task_custom_values` (2 runs) | 0.49, 0.54 | 1.67, 1.75 | 3.40, 3.41 | 189.2 |
| GIN `fastupdate = off` (2 runs) | 0.49, 0.53 | 5.11, 4.97 | 3.58, 3.42 | 363.9 |
| `gin_pending_list_limit = 256MB` | 0.48 | 2.11 | 3.48 | 211.1 |
| No task index but the primary key (2 runs) | 1.63, 0.57 | 2.76, 1.30 | 3.98, 3.41 | 169.1 |
| No foreign key triggers (`session_replication_role = replica`) | 0.53 | 2.82 | 2.38 | 256.5 |
| No activity index `ix_activity_task` | 0.53 | 2.84 | 3.25 | 244.5 |

| Scenario, after this packet | Lock step | Value `UPDATE` | Activity, one statement | WAL MB |
|---|---|---|---|---|
| Base (2 runs) | 0.53, 0.55 | 2.84, 2.85 | 1.93, 2.03 | 256.7 |
| No foreign key triggers | 0.52 | 2.76 | 1.42 | 256.5 |

- The first run without the task indexes saw a load spike: its lock step took 1.63 s against about 0.5 s in every other run. Its value `UPDATE` (2.76 s) is also affected by the load. The second run is the clean value.
- One run without the two board btrees took 6.26 s for the `UPDATE` and 6.43 s for the activity under a load spike. The table leaves it out. The run without all task indexes but the primary key covers these btrees.
- The Python mapping took 15 to 20 ms in every run.

### Cause

- Activity entries: one statement for each entry. psycopg `executemany` sent 50,000 single-row statements. The record of packet 112 called them batches, which was not correct. The packet 112 sampler shows it too: a new `INSERT` start every 21 to 46 ms.
- Value `UPDATE`: index maintenance and the write of 50,000 new row versions.
  - `custom_values` is in the GIN index, so no update of it can be HOT. Every new row version needs an entry in all five task indexes.
  - The GIN index costs about 1.1 s (2.84 to 1.7 s). Its pending-list clean-up inside the `UPDATE` is about 0.7 s of that. `fastupdate = off` costs 2.2 s more.
  - The three other btree indexes cost about 0.45 s (1.7 to 1.3 s). This is an inference from two runs without the GIN index (1.67 s and 1.30 s), not an isolated measurement.
  - The heap write, WAL and the join are the remaining 1.3 s.
  - Triggers: none fire for this `UPDATE`. Row width and TOAST: the rows are 1.3 KB on average, so few values reach TOAST. No run isolated TOAST.
- Lock step: 380 ms of row locks on the server (58 MB of WAL after a checkpoint) and the transfer of 50,000 rows. Spec 065 section g, step 7 requires this step.
  - The server time (0.38 s) and the Python mapping (15 ms) leave about 0.2 s of the 0.56 to 0.59 s step unexplained.
  - That time is likely the transfer of 50,000 rows and the `list(...)` materialisation in `_apply_values()`.
  - This packet did not isolate or change that time. It did not measure whether it blocks the event loop of the worker.
- Foreign key checks of the activity rows: about 0.5 s with the new statement.

## Measurement record

### Method

- The same method as packet 112: `make measure-fields` with the default sample sizes.
- A new PostgreSQL 17.12 test container with TLS, FIX-02 at full size, seed 46.
- CF-10: the conversion of Priority on 50,000 tasks through `run_execution()`, with six edit probes and the 20 ms sampler.
- Before: main at `db2de8c`, from a copy of its `api/` tree with the same venv, at 12:20 UTC.
- After: this packet with `make measure-fields` in the worktree, at 12:30 UTC.
- Host `pvectaidev`: 6 CPUs, Python 3.14.11. Other packets ran on the same host at the same time.
- Load average (1, 5 and 15 minutes): 2.60, 2.07 and 1.68 after the before run. 2.15, 2.02 and 1.68 before the after run. 1.84, 1.95 and 1.68 after it.

### CF-10 job (target for edits: 95% within 1,000 ms, C, 04 section 5)

| Value | Packet 112 record | Before | After |
|---|---|---|---|
| Job time, start to commit (ms) | 7,958 | 7,964 | 6,309 |
| Outcome | `done` | `done` | `done` |

Steps on the database clock (start in seconds after the job start, duration in seconds):

| Step | Before start | Before duration | After start | After duration |
|---|---|---|---|---|
| Lock step and mapping | 0.042 | 0.59 | 0.040 | 0.59 |
| Value `UPDATE` | 0.630 | 3.99 | 0.628 | 4.18 |
| Activity entries | 4.622 | 3.12 | 4.809 | 1.27 |
| Definition update, outbox rows | 7.738 | 0.19 | 6.076 | 0.20 |
| `COMMIT` | 7.932 | - | 6.274 | - |

- Before: the sampler saw 117 different `INSERT INTO activity ... VALUES` starts between 4.622 and 7.683 seconds. After: one `INSERT INTO activity ... SELECT`.
- The `UPDATE` takes longer in the measurement than in the lab (4 s against 2.8 s). The measurement runs probes, the sampler and the job on one event loop. The lab ran a `VACUUM` and a `CHECKPOINT` before each scenario, and the measurement does not. The packet did not examine this difference further.
- So the measured value `UPDATE` (4.0 to 4.2 s) is 1.2 to 1.4 s slower than the lab replay (2.8 s). The cause of this gap is not isolated. The gains of the proposals come from the lab and can be larger in the measured run.

Edit probes on the task with the lowest affected ID:

| Probe sent after (s), before | Wait (ms), before | Probe sent after (s), after | Wait (ms), after |
|---|---|---|---|
| 0.631 | 7,338.2 | 0.630 | 5,715.4 |
| 0.631 | 7,348.6 | 0.630 | 5,709.9 |
| 1.002 | 6,988.5 | 1.001 | 5,354.9 |
| 2.002 | 5,983.5 | 2.002 | 4,359.2 |
| 4.622 | 3,352.9 | 4.818 | 1,532.7 |
| 8.001 | 6.3 | 8.001 | 16.9 |

- The probes start at fixed offsets, so they are not a sample of edit times. These waits are not a 95% value.
- Lock waits: before, 1,162 samples saw a probe wait (280 blocked by the job directly). After, 873 samples (221 blocked by the job directly).
- Result: miss. Every probe sent before the commit still waited more than 1,000 ms. The longest wait fell from 7,349 ms to 5,715 ms, and the job time by 1,655 ms (21%).
- One run of each. The before run is within 6 ms of the packet 112 record.
- Each figure comes from one run. The value `UPDATE` differed by about 0.2 s between the runs without a code change.
- So the noise of one step is about 0.2 s. The gain of the activity step (3.12 s to 1.27 s) is far above that noise.
- The board reads and the `EXISTS` checks of the same runs passed, as in packet 112. This packet does not change them.

## Proposals for David

Each item needs an index change, a migration or a DEC. This packet does not make them. The gains come from the lab table above.

1. Change the GIN index `ix_task_custom_values`. Without it, the value `UPDATE` took 1.7 s instead of 2.84 s (1.1 s less) and wrote 68 MB less WAL.
   - The index serves the select, multi-select, person and checkbox filters of packet 084. A replacement, for example a partial or narrower index, needs a spec and a new board measurement.
2. A `gin_pending_list_limit` storage parameter on the index: 0.7 s less. We do not recommend it. The clean-up moves to autovacuum or to a later writer, which can be a user edit, and every GIN search reads a longer pending list.
3. Batching (CF-10 allows it "only if measurement shows a need"). The C rule "all old or all new values" needs a DEC for any split. This packet did not measure a batched job. Each batch holds its rows for about its share of the job time.
4. The foreign keys of `activity`: about 0.5 s with the new statement. We do not recommend a change. They keep the history consistent.
5. Accept the window for a rare administrator action, as packet 112 offered, and show "Applying the change" on the task page too.

With items 1 and 4 the lab sum is still about 3.9 s: 0.53 s, 1.7 s, 1.42 s and 0.2 s. We expect that only batching (item 3) can reach 1,000 ms for 50,000 tasks.

Outcome (accepted by David on 2026-12-25):

- 2026-12-25 (packet 117): David chose item 5. The edit wait of the CF-10 job on large fields stays: 6,309 ms job time and 5,715 ms longest probe wait in this record.
- Items 1, 2, 3 and 4 are not made.
- The task page shows "Waiting for the worker" or "Applying the change" and disables the Set control of the field. The task page and the field list read again until the change ends.
- A DEC entry for the deviation from 04 section 5 is to record.

## Commands

```bash
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 uv run --no-sync pytest api/tests/test_field_change_activity.py -q
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make lint
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make test
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make security
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make measure-fields MEASURE_ARGS="--out /tmp/fields.json"
```
