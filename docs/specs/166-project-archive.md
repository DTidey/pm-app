# Add project archive and restore

**Spec file:** `docs/specs/166-project-archive.md`  
**Spec slug:** project-archive  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-31

## Problem statement

- The owner and administrators must archive and restore a project (AC-13, D-04, LIF-02). Main has the `project.archived` column and the actions `project.archive` and `project.restore`, but no route writes the flag.
- Each archive and restore is an access change (AC-25 rule 20). It must bump the disclosure revision in its transaction.
- A project restore must put the returning tasks at the bottom of their board columns (AT-95 bullet 6). Decision 13 A puts the rank moves and the flag clear in one transaction.
- The open boards, task pages and project pages must learn of the change. Decision 8 gives one outbox row for each write.
- This packet is build packet I4-12b of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-13 | C | 03-access-control | The owner with the Contributor role and administrators archive and restore a project |
| AC-02 | C | 03-access-control | A Portfolio viewer who reads the project gets `403`. A user who cannot read it gets `404` |
| AC-25 rule 20 | C | 03-access-control | Each archive and restore increments the disclosure revision, also for the effect on child tasks |
| AC-28 rules 1, 2 and 5 | C | 03-access-control | The check runs inside the write transaction after the exclusive disclosure lock. A revocation that commits first rejects the whole restore |
| AC-27 rules 6, 7 and 12 | C | 03-access-control | The live frames hold identifiers and a change type only. A watcher who cannot read a task gets no frame of it |
| D-04 | C / P | 01-work-management | The project flag is separate from the lifecycle status and the task flags. The "Restore a project" row: only tasks with a clear own flag return |
| D-06 | C (DEC-37.3) | 01-work-management | Active boards show no task of an archived project |
| LIF-02 | C (DEC-04) | 01-work-management | The archive changes no task flag and no workflow state |
| LIF-03, row "Archive or restore the project" | C (DEC-37.3) | 01-work-management | Allowed in every lifecycle state |
| CON-01 | C | 01-work-management | `If-Match` holds `project.revision` |
| DEC-29.1, DEC-29.3, DEC-29.4 | C | 07-decision-register | The departure event, the check before send and the lock order |
| DEC-31 | C | 07-decision-register | The C, P and O markers of the cited rules |
| DEC-37.15 | C | 07-decision-register | The global lock design stays. I4-17 measures the wait |
| DEC-50.4, DEC-50.6 | C | 07-decision-register | AT-95 bullet 6, and the grant removal pair that proves the commit order only |
| DEC-62.12 | C | 07-decision-register | The `project.archived` and `project.restored` history entries |
| DEC-62.15 | C | 07-decision-register | `Timeouts(lock="2s", statement="10s")` for each access-change write (Decision 15) |
| DEC-62.18 | C | 07-decision-register | Builds I4-12b as spec 147 designs it, with Decisions 8, 13 A, 15 and 16 |
| AT-95 bullet 6 | C | 06-delivery-and-acceptance | A task that re-enters a board goes to the bottom of its column |
| ARCHITECTURE.md 5.3 | P | ARCHITECTURE.md | "Bottom" is computed in the same transaction as the change |
| Increment 4 catalogue, I4-12b rows | C / P | docs/acceptance/increment-4-catalogue.md | The test names hold the child case IDs. "Test guidance" lists them |

## Scope

In scope:

- `POST /api/v1/projects/{project_id}/archive` and `POST /api/v1/projects/{project_id}/restore`, with `If-Match`.
- The one-transaction restore of Decision 13 A, with the rank moves on both boards.
- Migration `0022`: `ck_activity_action` adds `project.archived` and `project.restored`. `ck_outbox_event_type` adds `project.archive_changed`.
- The event `project.archive_changed`, its `PAYLOAD_KEYS` entry and its hub resolver.
- The history entries `project.archived` and `project.restored`, and their text in `ProjectHistory.tsx`.
- The archive and restore control of the project page for the owner and administrators.

Out of scope / non-goals:

- I4-13: the archived views, the archived task lists and the archive switches.
- I4-17: the measurement of the hold time under load.
- Packet 165: the owner transfer route and the access screen.
- Packet 164: the team board refetch race.
- I4-12c: the LIF-03 suite.
- A new dependency.
- Changes to the requirement documents, the register, ARCHITECTURE.md, the ADRs and spec 147. "Follow-ups" lists them.

