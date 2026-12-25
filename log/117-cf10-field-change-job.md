# Packet 117: CF-10 field changes on the task page

## 2026-12-25: the state on the existing task read

- The task page reads `GET /api/v1/tasks/{task_id}`. Its `custom_fields` list is built in `task_fields()`. That read did not carry the change state.
- `task_fields()` now runs one more query for all fields of the task. It reads `field_id` and `state` of the active rows of `field_change`. `uq_field_change_active` allows one such row for each field, so a dictionary by field ID is exact.
- A task without a field sends no query. So a task read sends at most one more statement. `test_one_query_for_all_fields` counts the statements that name `field_change`.
- No new route. The live `task.changed` frame and the window focus already reload this read, so the state comes with every reload.
- The field list helper `change_states()` reads the latest change of each field with `DISTINCT ON`, also failed ones. The task page needs active states only, so the simpler query fits. It uses the partial unique index.

## 2026-12-25: no failed state on the task read

- The field list shows a failed change with its reason code to the defining authority. A task reader is any reader of the task. The reason sentences talk about the requester and the worker. They do not help a task reader, and the field accepts a new request at once.
- So the task read gives `null` for a failed change, and the task page enables Set again.

## 2026-12-25: no 409 message on a task value edit

- The brief asks for the plain message on a 409 `field_change_pending` answer "to an edit of a task field or a field action".
- The server sends `field_change_pending` only from the definition routes (`refuse_when_pending()` in `service.py` and `changes.py`). A task value edit never gets it. It waits for the job locks, or gets `503 write_conflict_retry` after its retries (packet 110).
- A branch for an answer the server never sends is dead code. The task page disables Set and Save while the change is active, so a user does not start the edit that waits. The `503` keeps its "The save failed. Try again." text.
- The field actions get the message through `fieldFailureMessage()`, which the field form, the action Dialogs and the promotion preview all use.

## 2026-12-25: the timed read

- A failed change writes no outbox event. So the live hub cannot end a wait for a failed change, and a timed read is needed. The brief excludes a live subscription for field changes.
- The delays are 3, 4, 5, 8 and 12 seconds, then 12 seconds. A 50,000-task job runs 6 to 8 seconds (packets 112 and 114), so the first two reads usually see the end. A stopped worker can keep a change active for minutes, and 12 seconds keeps that cheap.
- Each read waits for the one before it. `useApiData().reload` and `useTaskPage().reload` give a promise that ends with the newest answer.
- The hook follows `document.visibilityState`, as `useNotificationFeed.ts` does. A visible page starts again at 3 seconds. The existing window focus reload can come first.
- The task page reload also reads the first activity page. A live frame starts the same reload. So a loaded "Show more" page goes back to the first page, as after any live frame.

## 2026-12-25: the open editor

- An editor that opened before the change starts keeps its draft. The brief asks to disable the edit control. An open editor is an edit control too, so Save is inactive with the same description, and a submit sends nothing.
- The draft is not discarded. After a done change, the save gets `409` on the old `detail_revision` (P, ARCHITECTURE.md 5.2), and `TaskFields` shows its conflict text with the new value.

## 2026-12-25: screen reader behaviour

- The note is a `role="status"` paragraph, as on the field list (packet 110). It is polite and takes no focus.
- It shows only while a change is active, as on the field list. The page notice keeps its own status region.
- Set and Save use `aria-disabled`, not `disabled`, as the Edit button of packet 105. A timed read can start a change while Set has the focus. Chromium drops the focus of a control that becomes disabled (packet 105), and the focus then falls to the page body.
- With `aria-disabled`, Set stays in the Tab order. Its `aria-describedby` names the note and the reason, so a screen reader user hears why it does nothing. A click opens no editor, and a submit of Save sends nothing.
- The field item moved from `TaskFields` to `FieldItem`, with no change of the markup order. So `TaskFields` stays within the function limit of AGENTS.md.

## 2026-12-25: round 2 (review of 7371f65)

- `useChangePoll` called `.finally()` on the read promise. A rejected read then gave an unhandled rejection from the derived promise. A `.catch()` before `.finally()` now ends it, and the next read comes after the next delay. `useChangePoll.test.tsx` failed without the catch.
- The test plan mapped the packet to AT-58. AT-58 is "Type changes and option removal mapping", and packet 110 tests it. This packet shows the state during that job. The row now says "support only".
- The spec decision log used "would" for possibility. It now uses the simple present tense.
- The PR draft names what an old editor gets after a conversion. The job raises `detail_revision` only on tasks that hold a value of the field (`apply.py`). `edit.py` answers `409 revision_conflict` for an old `If-Match`.

## 2026-12-25: round 3 (review of 9f20d8d)

- The draft DEC said a value edit gets `503` "after its 2-second lock bound". Spec 110 says "after the retries", so the draft, the spec and this log now say "after its retries".
- The measurement probes were `UPDATE task SET title = title` statements with no lock timeout (`api/tests/measure/cf10.py`). The draft DEC now names them as edits without custom values. The measurement did not time a value edit.
- The post-commit probes waited 6.9 ms (packet 112) and 16.9 ms (packet 114). The draft said "7 to 17 ms". It now gives both values.
- The other added numbers match the result tables of the 112 and 114 test plans.
- A failed background read of the field list replaces the list with the alert, and the poll stops. The fix belongs in the shared `useApiData`, so it is a follow-up item.
- A UI test now covers the 409 message in the field edit form. It fails without the mapping in `fieldMessages.ts`.
