# Add task archive and restore

**Spec file:** `docs/specs/157-task-archive-writes.md`  
**Spec slug:** task-archive-writes  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- A Contributor or administrator who can read a task must archive and restore it (AC-14, D-04, LIF-02). Main has the `task.archived` column, but no route writes it.
- Each archive and restore is an access change (AC-25 rule 20). It must bump the disclosure revision in its transaction.
- A restored task must go to the bottom of its column on each board where it returns (AT-95.14, DEC-50.4).
- The task page shows only the text "(archived)". D-06 asks for the reason: the task flag, the project flag or both.
- This packet is build packet I4-12a of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-14 | C | 03-access-control | A Contributor or administrator with task access archives and restores the task. The archive state never broadens visibility |
| AC-17 | C (DEC-01) | 03-access-control | An operational task needs membership of its team, or the administrator role |
| AC-02 | C | 03-access-control | A Portfolio viewer reads no task record, so a viewer gets the answer for a missing task |
| AC-25 rule 20 | C | 03-access-control | Each archive and restore increments the disclosure revision |
| AC-28 rules 1, 2 and 5 | C | 03-access-control | The check runs inside the write transaction, after the disclosure revision lock |
| D-04 | C / P | 01-work-management | The task flag is separate from the workflow state and the project flag. The "Archive a task" row is P |
| D-06 | C (DEC-37.3) | 01-work-management | The labels of an effectively archived task |
| LIF-02 | C (DEC-04) | 01-work-management | A restore inside an archived project clears the task flag only |
| LIF-03, row "Archive or restore a task" | C (DEC-37.3) | 01-work-management | Allowed in every lifecycle state |
| ACT-01 | C | 01-work-management | `task.archived` and `task.restored` entries |
| CON-01 | C | 01-work-management | `If-Match` holds the scope revision |
| DEC-29.1, DEC-29.4 | C | 07-decision-register | The board departure event and the lock order |
| DEC-50.4 | C | 07-decision-register | AT-95.14: a restored task goes to the bottom of its column |
| DEC-62.15 | C | 07-decision-register | `Timeouts(lock="2s", statement="10s")` for each access-change write |
| DEC-62.18 | C | 07-decision-register | Builds I4-12a as spec 147 designs it |
| ARCHITECTURE.md 5.3 | P | ARCHITECTURE.md | "Bottom" is computed in the same transaction as the change |
| Increment 4 catalogue, I4-12a rows | C / P | docs/acceptance/increment-4-catalogue.md | The test names hold the child case IDs. AT-26.1 to AT-26.3, AT-27.7 to AT-27.10, AT-27.13, AT-27.17, AT-27.18, AT-27.21, AT-27.22, AT-38.36 to AT-38.38, AT-62.45 to AT-62.49, AT-78.6, AT-78.7, AT-95.14, AT-95.31, AT-95.32, AT-95.35 and AT-121.56 to AT-121.68 |

## Scope

In scope:

- Migration `0019`, with the content of the `0021` row of spec 147, section i.
- `POST /api/v1/tasks/{task_id}/archive` and `POST /api/v1/tasks/{task_id}/restore`, with `If-Match`.
- The actions `task.archive` and `task.restore`.
- The disclosure bump, the activity entries and the live events.
- The restore ranks.
- `archive_labels` on the task detail, the My tasks rows and the search task rows.
- The project board of an archived project holds no task (D-06, AT-26.2).
- The archive and restore control of the task page, and the labels in the web.
- The page of an effectively archived task offers no other write control (AT-27.18, LIF-02).

Out of scope / non-goals:

- I4-12b: the project archive and restore, migration `0022`, `project.archive_changed`.
- I4-12c: the LIF-03 suite.
- I4-13: the archived views, the archived task lists and the archive switches of search and My tasks.
- I4-14: bulk archive.
- RAG, written updates, grants, custom fields.
- Changes to the requirement documents, the register, ARCHITECTURE.md, the ADRs and spec 147. "Follow-ups" lists them.

