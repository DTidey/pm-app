# Build the live task page and the open-editor notice

**Spec file:** `docs/specs/030-live-task-page.md`  
**Spec slug:** live-task-page  
**Status:** Draft  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-15

## Problem statement
- DEC-45 approves the live updates design of spec 025. Packets 026 to 029 built the outbox, the hub, `/api/v1/live`, the subscriptions and the live project board.
- The task page has no live code. A second user sees a change of the task only after a focus or a reload. RT-01 (C) needs the change "within about 1 second".
- RT-03 (C) needs the notice "Changed by <name>" in an open editor, the new values and the unsaved text kept. The page has no reliable way to detect a change. DEC-45.9 (C) decides a task counter, `change_revision`.
- Packet 030 is the fifth build packet (spec 025, "Build plan", 030).
- Goal: a live task page, the open-editor notice and the AC-29 exceptions on the task page.
- Affected area:
  - a migration and the task writes in `api/src/pm/modules/tasks/`
  - the task detail schema and its OpenAPI entry
  - the task page in `web/src/` and a new hook `web/src/useLiveTask.ts`
  - one Playwright case with three browser sessions.
- Expected outcome:
  - The task page shows a change of another user without a Refresh.
  - An open editor keeps its unsaved text. It shows "Changed by <name>" and the new values.
  - A user who loses read access sees the editor close with a notice that discloses nothing of the task.
  - After a reconnect, the page reads its data again. The server replays nothing.

## Build plan section 030 (spec 025, quoted)
> - Scope:
>   - the `task:{id}` subscription from `useTaskPage()`
>   - the reload on `task.changed`
>   - the "Changed by <name>" notice, the kept draft and base revision, and the AC-29 exceptions.
> - Migration: none.
> - Migration: `task.change_revision` (section e), the next free revision. No new grant.
> - AT: AT-63 (with an assignee-change case), AT-62 (task detail part), AT-65 (task detail part), AT-28 (the conflict path stays the same).
> - Test (New): a transaction that starts before the editor opens and commits after it. The notice still shows, with the correct name.
> - Depends on: 029.

Reading of the two "Migration:" lines: section 030 has two of them. DEC-45.9 (C) decides: "Packet 030 adds the column." This packet therefore adds the column in migration `0010`, the next free revision. "Migration: none" is a left-over line of the first draft of spec 025.

Mapping of each line to an acceptance criterion:

| Line of section 030 | AC |
|---|---|
| The `task:{id}` subscription from `useTaskPage()` | AC6 |
| The reload on `task.changed` | AC7 |
| The "Changed by <name>" notice | AC8 |
| The kept draft and base revision | AC8, AC9 |
| The AC-29 exceptions | AC10 |
| Migration: `task.change_revision`, the next free revision, no new grant (DEC-45.9) | AC1, AC2, AC3 |
| AT-63 (with an assignee-change case) | AC4, AC8, AC9, AC10, AC13 |
| AT-62 (task detail part) | AC4, AC7, AC13 |
| AT-65 (task detail part) | AC11 |
| AT-28 (the conflict path stays the same) | AC9 |
| Test (New): a transaction that starts before the editor opens and commits after it | AC5 |
| Depends on 029 | AC6 (the live client of packet 029) |

