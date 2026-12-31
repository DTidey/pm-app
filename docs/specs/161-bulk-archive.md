# Add the bulk archive of Done tasks

**Spec file:** `docs/specs/161-bulk-archive.md`  
**Spec slug:** bulk-archive  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-31

## Problem statement

- BK-01 (C) and DEC-52.5 (C) ask for the bulk archive of Done tasks in Increment 4, with the archive writes.
- Main has the bulk actions `replace_assignee` and `change_team` of packet 087, and the single task archive of packet 157. No bulk action archives tasks.
- This packet is build packet I4-14 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| BK-01 | C (DEC-52.5) | 01-work-management | The action `archive`, at most 100 explicit task IDs, Done tasks only |
| BK-02 | C | 01-work-management | One transaction for every selected task. One failed item changes nothing |
| DEC-52.5 | C | 07-decision-register | Bulk archive of Done tasks in Increment 4 |
| DEC-58.3 | C | 07-decision-register | A selected task that does not change gets no activity event |
| DEC-52.7 | C | 07-decision-register | The write sends the `change_revision` of each task from the preview |
| AC-25 rule 20 | C | 03-access-control | One increment of the disclosure revision for the batch |
| AC-28 rule 7 | C | 03-access-control | One transaction checks visibility, permission, lifecycle and revision of every task |
| AC-14, AC-17 | C | 03-access-control | The rule of the single task archive for each task |
| AC-02 | C | 03-access-control | A Portfolio viewer is refused before any task check |
| ACT-01 | C | 01-work-management | One `task.archived` entry for each changed task |
| LIF-03, row "Archive or restore a task" | C (DEC-37.3) | 01-work-management | Allowed in every lifecycle state |
| CON-01 | C | 01-work-management | An archive raises the scope revision |
| DEC-29.1, DEC-29.4 | C | 07-decision-register | The board departure event of each task and the lock order |
| DEC-62.15 | C | 07-decision-register | `Timeouts(lock="2s", statement="10s")` for the bulk archive |
| DEC-62.18 | C | 07-decision-register | Builds I4-14 as spec 147 designs it |
| Increment 4 catalogue, I4-14 rows | C / P | docs/acceptance/increment-4-catalogue.md | AT-141.53 to AT-141.71, AT-78.10, AT-78.11 and AT-120.216. The test names and comments hold the IDs |

## Scope

In scope:

- The action `archive` for `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk`.
- The per-task checks, the DEC-58.3 no-op item, the one bump, the activity entries and the live events.
- The archive action in the board selection bar, its preview, its confirmation and its result.

Out of scope / non-goals:

- Bulk restore. BK-01 names archive only.
- I4-12b (project archive), I4-12c (LIF-03 suite), I4-13 (archived views and archive switches).
- Any migration. `0019` already allows `task.archived`.
- Any new dependency.
- Changes to the requirement documents, the register, ARCHITECTURE.md, the ADRs, spec 147 and the Increment 4 catalogue. "Follow-ups" lists them.

## Assumptions

- Packet 157 is on main, with `archive.py`, the action `task.archive` and the activity action `task.archived`.
- Other packets in flight change the projects module, `pm.live.affected`, a risks and issues module and the written updates screen. This packet does not edit their files.

## Proposed behavior / API

### Public interface

| Route | Body | Answer |
|---|---|---|
| `POST /api/v1/tasks/bulk/preview` | `{"action": "archive", "task_ids": [...]}` | `200` with `BulkResult`. Nothing changes |
| `POST /api/v1/tasks/bulk` | `{"action": "archive", "task_ids": [...], "change_revisions": [...]}` | `200` with `BulkResult` after the change |

- `BulkResult.action` gets the value `archive`. The item shape does not change.
- An item has `changed: true` for a task that the batch archives, and `changed: false` for a no-op item.
- The body accepts no other key. A `team_id`, a filter or a person ID gives `422`.
- There is no `restore` action. A body with `"action": "restore"` gives `422`.

### Checks for each task (BK-02, AC-28 rule 7)

The preview and the write use the same checks, in request order:

