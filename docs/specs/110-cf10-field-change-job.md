# Add the CF-10 field change job

**Spec file:** `docs/specs/110-cf10-field-change-job.md`  
**Spec slug:** cf10-field-change-job  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-24

## Problem statement

- Build plan row I3-19 of spec 065 is the CF-10 job. David approved it as PM-316 A, with migration `0015`.
- CF-10 (C) allows five safe type conversions and option removal with a mapping. One transaction must change every stored value (AT-58).
- Main has the worker of packet 104, but no job kind. The definition routes refuse a type change and an option removal (packet 084).
- Goal: the convert and remove-option routes, the `field_change` admission, the relay hook, the `apply_field_change` job with its claim and fencing check, recovery, the grouped live event and the pending state on the field list.
- Affected area: migration `0015`, `api/src/pm/modules/fields/`, `api/src/pm/worker/`, the live outbox, fan-out and checks, `run_protected_write()` timeouts, and the field table of packet 099.
- Expected outcome: an administrator or a project owner converts a field or removes an option. The worker applies the change to every value in one transaction, or marks the change `failed` with a safe reason.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-10 | C | `docs/requirements/01-work-management.md` | The five conversions, the option mapping, one transaction, authority and LIF-03 inside it, one history entry for each changed record |
| CF-12 | C | `docs/requirements/01-work-management.md` | One `task.custom_values_changed` entry for each changed task. The definition change goes to the administrator audit |
| CF-16 | C | `docs/requirements/01-work-management.md` | Single person to multiple people is a conversion. Multiple to single needs a new field |
| AC-23 rule 6, AC-28 | C | `docs/requirements/03-access-control.md` | The job re-checks the requesting actor inside its transaction |
| AC-27 rules 7 and 14 | C | `docs/requirements/03-access-control.md` | A CF-10 frame needs current task access and originating-scope access, both |
| LIF-03, AC-19, AC-24 rule 9 | C | `docs/requirements/01-work-management.md`, `03-access-control.md` | No change of a project field on an archived project, also inside the job |
| ACT-01, AC-22 | C | `docs/requirements/01-work-management.md`, `03-access-control.md` | The activity entries of the job use the existing action and reader rules |
| DEC-52.14 | C | `docs/requirements/07-decision-register.md` | One grouped outbox event for the whole job |
| DEC-52.16, spec 065 sections f, g, i and j | P / New | `docs/ARCHITECTURE.md` 4.5, 5.1, 5.2, 5.5, 6.1, 7.2 | The `field_change` table, states, claim, fencing, budget, recovery, clean-up and the lock order |

## Scope

In scope:

- Migration `0015` exactly as the spec 065 section i row says.
- `POST /api/v1/fields/{field_id}/convert` and `POST /api/v1/fields/{field_id}/options/{option_id}/remove`, both `202` with the change.
- `409 field_change_pending` for a second request and for an edit, retirement, restoration or promotion of the field while a change is active.
- The relay hook of `field.change_requested`, the job `apply_field_change`, the reconciliation task and the nightly job clean-up.
- `field.values_changed` and its frames on project boards, team boards and task pages.
- The field list states "Waiting for the worker", "Applying the change" and the failure with its safe reason.

Out of scope:

- Batching (CF-10: only after a measurement). FIX-01 and FIX-02 data and measurements (I3-20). The catalogue (I3-21).
- Screens to start a conversion or an option removal. The build plan row names the pending state only.
- A "cancel" action for a failed change. The field accepts a new request after a failure.
- Any new dependency. Any change of ADR-0008 status, requirements or decisions.

## Assumptions

- Packet 104 is on main: the worker, the relay and the stalled-job task.
- An option is "active" when it is in the field settings. Options have no state of their own.
- A conversion changes every task that holds a value of the field. A removal changes every task that holds the removed option.

## Design

### Migration `0015` (spec 065 section i)