Spec 025, section e, is the design of this packet. Its write table gives the revisions of each write. Section "The writes and their revisions" below repeats it with the function names on main.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-01 | C | 01-work-management.md | A second viewer of a task detail sees a change without a manual refresh. Packet 033 measures the time |
| RT-03 | C | 01-work-management.md | The reload on `task.changed`, "Changed by <name>", the new values and the kept unsaved text |
| RT-03 exceptions | C (AC-29, DEC-37.3) | 01-work-management.md | The editor closes with a non-disclosing notice and discards its unsaved text when the user can no longer read the task |
| RT-05 | C | 01-work-management.md | Every refetch after an event or a reconnect is a background request without the marker |
| RT-07 | C | 01-work-management.md | After a reconnect, the task page reads its data again. No replay |
| D-05, CON-01 | C | 01-work-management.md | `If-Match` stays on `detail_revision`. The conflict flow of packet 019 does not change |
| AC-27 rules 15, 19 | C | 03-access-control.md, section 2.5 | The client side for the task topic: a non-disclosing message and a reload after a closed subscription |
| AC-29 rules 3, 4, 6 | C | 03-access-control.md, section 2.9 | The purge of the task page and its open editor. Results under the old authority are dropped |
| DEC-17 | C | 07-decision-register.md | Live updates do not interrupt the input of a user (AT-31.6) |
| DEC-29.1 | C | 07-decision-register.md | Invalidation only. The page reads the task again through the REST route |
| DEC-31.4 (300 ms) | C | ARCHITECTURE.md 6.6, 6.8 | The refetch debounce for the view |
| DEC-45.9 | C | 07-decision-register.md, section 5.24 | The task counter `change_revision`, `TaskDetail.change_revision` and `TaskDetail.updated_by` |
| DEC-45.14 | C | 07-decision-register.md, section 5.24 | The task detail is in the live scope of Increment 2 |
| DEC-47.14 | C | 07-decision-register.md | The live packets keep their order. Packet 030 comes after 029 |
| DEC-48 | C | 07-decision-register.md, section 5.27 | Every read carries the session token. A `401` takes the session-end path of packet 051. No new session logic |
| ARCHITECTURE.md 5.1 (`task`) | C / P | ARCHITECTURE.md | The column `change_revision` (C, DEC-45.9). Its type and default stay P (spec 025, section e) |

AT mapping:
- AT-62 (C), task detail part: a change, a move and an assignee change reach the open task detail of B (catalogue AT-62.5, AT-62.19, AT-62.20).
- AT-63 (C): "Changed by A", the new values and the kept unsaved text. The assignee-change case. The AC-29 exception. The CON-01 path on save (catalogue AT-63.1 to AT-63.7).
- AT-65 (C), task detail part: the reconnect refetch (catalogue AT-65.2, AT-65.7 to AT-65.9). The cases add a long outage, many changes and the board open at the same time.
- AT-28 (C): the conflict path stays the same.
- AT-31 (C / P): web tests of announcements without a focus move and of input that a reload does not interrupt (catalogue AT-31.6). Packet 033 runs the manual sessions.

## Scope
In scope:
- Migration `0010` (`down_revision` `0009`): the column `task.change_revision`, `bigint`, not null, default 1. No grant.
- `api/src/pm/modules/tasks/models.py`: the column.
- The task writes: each write of the write table raises `change_revision` by 1 in its update of the task row.
- `TaskDetail` in `api/src/pm/modules/tasks/schemas.py` and `detail.py`: the fields `change_revision` and `updated_by`. OpenAPI documents them.
- `web/src/live.ts`: the client accepts the frame type `task.changed`.
- `web/src/useLiveTask.ts` (new): the task subscription, the 300 ms debounce, the reload after `subscribed` and the AC-29 purge.
- `web/src/useTaskPage.ts`, `TaskDetail.tsx`, `TaskEditForm.tsx` and `taskApi.ts`: the purge, the notice and the new fields.
- pytest tests for the migration, the write rules, the detail fields, the live delivery and the late commit.
- Vitest tests with a fake socket.
- `e2e/tests/live-task.spec.ts`: one Playwright case with three browser sessions, and its project in `e2e/playwright.config.ts`.
- `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Packet 032: the `user:{id}` subscription, live notifications and polling. Packet 033: the measurements and the manual sessions.
- The team board (Increment 3). Comment notifications (Increment 3). The project page (Increment 4).
- A change of the live protocol in `api/src/pm/live/`. Every write of the write table already publishes `task.changed` (packet 026).
- A connection indicator on the task page. RT-02 and AT-62 name it for the board only.
- New session logic or new cross-tab logic. DEC-48 and packets 029 and 051 cover them.
- A new dependency.
- `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs, other specs and `.github/`. Refer to "Follow-ups".

