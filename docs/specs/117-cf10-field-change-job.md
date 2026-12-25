# Show CF-10 field changes on the task page and refresh the field list

**Spec file:** `docs/specs/117-cf10-field-change-job.md`  
**Spec slug:** cf10-field-change-job  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-25

## Problem statement

- Packets 112 and 114 measured the CF-10 job on 50,000 tasks. Edits of the affected tasks wait for the job transaction.
  - Packet 112: the job ran 7,958 ms. The longest probe wait was 7,377 ms.
  - Packet 114: the job ran 6,309 ms. The longest probe wait was 5,715 ms.
  - The write target is 95% within 1,000 ms (C, 04 section 5, "Write response").
- David accepts this wait for this rare administrator action (2026-12-25). Batching and the index change are not made.
- Instead, the screens tell people what happens:
  - The task page shows no change state. A user can start a value edit that then waits or gets `503`.
  - The field list shows "Applying the change", but it reads the list only once. The state and the disabled row actions stay until a reload (review of #175, finding 4).
  - A `409 field_change_pending` answer to a field action shows the general text "The field changed. Check the list and try again."
- Goal: the task page shows the change state of each field and holds its editor. The field list and the task page read again until the change ends. The field actions show a plain message for `409 field_change_pending`.
- Affected area: `api/src/pm/modules/fields/task_values.py`, `api/src/pm/modules/tasks/schemas.py`, `web/src/TaskFields.tsx`, `TaskDetail.tsx`, `FieldManager.tsx`, `fieldLabels.ts`, `fieldMessages.ts`, `taskApi.ts`, a new `web/src/useChangePoll.ts`, and the documents of packets 112, 114 and spec 065.
- Expected outcome: a user sees "Waiting for the worker" or "Applying the change" next to the value. The user cannot start an edit of that field until the change ends. The new value then shows without a reload.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Write response | C | `docs/requirements/04-non-functional-and-operations.md` section 5 | Not changed. The CF-10 edit wait on large fields stays. David accepts it. The PR draft holds a draft DEC text for the deviation. The screens show the pending state, as the row asks ("Show pending/failure states") |
| CF-10 | C | `docs/requirements/01-work-management.md` | Not changed. One transaction, no batching. The screens show the state of the change |
| CF-06, KX-07 | C | `docs/requirements/01-work-management.md` | The task page field section shows the change state next to the value |
| AC-25 rules 4 and 8 | C | `docs/requirements/03-access-control.md` | Not changed. The change state comes with the task read, under the same authorisation |
| Spec 065 section g, the field change states | New | `docs/specs/065-increment-3-design.md` | The task read names the active state of each field. Section g records the accepted wait |
| Spec 110 AC8 | New | `docs/specs/110-cf10-field-change-job.md` | The same state words on the task page. The field list reads again while a change is active |

## Scope

In scope:

- `change_state` on each item of `custom_fields` in the task read (`GET /api/v1/tasks/{task_id}` and every answer that holds a task detail).
- The task page: the state words next to the value, and Set and Save inactive with a reason. A timed read runs until the change ends.
- The field list: a timed read while a row shows an active change.
- The plain message for `409 field_change_pending` on the field form and the field action Dialogs.
- Dated lines in spec 065 section g and the test plans of packets 112 and 114.

Out of scope:

- The CF-10 job, its transaction, the run count, indexes, migrations, dependencies, requirements, ADRs and DECs. The DEC text is a draft in the PR draft only.
- A live subscription for field changes. The screens poll.
- A new route.
- A change of the shared `useApiData`. A later item keeps the last good field list after a failed background read and keeps polling.
- A message for `409 field_change_pending` on a task value edit. The server never sends it for a value edit. A value edit waits for the job locks, or gets `503 write_conflict_retry` after its retries (packet 110).

## Assumptions

- `uq_field_change_active` allows one active change for each field. So each field has at most one active state.
- A failed change writes no live event (spec 110). A done change writes `field.values_changed`, and the hub sends `task.changed` to open task pages. Only a timed read ends a wait for a failed change.
- The task page already reloads on window focus and on each live frame. The timed read uses the same reload.

## Design

### API: the change state on the task read

- `FieldValue` (`api/src/pm/modules/tasks/schemas.py`) gets `change_state`. It is `pending_dispatch`, `dispatched`, `running` or `null`.
- `task_fields()` reads the active changes of all fields of the task in one query:
  - `SELECT field_id, state FROM field_change WHERE field_id IN (...) AND state IN ('pending_dispatch', 'dispatched', 'running')`.
  - A task without a field sends no query.
  - So a task read sends at most one more query, for all fields together.
- A failed change gives `null` on the task read. Its reason code stays on the field list of the defining authority (packet 110).
- No new route, permission, migration or index. The task read keeps its authorisation.

### Web: the state words

- `activeChangeText()` in `fieldLabels.ts` gives "Waiting for the worker" for `pending_dispatch` and `dispatched`, and "Applying the change" for `running`. Else it gives null.
- The field list (`changeStatus()`) and the task page use it, so the words are the same.

### Web: the task page

- While a field has an active state, its item shows:
  - the value, as before
  - the state words, in a paragraph with `role="status"`
  - for a writer, the reason "You can set this field when the change ends."
- Set is inactive: `aria-disabled="true"`, and a click opens no editor. Its `aria-describedby` names the state words and the reason.
  - It is not `disabled`. A browser drops the focus of a control that becomes disabled (packet 105). A timed read can start the change while Set has the focus.
  - Tab still reaches it, so a screen reader user hears the reason.
- An editor that opened before the change keeps its draft. Its Save is inactive with the same description until the change ends. A submit sends nothing.
- The status region is polite (`role="status"`). It never takes the focus, as on the field list.

### Web: the timed read (`useChangePoll`)

- While a shown field has an active change, the screen reads again in the background.
- The delays are 3, 4, 5, 8 and 12 seconds, then 12 seconds for each later read.
- Each read waits for the one before it, so reads never overlap.
- The timer stops when no change is active, while the page is hidden (`visibilitychange`), and at unmount. A visible page starts again at 3 seconds.
- The field list reads the active and retired lists again (`FieldManager`). The task page reloads the task and its activity (`useTaskPage().reload`).
- The read that shows the end of the change also carries the new value.

### Web: the 409 message

- `fieldFailureMessage()` maps `field_change_pending` to "This field is being changed. Try again when the change ends."
- The field form, the retire, restore and promote Dialogs and the promotion preview use this function.

## Acceptance criteria

- AC1: The task read gives `change_state` on each field: `pending_dispatch`, `dispatched` or `running` while the field has an active change, else `null`. A failed or done change gives `null`. One query reads the state of all fields of the task, and a task without a field sends none. The authorisation of the task read does not change.
- AC2: The task page shows the state next to the value, in a polite status region. It shows "Waiting for the worker" for `pending_dispatch` and `dispatched`, and "Applying the change" for `running`. Set is inactive (`aria-disabled`), a click opens no editor, and its description names the state and the reason. A reader without the write role sees the state only.
- AC3: While a field of the task has an active change, the task page reads again. The delays are 3, 4, 5, 8 and 12 seconds, then 12 seconds. The reads stop when the change ends, while the page is hidden and after the page closes. The read that shows the end shows the new value and enables Set.
- AC4: An editor that opened before the change keeps its draft, and Save is inactive and sends nothing while the change is active. The focus stays where it is, also on a focused Set.
- AC5: While a row of the field list shows an active change, the list reads again with the same delays. When the change ends, the note goes and the row actions are enabled again. A failed change alone starts no timed read.
- AC6: A `409 field_change_pending` answer to a field edit, retire, restore or promotion shows "This field is being changed. Try again when the change ends."
- AC7: Spec 065 section g and the test plans of packets 112 and 114 record the accepted wait with a dated line. The PR draft holds a draft DEC text with the measured numbers. No file in `docs/requirements/` changes.

## Security considerations

- Auth/authz impact: none. `change_state` comes with the task read, which keeps its authorisation (AC-25 rules 4 and 8). It shows only for the fields that the task read already returns.
- Input handling or injection risk: none. The query has fixed text and bound parameters.
- Secrets or credential handling: none.
- Data exposure or privacy impact: low. A task reader learns that a field of the task has a change in progress. The state holds no requester, no kind, no reason code and no value. A failed change shows nothing on the task read.
- File system access impact: none.
- Network or external service impact: each open task page with an active change adds at most one task read and one activity read. They come every 3 to 12 seconds. The field list adds two list reads at the same rate. The timer stops on a hidden page.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the timed read uses the existing reload. A purge, a sign-out and a session change behave as for a live reload.

## Edge cases

- A change that fails: the next read shows no state, and the task page enables Set. The value does not change.
- A task with two fields, one with a change: only that field shows the state and holds its control.
- A failed background read on the field list: it shows the load alert, as on window focus. The timer stops, because the list shows no change. The next focus reads again. A later item keeps the last good list and keeps polling.
- A page hidden for a long time: no read while hidden. The first read comes 3 seconds after the page is visible again. The window focus reload of the page can come earlier.

## Test guidance

- AC1 -> `api/tests/test_task_field_change_state.py`
- AC2 -> `web/src/TaskFieldChange.test.tsx`: the three state cases, the reader without the write role
- AC3 -> `web/src/TaskFieldChange.test.tsx`: the read until the end, the back-off, the hidden page, the closed page, and `web/src/useChangePoll.test.tsx`: a rejected read
- AC4 -> `web/src/TaskFieldChange.test.tsx`: the open editor
- AC5 -> `web/src/FieldListRefresh.test.tsx`: the read until the end, the failed change, and `web/src/FieldChangeStatus.test.tsx`
- AC6 -> `web/src/FieldListRefresh.test.tsx`: the retire Dialog, the edit form, the edit and promotion messages
- AC7 -> review of the document lines and the PR draft

## Decision log

- 2026-12-25: the state goes on the existing task read. A new route is not necessary, and the page already reloads the task on each live frame.
- 2026-12-25: the task read gives active states only. The reason code of a failed change stays with the defining authority on the field list.
- 2026-12-25: no message for `409 field_change_pending` on a task value edit. The server never sends it there. A dead branch for it hides which answer the server sends.
- 2026-12-25: Set and Save use `aria-disabled`, as the Edit button of packet 105. A `disabled` control loses the focus when a timed read disables it.
- 2026-12-25: the delays rise from 3 to 12 seconds. A 50,000-task job runs 6 to 8 seconds, so the first two reads cover it. A stopped worker can keep a change active for minutes, and the longer delay keeps that cheap.