## Assumptions

- Main is at migration `0020` (the chain is `0019`, `0021`, `0020`). `alembic heads` on the base commit gives `0020`, so `0022` is on `0020`.
- The owner transfer route is not on main. The AT-106 transfer pairs use the SQL access change `OWNER_TRANSFER` of `test_project_link_access.py`.
- Packets 164 and 165 change `api/src/pm/live/` and the project page in parallel. This packet changes only the lines that its event and its control need.

## Proposed behavior / API

### Public interface

| Route | Body | Header | Answer |
|---|---|---|---|
| `POST /api/v1/projects/{project_id}/archive` | none | `If-Match: "<revision>"` | `200` with the manager view and `ETag` |
| `POST /api/v1/projects/{project_id}/restore` | none | `If-Match: "<revision>"` | `200` with the manager view and `ETag` |

### Order of the checks

1. The session and the CSRF check, as for every write.
2. `If-Match` must be one strong tag of digits. Otherwise `428 if_match_required`.
3. A project that the fresh actor cannot read: `404 not_found`. A missing project gets the same answer.
4. A reader who is not the owner with the Contributor role and not an administrator: `403 forbidden`. A Portfolio viewer gets this answer (AT-38).
5. A stale revision: `409 revision_conflict` with the current manager view.
6. An archive of an archived project: `422 project_already_archived`. A restore of a project that is not archived: `422 project_not_archived`.
7. The action rule `project.archive` or `project.restore` runs last, as a guard.

A refused request changes nothing, bumps nothing and writes no outbox row.

### The access-change write

- Each write runs `run_protected_write()` with `access_change=True` and `Timeouts(lock="2s", statement="10s")` (DEC-62.15).
- The lock order (DEC-29.4): `disclosure_revision` FOR UPDATE, the fresh actor, then the project row FOR NO KEY UPDATE. The write changes that row, so it takes the update mode at once.
- An archive then changes the project row only: the flag, `revision`, `updated_at` and `updated_by`. No task row changes (D-04, AT-25).
- A restore then takes the column locks of both boards in key order and the returning task rows in ID order (Decision 13 A). "Restore ranks" gives the rank moves. Then the flag clears.
- Each write appends one history entry, bumps the disclosure revision with the `access.changed` payload `{kind, project_id}` and writes one `project.archive_changed` row.
- The `kind` is `project.archived` or `project.restored`. The live access examination has no undo branch for it, because an archive changes no read access.

### Restore ranks (AT-95 bullet 6, Decision 13 A)

- The returning tasks are the tasks of the project with a clear own flag (AT-26).
- For each board column, the new keys come after the last key of the whole column. The whole column holds archived tasks and tasks of archived projects too, so every reader sees the same order.
- The tasks of one column keep their old (rank, task ID) order.
- One UPDATE for each task row, in ID order, writes both ranks. No task revision changes, as for a reorder.
- A task restored alone inside the archived project has a clear flag, so it returns with the project.
- An individually archived task keeps its flag and its ranks.

### Live events (spec 147 section h, Decision 8)

| Write | Outbox rows | Frames |
|---|---|---|
| Archive | `access.changed`, `project.archive_changed {project_id, archived: true}` | `task.left_board` on the project board and on the team board for each task with a clear own flag. `task.changed {archive}` on each open task page of the project. `project.changed {archive}` on the project page |
| Restore | `access.changed`, `project.archive_changed {project_id, archived: false}` | `column.changed {archive}` in the column of each returning task on both boards. `task.changed {archive}` on each open task page. `project.changed {archive}` on the project page |

- The hub resolver runs as a batch hook before the team board screen. It reads the tasks of the project for the open views only: the project board, the watched team boards and the watched task pages. With no open view, it runs no query.
- It expands the row into ordinary task events. So each frame passes the team board screen and the check before send of its own event type (DEC-29.3). A watcher who cannot read a task gets no frame of it (AC-27 rule 7).
- The expanded board events of the project board also map to `project.changed {counts}` on the project page (packet 153).
- A database error of the resolver takes the reconnect path of the hub. The read after the reconnect gives the same row again.
- The resolver type-checks each field of a row before use. A row that does not parse expands to nothing, with one log line that holds no payload value.

