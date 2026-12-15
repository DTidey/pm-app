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
| AT-31.6 | `TaskLive.test.tsx` "the editor keeps the draft and the focus, and shows Changed by with the current values" (B types during the reload). `live-task.spec.ts`, step "W edits the title" (`toBeFocused`) |
| AT-62.5 | `test_live_task_page.py::test_changes_reach_the_task_page` (the edit). `TaskLive.test.tsx` "a task.changed frame reloads the page once and shows the new values". `live-task.spec.ts`, step "W edits the title" |
| AT-62.19 | `test_changes_reach_the_task_page` (the move). `TaskLive.test.tsx` "a task.changed frame reloads ..." (status Done). `live-task.spec.ts`, step "W moves the task" |
| AT-62.20 | `test_changes_reach_the_task_page` (the assignee). `TaskLive.test.tsx` "a task.changed frame reloads ..." and "an assignee change shows the notice ...". `live-task.spec.ts`, step "W adds B as an assignee" |
| AT-63.1 | `TaskLive.test.tsx` "the editor keeps the draft and the focus ..." and "the notice names the last actor". `live-task.spec.ts`, step "W edits the title" |
| AT-63.2 | `TaskLive.test.tsx` "the editor keeps the draft and the focus ..." (the heading and "Current values"). `live-task.spec.ts`, step "W edits the title" |
| AT-63.3 | `TaskLive.test.tsx` "the editor keeps the draft and the focus ...". `live-task.spec.ts`, every step checks the draft |
| AT-63.4 | `TaskLive.test.tsx` "subscription.closed purges the page and the editor at once ..." and "a reload in flight at the purge applies nothing". Round 2: every test of `TaskLost.test.tsx` |
| AT-63.7 | `TaskLive.test.tsx` "subscription.closed purges ..." (the notice `EDITOR_CLOSED` names no task) and "a not-found reload after a frame closes the editor ...". `TaskLiveApp.test.tsx` (4001 and 401). Round 2: `TaskLost.test.tsx` (each not-found path and the `not_found` error) |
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

## Round 2 (Codex review of `911905b`)

### Generalising check of finding 1
Every place that receives a not-found answer for this task, and its test. All rows run `lose()` in `web/src/useTaskPage.ts`, which calls `purge()`. The `subscription.closed` path calls the same `purge()`.

| Path | Where the answer arrives | Behaviour | Test in `web/src/TaskLost.test.tsx` |
|---|---|---|---|
| Reload, task read | `reload()` in `useTaskPage.ts` | Purge at once, with no wait for the activity read | "a task 404 purges at once while the activity read is pending" |
| Reload, activity read | `reload()` | Purge at once, in both answer orders | "an activity 404 with a task 200 purges (task first)" and "(activity first)" |
| Show more activity | `loadMoreActivity()` | Purge at once | "a 404 of Load more activity purges the page at once" |
| Assignee candidates | `request()` through `getCandidates()` in `TaskAssignees.tsx` | Purge at once | "a 404 of the assignee candidates purges the page at once" |
| Project-link options | `request()` in `TaskProjectLink.tsx` | Purge at once | "a 404 of the project-link options purges the page at once" |
| Save of the editor | `write()` in `TaskEditForm.tsx` | Purge at once, no reload | "a 404 of Save of the editor purges the page at once" |
| Assignee add and remove | `write()` in `TaskAssignees.tsx` | Purge at once, no reload. Remove uses the same `change()` call as add | "a 404 of Add assignee purges the page at once" |
| Project-link write | `write(..., false)` in `TaskProjectLink.tsx` | No purge. The 404 is also the denial (DEC-37.8). The reload decides | "a 404 of the project-link write keeps the draft, and the reload decides" |
| A write answer after a purge | `write()` | Changes nothing and starts no reload | "a save that answers 200 after a 404 reload shows nothing and reloads nothing" |
| Subscription, `not_found` | `closed()` in `useLiveTask.ts` | Purge at once, then one reload | "a not_found error at subscribe purges at once, also when the reload gets a 500" and "... a network error" |
| Subscription, `limit` | `closed()` in `useLiveTask.ts` | One reload. The draft stays | "a limit error at subscribe keeps the task and the draft" |
| `TaskDetail.tsx` | the render check `editing && task === null` | Closes the editor with `EDITOR_CLOSED` for every purge above | the editor checks of each test (`expectPurged()`) |
| `useLiveTask.ts`, `task.changed` | no answer | Starts a reload only, so the reload rows apply | rows "Reload" above |