1. Visibility: a task that the fresh actor cannot read is `not_found`, the same as a missing ID.
2. Permission: the rule of the single archive (`task.archive`, AC-14, AC-17). A failure is `denied`. LIF-03 allows archive in every lifecycle state, so the rule has no lifecycle check.
3. Lifecycle (BK-01): a task that is not Done is `invalid`. This also applies to an archived task that is not Done.
4. A Done task that is already archived is a no-op item (DEC-58.3).

- One failed item refuses the whole batch with `422 bulk_rejected`. The answer names positions and classes only.
- The write then compares the `change_revision` of each task with the preview (DEC-52.7). One difference gives `409 bulk_stale` with its position.
- A Portfolio viewer gets `403 forbidden` before any task check (AC-02).

### The write (AC-25 rule 20, DEC-62.15)

- One `run_protected_write()` transaction in the access-change mode, with `Timeouts(lock="2s", statement="10s")`. Spec 147 Decision 15 asks for these values, not the 30 seconds of `BULK_TIMEOUTS`.
- Lock order (DEC-29.4): `disclosure_revision` FOR UPDATE, the projects of the tasks FOR SHARE in ID order, then the task rows FOR NO KEY UPDATE in ID order. An archive writes no rank, so it takes no column lock.
- For each changed task, in ID order, the values of the single archive: `archived = true`, `scope_revision + 1` (CON-01), `change_revision + 1` (DEC-45.9), `updated_at` and `updated_by`. The ranks stay.
- One `task.archived` activity entry for each changed task (ACT-01). A no-op item gets no entry (DEC-58.3).
- One increment of the disclosure revision for the batch, and only when at least one task changes (P, spec 147 section e).
- The `access.changed` payload is `{"kind": "task.archived", "tasks": [...]}`. It holds one scope record for each changed task, in ID order.
  - A record has `task_id`, `project_id`, `from_team_id` and `to_team_id`, the keys of the bulk team change on main.
  - `from_team_id` equals `to_team_id`: an archive changes no access route (spec 147 section d). The examination of the hub therefore finds the same answer as for a single archive.
- A batch where no task changes writes nothing: no row, no entry, no bump and no outbox row.

### Live events (spec 147 section h, DEC-29.1)

- Each changed task gets the events of the single archive: `task.left_board` on its boards and `task.changed {archive}` on its task page.
- The hub maps the project board departure to the counts frame of the project page (packet 153).
- A no-op item gets no event.

### Web

- The selection bar of the project board and the team board gets the action "Archive Done tasks". The bar shows only in select mode, which writers get. A Portfolio viewer has no select mode (AC-02).
- The action has no value to choose. The bar shows "Only Done tasks can be archived."
- The preview dialog has the title "Archive Done tasks", the selected count and the changed count.
- Each item shows "T-n: becomes archived" or "T-n: already archived, no change".
- A refused preview names each task that is not Done: "Not Done, so it cannot be archived: T-n. Nothing changed."
- The confirmation and the result reuse the bulk flow of packet 096: the revisions of the preview, the stale message and the result notice.

### Examples

```text
POST /api/v1/tasks/bulk/preview
{"action": "archive", "task_ids": ["019ae4c0-0000-7000-8000-000000000301", "019ae4c0-0000-7000-8000-000000000302"]}

200
{"action": "archive", "count": 2, "changed_count": 1, "items": [
  {"task_id": "...0301", "display_id": "T-31", "change_revision": 4, "changed": true, "team": {...}, "assignees": []},
  {"task_id": "...0302", "display_id": "T-32", "change_revision": 2, "changed": false, "team": {...}, "assignees": []}]}

422 (the second task is In Progress)
{"type": "bulk_rejected", "title": "An item of the batch cannot change. Nothing changed.", "status": 422,
 "items": [{"position": 1, "reason": "invalid"}]}
```

## Acceptance criteria

