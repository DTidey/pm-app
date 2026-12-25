## Summary

- Spec: `docs/specs/117-cf10-field-change-job.md`
- Test plan: `docs/test-plans/117-cf10-field-change-job.md`
- PR draft: `.ai/pr-description/117-cf10-field-change-job.md`
- Follow-up of packets 110, 112 and 114, which David approved. David accepts the CF-10 edit wait on large fields. The screens now tell people what happens.
- Task page: a field with an active CF-10 change shows "Waiting for the worker" or "Applying the change" next to its value. Set and Save are inactive (`aria-disabled`) with a reason, so a focused Set keeps the focus. The page reads again until the change ends and then shows the new value.
- Field list: while a row shows an active change, the list reads again (review of #175, finding 4). The note clears and the row actions come back without a reload.
- A field action refused with `409 field_change_pending` shows "This field is being changed. Try again when the change ends."

## Changes

- `api/src/pm/modules/fields/task_values.py`: `_active_changes()`, one query for the active change state of all fields of the task. `task_fields()` sets `change_state`.
- `api/src/pm/modules/tasks/schemas.py`: `FieldValue.change_state` (`pending_dispatch`, `dispatched`, `running` or `null`).
- `web/src/useChangePoll.ts` (new): the timed read. Delays 3, 4, 5, 8 and 12 seconds, then 12 seconds. It stops when no change is active, while the page is hidden and at unmount. A rejected read waits for the next delay and leaves no unhandled rejection.
- `web/src/TaskFields.tsx`: the state note, the reason, Set and Save inactive (`aria-disabled`). The field item is now `FieldItem`.
- `web/src/TaskDetail.tsx`, `web/src/FieldManager.tsx`: the timed read.
- `web/src/fieldLabels.ts`: `activeChangeText()`, shared by the field list and the task page.
- `web/src/fieldMessages.ts`: `FIELD_CHANGE_PENDING`.
- `web/src/taskApi.ts`: `FieldValue.change_state`.
- `docs/specs/065-increment-3-design.md` section g and decision log, `docs/test-plans/112-fix-data-measurement.md`, `docs/test-plans/114-cf10-field-change-job.md`: dated lines for the accepted wait.
- Packet documents: spec, test plan, this draft, `log/117-cf10-field-change-job.md` and the changelog fragment.

API addition: one field, `change_state`, on each item of `custom_fields` in the task detail. No new route. A task read sends at most one more query, for all fields together, and none for a task without a field.

## Tests

- `api/tests/test_task_field_change_state.py`: 5 tests. The states through the relay and the job, a failed change, the query count, and two adversarial cases.
- `web/src/TaskFieldChange.test.tsx`: 11 tests. They cover the three states and the reader without the write role. They cover the reads until the end, the back-off, the hidden page and the closed page. They also cover no read without an active change, the open editor and the focused Set.
- `web/src/FieldListRefresh.test.tsx`: 5 tests. The field list reads until the end, and a failed change starts no read. The 409 message shows in the retire Dialog and the edit form.
- `web/src/useChangePoll.test.tsx`: 1 test. A read that rejects once does not stop the poll, and no unhandled rejection occurs. It fails without the catch.

## Acceptance criteria

- [x] AC1: The task read gives `change_state` on each field: `pending_dispatch`, `dispatched` or `running` while the field has an active change, else `null`. A failed or done change gives `null`. One query reads the state of all fields of the task, and a task without a field sends none. The authorisation of the task read does not change.
- [x] AC2: The task page shows the state next to the value, in a polite status region. It shows "Waiting for the worker" for `pending_dispatch` and `dispatched`, and "Applying the change" for `running`. Set is inactive (`aria-disabled`), a click opens no editor, and its description names the state and the reason. A reader without the write role sees the state only.
- [x] AC3: While a field of the task has an active change, the task page reads again. The delays are 3, 4, 5, 8 and 12 seconds, then 12 seconds. The reads stop when the change ends, while the page is hidden and after the page closes. The read that shows the end shows the new value and enables Set.
- [x] AC4: An editor that opened before the change keeps its draft, and Save is inactive and sends nothing while the change is active. The focus stays where it is, also on a focused Set.
- [x] AC5: While a row of the field list shows an active change, the list reads again with the same delays. When the change ends, the note goes and the row actions are enabled again. A failed change alone starts no timed read.
- [x] AC6: A `409 field_change_pending` answer to a field edit, retire, restore or promotion shows "This field is being changed. Try again when the change ends."
- [x] AC7: Spec 065 section g and the test plans of packets 112 and 114 record the accepted wait with a dated line. The PR draft holds a draft DEC text with the measured numbers. No file in `docs/requirements/` changes.

## Security review

- No permission, route, migration, index, setting or dependency change.
- `change_state` comes with the task read and keeps its authorisation (AC-25 rules 4 and 8). It holds a state only: no requester, kind, reason code or value. A failed change gives `null`.
- The new query has fixed text and bound parameters.
- The timed reads use the existing reloads, so purges, sign-out and session changes behave as before. They stop on a hidden page.

## Items for the approver

Draft DEC text (for `docs/requirements/07-decision-register.md`, not added by this packet):

> DEC-nn (2026-12-25). CF-10 edit wait on large fields. Approver: David Tidey.
>
> - Context: 04 section 5, "Write response" (C, DEC-11, DEC-31.1), sets a target for ordinary task edits. At least 95% get a saved acknowledgement within one second.
> - CF-10 (C) asks for one transaction for a conversion or an option removal. It allows batching only if measurement shows a need.
> - Measurement on the FIX-02 scale fixture: one conversion over 50,000 tasks (Priority, single-select to multi-select).
>   - The edit probes were SQL updates of the title of one affected task, with no lock timeout. They stand for an edit without custom values.
>   - Packet 112: the job ran 7,958 ms from start to commit. The probes sent before the commit waited 7,377, 7,361, 6,984, 5,990 and 3,309 ms.
>   - Packet 114: the activity entries became one statement. The job ran 6,309 ms. The probes waited 5,715, 5,710, 5,355, 4,359 and 1,533 ms.
>   - A probe sent after the commit waited 6.9 ms (packet 112) and 16.9 ms (packet 114).
>   - Edits without custom values wait for the commit, as the probes did.
>   - A value edit of an affected task gets the retryable `503 write_conflict_retry` after its retries (spec 110). The measurement did not time it.
> - Decision: the edit wait of a CF-10 job on a large field is an accepted deviation from the "Write response" target. A conversion or an option removal is a rare administrator action.
> - Batching and a change of the GIN index `ix_task_custom_values` are not made. They stay options for a later DEC.
> - The screens show the pending state. The task page shows "Waiting for the worker" or "Applying the change" next to the field and disables its edit control. The task page and the field list read again until the change ends (packet 117).
> - Scope: CF-10 jobs only. Every other task edit keeps the "Write response" target.

Other points:

- No message for `409 field_change_pending` on a task value edit. The server never sends it there. A value edit waits for the job locks or gets `503 write_conflict_retry` (packet 110). The task page now disables the controls instead, so a user does not start that edit.
- The task page reload also reads the first activity page, as after any live frame. So a loaded "Show more" page goes back to the first page after each timed read.
- An editor that opened before a type-changing conversion keeps its draft of the old type after the change ends. The live `task.changed` reload had the same behaviour before this packet. This packet does not change the editor.
  - Verified in the code: the job raises `detail_revision` of each task that holds a value of the field (`apply.py`, the value `UPDATE`). So the first Save gets `409 revision_conflict` with the current task (`edit.py`). The editor shows its conflict text and keeps the draft. A second Save sends the old draft, and the server checks it against the new type.
  - A task without a value of the field keeps its `detail_revision`. Its first Save goes straight to the check against the new type.
- The full `make e2e-dev` run of round 1 had one failure, `at108-back-forward.spec.ts`: a 240-second timeout while it waited for "Sign in". It passed alone in 7.3 seconds.
- `docs/ARCHITECTURE.md` does not name `change_state` yet. A later documents packet can add it with the other CF-10 additions of packets 110 to 116.

## Not in this PR (Follow-ups)

- The DEC entry itself. The approver records it in `docs/requirements/07-decision-register.md`.
- The `docs/ARCHITECTURE.md` record of `change_state`, with the other CF-10 additions.
- Screens to start a conversion or an option removal (out of scope since packet 110).
- On a failed background read, keep the last good field list and keep polling. Today the "could not be loaded" alert replaces the list, and the poll stops. The fix belongs in the shared `useApiData`.

## Checks

Round 3 (this tip):

- `make lint`: passed.
- `make test`: pytest 5364 passed in 1,525 seconds. Vitest 1549 of 1550 passed in 78 files.
  - `src/BoardLive.test.tsx` ("a focused Move to button keeps the focus during a held live reload and after it") failed once. The load average was about 7.
  - This packet does not change the board. Rerun alone 5 times on this branch: 5 passed. The whole file alone: 72 of 72 passed.
  - `scripts/eslint-config.test.mjs` passed in this run, with the default timeout. So the round 2 rerun on a worktree of `origin/main` was not necessary.
  - The web build and the no-eval check, run after it, passed.
- `make security`: passed.
- `make changelog-check`: passed, 53 fragments.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 142 of 142 passed in 14.5 minutes. The run removed all its resources.

Round 2:

- `make lint`: passed.
- `make test`: pytest 5364 passed in 1,622 seconds. Vitest 1548 of 1549 passed in 78 files.
  - `scripts/eslint-config.test.mjs` ("the normal lint run ignores the fixture and finds no error") timed out at 5,000 ms. The load average was about 12.5.
  - Rerun alone 4 times at the same load: the same timeout each time.
  - Rerun with `--testTimeout=60000`: all 6 tests passed in 7.5 seconds. So the test finds no lint error, and only its time limit fails under load.
  - The web build and the no-eval check, run after it, passed.
- `make security`: passed.
- `make changelog-check`: passed, 53 fragments.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
- `make e2e-dev`: not run again. Round 2 changes only `useChangePoll.ts` in web source, and its new test file.

Round 1:

- `make test`, after the fix of `VALUE_KEYS` and a "#175" comment: pytest 5364 passed, Vitest 1548 of 1548 passed, build and no-eval passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 141 passed, 1 failed (`at108-back-forward.spec.ts`, a 240-second timeout while it waited for "Sign in"). Rerun alone, it passed in 7.3 seconds. Each run removed all its resources.