### New and changed tests
- `web/src/TaskLost.test.tsx` (new, 13 tests): findings 1 and 2.
- `web/src/live.test.ts`: "error closes the subscription with the kind error" now expects the code as a second argument. New: "an error without a string code passes no code".
- `web/src/TaskProjectLink.test.tsx` "no control when the options fail" uses a `500`. The route answers 404 only for an unreadable task, and that 404 now purges.
- `api/tests/test_live_task_page.py::test_late_commit_still_raises_the_counter`: the writer is `admin`. It asserts that `updated_by` names the admin and that the counter is higher than the value of the editor read.
- `api/tests/test_live_at100.py`: each run reads the counter of the shown task first and requires a rise of exactly `VISIBLE_CHANGES` (1).
- `e2e/tests/live-task.spec.ts`: a third user W (`admin`) writes. B sees "Changed by admin.".
- `web/src/BoardLive.test.tsx`: unchanged, and it passes.

### Red to green
- Findings 1 and 2: the 13 tests of `TaskLost.test.tsx` ran on `911905b` first. 11 failed, each for the intended reason ("This task was not found." missing, the task still on the page, or a fourth task read). The 2 tests that passed are the link denial and the `limit` code, which round 2 must keep. After the fix, 13 passed.
- Finding 3 and finding 4 are test-strength findings, and the code was correct. So the red step is a mutation run, with the old test as a control:

| Mutation | Old test (`911905b`) | New test |
|---|---|---|
| `_touch()` in `assignees.py` does not set `updated_by` | Passes | Fails |
| `_apply()` in `edit.py` also raises the counter of every other task | Passes | Fails |

- Mutation runs of the web fixes (each restored after the run):

| Change | Result |
|---|---|
| `request()` does not purge on not-found | 4 tests of `TaskLost.test.tsx` fail |
| `reload()` does not purge on a not-found read | 4 tests fail |
| `useLiveTask.ts` purges only on `access`, not on `not_found` | 2 tests fail |
| The project-link write purges on its 404 | 1 test fails |

## Round 3 (Codex review of `80732a0`)

### Generalising check of findings 1 and 2: every purge entry point
Every purge runs `purge()` in `web/src/useTaskPage.ts`. `purge()` clears the task and the activity, then calls `onPurge`. In `TaskDetail.tsx`, `onPurge` drops the live window and sets the notice to "This task is no longer available." with no alert. The render check `editing && task === null` then closes the editor and sets `EDITOR_CLOSED`.

| Entry point | Task and activity | Editor | Notice and alert | Waiting window |
|---|---|---|---|---|
| `subscription.closed {access}` | `TaskLive.test.tsx` "subscription.closed purges the page and the editor at once ..." | the same test | `TaskLost.test.tsx` "subscription.closed clears an earlier notice in the same way" | `TaskLive.test.tsx` "subscription.closed purges ..." (one reload only) |
| `error {code: not_found}` | `TaskLost.test.tsx` "a not_found error at subscribe purges at once ..." | the same test | the shared `onPurge` path. No separate test | the `closed` handler clears it first. No separate test |
| Reload, task 404 | `TaskLost.test.tsx` "a task 404 purges at once while the activity read is pending" | the same test | `TaskLost.test.tsx` "a not-found purge clears a notice of a successful add" and "... an alert of a failed add" | `TaskLost.test.tsx` "a not-found purge drops the waiting window of a frame" |
| Reload, activity 404 | `TaskLost.test.tsx` "an activity 404 with a task 200 purges" (both orders) | the same tests | the shared `onPurge` path. No separate test | the shared `onPurge` path. No separate test |
| Show more activity, candidates, link options, save, assignee add | `TaskLost.test.tsx` "a 404 of %s purges the page at once" (5 cases) | the same tests | the shared `onPurge` path. No separate test | the shared `onPurge` path. No separate test |

The cells without a separate test use the same `purge()` call, so the tests of the other rows cover the code.

### New tests
- `web/src/TaskLost.test.tsx`:
  - "a not-found purge clears a notice of a successful add"
  - "a not-found purge clears an alert of a failed add"
  - "subscription.closed clears an earlier notice in the same way"
  - "a not-found purge drops the waiting window of a frame"
- `api/tests/test_task_change_revision.py::test_etag_and_if_match_stay_on_the_detail_revision`.

### Red to green
- The 4 new web tests ran on `80732a0` first. 3 failed for the intended reason: the earlier notice stayed, the alert stayed, and a fourth task read went out. "subscription.closed clears an earlier notice in the same way" passed, because that path already called `report()`. After the fix, all 4 pass.
- Finding 3 is a test-strength finding. The red step is a mutation run, with the old test file as a control:

| Mutation | Old test file (`80732a0`) | New test |
|---|---|---|
| The `ETag` header holds `change_revision` | Passes | Fails |
| `If-Match` is compared with `change_revision` | Fails (`test_each_write_raises_by_one`) | Fails |

- Mutation runs of the web fix (each restored after the run):

| Change | Result |
|---|---|
| `onPurge` does not drop the live window | "a not-found purge drops the waiting window of a frame" fails |
| `onPurge` does not clear the alert | "a not-found purge clears an alert of a failed add" fails |