### Migration `0022`

- `ck_activity_action`: the list of `0020` plus `project.archived` and `project.restored`.
- `ck_outbox_event_type`: the list of `0016` plus `project.archive_changed`. No revision after `0016` changed this check.
- The downgrade restores both older checks as `NOT VALID`, so it deletes no history.
- No grant changes.

### Web

- The project page shows an "Archive" section to the owner and administrators only. The manager view holds `revision`, and the page shows the control with it.
- "Archive project" or "Restore project" opens a confirmation Dialog. The request sends the revision that the user saw.
- `409`, `422`, `403` and `404` close the Dialog, show an alert and read the project again.
- A retryable `503` keeps the Dialog open with "The server is busy. Nothing changed. Try again."
- Any other failure keeps the Dialog open with a failure message.
- The live `archive` change reloads the project page and the board header.
- The project history shows "archived the project." and "restored the project.". An unknown action keeps the neutral fallback.

### Examples

```
POST /api/v1/projects/0190.../archive
If-Match: "3"

200 OK
ETag: "4"
{"id": "0190...", "archived": true, "revision": 4, ...}
```

```
POST /api/v1/projects/0190.../restore
If-Match: "3"

409 Conflict
{"type": "revision_conflict", "title": "...", "status": 409, "current": {"revision": 4, "archived": true, ...}}
```

## Acceptance criteria

- AC1: The owner with the Contributor role and an administrator archive and restore a project, in every lifecycle state (AC-13, LIF-03, AT-27). A reader without the authority, a Portfolio viewer included, gets `403`. A user who cannot read the project gets `404` (AT-38). Nothing changes on a refusal.
- AC2: An archive changes the project row only. No task flag, workflow state, rank or revision changes (D-04, LIF-02, AT-25). Active boards then show no task of the project.
- AC3: Each write raises `project.revision` by one and bumps the disclosure revision once. It writes exactly one `access.changed` row and one `project.archive_changed` row (AC-25 rule 20, AT-78, Decision 8).
- AC4: `If-Match` holds `project.revision`. A missing or malformed tag gives `428`. A stale tag gives `409` with the current manager view. An unchanged request gives `422`.
- AC5: Each write appends `project.archived` or `project.restored` to the project history (DEC-62.12). The history read shows the entries with the base keys only.
- AC6: A restore returns only the tasks with a clear own flag. Each goes to the bottom of its column on the project board and on its team board, in its old relative order. An individually archived task keeps its flag and its ranks (AT-26, AT-95 bullet 6).
- AC7: A restore runs in one transaction. A downgrade or an owner transfer that commits first rejects the restore, and nothing of it commits. A restore that commits first stays, and the next request of the former owner gets `403`. A grant removal commits in both orders (AT-106 style pairs).
- AC8: The hub resolver gives the frames of "Live events". A watcher who cannot read a task gets no frame of it (AC-27 rule 7). With no open view, the resolver runs no query.
- AC9: Each write runs in the access-change mode with `Timeouts(lock="2s", statement="10s")` and the DEC-29.4 lock order. A write behind a held disclosure lock gets `503` after 4 attempts, and nothing changes.
- AC10: Migration `0022` on `0020` adds the two actions and the event type. The downgrade keeps the rows with `NOT VALID` checks.
- AC11: The project page offers Archive or Restore to the owner and administrators only. It asks for a confirmation and shows the `409`, `422`, `403` and `503` states. The history shows both entries.
- AC12: A browser test archives and restores a project on the project page with the axe-core scan. A viewer has no control, and direct requests get `403`.

## Security considerations

- Authorisation: the project read with the fresh actor comes first, then the manager check. Every check runs inside the write transaction after the exclusive disclosure lock (AC-28 rules 1 and 2).
- Non-disclosure: a user who cannot read the project gets the `404` of a missing project. No refused request writes an event.
- The archive flag never broadens visibility (AT-27). `visible_projects()` and `visible_tasks()` do not change.
- Live frames: the resolver reads tasks without an actor. Each expanded frame passes the team board screen and the check before send of its recipient, so no unreadable task reaches a watcher. The frames hold identifiers and a change type only. The `archived` payload key stays in the server.
- Denial of service: a restore holds the global `disclosure_revision` row FOR UPDATE while it moves the ranks. The test database restores 5,000 tasks in well under 1 second. The 10-second statement timeout bounds each statement. I4-17 measures the hold under load (Decision 16).
- Input: no body. `If-Match` accepts digits only.
- No secret, no new dependency.

