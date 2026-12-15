# Test Plan: live-task-page

Path: `docs/test-plans/030-live-task-page.md`

## What changed
- Migration `0010`: the column `task.change_revision`. No grant.
- Six writes raise the counter by 1 in their update of the task row. They are the move, the edit, the team change, the project-link change and the assignee changes.
- `TaskDetail` adds `change_revision` and `updated_by`. OpenAPI lists both.
- `web/src/live.ts` accepts `task.changed`. New hook `web/src/useLiveTask.ts`.
- `useTaskPage.ts` gets `purge()`. `TaskDetail.tsx` wires the live hook and closes the editor on a purge. `TaskEditForm.tsx` shows "Changed by <name>".
- New Playwright case `e2e/tests/live-task.spec.ts` and its project `live-task`.

## Acceptance tests (06)
- AT-62 (C), task detail part: `api/tests/test_live_task_page.py`, `web/src/TaskLive.test.tsx` and `e2e/tests/live-task.spec.ts`.
- AT-63 (C), with the assignee-change case: `web/src/TaskLive.test.tsx`, `web/src/TaskLiveApp.test.tsx` and `e2e/tests/live-task.spec.ts`.
- AT-65 (C), task detail part: `web/src/TaskLive.test.tsx`.
- AT-28 (C): the conflict tests of packet 019 in `web/src/TaskDetail.test.tsx` pass unchanged. `api/tests/test_task_change_revision.py` and the Playwright case add the live path.
- AT-31 (C / P): the tests of input and focus during a live reload. Packet 033 runs the manual sessions.

## Catalogue cases (`docs/acceptance/increment-2-catalogue.md`)
Packet 030 owns 15 atomic cases. Each one maps to a test.