## Assumptions
- The server is as packets 026 to 028 built it. The topic `task:{id}` has the read check of `GET /api/v1/tasks/{id}`. The frame is `{type: "task.changed", sub, task_id, change}`.
- The hub closes a `task:{id}` subscription with `subscription.closed {reason: access}` when its user loses read access (spec 025, section d). It sends `view.refetch` only to `user:{id}` subscriptions in Increment 2.
- Increment 2 has no field-level read access on a task. The RT-03 rule for one unreadable field therefore has no case yet. Custom fields come in Increment 3.
- The live client of packet 029 is one client for each signed-in tab. A 4001 close takes the session-end path of packet 051.

## Proposed behavior / API
### The migration (`0010_task_change_revision.py`)
- `upgrade()`: `ALTER TABLE task ADD COLUMN change_revision bigint NOT NULL DEFAULT 1`. PostgreSQL 17 stores the constant default in the catalogue, so existing rows get 1 without a table rewrite. The statement takes an `ACCESS EXCLUSIVE` lock on `task` for a short time, so it waits for open transactions on `task` (round 3).
- `downgrade()`: drop the column.
- No grant. The runtime role already has SELECT and UPDATE on `task` (revision `0004`).

### The writes and their revisions (spec 025, section e)
Each write raises `change_revision` by 1 in the `UPDATE` of the task row. That update runs after the task row lock (`_lock_task()`, `FOR NO KEY UPDATE`). The lock serialises the commits on one row, so the counter rises in commit order. The same update sets `updated_by` to the actor.

| Write (function on main) | Revisions it raises | `change_revision` | `task.changed` |
|---|---|---|---|
| Move (`_apply_move()` in `service.py`) | `workflow_revision` | +1 | `workflow` |
| Edit of title or description (`_apply()` in `edit.py`) | `detail_revision` | +1 | `detail` |
| Team change (`_apply()` in `edit.py`) | `scope_revision`, `detail_revision` | +1 | `scope` |
| Project-link change (`_apply()` in `edit.py`, packet 043) | `scope_revision`, `detail_revision` | +1 | `scope` |
| Assignee added or removed (`_touch()` in `assignees.py`) | none | +1 | `detail` |
| Reorder (`reorder.py`), and the neighbour ranks of a drop (`write_ranks()`) | none | none | none |
| Create (`create_task()`) | none, all start at 1 | starts at 1 | none |
| A write that changes nothing (a move to the current state, an existing assignee, an absent assignee, an edit with the current values) | none | none | none |

- The project-link change is not in the table of spec 025. Packet 043 added it later. DEC-45.9 says "raised under the task row lock by every change", so it raises the counter.
- C (D-05, CON-01): `If-Match` stays on `detail_revision`. An assignee change and a move do not raise `detail_revision`, so they do not make a save stale.

### `TaskDetail` (`GET /api/v1/tasks/{id}` and every answer that returns it)
- New `change_revision` (integer). The counter of the task row.
- New `updated_by` (`UserRef`: `id` and `name`). The actor of the latest committed change. After a create, it is the creator.
- These answers carry both fields, because they all use `read_detail()`:
  - the PATCH answer and the project-link answer
  - the assignee answers
  - the `current` record of a `409 revision_conflict`.
- OpenAPI lists both fields as required properties of `TaskDetail`.
- The `ETag` stays the detail revision.
- The board card (`TaskCard`) does not change.

### The task subscription (`web/src/useLiveTask.ts`)
- The task page subscribes to `task:{task_id}` while it is mounted and a live client exists. It uses `useLiveClient()` and `subscribe()` of packet 029. The unmount closes the subscription.
- `web/src/live.ts` accepts the frame type `task.changed` and gives it to the `frame` handler.
- `task.changed`: the first frame opens a 300 ms window (C, DEC-31.4). The window does not restart on later frames. When it ends, the page runs one background reload of the task and its activity.
- After each `subscribed`, also the first and also after a reconnect, the page runs one background reload. The server sends events only after its subscribe snapshot, so a load after `subscribed` misses nothing (RT-07).
- Every close of the connection drops the waiting window of the old connection. The reload after the next `subscribed` replaces it.
- Every live reload and every reconnect reload is a background request, without the marker (SES-01 item 3, AT-66).
- The newest load wins, as in packet 019. An older answer that arrives later changes nothing.