- Table `field_change`: `id`, `field_id`, `kind`, `request JSONB`, `state`, `runs`, `job_attempt`, `procrastinate_job_id`, `actor_id`, `created_at`, `finished_at`, `error`.
- `runs` and `job_attempt`: integers, default 0. `state` default `pending_dispatch`. Foreign keys to `field_definition` and `user`. No foreign key to `procrastinate_jobs`, because a missing job is a state.
- `uq_field_change_active`: unique on `field_id` where `state` is `pending_dispatch`, `dispatched` or `running`.
- `ck_outbox_event_type` adds `field.change_requested` and `field.values_changed`. The downgrade restores the old check as `NOT VALID`.
- Runtime grants: `SELECT, INSERT, UPDATE` on `field_change`.
- No data row. The relay of packet 104 creates the `jobs` cursor at its first start.

### Requests (spec 065 sections f and g, step 1)

- Each request runs in `run_protected_write()`. It locks the definition as the other definition writes do (`service.locked_field()`).
- Authority: `field.manage`. An organisation field needs an administrator. A project field needs its owner or an administrator. An archived project refuses it (LIF-03).
- Conversion: the pair (type, new type) must be one of the five pairs of CF-10. For a person field, the new type is `person` with `cardinality: multiple`, from a single field. Every other request gets `422 field_type_change_not_allowed`.
- Option removal: the option must be an option of a select field, else `404`. The body needs `target_option_id`, an other option of the field or `null` for empty. An invalid target gets `422 field_settings_not_valid`.
- The transaction writes the `field_change` row and `field.change_requested`. A second active change gets `409 field_change_pending`, from the check and from the index.
- `GET /api/v1/fields` and `GET /api/v1/fields/{field_id}` add `change`: the latest change of the field when it is active or failed, else `null`.

### Relay, claim and job (spec 065 section g, steps 2 to 10)

- `JobKind` gets two optional hooks. `ready` locks the `field_change` row and checks `pending_dispatch`. `created` stores the job ID and sets `dispatched`. A row that is not `pending_dispatch` gets no job.
- The task `apply_field_change` has `RetryStrategy(max_attempts=2)`, so its budget is 3 runs. Its execution number is `attempts + 1`.
- The claim: the compare-and-set `UPDATE` of spec 065 step 3. No row: the execution stops.
- The job transaction uses `run_protected_write()` with `Timeouts(lock="2s", statement="120s", idle="5s")`. `Timeouts` gets the `idle` setting.
- Lock order: `disclosure_revision`, the project of a project field, the definition `FOR UPDATE`, the `field_change` row `FOR UPDATE`, then the affected task rows in ID order.
- A denial or a definition that no longer fits rolls the transaction back. A second short transaction with the same fence marks the row `failed` (`denied` or `not_applicable`).
- One `UPDATE` over `unnest()` changes the key of every locked task and raises `detail_revision` and `change_revision`. A `null` value removes the key.
- One multi-row insert writes one `task.custom_values_changed` entry for each changed task. A long text target records an edit without text (CF-12).
- The definition gets its new type or settings and a new revision. The administrator audit gets `field.converted` or `field.option_removed`.
- The row becomes `done`. `publish()` writes one `field.values_changed` row last.

### Value mapping

| Change | Stored value after the job |
|---|---|
| Text to long text, date to text, single to multiple people | Unchanged |
| Number to text | The numeric text that PostgreSQL stores, for example `"0.5"` |
| Single-select to multi-select | A list with the one option |
| Remove a single-select option | The target option, or no key |
| Remove a multi-select option | The list without the option, with the target once. An empty list removes the key |

### Recovery (spec 065 section g)

- `reconcile_field_changes` runs every minute. It reads each `dispatched` or `running` row whose job is `succeeded`, `failed`, `cancelled`, `aborted` or missing.
- In one transaction it locks the row, reads it again and acts only when the state, the job ID and `job_attempt` are unchanged.
- `cancelled` or `aborted`: `failed` with `job_cancelled`. Missing: `failed` with `job_missing`. Neither is requeued.
- `succeeded` or `failed`: the last execution counts one run when it ended without a completed claim (`job_attempt < attempts`). Below 3 runs, a new job replaces the old one on the same connection, with `job_attempt` 0. At 3 runs: `failed` with `attempts_exhausted`.
- A real job runs at most 3 times. A worker killed on every claim therefore ends with 3 claims on one job ID and a `failed` job.
- A `pending_dispatch` row is never replaced. One older than 10 minutes logs an operator alert with the count only.
- `clean_old_jobs` runs nightly and once at worker start. It deletes jobs that ended 14 days ago, and failed jobs after 30 days. It keeps every job that an active `field_change` names.