| Case | Test |
|---|---|
| AT-31.6 | `TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values" (B types during the reload). `live-task.spec.ts`, step "A edits the title" (`toBeFocused`) |
| AT-62.5 | `test_live_task_page.py::test_changes_reach_the_task_page` (the edit). `TaskLive.test.tsx` "a task.changed frame reloads the page once and shows the new values". `live-task.spec.ts`, step "A edits the title" |
| AT-62.19 | `test_changes_reach_the_task_page` (the move). `TaskLive.test.tsx` "a task.changed frame reloads ..." (status Done). `live-task.spec.ts`, step "A moves the task" |
| AT-62.20 | `test_changes_reach_the_task_page` (the assignee). `TaskLive.test.tsx` "a task.changed frame reloads ..." and "an assignee change shows the notice ...". `live-task.spec.ts`, step "A adds B as an assignee" |
| AT-63.1 | `TaskLive.test.tsx` "the editor keeps the draft and the focus ..." and "the notice names the last actor". `live-task.spec.ts`, step "A edits the title" |
| AT-63.2 | `TaskLive.test.tsx` "the editor keeps the draft and the focus ..." (the heading and "Current values"). `live-task.spec.ts`, step "A edits the title" |
| AT-63.3 | `TaskLive.test.tsx` "the editor keeps the draft and the focus ...". `live-task.spec.ts`, every step checks the draft |
| AT-63.4 | `TaskLive.test.tsx` "subscription.closed purges the page and the editor at once ..." and "a reload in flight at the purge applies nothing" |
| AT-63.7 | `TaskLive.test.tsx` "subscription.closed purges ..." (the notice `EDITOR_CLOSED` names no task) and "a not-found reload after a frame closes the editor ...". `TaskLiveApp.test.tsx` (4001 and 401) |
| AT-63.5 | `TaskLive.test.tsx` "after an edit of another user, the save conflicts ...". `live-task.spec.ts`, step "B saves with the old revision" |
| AT-63.6 | The same two tests: the draft stays after the conflict message |
| AT-65.2 | `TaskLive.test.tsx` "a reconnect drops the window of the old connection and reloads once after subscribed" |
| AT-65.7 | `TaskLive.test.tsx` "a long outage with many changes ends with one load of the saved state" (refused attempts) |
| AT-65.8 | The same test: 30 assignees and counter 40 in the saved state, one load |
| AT-65.9 | `TaskLive.test.tsx` "the board and the task page both reload after a reconnect" |

## Acceptance criteria coverage
- AC1 (migration): `api/tests/test_task_change_revision_migration.py`
  - `test_column_shape`, `test_new_task_starts_at_one`
  - `test_runtime_grants_unchanged` (the runtime role raises the counter and cannot drop the column)
  - `test_single_head`, `test_upgrade_and_downgrade` (an existing row of `0009` gets 1. Down to `0009` and up again)
- AC2 (write rules): `api/tests/test_task_change_revision.py`
  - `test_each_write_raises_by_one` (edit, assignee add, assignee remove, move, team change, project-link change)
  - `test_no_change_keeps_the_counter`, `test_reorder_and_respace_keep_the_counter`
  - `test_save_after_assignee_change`
- AC3 (`TaskDetail`): `test_create_starts_at_one`, `test_conflict_current_names_the_winner`, `test_openapi_documents_the_fields`, `test_updated_by_reads_the_current_name`. `DETAIL_KEYS` in `api/tests/detail_support.py` adds the two keys, so every detail key test of packets 019 and 043 checks them.
- AC4 (live delivery): `api/tests/test_live_task_page.py::test_changes_reach_the_task_page`
- AC5 (late commit): `test_live_task_page.py::test_late_commit_still_raises_the_counter`. Client: `TaskLive.test.tsx` "the notice follows change_revision only, not the activity"
- AC6 (subscription):
  - `TaskLive.test.tsx` "the page subscribes to its task topic, reloads after subscribed and unsubscribes on unmount"
  - `TaskLive.test.tsx` "a page without a live client subscribes to nothing"
  - `live.test.ts` "a task.changed frame of an open sub reaches the frame handler"
- AC7 (reload): `TaskLive.test.tsx`
  - "a task.changed frame reloads the page once and shows the new values, without the marker"
  - "frames of another sub or another task reload nothing"
  - "the debounce window starts at the first frame and does not restart"
- AC8 (notice): `TaskLive.test.tsx`
  - "the editor keeps the draft and the focus, and shows Changed by with the current values"
  - "an assignee change shows the notice, and the save with the base revision succeeds"
  - "the notice follows change_revision only, not the activity"
  - "the notice names the last actor" (own name, empty name)
- AC9 (save): `TaskLive.test.tsx` "an assignee change shows the notice, and the save ..." and "after an edit of another user, the save conflicts ...". `TaskDetail.test.tsx` conflict tests (AT-28), unchanged
- AC10 (AC-29 exceptions): `TaskLive.test.tsx`
  - "subscription.closed purges the page and the editor at once, then the reload shows not found"
  - "a reload in flight at the purge applies nothing"
  - "a save that answers after the purge reports nothing and shows nothing"
  - "after subscription.closed and an ok reload, the page subscribes again"
  - "a not-found reload after a frame closes the editor and discards the draft"
  - "an error at subscribe reloads once and keeps the draft of a readable task"
  - "view.refetch reloads, and the older reload in flight applies nothing"
  - `TaskLiveApp.test.tsx` "a 4001 close removes the task page and its draft at once, and only /me goes out"
  - `TaskLiveApp.test.tsx` "a live reload that answers 401 ends the session and removes the task page and its draft"
- AC11 (reconnect): `TaskLive.test.tsx`
  - "a reconnect drops the window ..." and "a long outage ..."
  - "the board and the task page both reload after a reconnect"
- AC12 (focus): `TaskLive.test.tsx`
  - "a live reload and a purge move no focus"
  - the focus check of "the editor keeps the draft and the focus ..."
- AC13 (Playwright): `e2e/tests/live-task.spec.ts` in `make e2e-dev`
- AC14 (no protocol change): `git diff --stat origin/main -- api/src/pm/live` is empty. Review of the documents

## Existing tests that change
- `api/tests/detail_support.py`: `DETAIL_KEYS` adds `change_revision` and `updated_by`.
- `api/tests/test_database.py`: the Alembic head is `0010`.
- `api/tests/test_task_drop_api.py::test_drop_is_one_narrow_write`: a drop also changes `change_revision`.
- `api/tests/test_live_at100.py`: the two runs leave out `change_revision`, as they leave out `detail_revision`. Both count the visible edits of this task. No change of another task raises them.
- `web/src/live.test.ts`: the example of a frame type of a later packet is `notifications.changed`, because `task.changed` is now known.
- `web/src/TaskDetail.test.tsx` and `web/src/TaskProjectLink.test.tsx`: the task factories add the two fields.

## Edge cases
- From spec:
  - Two frames in one window: one reload ("a task.changed frame reloads the page once ...").
  - A purge while a write runs: "a save that answers after the purge reports nothing and shows nothing".
  - A conflict ends the notice: "after an edit of another user, the save conflicts ...".
  - A subscription closed for access, then access back: "after subscription.closed and an ok reload, the page subscribes again".
  - A failed reload keeps the task and the draft: packet 019 test "a failed reload after a conflict keeps the draft" in `TaskDetail.test.tsx`.
- Additional adversarial cases:
  - Rejected writes (a stale move, a denied edit, an invalid title) raise nothing: `test_rejected_writes_keep_the_counter`.
  - Two concurrent assignee adds lose no increment: `test_concurrent_writes_lose_no_increment`.
  - A drop that respaces equal-key neighbours raises only the moved task: `test_reorder_and_respace_keep_the_counter`.
  - A frame that names another task, a frame of another sub and a board frame on the task sub reload nothing. Test: "frames of another sub or another task reload nothing".
  - An empty profile name shows "Unnamed user": "the notice names the last actor".
  - A reload in flight at the purge, with task data in its answer, shows nothing: "a reload in flight at the purge applies nothing".
  - An `error` with the code `limit` keeps the draft: "an error at subscribe reloads once and keeps the draft of a readable task".

## Mutation runs
Each run changed one rule, ran the named test and restored the file.

| Change | Test | Result |
|---|---|---|
| `write()` in `useTaskPage.ts` ignores the purge generation | "a save that answers after the purge ..." | Fails |
| `TaskDetail.tsx` does not close the editor when the task goes | the editor tests | 2 fail |
| `useLiveTask.ts` restarts the window on each frame | "the debounce window starts at the first frame ..." | Fails |
| `reset` of `useLiveTask.ts` keeps the window | "a reconnect drops the window ..." | Fails |
| `purge()` does not advance the load counter | "a reload in flight at the purge applies nothing" | Passes. The purge reload also drops older loads. The log explains why the line stays |

## Notes
- Flaky risks:
  - The web tests use real timers for the 300 ms window, as `BoardLive.test.tsx` does. The margins are at least 60 ms.
  - The late-commit API test waits for a known lock holder through `pg_blocking_pids()` (packet 052), not for a time.
- Determinism considerations:
  - The live client uses `random: () => 0`, so the first retry waits 1 second.
  - The Playwright case writes only after the server confirmed the task subscription of B. It records the `subscribed` frame through `routeWebSocket`.