## Assumptions

- Packet 155 holds migration `0018`, and packet 156 changes `api/src/pm/policy/actor.py` and `selectors.py`. This packet does not edit their files.
- On main, every task read path except the task page leaves archived tasks out.

## Proposed behavior / API

### Public interface

| Method and path | Body | Answer |
|---|---|---|
| `POST /api/v1/tasks/{task_id}/archive` | None. `If-Match: "<scope_revision>"` | `200` with `TaskDetail`. The `ETag` is the detail revision |
| `POST /api/v1/tasks/{task_id}/restore` | None. `If-Match: "<scope_revision>"` | `200` with `TaskDetail` |

Error answers:

- `401`: no valid session. `403 csrf_rejected`: no CSRF token.
- `403 forbidden`: a reader without the authority. With the rule below, no reader reaches it, because a reader of an operational task is already a member of its team.
- `404 not_found`: a missing task, or a task that the actor cannot read. A Portfolio viewer reads no task (AC-02), so a viewer always gets `404`.
- `409 revision_conflict`: a stale scope revision. `current` holds the task detail.
- `422 task_already_archived`: an archive of an archived task.
- `422 task_not_archived`: a restore of a task that is not archived.
- `428 if_match_required`: no `If-Match`, or a value that is not one strong tag of digits.
- `503 write_conflict_retry`: a lock timeout on all four attempts. Nothing changes.

### Actions (P, spec 147 section e)

- `task.archive` and `task.restore` share one rule: an enabled Contributor or administrator, and AC-17 for an operational task.
- The caller reads the task with the fresh actor. So the rule needs no visibility check.
- There is no lifecycle check, because LIF-03 allows the row in every state.
- The rule does not look at the task flag. The service refuses an unchanged request with `422`.

### Order of the checks

1. The task read with the fresh actor. A task that the actor cannot read gets `404`. A viewer reads no task (AC-02), so a viewer gets `404` here, the same body as for a missing task.
2. The locks (below), then the action rule (`403`).
3. The scope revision (`409`).
4. The unchanged request (`422`).

Reason for `404` to a viewer: the catalogue cases AT-27.10, AT-38.36 and AT-38.38 (C, AC-02) say "The request gets the answer for a missing task". This is also the answer of every other task write to a viewer on main (move, edit, comments). The brief of I4-12a named `403` for a viewer "on a readable task". A viewer has no readable task (AC-02), so the `404` of an unreadable task applies.

Reason for `422` on an unchanged request: spec 147 does not decide it. The nearest pattern is `rag_unchanged` (packet 154): a request that changes nothing is `422`. A stale revision comes first, so a client with an old copy reloads before it sees `422`.

### The access-change write

- Each write runs `run_protected_write()` with `access_change=True` and `Timeouts(lock="2s", statement="10s")` (DEC-62.15).
- The lock order (DEC-29.4):
  1. `disclosure_revision` FOR UPDATE
  2. the project row FOR SHARE, for a project task
  3. for a restore that enters a board, the column locks of its state on each board, in key order
  4. the task row FOR NO KEY UPDATE.
- The write sets `archived`, raises `scope_revision` and `change_revision` by 1, and sets `updated_at` and `updated_by`.
- It writes one activity entry with empty details and the audience `task_readers`.
- It calls `bump_disclosure_revision()` with `{kind, task_id, project_id, team_id}`. `kind` is `task.archived` or `task.restored`. The hub examines the subscriptions. The payload names no user, so `_Before.undo()` changes nothing. The archive flag does not change visibility (AC-14).

### Restore ranks (AT-95.14, DEC-50.4)

| Parent | Boards that the task enters | Ranks |
|---|---|---|
| No project | The team board | `team_board_rank` goes to the bottom of the column of its state |
| An unarchived project | The project board and the team board | Both ranks go to the bottom of the column on each board |
| An archived project | None (LIF-02, AT-26) | No rank changes. The later project restore places the task |

