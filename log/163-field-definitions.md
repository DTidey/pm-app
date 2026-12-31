# Packet 163: field definitions on projects and risks/issues

## 2026-12-31: require_task() removed

- Spec 147, section f, says that `require_task()` accepts `project` and `risk_issue`.
- `RecordType` has exactly these three members, and FastAPI refuses any other value. An opened gate then refuses nothing.
- So the packet removes the function and its three callers. The problem type `record_type_not_available` stays for the CF-10 refusal below.

## 2026-12-31: CF-10 on the new record types

- Spec 147 puts CF-10 for projects and risks/issues in I4-15b. Once `locked_field()` opens, a conversion of a project field starts a job.
- The job finds no value, because no `custom_values` column exists yet. It changes only the definition and writes the audit entry.
- The packet refuses the allowed changes with `422 record_type_not_available` instead. I4-15b removes the refusal when the job handles the new records.
- The refusal runs after the authority check and after the request check. A Contributor still gets `403`, and AT-58.21 still gets `field_type_change_not_allowed`.

## 2026-12-31: viewer definition reads

- On main, `_listed()` returned an empty list for every non-Contributor before any query.
- The packet checks each row with `field.read` instead. The rule holds the record type and the "Contributors only" mark, so one rule decides lists and single reads.
- A viewer reads organisation fields of projects and risks/issues that are active and not "Contributors only". A retired field reads as missing, because only the defining authority reads retired definitions (01 section 6.2, P).
- AC-23 rule 9 says "whose values that user can read". A viewer can read organisation project values on any readable project. The packet does not require a project in the list request, because the rule forbids only task and "Contributors only" definitions.
- DEC-62.17 A: no project custom field definition for a viewer, so `_viewer_field_read()` refuses every row with a project.

## 2026-12-31: limit sets and the lock key

- DEC-62.9: one project set for tasks and risks/issues. `in_limit_set()` drops the record type for the project tier. `count_active()` uses it.
- `set_lock_key()` builds the project key from the tier and the project only. `test_at59_project_set_lock_key` shows one key for tasks and risks/issues of a project, and another key for another project.
- `test_at59_concurrent_creates_across_record_types` holds a task field create inside the lock of the project set. A risk/issue field create of the same project waits for that lock key.
- `pg_blocking_pids()` names exactly the held create as the blocker. After the release, the second create counts the 30th field and gets `409`.
- The display order stays per tier, record type and project (`in_set()`), so the order of the task fields does not move.

## 2026-12-31: review round 2

- The first concurrency test ran the two creates with `asyncio.gather` and no pause. It also passed when the creates ran one after the other.
- The new test waits for a condition, the waiting lock in `pg_locks`, not for a fixed time. It follows `test_lock_order_concurrency.py`.
- `test_at77_viewer_single_reads_and_lists_without_project` adds the viewer positive paths: single reads and lists without a project.
- `test_viewer_hidden_project_is_missing` now covers the three record types.

## 2026-12-31: review round 3

- `test_picker_refused_on_archived_project` covers the archive check of the picker rule. The same queries give `200` before the archive and `404` after it.
- `visible_projects()` keeps archived projects, so only the archive check refuses them. Without the check, this test fails, and the two other picker tests still pass.
- The denial tests assert the exact status of each actor and request, with the reason in a comment. They no longer accept a set of statuses.
- The suspended former owner uses sessions made before the suspension, one for each request. A `401` clears the cookie of its browser, so one browser cannot send the old session twice.
- `RECORD_TYPE_NOT_AVAILABLE` has one copy, in `field_support.py`.

## 2026-12-31: person picker query forms

- AC-26 rule 8: "The request names the field and the record, or the project and record type for a new record."
- `project_id` alone was a `422` on main. It now names the project record. `record_type=project` alone names a new project. `risk_issue_id` names a risk/issue.
- The record type of the request must equal the record type of the field. A mismatch gets `404`, like every other picker denial.
- A withdrawn risk/issue takes no managed edit (packet 159 answers `409 risk_issue_withdrawn`). The picker answers `404` for it, also for an administrator.

## 2026-12-31: required_on_create on create

- `create_field()` did not write `required_on_create` to the row. Tasks refused the flag, so nobody noticed.
- `test_at56_required_on_organisation_records` failed on the first run. The insert now writes the flag.

## 2026-12-31: CF-02 refusal

- On main, `record_type=project` with a `project_id` never reached the database, because `require_task()` refused it.
- With the gate open, the insert reaches `ck_field_definition_project`. `_insert()` re-raises an integrity error of every constraint except the key, and no handler maps it.
- So a model validator on `FieldCreate` refuses the body first, with the FastAPI `422`.