### The open-editor notice (`web/src/TaskEditForm.tsx`)
- The form keeps the draft and its base task. The base holds `detail_revision` and `change_revision`. A reload changes the `task` of the page, not the base or the draft.
- After a reload, the reloaded `change_revision` can differ from the base. The form then shows "Changed by <name>." The name is `updated_by.name` of the reloaded task, or "Unnamed user" for an empty name.
- The notice is in a polite live region (`role="status"`) that is always in the form. Focus does not move.
- Under the notice, the form lists the current values of the form fields that differ from the base. The labels are "Current title", "Current description" and "Current responsible team". The page also shows the new status, project, team, assignees, description and activity.
- A reload never replaces a field of the form. The user can type during a reload, and the focus and the caret stay.
- A change by the same user in another tab shows the name of the user.
- A save sends `If-Match` with the base `detail_revision`, as now.
  - An assignee change or a move does not raise `detail_revision`. The save then succeeds.
  - An edit by another user raises it. The save gets `409 revision_conflict`. The form shows `CONFLICT_MESSAGE` and keeps the draft. The base becomes the `current` record, so the notice goes (packet 019 round 2).

### The AC-29 exceptions on the task page
- `subscription.closed {reason: access}`: the page purges at once:
  1. It drops the waiting window.
  2. It drops every reload in flight and every write answer that arrives after the purge.
  3. It removes the task and the activity from the page.
  4. It closes the editor and discards its draft. The assignee control and the project-link control close with their loaded lists.
  5. The status line says "This task is no longer available." With an open editor, it adds "The editor closed and its unsaved text was discarded."
  6. It runs one background reload. The reload gets the not-found answer, or the task that the user can still read.
  7. After an ok load, the page subscribes again.
- Round 2: every not-found (404) answer of this task runs the same purge at once, through `purge()`. The page then shows "This task was not found." These answers are:
  - either read of the newest reload, the task or the activity. The purge does not wait for the other read, and its later answer changes nothing
  - Show more activity
  - the assignee candidates and the project-link options
  - the save of the editor, and the assignee add and remove.
- A write that started before the purge changes nothing when it answers, also with `200`. It starts no reload.
- Exception: a 404 of the project-link write is also the denial of the move (DEC-37.8). It does not purge. The reload after it decides.
- `error {code: not_found}` at subscribe: the denial of the subscription (AC-27 rule 4). The page purges at once, as for `subscription.closed`. Then it runs one background reload, and after an ok load it subscribes again. A reload that fails keeps nothing (round 2).
- `error` with another code (for example `limit`): the page runs one background reload and keeps the draft.
- The live client passes the code of an `error` frame to the `closed` handler as a second argument (round 2). The board of packet 029 ignores it.
- Round 3: every purge ends in one shared path. The purges are `subscription.closed {access}`, `error {code: not_found}` and each not-found answer. The shared path does three things:
  - It drops the waiting 300 ms window, so a frame before the purge starts no reload.
  - It replaces the notice and the alert of earlier actions with "This task is no longer available."
  - An open editor then adds the `EDITOR_CLOSED` notice.
- `view.refetch`: the page drops the reloads in flight and runs one background reload (AC-29 rule 2). Increment 2 sends it to `user:{id}` only. The handler exists for a later packet.
- A `401` of a page request and a 4001 close take the session-end path of packet 051 (`endSession()` in `App.tsx`). The screens unmount, so the task data and the draft go. The app reads `/me`. No request of the page goes out after it.
- The notice names no task, because the user can possibly no longer read it (AC-29 rule 3).