### Live event (DEC-52.14, spec 065 section g)

- Payload: `groups`, each with `project_id`, `team_id`, `column` and `tasks`. The project and team are the scope of each task when the job changed it.
- The hub gives one `column.changed` (`detail`) for each group on its project board and its team board. Each open task page of a changed task gets `task.changed` (`detail`).
- Each frame has a `Check` with `changed` and `change_scope`. It passes only when the recipient reads the scope and reads at least one of the tasks now. The task part is one `EXISTS` query with one array parameter. The `old_scope` OR rule does not apply.
- The team board screen and the check before send use the same rule (`permitted()`, `permitted_many()`).
- `field.change_requested` gives no frame.
- The team board screen keeps one result for each `(event, subscription, check)`. The groups of one CF-10 event have their own checks on one team board, so each group gets its own result. Packet 107 kept one result for each `(event, subscription)`.

### Value writes during a job (spec 065 section j)

- A task create or update that names `custom_values` runs with `Timeouts(lock="2s", statement="30s")`.
- A value write that waits for a definition row or a task row that a CF-10 job holds therefore gets the retryable `503 write_conflict_retry` after the retries.
- A task update without `custom_values` is unchanged.

### Screen (build plan row I3-19)

- The field table of packet 099 shows the change state under the state badge, as a status region.
- "Waiting for the worker" for `pending_dispatch` and `dispatched`. "Applying the change" for `running`.
- A failure shows "The change failed.", the sentence of its reason and "No value changed."
- While a change is active, the row actions are disabled.

## Acceptance criteria

- AC1: Migration `0015` creates `field_change`, `uq_field_change_active`, the defaults of `runs` and `job_attempt`, the two event types and exactly `SELECT, INSERT, UPDATE` for the runtime role. It writes no data row. Upgrade, downgrade and a second upgrade succeed.
- AC2: The two routes answer `202` with the change for an allowed request. They check `field.manage` and LIF-03. They refuse every other type change with `422 field_type_change_not_allowed`. A second active change and an edit, retirement, restoration or promotion of the field get `409 field_change_pending`.
- AC3: The job applies each allowed conversion and each option mapping to every affected task in one transaction. Each changed task gets exactly one activity entry and one revision step. The definition changes, and the change ends `done`. No task holds a removed option.
- AC4: The claim, the fencing check and the re-check of authority and LIF-03 decide which execution acts. A stopped execution that resumes changes nothing and writes no outbox row. A denial marks the change `failed` with no value change.
- AC5: Real worker processes recover as the Design section states after `SIGSTOP` and after a kill on every claim. The reconciliation states, the budget of 3 runs and the idle timeout behave as the Design section states. So do the rollback test, the held `disclosure_revision` lock and the clean-up. A value write waits at most 2 seconds for each lock while a job holds the field.
- AC6: The job writes one `field.values_changed`. Its frames reach a watcher only when the watcher reads the task now and its originating scope. A task that moved from a restricted project carries no earlier change to a watcher of the new project.
- AC7: The job transaction takes its locks in the order of the Design section, with no lock upgrade.
- AC8: The field list shows "Waiting for the worker", "Applying the change" and the failure with its safe reason, and disables the row actions while a change is active.

## Security considerations

- Auth/authz impact: the routes use `field.manage` (CF-07, AC-23, AC-24) and the definition read rule (AT-72: a field of an unreadable project is a missing record). The job re-checks the requesting actor and the project state in its transaction (AC-28, LIF-03). A suspended or demoted requester gets `denied`.
- Input handling or injection risk: the bodies are strict Pydantic models. The option ID has a fixed pattern and length. Values travel as bound parameters. The timeout values pass a duration pattern before `SET LOCAL`.
- Secrets or credential handling: none. The worker uses the runtime role, as before.
- Data exposure or privacy impact: the outbox payload, the job arguments and the `field_change` row hold IDs and codes only. The audit log line holds IDs only (`log_details=False`). The live frames hold the column and the change type only, and the round 8 check stops a frame for a restricted originating scope. The `change` view holds a state and a reason code, never a label, a value or the requester.
- File system access impact: none.
- Network or external service impact: none. The job transaction holds task row locks. The 2-second lock timeout, the 120-second statement timeout and the 5-second idle timeout bound them.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: the reconciliation never replaces a `pending_dispatch` row, and only the relay writes a first job ID.