- "Bottom" is after the last key of the whole column, archived cards included (`bottom_rank()`, ARCHITECTURE.md 5.3).
- An archive changes no rank (D-04).

### Live events (spec 147 section h, DEC-29.1)

| Write | Outbox events, in order |
|---|---|
| Archive | `access.changed`, `task.left_board {boards: [project, team]}` (only `[team]` for operational work), `task.changed {change: archive, fields: [archived]}` |
| Restore with an unarchived parent | `access.changed`, `column.changed {change: archive}` on each board that the task enters, `task.changed {change: archive}` |
| Restore inside an archived project | `access.changed`, `column.changed {change: archive}` on the project board only, `task.changed {change: archive}` |

- The `Change` value `archive` joins `api/src/pm/live/enums.py`. I4-12b uses it later.
- `COUNT_CHANGES` of `pm.live.fanout` adds `archive`. So a restore gives `project.changed {change: counts}` on the project page, as a departure already does (packet 153).
- A restore inside an archived project enters no board. But `counted_project_tasks()` reads only the task flag, so the counts of the project change. So the restore writes `column.changed {archive}` on the project board alone. The counts mapping turns it into the counts frame of the project page. The empty project board of an archived project (D-06) only reads its columns again.
- Every case that changes the counts gives one counts frame:

| Write | Unarchived project | Archived project | No project |
|---|---|---|---|
| Archive | `task.left_board` on both boards: counts frame | `task.left_board` on both boards: counts frame | Team board only: no project count, no counts frame |
| Restore | `column.changed` on both boards: counts frame | `column.changed` on the project board: counts frame | Team board only: no project count, no counts frame |
- This packet writes no `project.changed {change: archive}` row. Spec 147 gives that value to the project archive of I4-12b. The task counts reach the page through the counts mapping.
- Fix: the departure check of packet 081 (`off_team`) asks whether the task is still on the team board for the reader. `task_teams()` of `pm.live.checks` read only the team. An archived task keeps its team, so the team board frame of an archive was dropped. `task_teams()` now returns a team only for a task that a team board shows: no own flag and no archived project (D-06).

### D-06 labels

- `TaskDetail`, `MyTask` and `SearchTask` get `archive_labels`: a list with `archived`, `project_archived` or both, in this order. An unarchived task with an unarchived parent has an empty list.
- `card_statement()` adds `project.archived` as `project_archived`. The three readers use it.
- My tasks and search leave archived records out on main. So their rows have an empty list until I4-13 adds the archive switch.

### The project board of an archived project (D-06, AT-26.2)

- D-06 (C): active boards use Unarchived only, and a task of an archived project is effectively archived. On main, the project board read of an archived project still lists its tasks without an own flag.
- The catalogue gives AT-26.2 to I4-12a: after a task restore inside an archived project, "The board holds no task".
- So `board_population()` of `pm.modules.boards.service` adds `project.archived = false` for the project board, as the team board already has. The totals, the pages and the Done window use the same population.
- Spec 147 gives the notice of an archived project board to I4-13. This packet adds no notice. It changes a P statement of the packet split (DEC-62.18).

### Migration `0019`

- Spec 147 names the I4-12a migration `0021`. Revision numbers follow the merge order (the `0005` rule). Packet 155 holds `0018`.
- So this packet adds `0019_task_archive.py` with `down_revision = "0017"`, the head at the base of this packet.
- Packet 155 also has `down_revision = "0017"`. So the repository has two heads until Hermes re-points the `down_revision` of the packet that merges second. This is expected.
- Content: `ck_activity_action` adds `task.archived` and `task.restored`. No grant: the runtime role has `UPDATE` on `task` and `INSERT` on `activity`.
- The downgrade restores the older check as `NOT VALID`. So it deletes no history.

### Web