### Examples
```text
client -> {"type":"subscribe","sub":"s2","topic":"task:<id>"}
server -> {"type":"subscribed","sub":"s2"}             -> one background task and activity load
server -> {"type":"task.changed","sub":"s2","task_id":"<id>","change":"detail"}
                                                        -> 300 ms later: one background load
                                                        -> change_revision 4 != base 3
                                                        -> "Changed by Ada Lovelace."
server -> {"type":"subscription.closed","sub":"s2","reason":"access"}
                                                        -> purge, editor closes, one reload (404)
```

## Acceptance criteria
- AC1: Migration `0010` (`down_revision` `0009`) adds `task.change_revision`, `bigint`, not null, default 1. An existing task gets 1. The runtime grants on `task` do not change. A downgrade to `0009` drops the column, and an upgrade adds it again. Alembic has one head.
- AC2: Each write of the write table raises `change_revision` by exactly 1 and sets `updated_by` to the actor. These writes are the move, the edit, the team change, the project-link change and the assignee changes. A reorder, a drop that respaces its neighbours, a create and a write that changes nothing leave the counter of every task row unchanged. The other revisions follow packet 019 and packet 043, so an assignee change does not raise `detail_revision`. A save with the base `detail_revision` after an assignee change succeeds.
- AC3: `TaskDetail` has the keys `change_revision` and `updated_by` (`id` and `name`). The GET, PATCH, project-link and assignee answers have them, and so does the `current` record of a `409`. `updated_by` names the actor of the latest committed change. OpenAPI lists both as required properties. The `ETag` stays the detail revision.
- AC4: A `task:{id}` subscriber gets `task.changed` for an assignee change, an edit and a move of another user, with identifiers only. The next GET shows the raised `change_revision` and `updated_by` of that user.
- AC5: A write transaction can start before the editor reads the task and commit after that read. Its activity entry then sorts before the read time. After the commit, `change_revision` is still higher than the read value, and `updated_by` names the writer. A web test shows that the notice uses `change_revision` only, with an activity list that has no new entry.
- AC6: The task page subscribes to `task:{task_id}` through `useLiveClient()` while it is mounted and a client exists. The unmount sends `unsubscribe`. Without a client, the page subscribes to nothing and works as before. After each `subscribed`, also after a reconnect, the page runs one background reload of the task and the activity.
- AC7: Each `task.changed` frame joins a 300 ms window that starts at the first frame and does not restart. When the window ends, the page runs one background reload of the task and the activity. The page then shows the new title, description, status, team, project, assignees and activity. Every live and reconnect reload carries no `X-PM-Interaction` header. A frame of another `sub` changes nothing.
- AC8: The editor keeps its draft and its base. A reload can give a `change_revision` that differs from the base. The form then shows "Changed by <name>." with the name of `updated_by`. The text is in a polite live region that is always present. It lists the current values of the changed form fields. The draft is not replaced. A focused field keeps the focus and its text while the reload runs and after it. An assignee change shows the notice. A reload with the same `change_revision` shows no notice.
- AC9: After the notice, a save sends `If-Match` with the base `detail_revision`. After an assignee change, the save succeeds. After an edit of another user, the save gets the CON-01 conflict answer. The form shows `CONFLICT_MESSAGE` and keeps the unsaved text, and the notice goes. The conflict tests of packet 019 still pass unchanged (AT-28).
- AC10: `subscription.closed {reason: access}` purges the page at once. The waiting window, the reloads in flight and a late write answer are dropped. The task, the activity, the editor with its draft and the assignee and project-link controls go. The status line shows a notice that names no task. Then one background reload runs, and after an ok load the page subscribes again. Every not-found answer of this task runs the same purge at once. This covers either reload read, with no wait for the other read. It also covers Show more activity, the candidates, the link options, the save and the assignee writes. A later write answer then changes nothing and starts no reload. A 404 of the project-link write does not purge, and the reload decides. `error {code: not_found}` at subscribe purges at once, also when the reload then fails. Another error code starts one background reload and keeps the draft. Every purge drops the waiting window and replaces earlier notices and alerts with the text that names no task. A `401` of a live reload and a 4001 close take the session-end path. The page unmounts, and no request of the page goes out after it.
- AC11: Every close other than 4001 drops the waiting window of the old connection. After the reconnect and `subscribed`, the page reloads once and matches the saved state. This holds after a long outage and after many changes. No change is applied from a replay. With the board and the task page open on one client, both views reload after the reconnect.
- AC12: The live notices use polite live regions. A live reload, a purge and a reconnect move no focus.
- AC13: The Playwright case `live-task.spec.ts` uses three browser sessions. A creates the task. B has the task open in the editor with unsaved text. W edits the task and then adds an assignee. B sees "Changed by" with the name of W, the new values and the unsaved text, without a reload. W then moves the task, and the page of B shows the new status. `make e2e-dev` passes every test.
- AC14: No file in `api/src/pm/live/` changes, and no dependency changes. `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft describe the packet. The PR draft states that migration `0010` on the shared development database needs the approval of David after the merge.

## Security considerations
- Auth/authz impact:
  - The server stays the authority. The page reads every value through `GET /api/v1/tasks/{id}`, which applies POL-01. A frame never carries a value (DEC-29.1).
  - The subscription uses the read check of packet 028. A denial is `error {code: not_found}`.
  - The purge removes the task data at once on `subscription.closed` and on `error {code: not_found}`. Every not-found answer of this task does the same (AC-29 rules 3, 4 and 6).
- Input handling or injection risk: the client acts only on known frame types of a known `sub`. No frame text reaches the page. React escapes the name of `updated_by`.
- Secrets or credential handling: none. The live client of packet 029 sends the CSRF token in `hello` only.
- Data exposure or privacy impact:
  - `updated_by` shows the name of the last actor to every reader of the task. The activity of the task already shows the actor of each entry to the same readers (ACT-01). No email leaves the server.
  - The purge notice names no task.
- File system access impact: none.
- Network or external service impact: one more subscription on the existing connection of the tab. One background reload for each window of frames.
- Dependency or supply-chain impact: none.
- Database impact:
  - The migration adds one column with a constant default. PostgreSQL 17 then rewrites no table. No new grant.
  - `ALTER TABLE ... ADD COLUMN` takes an `ACCESS EXCLUSIVE` lock on `task` for a short time. It waits for open transactions on `task` (round 3).
  - The task writes raise the counter in their existing `UPDATE` of the locked task row. They reuse their row locks, so the DEC-29.4 lock order does not change.
- Security notes for reviewers/testers: examine `purge()` in `web/src/useTaskPage.ts`, `web/src/useLiveTask.ts` and `read_detail()` in `api/src/pm/modules/tasks/detail.py`.

## Edge cases
- Two `task.changed` frames in one window: one reload.
- A frame during a reload: a new window and one more reload. The newest load wins.
- A user writes from the same page while the editor is open, for example an assignee change. The counter rises, and the form shows "Changed by" with the name of the user.
- A save of the editor: the editor closes after the answer. A later frame of the own save reloads the page and shows no notice.
- A conflict: the base becomes the current record, so the notice goes. A later change of another user shows it again.
- A 4001 while a window waits: the timer stops, and no reload goes out.
- A purge while a write runs: the write answer changes nothing, and the form is gone.
- A subscription closed for access, then access comes back: the reload shows the task, and the page subscribes again.
- A reload that fails (for example a 503) keeps the shown task and the draft, as in packet 019.

## Test guidance
- AC1 -> `api/tests/test_task_change_revision_migration.py`
- AC2, AC3 -> `api/tests/test_task_change_revision.py`, `api/tests/test_task_detail_api.py`
- AC4, AC5 -> `api/tests/test_live_task_page.py`
- AC5 (client), AC6, AC7, AC8, AC9, AC10, AC11, AC12 -> `web/src/TaskLive.test.tsx`
- AC6 (frame type) -> `web/src/live.test.ts`
- AC9 (AT-28) -> `web/src/TaskDetail.test.tsx` (unchanged conflict tests)
- AC10 (401, 4001) -> `web/src/TaskLiveApp.test.tsx`
- AC10 (round 2: not-found answers, `not_found` error) -> `web/src/TaskLost.test.tsx`, `web/src/live.test.ts`
- AC5 (round 2: third writer), AT-100 counter rise -> `api/tests/test_live_task_page.py`, `api/tests/test_live_at100.py`
- AC13 -> `e2e/tests/live-task.spec.ts` in `make e2e-dev`
- AC14 -> `git diff --stat origin/main`, review of the documents

Test plan: `docs/test-plans/030-live-task-page.md`

## Follow-ups
- ARCHITECTURE.md section 5.1, the `task` row, for the next docs sync:
  - "Migration revision `0010` (packet 030) adds `change_revision`."
  - Name the project-link change as a write that raises the counter.
- Spec 025, section e: the write table can add the project-link change of packet 043. The second "Migration:" line of section 030 replaces the first.
- Packet 032: subscribe to `user:{id}` with the same client. The task page needs no change for it.
- Packet 033: measure AT-62 for the task detail (AT-130). Run the manual screen-reader sessions with a live change during an edit (AT-31, AT-136).

## Risks and open items
- Migration `0010` on the shared development database needs the approval of David after the merge.
- A user who changes the task from the same page while the editor is open sees "Changed by" with the own name. RT-03 names changes by another user. The notice is true, and it does not discard text.
- A purge that removes the focused field drops the focus to the document. The page does not move the focus itself (packet 029, the same rule for the create form).

## Decision log
- 2026-12-15: packet 030 adds the column, as DEC-45.9 decides. Reason: section 030 of spec 025 has two "Migration:" lines, and DEC-45.9 is the decision.
- 2026-12-15: the project-link change raises `change_revision`. Reason: DEC-45.9 says "raised under the task row lock by every change", and the link change shows on the task page.
- 2026-12-15: the reload after every `subscribed`, also the first. Reason: the packet 029 rule. A load that started before `subscribed` can miss a change.
- Superseded in round 2: "an `error` at subscribe reloads and does not purge."
- 2026-12-15, round 2: `error {code: not_found}` purges at once, then reloads. Other codes reload and keep the draft. Reason: `not_found` is the denial of the subscription (AC-27 rule 4). A failed reload must not keep the task on a connection with no subscription.
- 2026-12-15, round 2: every not-found answer of this task purges at once through one helper. Reason: a 404 of either read, or of a write, means the same loss. The project-link write is the exception, because its 404 is also a denial (DEC-37.8).
- 2026-12-15: `updated_by.name` is read in the read snapshot of the detail. Reason: one query, and the name is the current profile name, as for the activity actor.
- 2026-12-15: no connection indicator on the task page. Reason: RT-02 and AT-62 name the indicator for the board only.

## Review round 2
Codex reviewed `911905b`. Hermes found four findings valid. All four are fixed:
- Finding 1: a not-found answer of either reload read, and of every other request of this task, now purges at once through `purge()`. A write that answers later changes nothing.
- Finding 2: the live client passes the error code. `error {code: not_found}` purges at once, also when the reload fails.
- Finding 3: the late-commit test and the Playwright case write as a third user. `updated_by` must name that writer.
- Finding 4: the AT-100 runs require a rise of exactly one of the counter of the shown task in each run.

## Review round 3
Codex reviewed `80732a0`. Hermes found five findings valid. All five are fixed:
- Finding 1: every purge replaces the earlier notice and alert with "This task is no longer available." One callback of the page does it.
- Finding 2: the same callback drops the waiting window of the live hook.
- Finding 3: an API test shows that `ETag` and `If-Match` use `detail_revision` when it differs from `change_revision`.
- Finding 4: the documents state the short `ACCESS EXCLUSIVE` lock of the migration.
- Finding 5: one sentence of the PR draft is in the simple tense.