- AC1: The preview of the action `archive` gives the action, the counts and each item in request order. A Done task that is already archived has `changed` false. Nothing changes (BK-01, AT-141.59, AT-141.60).
- AC2: The write archives each changed task with the values of the single archive. Each changed task gets one `task.archived` entry and the live events of the single archive. The batch bumps the disclosure revision once, and not at all when no task changes. A no-op item gets no entry and no event (BK-02, AC-25 rule 20, DEC-58.3, AT-141.53, AT-141.64 to AT-141.66, AT-78.10, AT-78.11).
- AC3: A task that is not Done stops the whole batch with `invalid` and its position, on the preview and on the write. 100 Done tasks are allowed. 101 IDs, a duplicate, a filter, a value of another action and a `restore` action give `422`. Nothing changes (BK-01, AT-141.54 to AT-141.58).
- AC4: A Portfolio viewer gets `403`. A task that the actor cannot read gets the `not_found` answer of a missing ID. Each task follows the rule of the single archive, in every lifecycle state (AC-02, AC-14, AC-17, LIF-03, AT-141.62, AT-141.63, AT-141.67, AT-141.68, AT-141.71, AT-120.216).
- AC5: A task that changed after the preview stops the batch with `409 bulk_stale`. The bulk archive raises the scope revision, so a single restore with the old `If-Match` gets `409`. A move and a bulk archive of the same task are ordered by the disclosure lock (AT-78, AT-141.61, DEC-52.7, CON-01).
- AC6: The write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")` (DEC-62.15).
- AC7: The board selection bar offers "Archive Done tasks" to writers. The preview shows the action, the count, the changed and no-op items, and the refusal of a task that is not Done. Confirm sends the preview revisions (AT-141.55, AT-141.69, AT-141.70).
- AC8: A browser test archives the selected Done tasks on the project board, after a refused preview that names a task that is not Done.

## Security considerations

- Authorisation: the same per-task rule as the single archive, inside one write transaction after the exclusive disclosure lock (AC-28). A viewer gets `403` before any task read.
- Non-disclosure: a hidden task and a missing ID give the same answer. The answer names positions and classes only (DEC-58.1, DEC-59.3).
- The archive flag never broadens visibility (AC-14). The scope records keep the scope of each task.
- Live frames hold IDs and the `change` value only. Each frame passes the check before send (AC-27 rules 7 and 14).
- Denial of service: at most 100 task IDs. The exclusive hold covers at most 100 task rows. The 2-second lock timeout and the 10-second statement timeout bound one attempt (DEC-62.15).
- Input: the body accepts the listed keys only (`extra="forbid"`).
- No secret, no new dependency.

## Edge cases

- Every selected Done task is already archived: `200`, `changed_count` 0, no bump and no outbox row.
- A mixed batch: the no-op item stays as it is, the other tasks change, and the batch bumps once.
- An archived task that is not Done: `invalid`, not a no-op item.
- A Done task of a Completed project or of an archived project: archived (LIF-03).
- A move out of Done that commits before the bulk archive takes its row lock: the batch is `invalid`.
- A bulk archive that commits before a move of the same task: the move gets `409`.

## Test guidance

- AC1 to AC6 -> `api/tests/test_bulk_archive_api.py`.
- AC2 (live frames, examination), AC6 (lock order) -> `api/tests/test_bulk_archive_live.py`.
- AC6 (lock site inventory) -> `api/tests/test_lock_inventory.py`, with the path "bulk archive" at the end of each list.
- AC3 (existing body cases) -> `api/tests/test_bulk_api.py`, whose unknown-action case now uses `restore`.
- AC7 -> `web/src/BoardSelect.test.tsx`.
- AC8 -> `e2e/tests/bulk-archive.spec.ts`.

## Follow-ups

- ARCHITECTURE.md 4.5 and 6.1: record the bulk action `archive`, its timeouts and the `access.changed` payload `{kind: task.archived, tasks}` with equal team IDs.
- I4-17: measure the hold time of a 100-task bulk archive (Decision 16).
- I4-12c: the LIF-03 suite can reuse `test_at120_216_done_task_of_completed_project` for the bulk row.
- The Increment 4 catalogue: set the I4-14 rows to the run state after the I4-19 run.

## Decision log

- 2026-12-31: An archived task that is not Done is `invalid`. BK-01 (C) names Done tasks only. Spec 147 makes a no-op item only of a Done task.
- 2026-12-31: The batch payload reuses the scope records of the bulk team change, with `from_team_id` equal to `to_team_id`. No change to `pm.live` is needed.
- 2026-12-31: The write keeps the `change_revisions` of DEC-52.7. A bulk request has no `If-Match`. AT-78 for the bulk archive is the `409 bulk_stale` answer.
- 2026-12-31: The web shows the action to every writer. The preview names a task that is not Done, as spec 147 asks.
