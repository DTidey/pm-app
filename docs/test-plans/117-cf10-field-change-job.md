# Test Plan: cf10-field-change-job

**Spec:** `docs/specs/117-cf10-field-change-job.md`

## What changed

- `api/src/pm/modules/fields/task_values.py`: `_active_changes()` reads the active change state of all fields of the task in one query. `task_fields()` puts it on each field.
- `api/src/pm/modules/tasks/schemas.py`: `FieldValue.change_state`.
- `web/src/useChangePoll.ts`: the timed read with rising delays. It stops when no change is active, on a hidden page and at unmount. A rejected read waits for the next delay.
- `web/src/TaskFields.tsx`: the state words, the reason, and Set and Save inactive (`aria-disabled`) while a change is active. The field item is its own component (`FieldItem`).
- `web/src/TaskDetail.tsx` and `web/src/FieldManager.tsx`: the timed read.
- `web/src/fieldLabels.ts`: `activeChangeText()`, shared by the field list and the task page.
- `web/src/fieldMessages.ts`: `FIELD_CHANGE_PENDING` for `409 field_change_pending`.
- `web/src/taskApi.ts`: `FieldValue.change_state`.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-58 (support only) | No coverage of AT-58 "Type changes and option removal mapping". The tests show the change state on the task page while the AT-58 job runs. Packet 110 covers the mapping | `test_task_read_names_the_active_change_state`, `TaskFieldChange.test.tsx` |

The timed reads and the 409 message have no AT of their own. They support the 04 section 5 "Write response" row: "Show pending/failure states".

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_task_read_names_the_active_change_state`, `test_failed_change_is_null_on_the_task`, `test_one_query_for_all_fields`, `test_adversarial_other_project_and_retired_field`, `test_adversarial_done_then_active` |
| AC2 | `a %s change shows %s and disables Set with a reason` (3 cases), `a reader without the write role sees the state, with no reason` |
| AC3 | `adversarial: a rejected read keeps the poll going with the next delay`, `the page reads again until the change ends, then shows the new value and stops`, `the delays back off to 12 s`, `a hidden page sends no read, and a visible page starts again`, `a closed page sends no read` |
| AC4 | `adversarial: an open editor keeps its draft and holds Save while the change runs`, `adversarial: a focused Set keeps the focus when the change starts` |
| AC5 | `the field list reads again until the change ends, then stops`, `adversarial: a failed change sends no timed read`, `FieldChangeStatus.test.tsx` (unchanged) |
| AC6 | `a retire refused with field_change_pending shows the plain message`, `an edit refused with field_change_pending shows the plain message in the form`, `the edit and promotion messages of field_change_pending` |
| AC7 | Review of the dated lines in spec 065 section g, `docs/test-plans/112-fix-data-measurement.md` and `docs/test-plans/114-cf10-field-change-job.md`, and of the PR draft |

## Tests

API, `api/tests/test_task_field_change_state.py` (5 tests, testcontainers PostgreSQL 17):

- `test_task_read_names_the_active_change_state`: an administrator and a Contributor read `pending_dispatch` on the converted field and `null` on the other field. After the relay step, `dispatched`. After a direct `UPDATE` to `running`, `running`. After the job, `null`, the new type and the kept value.
- `test_failed_change_is_null_on_the_task`: a failed change gives `null` on the task read. The field read still gives `failed` and `job_missing`.
- `test_one_query_for_all_fields`: a task without a field sends no statement on `field_change`. A task with three fields, two with a change, sends exactly one.
- `test_adversarial_other_project_and_retired_field`: refer to "Adversarial cases".
- `test_adversarial_done_then_active`: refer to "Adversarial cases".

Web, Vitest with a fake clock for `setTimeout` and `clearTimeout`:

- `web/src/TaskFieldChange.test.tsx` (11 tests):
  - The three active states show their words next to the value in the one status region of the field section. Set has `aria-disabled="true"`, and a click opens no editor. Its `aria-describedby` gives the state words and the reason. Set of the other field is enabled, with no description.
  - A Portfolio viewer sees the state words, no reason and no Set.
  - The reads come at 3 and 7 seconds. When the server shows the end, the note goes, "New" shows, Set is enabled, and no read comes in the next 60 seconds.
  - The delays are 3, 4, 5, 8, 12, 12 and 12 seconds.
  - A hidden page sends no read in 60 seconds. A visible page reads 3 seconds later.
  - A closed page sends no read in 60 seconds.
- `web/src/FieldListRefresh.test.tsx` (5 tests):
  - The field list reads both lists again at 3 seconds. The end of the change removes the note and enables Edit. No read comes in the next 60 seconds.
  - A retire Dialog shows "This field is being changed. Try again when the change ends." for `409 field_change_pending`.
  - The field edit form shows the same message in its alert for a `PATCH` refused with `409 field_change_pending`. The test fails without the mapping.
  - `fieldFailureMessage()` for both tiers and `promotionFailureMessage()` give the same message. `revision_conflict` keeps its own message.

## Adversarial cases

- `test_adversarial_other_project_and_retired_field`: a change of a project field of another project does not show on the task. A retired field with an active change is not on the task at all (CF-09).
- `test_adversarial_done_then_active`: a field with a done change and then a new active change shows the active state. The done change alone gives `null`.
- `adversarial: no change, done and failed send no timed read`: a task page with a done or failed state from the server shows no note and sends no timed read.
- `adversarial: an open editor keeps its draft and holds Save while the change runs`: an editor opened before the change keeps "Draft" and the focus. A submit sends no `PATCH`.
- `adversarial: a focused Set keeps the focus when the change starts`: a read shows the change while Set has the focus. Set keeps the focus and becomes inactive.
- `adversarial: a rejected read keeps the poll going with the next delay` (`web/src/useChangePoll.test.tsx`): the first read rejects. The next reads come after 4 and 5 seconds, and no unhandled rejection occurs.
- `adversarial: a failed change sends no timed read`: the field list shows the failure and sends no timed read.

## Edge cases

- A failed background read of the field list shows the load alert and stops the timer. This is the behaviour of the existing window focus read. No new test.
- The live `task.changed` frame of a done job reloads the task page too. Packet 110 tests that frame. The timed read does not depend on it.

## Commands

```bash
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 uv run --no-sync pytest api/tests/test_task_field_change_state.py -q
npm --prefix web test -- src/TaskFieldChange.test.tsx src/FieldListRefresh.test.tsx src/FieldChangeStatus.test.tsx src/TaskFields.test.tsx
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make lint
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make test
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
```
