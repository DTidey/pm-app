# Packet 065: Increment 3 design and build plan

## 2026-12-20: first version

Scope and sources:
- The scope is the Increment 3 row of 06 section 2.3 and every DEC that names Increment 3. `grep -rn "Increment 3" docs/` found DEC-41.1, DEC-42.3, DEC-44.9, DEC-45.15, DEC-45 conditions 3 and 4, DEC-47.2, DEC-47.4, DEC-47.7 and DEC-47.17. The catalogue, section 10, gave the 03 test parts that wait for Increment 3.
- Packet 061 (DEC-50) runs in parallel. This packet does not edit the register, the requirement documents or ARCHITECTURE.md.

Readiness:
- 06 section 2.2 has three rules for Increment 3. DEC-31.4 and DEC-37.3 meet them. The DEC-05 due date "Bulk details before Increment 3" is met for the rules, but three details stay open. Decisions 5, 6 and 7 ask them.

No new ADR:
- ARCHITECTURE.md 5.2 already holds the custom field storage model with C and P parts. A new ADR for it repeats that section.
- The job worker is ADR-0008. The team board topic and the job's live event extend ADR-0009. The DEC docs packet records these extensions.

Job worker:
- AT-58 (C) asks for "a background job" in one transaction. So a synchronous request is not an option. DEC-45.4 keeps ADR-0008 Proposed until the first job needs it, and CF-10 is that job.
- `uv pip compile` on 2026-12-20 resolves `procrastinate` to 3.12.0, the version of the spike group in `pyproject.toml`. Its dependencies are already in `uv.lock` for the spike group.
- The spike failures (points 5, 8 and 10) are export cases. CF-10 renders nothing and stores no file, so they do not block it.

Live events of the CF-10 job:
- One outbox row for each changed task holds the DEC-37.10 commit lock for the whole insert. At 50,000 tasks other writers can reach the 2-second `lock_timeout`. A grouped event keeps the insert to one row. `OutQueue` already folds frames at its limit, so option B stays possible.

Lock order for custom field values:
- A value edit that read an option before a mapping commits can store the removed option after it. A `FOR SHARE` lock on the named definitions, before the task row, orders the edit with the job. ARCHITECTURE.md 4.5 needs the addition.

Bulk archive:
- BK-01 lists bulk archive. DEC-46.4 (C) places the archive writes in Increment 4. The recommendation keeps bulk archive with them. Decision 5 asks David.

Decision 4 changed during the draft:
- A first draft asked whether status notifications cover every state change. NT-01 (C) already says "workflow-state change", so an option against it is not a real choice. The draft now asks for the discussion order, which no document decides.

Validator and the test plan:
- `.github/scripts/validate_pr.py` treats only Markdown under `docs/`, `.ai/` and `.github/` as documentation. `log/065-increment-3-design.md` therefore counts as code. A PR with code needs a linked spec, its test plan and its PR draft. This packet adds the test plan so that the validator passes. Packet 025 had no log file and so needed no test plan.

Name check (AC3):
- A script listed every backticked name of the spec. Each name that the spec calls existing was found on main at `2ac535e` (files, functions, constants, constraints and the procrastinate pin). The other names are New and carry the New marker.

## 2026-12-20: round 2, Codex findings (PM-189 A)

Facts checked on main for the fixes:
- `admin_audit`: migration `0002` gives the runtime role nothing, and `0005` gives `INSERT` only. The audit read route therefore needs a `SELECT` grant (`0012`).
- `write_audit()` in `api/src/pm/auth/bootstrap.py` logs the row with all its details. A `log_details` keyword keeps CF-17 values out of the log.
- `record_link()` writes `task.left_board` for the old project board only. A relink can also remove a card from a team board watcher who read it only through the old project.
- `OutQueue` keeps at most 64 checks for each frame and then falls back to a topic check. That is safe on a project board only, so a team board item is screened instead.
- `AccessWatcher` sends `view.refetch` to inboxes only (`inboxes_affected()`), and that function reads one task scope from each `access.changed` payload.
- `eligible_assignees()` already excludes a former team member of an operational task.
- `_destination_ranks()` already sends a sorted drop to the bottom on every board.
- The project board and My tasks take repeated `assignee`, `team`, `project` and `origin` parameters, without brackets. `boards()` in `api/src/pm/live/outbox.py` is a module function.
- The spike applied the Procrastinate schema with `app.schema_manager.apply_schema()`. Main grants table-wide `UPDATE` on `task` (`0004`) and `project` (`0003`), so new columns need no grant.

Choices:
- `field_change` moves to `0014` in I3-19. Then `0013` holds only the worker and stays reviewable alone.
- The field purge goes into I3-15, not I3-11. Before I3-15 no screen holds field values, so nothing in the browser needs a purge.
- The grouped job event is checked with one `EXISTS` query and an array of IDs. A per-task set query over 50,000 IDs at every hand-off is too slow for the 1-second send deadline.
- The history entry records the scope of each key. A check of the current key alone exposes old values after a promotion.

## 2026-12-20: round 3, second Codex review