## Edge cases

- A request on a field without values still runs a job. The job changes only the definition.
- A value edit that commits before the job is converted by the job. A value edit after the job is validated against the new type.
- An open editor with an old `detail_revision` gets `409` on save (P, ARCHITECTURE.md 5.2).
- A retired field can be converted. Its values stay hidden (CF-09).
- A failed change leaves the field as it was. A new request starts a new change.
- An organisation field change updates tasks in every state (C, LIF-03 note).

## Test guidance

- AC1 -> `test_field_change_migration.py`, `test_migration_metadata.py`, `test_database.py`, `test_worker_migration.py`
- AC2 -> `test_at58_other_changes_rejected`, `test_at122_single_to_multiple_people`, `test_option_removal_requests`, `test_admission_and_pending_refusal`, `test_authority`, `test_adversarial_promotion_refused_while_pending`, `test_write_inventory.py`
- AC3 -> `test_at58_conversions_keep_values`, `test_at58_single_to_multi_select`, `test_at58_option_removal_maps_to_target`, `test_multi_select_removal`, `test_adversarial_edit_while_waiting`
- AC4 -> `test_sigstop_attempt_then_resume`, `test_not_applicable_when_definition_changed`, `test_first_claim_and_late_older_claim`, `test_stopped_attempt_resumes_after_newer_attempt`, `test_stopped_attempt_resumes_during_newer_transaction`, `test_denied_when_requester_loses_authority`, `test_lif03_archived_project_while_waiting`
- AC5 -> `test_sigkill_on_every_claim_ends_failed`, `test_job_with_disclosure_lock_held`, `test_value_writes_wait_bounded_while_job_holds_locks`, `test_obsolete_completion_then_newer_death`, `test_three_runs_across_two_job_ids_end_failed`, `test_scheduled_retry_is_not_replaced`, `test_death_before_claim_counts_one_run`, `test_pending_dispatch_not_replaced`, `test_missing_and_cancelled_jobs_fail`, `test_stopped_worker_loses_session_within_idle_timeout`, `test_rollback_to_this_image_then_forward`, `test_adversarial_i3_18_relay_passes_over_request`, `test_adversarial_relay_skips_a_failed_row`, `test_clean_up_keeps_active_change_jobs`, `test_worker_relay.py`
- AC6 -> `test_moved_task_through_permitted_many`, `test_moved_task_through_team_board_screen`, `test_one_grouped_event_for_the_job`, `test_frames_of_a_group`, `test_adversarial_group_shape`, `test_moved_task_carries_no_restricted_change`, `test_adversarial_no_board_fallback`
- AC7 -> `test_field_change_job_lock_order`, `test_job_timeouts`, `test_lock_inventory.py`
- AC8 -> `web/src/FieldChangeStatus.test.tsx`

## Decision log

- 2026-12-24: the reconciliation adds one run only when the last execution of the ended job did not claim (`job_attempt < attempts`).
  - Spec 065 section g adds one run "for the run that ended without a completed claim".
  - Its test "obsolete completion then death of the newer attempt" expects `done`.
  - A run added for a claimed execution makes that test end `failed`. The log file gives the detail.
- 2026-12-24: `0015` does not seed the `jobs` cursor. The packet 104 review asks for it, but the spec 065 row lists no data row. A seeded row also makes the `fixture-scale` command refuse a fresh database. The PR draft names it for the approver.
- 2026-12-24 (round 2): `SIGSTOP` and the kill on every claim run with real worker processes. The other recovery cases run in the test process, with the job rows that a real worker leaves.
- 2026-12-24 (round 2): a real job gets 3 executions (`RetryStrategy(max_attempts=2)` and the stalled-job rule). A worker killed on every claim therefore ends `failed` after 3 claims on one job ID, not two. The two-job-ID case needs a job replacement first.
- 2026-12-24: the conversion audit actions are `field.converted` and `field.option_removed`.