## Edge cases

- A project with no task. The restore clears the flag and changes no task.
- Tasks with equal old keys. They keep their task ID order, and the new keys are distinct.
- A task restored alone inside the archived project. It returns with the project restore.
- An archive and a restore in one outbox read of the hub. Each row carries its own flag, so each expands in its own direction.
- A team board watcher who reads the team but not the project. The screen drops the frames of the project tasks.
- A subscription that closes for access. Its drain query in `api/src/pm/live/access.py` reads only the event types of `FRAME_EVENTS`, and `project.archive_changed` is not one of them. So the drain sends no frame for this row. The client refetches the closed view anyway (AC-29).
- A bad `project.archive_changed` row: a flag that is not a boolean, a project ID that is not a UUID text, or a missing key. The resolver skips it with one log line and resolves the other rows. The fan-out gives it no frame.

## Test guidance

- AC1 to AC5 -> `api/tests/test_project_archive_api.py`.
- AC6 -> `api/tests/test_project_archive_ranks.py`, with a 5,000-task restore.
- AC7 -> `api/tests/test_project_archive_access.py`.
- AC8, AC9 -> `api/tests/test_project_archive_live.py`.
- AC10 -> `api/tests/test_project_archive_migration.py` and the updated earlier migration tests.
- AC11 -> `web/src/ProjectArchive.test.tsx`, `web/src/api.test.ts`.
- AC12 -> `e2e/tests/project-archive.spec.ts`.
- The inventories: `test_write_inventory.py`, `test_lock_inventory.py` and `test_viewer_team_exposure.py` list the new routes and lock sites.
- Catalogue cases:
  - AT-25.1 to AT-25.3, AT-25.5 to AT-25.8 and AT-26.4 to AT-26.11
  - AT-27.1 to AT-27.6, AT-27.11, AT-27.12, AT-27.19 and AT-27.20
  - AT-38.39 to AT-38.41 and AT-38.49
  - AT-62.50 to AT-62.53 (API part), AT-78.8 and AT-78.9
  - AT-95.33, AT-95.34 and AT-106.49 to AT-106.60.

## Follow-ups

- ARCHITECTURE.md 4.5: record the `422 project_already_archived` and `422 project_not_archived` answers with the actions `project.archive` and `project.restore`.
- ARCHITECTURE.md 6.1 and spec 147 section h: record the `archived` key of `project.archive_changed`. Also record that the team board screen and the check before send give the per-recipient filter.
- I4-10 (packet 165): run AT-106.54 to AT-106.58 again through the owner transfer route.
- The browser parts of AT-62.50 to AT-62.52 (two browsers, live). This packet proves their events and frames at the API level.
- I4-13: the notice on the empty board of an archived project.
- I4-17: the hold time of a 5,000-task restore under load (Decision 16 target, 3 seconds).
  - Also measure the resolver and team board screen cost of that restore with an open board.
  - `project_archive.py` expands the one outbox row into one `column.changed` event for each returning task.

## Decision log

- 2026-12-31: `project.archive_changed` holds `archived` as well as `project_id`. The hub expands a row after the commit. A read of the current flag gives the wrong direction when an archive and a restore fall in one outbox read. A P statement of spec 147 changes here (DEC-62.18).
- 2026-12-31: The resolve query reads the tasks without an actor. The team board screen and the check before send then filter each frame for its recipient. Spec 147 names `visible_tasks()` of the recipient. The outcome of AC-27 rule 7 is the same, with one query for each row instead of one for each recipient.
- 2026-12-31: An unchanged request gets `422`, as the task archive of packet 157.
- 2026-12-31: A restore changes only the ranks of the task rows. No task revision changes, as for a reorder.
- 2026-12-31: The board header also reloads on the `archive` change, so an open board shows the archived state.
- 2026-12-31: The AT-106 transfer pairs use SQL, because the transfer route is not on main.