- `TaskArchive.tsx` on the task page, after the project-link control. A writer (Contributor or administrator) who reads the task sees "Archive task" or "Restore task". A viewer sees no control.
- Each action opens a Dialog with a confirmation text:
  - Archive: the task leaves its boards, stays readable and can return.
  - Restore with an unarchived parent: the task returns to the bottom of its column.
  - Restore inside an archived project: the task stays off the boards.
- The request sends the scope revision in `If-Match`.
- Answers:
  - `200`: the Dialog closes, the page shows the task and "Task archived." or "Task restored.".
  - `409`: the Dialog closes, the page shows `current` and a conflict message.
  - `422`: the Dialog closes, the page reloads and names the state.
  - `403`: the Dialog closes with a denial message.
  - `503 write_conflict_retry`: the Dialog stays open with "The server is busy. Nothing changed. Try again." and a "Try again" button.
  - Other failures: the Dialog stays open with a failure message.
- `requestJson()` gives `{kind: "failed", retry: true}` for the retryable `503`, and `{kind: "archive-unchanged"}` for the two `422` bodies. Other callers see the same `failed` kind as before.
- AT-27.17, AT-27.18: the page of an effectively archived task (own flag or project flag) shows Archive or Restore and no other write control. Edit, the project-link control, the assignee and field editors and the comment form are hidden. The server refuses those writes already (LIF-02).
- `ArchiveLabels.tsx` shows "Archived", "Project archived" or both as Badges with text. It replaces "(archived)" on the task page and shows on the My tasks and search rows.
- The activity list names "Archived the task." and "Restored the task.".

### Examples

```http
POST /api/v1/tasks/019ae4c0-0000-7000-8000-000000000301/archive
If-Match: "1"
X-PM-CSRF-Token: <token>

200 OK
ETag: "1"
{"id": "...", "archived": true, "archive_labels": ["archived"], "scope_revision": 2, ...}
```

```http
POST /api/v1/tasks/019ae4c0-0000-7000-8000-000000000301/restore
If-Match: "1"

409 Conflict
{"type": "revision_conflict", "title": "...", "status": 409, "current": {"scope_revision": 2, ...}}
```

## Acceptance criteria

- AC1: Migration `0019` on `0017` adds `task.archived` and `task.restored` to `ck_activity_action`. The downgrade keeps the history rows with a `NOT VALID` check. The runtime privileges on `task` and `activity` stay exact.
- AC2: A Contributor or administrator who reads the task archives and restores it (AC-14, AT-27). An operational task follows AC-17. A Portfolio viewer and a Contributor who cannot read the task get the `404` of a missing task (AT-27.10, AT-38.36), and no event names the task.
- AC3: Archive and restore succeed in every lifecycle state, also on an archived project (LIF-03). Each write bumps the disclosure revision once and writes `access.changed` with the task, the project and the team (AC-25 rule 20).
- AC4: `If-Match` holds the scope revision. A missing tag gives `428`. A stale tag gives `409` with the current detail (AT-78). An unchanged request gives `422`. A refused request changes nothing and bumps nothing.
- AC5: Each write appends `task.archived` or `task.restored` with the audience `task_readers` (ACT-01). The activity list shows them.
- AC6: `TaskDetail`, `MyTask` and `SearchTask` hold `archive_labels` (D-06).
- AC7: A restore puts the task at the bottom of its column on each board that it enters. Inside an archived project the ranks stay and the task enters no board. The project board of an archived project holds no task (AT-95.14, AT-26.1 to AT-26.3).
- AC8: The live events follow the table of "Live events". The departure frame of an archive passes the team board check. Each archive and restore that changes the counts of a project gives one counts frame to its project page, also inside an archived project (AT-62 task archive).
- AC9: Each write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")`, in the DEC-29.4 lock order. A write behind a held disclosure lock gets `503` after 4 attempts.
- AC10: The task page offers Archive or Restore to writers only, with a confirmation, the conflict state and the `503` retry state. An effectively archived task page offers no other write control (AT-27.18).
- AC11: The web shows "Archived", "Project archived" or both in place of "(archived)", on the task page and the list rows.
- AC12: A browser test archives and restores a task on the task page, and a viewer has no control.

