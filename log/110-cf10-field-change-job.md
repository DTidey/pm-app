# Packet 110: the CF-10 field change job (I3-19)

## 2026-12-24: migration and admission

- The `0015` table follows the spec 065 row. The model adds foreign keys to `field_definition` and `user`, as every other table of the repository does. No check constraint on `kind` or `state`: the row does not list one.
- `procrastinate_job_id` has no foreign key. A deleted job is a state that the reconciliation handles (`job_missing`).
- The packet 104 review asks I3-19 to seed the `('jobs', 0)` cursor in `0015`. A first version did. The full test run then showed two effects:
  - `fixture-scale` refuses the fresh database, because `outbox_relay_progress` has a row (`test_scale_load.py`).
  - The outbox purge keeps every row until a worker reads the outbox, so the 24-hour purge tests fail.
- The seed is therefore removed, and `0015` is exactly the spec 065 row. The relay creates the cursor at its first start, as in packet 104. A request made before any worker starts can lose its event to the 24-hour purge. The 10-minute alert of the reconciliation needs a running worker. The PR draft names this for the approver.
- Admission: the request checks for an active change after it locks the definition row. The unique index is the second guard. Both answer `409 field_change_pending`.
- The pending refusal sits in `service.refuse_when_pending()`. Edit, retire, restore and promote call it after their definition lock. The card field route is a project change, not a field change, so it does not call it.
- The person conversion request is `{"type": "person", "cardinality": "multiple"}`. Spec 065 names "the new type", and the person pair keeps the type.
- The removal body requires `target_option_id`, also when it is `null`. The mapping is then always an explicit choice of the administrator.

## 2026-12-24: the job

- The job reads the change and the definition without a lock first, to find the actor and the project for `run_protected_write()`. The transaction then locks the definition and checks that its project did not change. A changed project gives `not_applicable`. A promotion cannot happen meanwhile, because it waits for the change.
- Values travel to the single `UPDATE` as JSON text in a `text[]`, with SQL `NULL` for "remove the key". A JSONB array parameter cannot tell a JSON `null` from a SQL `NULL`.
- Number to text uses `custom_values ->> key`, the exact text that PostgreSQL stores. A Python float loses digits for a value such as 123456789012345.123456. The activity `before` of this conversion is that text too.
- A conversion changes every task that holds a value. Text to long text, date to text and single to multiple people keep the JSON value, but the task still gets one activity entry and one revision step. CF-10 says the change writes one entry for each changed record. The type of each stored value changes, and open editors must get a conflict (ARCHITECTURE.md 5.2).
- The activity rows go in one multi-row `INSERT`, through a new `record_task_activities()`. One statement for each task holds the transaction longer at 50,000 tasks.
- The definition audit uses `field.converted` and `field.option_removed`, with `log_details=False`.

## 2026-12-24: recovery and the run count

- Spec 065 section g says that the reconciliation adds 1 to `runs` "for the run that ended without a completed claim". It also lists the test "an obsolete completion followed by the death of the newer attempt: the check replaces the job, and the field ends `done`".
  - In that test, execution 1 claims (`runs` 1) and stops. Execution 2 claims (`runs` 2). Execution 1 completes the job, so the job is `succeeded` with `attempts` 2. Execution 2 dies.
  - If the check adds 1 here, `runs` becomes 3, the budget. The row ends `failed`, not `done`.
  - The last execution, number 2, did complete its claim: `job_attempt` 2 equals `attempts` 2. So the check adds a run only when `job_attempt < attempts`. Both statements of the spec then hold.
- The kill test: two claims on the first job, the job ends `failed`, the check replaces it. One claim on the second job, a fourth claim is refused, the job ends, and the row ends `failed` with `runs` 3.
- The stalled-job task of packet 104 needs no change. `RetryStrategy(max_attempts=2)` gives the CF-10 task its budget of 3 runs.
- The pending alert logs the count only, at ERROR, so an operator alert on the log level catches it. No ID goes to the log.
- The nightly clean-up uses the rule of Procrastinate `delete_old_jobs` (the latest event of the job), with two ages and the `field_change` exclusion. The worker runs it once at start-up too (R-040).

## 2026-12-24: live event

- Groups are keyed by the project, team and column of each task when the job changed it. A project board frame and a team board frame come from each group.
- Task page frames come only for watched task topics (`watched(TopicKind.TASK)`), so a job with 50,000 tasks builds no frame list of that size.
- The `Check` dataclass gets `changed` and `change_scope`. `changes_pass()` runs the scope check and one `EXISTS` with the task IDs as one array. `permitted()` and `permitted_many()` both apply it, so the hand-off and the team board screen use the same rule.
- The drain of a closing subscription (`AccessWatcher`) selects events by `project_id` or `team_id` at the top level. The grouped event has neither, so a closing subscription does not get it. A closing subscription refetches nothing, so this loses nothing.

## 2026-12-24: tests

- The kill and `SIGSTOP` cases run in the test process. The test holds an execution between its claim and its transaction, or stops it after the claim. No test sends a signal. The idle-timeout case keeps a real transaction open.
- `test_worker_migration.py` now upgrades to `0014` by name, because head is `0015`.
- The lock recorder places a `field_definition` row `FOR UPDATE` at step 2.5 and a `field_change` row at step 2.75, as ARCHITECTURE.md 4.5 orders them.

## 2026-12-24: review round 2

- Rebase on `b62ef58` (packets 107 and 108). Packet 107 changed the team board screen to keep one result for each `(event, subscription)`, decided by the check of the last frame.
  - A CF-10 event can put two groups with different checks on one team board. One group then decided for the other.
  - A restricted group could queue as screened, or an open group could drop. The screen and the registry now key each result by the frame check too. The four card field frames share one check, so packet 107 still screens them once.
- Real worker processes: `field_change_worker.py` runs the `pm.worker` entry point with a 0.5-second heartbeat and an optional pause after each claim. The test signals only its own PIDs.
- With real processes, a job gets 3 executions: `RetryStrategy(max_attempts=2)` and the stalled-job rule `attempts + 1 < 3`.
  - A worker killed on every claim ends with 3 claims on one job ID. The stalled-job task fails the job with `attempts` 3, and the reconciliation ends the row `failed` with `runs` 3.
  - The run count rule needs no change. The last execution claimed, so `job_attempt` equals `attempts`, and no run is added.
  - The in-process test now covers the spec case "three runs across two job IDs", with the `attempts` values that a real worker leaves.
- `permitted_many()` paces its new CF-10 loop (packet 062). The access examination of 50,000 subscriptions has one more paced pass, so the pinned steps of `test_live_examine_pacing.py` move by 50,000.
- The held `disclosure_revision` lock: each of the 4 attempts of `run_protected_write()` stops at the 2-second lock timeout. The job then raises `WriteRetryExhaustedError`, so Procrastinate retries it, and the row stays `running`.
- Value writes: a task create or update with `custom_values` now runs with `Timeouts(lock="2s", statement="30s")`, the values of the bulk write. A title edit of an affected task still waits without a bound. Spec 065 section j names value edits only, so this is a follow-up.
- The relay cursor seed and the run count rule stay items for the approver.