Facts checked on main and in Procrastinate 3.12.0:
- `OutQueue.push()` in `api/src/pm/live/outqueue.py` counts a pending item before its check. `_pending_full()`, `_fold()` and `_collapse_refetches()` then act on that count. Screening must therefore come before `push()`.
- `_item()` in `api/src/pm/modules/notifications/inbox.py` indexes `KINDS[row.action]`. The unread count (`own_visible()`) and the marks do not read the action.
- `lock_task_rows()` in `api/src/pm/modules/tasks/ranks.py` locks task rows in ID order with `FOR NO KEY UPDATE` (DEC-29.4).
- In the 3.12.0 `schema.sql` (uv cache), `procrastinate_retry_job` acts only on `doing` or `failed` jobs. The job states are `todo`, `doing`, `succeeded`, `failed`, `cancelled`, `aborting` and `aborted`. The schema creates four tables, three of them with `bigserial` keys.
- `apply_schema(dsn)` in `spikes/adr-0008/spike0008/db.py` opens its own psycopg connection in autocommit mode. With it, an Alembic rollback leaves the queue schema behind.

Choices:
- Finding 1: refuse a description or title change in a link `PATCH`. Checking a new description against the preview needs the preview to show the new text first, which adds a round trip for no user need.
- Finding 11: one new action, `task.assignee_replaced`, in its own migration `0012`. The later migrations move up by one. The rule of `0005` (the second packet to merge renumbers) still applies.
- Finding 12: the tolerant reader goes into I3-06, the first packet that the writers of new kinds depend on.

## 2026-12-20: round 4, third Codex review

Facts checked on main and in Procrastinate 3.12.0:
- `mark_all_read()` in `api/src/pm/modules/notifications/marks.py` marks every row of `own_visible()`, with no kind filter. A rolled-back reader therefore marks rows that it hides.
- `lock_timeout` is set only in `publish()` (`SET_LOCK_TIMEOUT` in `api/src/pm/live/outbox.py`). `SET_BACKSTOP` in `api/src/pm/live/handoff.py` sets the idle backstop of the hand-off only.
- Procrastinate 3.12.0 (`uv.lock`): `procrastinate_jobs.attempts` has the default 0. `schema.sql` raises it when a `doing` job ends or is retried. The running execution number is therefore `attempts + 1`.

Choices:
- Finding 2: the server link checks move into I3-06. Gating comment creation adds a flag for a short window, and the checks are small.
- Finding 3: a `comments` change event acts as the purge signal. The event already goes only to entitled readers, so no new control frame is needed.
- Finding 4: every board that offers a field for filters or sorting counts as affected. The server does not know the filter state of each board view.
- Finding 8: comments raise `change_revision`, as DEC-45.9 requires. The round 3 text that excluded them narrowed the DEC.
- Finding 9: the budget counts executions, not claims, so a death before the claim also counts.

## 2026-12-20: round 5, fourth Codex review

Facts checked on main and in the spike:
- `linkProject()` in `web/src/taskApi.ts` sends only `project_id`. A mandatory token needs a client that sends it first. `updateTask()` in `TaskEditForm.tsx` never sends `project_id`, so the link `PATCH` rule breaks no client.
- `Limit` in `api/src/pm/modules/boards/router.py` is `Query(ge=1, le=MAX_LIMIT)`, so a `limit` of 0 gets `422`.
- The spike relay (`spikes/adr-0008/spike0008/relay.py`) reads `JOB_KINDS.get(event_type, ())` and advances its cursor past an unknown event type.

Choices:
- Finding 1: the decision takes the `disclosure_revision` row `FOR SHARE`, the same lock as the hand-off. This orders it with every revocation, as AC-28 does for writes.
- Finding 2: two deploy steps inside I3-06, not a split packet. Comments still never exist without the mandatory check.
- Finding 4: the floor is the I3-19 image. A relay that refuses unknown event types needs a registry of future job types. The floor is simpler, and `field_change` exists only from I3-19 on.
- Finding 5: the count lives in the application row. A missing job adds one run, the least that it can have used.

## 2026-12-20: round 6, last Codex review

Facts checked on main:
- `_apply()` in `api/src/pm/modules/tasks/edit.py` raises `detail_revision` and `change_revision` for a team change, and `_values()` raises `scope_revision`. A `PATCH` can change the team and the project in one request.
- `run_protected_write()` in `api/src/pm/policy/write.py` takes the `disclosure_revision` lock in `protected_write()` before it calls the work. Settings in the work come too late.

Choices:
- Some findings need code to close fully: the fold rule, the client purges, the timeouts argument, the frozen schema and the run count. They are obligations of their build packets. The PR description lists them under "Open items".
- Finding 7: the run count only rises, and an unknown count ends the request. A subtraction from Procrastinate's `attempts` can go negative after an abort.

## 2026-12-20: round 7, PM-194 A

Facts checked on main:
- `openSessionSignal()` in `web/src/sessionSignal.ts` calls its handler for every message on `SESSION_CHANNEL`. A purge message on that channel therefore starts the session check.
- `link_change()` in `api/src/pm/modules/tasks/link.py` gives the destination project only. `undo()` in `api/src/pm/live/affected.py` restores only team scopes, so it misses an inbox that a move made unreadable.

Choices:
- The fold is recomputed at hand-off, because only the hand-off sees the committed access of every folded change.
- A combined link and value `PATCH` is refused, the same rule as for the description, title and team.
- The spec Risks now state that the live and purge rules are best effort at design level. The build packet tests are the binding control (PM-194 A).

## 2026-12-20: round 8, PM-195 A

- Fact on main: `_passes()` in `api/src/pm/live/checks.py` passes a task check when the task is readable now or its old scope is readable. For a CF-10 frame, that OR lets an earlier restricted change through after a move to a readable project.
- Fix: a CF-10 frame needs both checks for the same task. David decided that findings 2 to 7 become open items of their build packets, with no spec change.

