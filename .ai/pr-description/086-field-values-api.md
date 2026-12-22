## Summary

- Spec: `docs/specs/086-field-values-api.md`
- Test plan: `docs/test-plans/086-field-values-api.md`
- PR draft: `.ai/pr-description/086-field-values-api.md`
- Build packet I3-12 of spec 065, "Increment 3 design" (DEC-52.16, DEC-52.11).
- Tasks hold custom field values of eight types. The update and the create accept them. The task detail returns them with their definitions.
- A project move removes the source project's values. The administrator audit keeps them, and the task page clears them in every tab.
- No migration and no new dependency.

## Changes

- `api/src/pm/modules/fields/values.py` (new): the value of each type with the CF-11 limits. Person values get `422 person_values_not_available` until I3-13.
- `api/src/pm/modules/fields/task_values.py` (new): the definition lock `FOR SHARE`, the key and value checks, the SQL of the named keys, the activity entries, the detail fields and the CF-17 removal.
- `api/src/pm/modules/tasks/`: `custom_values` in `TaskUpdate` and `TaskCreate`, `custom_fields` in `TaskDetail`, `removed_fields` in the link options. The removal in the move.
- `api/src/pm/modules/activity/`: the two new actions, the scope rule and the value items (`values.py`).
- `api/src/pm/auth/bootstrap.py`: the keyword `log_details` of `write_audit()`. The field definition audit now logs IDs only.
- `api/src/pm/common/problems.py`: `field_value_not_valid` and `person_values_not_available`.
- `web/src/fieldPurge.ts` (new), with a few lines in `useTaskPage.ts`, `useLiveTask.ts`, `TaskActivity.tsx`, `TaskProjectLink.tsx` and `taskApi.ts`.

## Tests

- `api/tests/test_field_values_api.py` (new): each type, limit and refusal, writes, authority, create, detail and activity.
- `api/tests/test_field_values_move.py` (new): CF-17, audit, log lines, preview, the refused combined `PATCH`, and move, promote and move back.
- `api/tests/test_lock_order_values.py` (new): the lock order of the value edit and the value create.
- `web/src/FieldPurge.test.tsx` (new): the move purge in two tabs, a late answer, a reconnect and foreign messages.
- Updated inventories: the lock sites, the detail keys, the link option keys and the activity entry fields.

## Acceptance criteria

- [x] AC1: The registry stores a value of each of eight types at its limit exactly, and refuses every value over a limit or of a wrong form with the key and label. A person value gets `422 person_values_not_available`.
- [x] AC2: `PATCH` with `custom_values` changes only the named keys, clears a key with null, raises both revisions and checks `If-Match`. Unknown, retired and other-project keys get one answer that names only the sent key. One invalid value rejects the whole body. Value edits need the task edit authority and an open project. No notification.
- [x] AC3: `POST /api/v1/tasks` accepts optional values and still creates a task with the KX-06 inputs alone. The task detail lists the active fields in order with their display data and values.
- [x] AC4: Each value change writes one activity entry for each key scope, with before and after values, an edit only for long text, the current option labels and no values for a retired field.
- [x] AC5: Each value write takes its locks in the order of ARCHITECTURE.md 4.5, with the definitions `FOR SHARE` between steps 2 and 3. The lock inventory lists the new lock site.
- [x] AC6: A project move removes the source project's values and keeps the organisation values. The administrator audit holds the removed values. The activity and the request log lines hold none. The preview names the removed fields.
- [x] AC7: A `PATCH` with `project_id` and `custom_values` gets `422 link_with_detail_change`. After a move from P1 to P2, a promotion of the P1 field and a move back to P1, no ordinary reader sees a pre-move value.
- [x] AC8: The task page clears the values and their activity entries on a move event, in every tab, on a reconnect and for late answers.

## Round 2 (review of 0fbc64b)

- `_update()` in `edit.py` is 49 lines. The value plan and the removal moved to `_final_changes()`.
- A body with `project_id` locks no definition (`test_combined_link_locks_no_definition`).
- An equal value writes nothing: `1` over `1.0`, and the same multi-select options in another order (`test_equal_value_writes_nothing`).
- Dates must be exactly `YYYY-MM-DD`. URLs need a host name and hold no whitespace or control character.
- New tests: the live events of a value edit, one PATCH that sets and clears, the option labels and "(removed option)", the removal of a retired field value, and a write answer after a purge.

## Items for the approver

- Rollback floor (spec 065 section i): once a custom field value exists, the floor is this packet. An older image moves a task without the CF-17 removal, and a later promotion can show a retained value. A downgrade below this packet deletes values. The runbook allows image rollbacks only above the floor.
- Activity rule: a project scope entry from before the latest move is hidden, not only one from before the latest removal of its key. It is at least as strict as spec 065, and it also hides a value that was cleared before the move.
- Number values: the C limit of 6 decimal places applies. The field setting `decimal_places` is display data only.
- Empty string and empty multi-select list are refused. Null clears a key.
- A create with values writes one value entry for each scope after `task.created`.
- Spec 065 says that the move preview already states the removal. Main did not. This packet adds `removed_fields` and one sentence in `TaskProjectLink.tsx`.
- Every `task.changed {scope}` purges the values on the client, also a team change, because the frame names no field.

## Not in this PR (Follow-ups)

- I3-13: person values, the picker and the inactive display.
- I3-15: the task page field section and editors, and the Playwright case of the move purge. The page shows no value before it.
- I3-20: the `admin_audit` expression index for `details->>'task_id'` and `details->>'field_id'` (needs a migration).
- Spec 065, section f: the sentence "the preview already states the removal (`TaskProjectLink.tsx`, packet 043)" is not true on main. A docs packet can correct it.
- ARCHITECTURE.md 5.1: the two new activity actions as built, and the scope rule of the reader.
- I3-15: a purge from another tab clears the values but reloads that tab only at the next frame or focus. Call `reload` after a channel purge when the page shows values.
- The "before the latest move" activity rule compares `occurred_at`, the transaction start. A comparison by activity ID order closes a small race window.
- A concurrency test of a value write against a field edit (the `FOR SHARE` against `FOR NO KEY UPDATE` lock).

## Checks

The checks ran on the branch only. The branch does not merge `origin/main`.

- `make lint`: passed.
- `make test` (full, round 2 commit): pytest 4780 passed. Vitest 1230 passed and 4 expected fail, in 56 files. The web build and the no-eval check passed.
- `make security`: passed.
- `make changelog-check`: passed.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 107 passed and 4 failed. All 4 failures are in the AT-108 project. These 4 fail on main too, and packet 085 fixes them:
  - `at108-account-switch.spec.ts:54`
  - `at108-first-frame.spec.ts:139`
  - `at108-first-frame.spec.ts:210`
  - `at108-two-tabs.spec.ts:46`

Generated with [Claude Code](https://claude.com/claude-code)