## Security considerations

- Authorisation: the task read with the fresh actor comes first, then the action rule. Every check runs inside the write transaction after the exclusive disclosure lock (AC-28).
- Non-disclosure: a viewer and a Contributor without access get the `404` of a missing task, for every task ID. No refused request writes an event that names the task.
- The archive flag never broadens visibility (AC-14). `visible_tasks()` does not change.
- The disclosure bump runs the subscription examination. The payload holds IDs only and never leaves the server (AC-27 rule 14).
- The live frames hold IDs and the `change` value only. The counts frame names no task (AC-27 rule 9).
- Denial of service: each write holds the global `disclosure_revision` row FOR UPDATE for one short transaction. The 2-second lock timeout and the 10-second statement timeout bound one attempt (DEC-62.15).
- Input: no body. `If-Match` accepts digits only.
- No secret, no new dependency.

## Edge cases

- A task restored inside an archived project. The flag clears, the ranks stay, and the task enters no board (AT-26).
- An archive on a Completed or Cancelled project. It succeeds (LIF-03).
- Two archives of one task at once. The second waits for the disclosure lock, then gets `409`.
- An archive against a move. Archive first: the move gets `409`. Move first: the archive archives the moved task.
- An archived card of another team in the same project column. The restored task goes after it, so no two keys are equal.

## Test guidance

- AC1 -> `api/tests/test_task_archive_migration.py`.
- AC2, AC3, AC4, AC5, AC6 -> `api/tests/test_task_archive_api.py`.
- AC7 (board) -> also `api/tests/test_board_api.py` and the other board tests, which must still pass.
- AC7 -> `api/tests/test_task_archive_ranks.py`.
- AC3, AC8, AC9 -> `api/tests/test_task_archive_live.py`.
- AC10, AC11 -> `web/src/TaskArchive.test.tsx`, `web/src/api.test.ts`.
- AC12 -> `e2e/tests/task-archive.spec.ts`.

## Follow-ups

- The DEC docs packet or I4-12b: record the `422 task_already_archived` and `422 task_not_archived` answers in ARCHITECTURE.md 4.5 with the actions `task.archive` and `task.restore`.
- ARCHITECTURE.md 6.1: record that a task archive writes no `project.changed {change: archive}` row. The counts mapping covers the project page.
- I4-13: the notice on the empty project board of an archived project (spec 147 section e).
- The browser parts of AT-62.45 to AT-62.49 (two browsers, live). This packet proves their events and frames at the API level. A later live browser test or the I4-19 run checks them in two browsers.
- Hermes: re-point the `down_revision` of packet 155 or of this packet, whichever merges second.

## Decision log

- 2026-12-30: A viewer gets the `404` of a missing task. The catalogue cases AT-27.10 and AT-38.36 to AT-38.38 (C, AC-02) ask for it. It differs from the `403` of the brief, which assumed a readable task.
- 2026-12-30: The project board of an archived project holds no task (D-06, AT-26.2). The catalogue gives AT-26.2 to I4-12a.
- 2026-12-30: The page of an effectively archived task hides every other write control (AT-27.18).
- 2026-12-30: An unchanged request gets `422`, as `rag_unchanged`.
- 2026-12-30: `task_teams()` treats an archived task as off its team board. Without it, the archive departure frame never reached a team board.
- 2026-12-30: A restore inside an archived project writes `column.changed {archive}` on the project board, so the open project page gets its counts frame. It writes no `project.changed {change: archive}` row, which spec 147 gives to I4-12b.
- 2026-12-30: The 503 retry state uses `retry: true` on the `failed` kind. A new kind changes every screen that handles `failed`.
