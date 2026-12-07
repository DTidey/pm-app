## Summary
- Implements David's decision 2026-12-06: the next Increment 2 part. GATE-I2 passed (DEC-37).
- 06-delivery-and-acceptance, section 2.3, Increment 2 row: "Include assignment notifications and activity for the task actions delivered in this increment."
- API routes, all `interactive`. Every write goes through `run_protected_write()`:

| Method and path | Success | Errors |
|---|---|---|
| `GET /api/v1/tasks/{task_id}` | 200 `TaskDetail`, `ETag: "<detail_revision>"` | 401, 404 |
| `PATCH /api/v1/tasks/{task_id}` | 200 `TaskDetail`, new `ETag` | 401, 403, 404, 409 `revision_conflict` with `current`, 422 (body or `invalid_reference`), 428 `if_match_required`, 503 |
| `GET /api/v1/tasks/{task_id}/assignee-candidates` | 200 `CandidatePage` (names only) | 400 `invalid_cursor`, 401, 403, 404 |
| `POST /api/v1/tasks/{task_id}/assignees` | 201 `TaskDetail` (new assignee), 200 (already an assignee) | 401, 403, 404, 422 `invalid_reference`, 503 |
| `DELETE /api/v1/tasks/{task_id}/assignees/{user_id}` | 200 `TaskDetail` | 401, 403, 404, 503 |
| `GET /api/v1/tasks/{task_id}/activity` | 200 `ActivityPage`, newest first | 400 `invalid_cursor`, 401, 404 |

- The 403 of an unsafe route is `forbidden`, or `csrf_rejected` without a valid CSRF token. A Portfolio viewer, a missing task and an unreadable task get the same 404.
- New actions `task.update`, `task.assign` and `task.unassign` with the `task.move` rule (AC-08, AC-17, LIF-03). An operational team change also needs membership of the new team, or the administrator role.
- The general update changes title, description and responsible team. It has no project field, so it cannot change a project link (AC-15). A team change adds 1 to `scope_revision` and puts the card at the bottom of its current column on the new team board (KX-04). A retired new team gives `422 invalid_reference`, as in task create.
- Each new assignee who is not the actor gets one `notification` row in the same transaction as the assignment and its activity event (NT-01, NT-02). No route reads notifications yet, and no live delivery exists (RT-04 waits for ADR-0008).
- Activity events for edits (`task.edited`, field names only), team changes and assignee changes (ACT-01). The read route redacts teams and projects that the reader cannot read now.
- Every task card lists its assignees in name order (KX-02).
- Alembic revision `0006` (`down_revision = "0005"`, the newest revision on `main`): `task_assignment` (`SELECT, INSERT, DELETE`), `notification` (`SELECT, INSERT`) and the new `ck_activity_action` values. The downgrade keeps the activity rows of the new actions (the old check comes back `NOT VALID`).
- Web: the task page `/tasks/<task_id>` with the KX-07 items in order, the assignees and the activity. Edit has explicit Save and Cancel and the pending, saved, denied and conflict states. A conflict keeps every unsaved value. The card title opens the page, and "Back to board" keeps the board sort. The page sends no request and applies no answer after it closes. A late 401 still ends the session.
- The browser smoke test walk-through now opens the task page, edits the title, adds an assignee and goes back to the board.
- No change to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, the `e2e/` configuration or admin code.
- No change to the packet 017 rank helpers, reorder, Load more, Sort by or the board request queue. No new dependency.

## Spec
- Spec: `docs/specs/019-task-detail.md`
- Test plan: `docs/test-plans/019-task-detail.md`
- PR draft path: `.ai/pr-description/019-task-detail.md`
- Requirements covered:
  - David's decision 2026-12-06, 06 section 2.3 Increment 2 row (C)
  - KX-07, KX-02 (part), KX-04, TK-03, TK-03.P, ACT-01, NT-01 (part), NT-02 (part), D-05, LIF-01 to LIF-03
  - AC-08, AC-15 (part), AC-17, AC-02, AC-04, AC-22, AC-28
  - CON-01, POL-01, POL-02, DEC-29.4, DEC-37.9, DEC-29.5, DEC-19
  - AT-05, AT-07, AT-11 (part), AT-28, AT-38 and AT-41 (parts).

## Acceptance Criteria
- [x] AC1: Revision `0006` adds `task_assignment`, `notification` and the new activity actions with exactly the listed grants. Upgrade, downgrade with new-action rows, `compare_metadata` and the README grants pass.
- [x] AC2: The task detail has exactly the listed keys and the `ETag`. Viewer, missing and unreadable tasks get the same 404.
- [x] AC3: The title and description edit adds 1 to `detail_revision` only, keeps the ranks, and writes one `task.edited` event without text. Unchanged values write nothing.
- [x] AC4: The team change adds 1 to the detail and scope revisions and keeps the project rank. The card enters the new team board at the bottom of its column. One `task.team_changed` event. Unusable teams give 422. Operational team changes need membership.
- [x] AC5: A missing or malformed `If-Match` gives 428. A stale one gives 409 with the current detail. A project field, an empty body and a blank title give 422. Nothing changes.
- [x] AC6: Of two edits with the same revision, one succeeds and one gets 409. An edit and a move both succeed. A move with the scope from before a team change gets 409.
- [x] AC7: A new assignee gives 201, one event and one notification. A self-assignment writes no notification. A repeat add gives 200 and writes nothing. Two concurrent adds give one row, one event and one notification.
- [x] AC8: Suspended, viewer, missing and project-unreadable users give 422. A project task needs no team membership. An operational task needs an enabled team member.
- [x] AC9: A removal gives 200 with one event and no notification. A non-assignee gives 200 and writes nothing.
- [x] AC10: The candidate list holds exactly the eligible users, names only, in name order, with a working cursor.
- [x] AC11: Administrator, owner, team Contributor and other-team Contributor write. Unreadable tasks give 404, closed or archived work gives 403, no session gives 401, no CSRF token gives 403.
- [x] AC12: The activity route lists every event newest first with exactly the listed keys, a total and a cursor. Hidden teams are redacted. No text. Viewers get 404.
- [x] AC13: Every card lists its assignees in name order. Three assignees give one card and one count. No rank in any answer.
- [x] AC14: Each change commits with its events and notification, or not at all. Rejected writes write nothing.
- [x] AC15: Every new route is in OpenAPI, interactive and in the route inventories. Every new unsafe route is in the protected-write inventory.
- [x] AC16: `/tasks/<uuid>` opens the task page in the KX-07 order. The card title opens it with `pushState`. "Back to board" keeps the sort. Other task paths show "Page not found.".
- [x] AC17: Edit, Save and Cancel work by keyboard and click. Save sends only the changed fields with `If-Match` and the CSRF token. Pending, saved, denied and conflict states show, and a conflict keeps every unsaved value.
- [x] AC18: Add and Remove send the right requests with the CSRF token and reload. Candidates leave out current assignees. Cards show assignees or "Unassigned". Viewers get no controls.
- [x] AC19: A closed page sends nothing and applies nothing. A late 401 still ends the session. User text renders as text.
- [x] AC20: README "Task detail", `CHANGELOG.md`, `log/changelog-2026-12-07.md` and the smoke test walk-through. `make e2e-dev` passes.

## Review round 1
- David's answers (PM-6 A): project-link change in a separate packet, and no retired-team check on moves here. Status-change notifications are Increment 3 work. A team change goes to the bottom of the current column. The spec Decision log records them.
- `web/src/useTaskPage.ts`: a failed reload keeps the loaded task and the open editor with its unsaved text, and shows the error next to the editor. A 404 or a 401 still replaces the page.
- `web/src/taskApi.ts`: every candidate page goes through the page guard. A closed page requests no further page.
- `web/src/TaskEditForm.tsx`: the team list goes through the page guard, so a late 401 ends the session. A closed form changes no state.
- `web/src/TaskAssignees.tsx`: the candidate list reloads when the responsible team or the project changes.
- `api/src/pm/modules/tasks/assignees.py`: the service looks up the cursor anchor in the eligible set of the page. Any other user gives `400 invalid_cursor`.
- Generalising check: every request and state update of the task page goes through the guard. Of the API cursor decodes, activity filters its anchor by task and audience. Projects and teams hold their key in the cursor, and the server seals the board cursor. "Open Risks" names the packet 018 user and member lists.

## Review round 2
- `web/src/TaskEditForm.tsx`: Title, Description and Responsible team are disabled while a save waits for its answer, so no text typed after Save gets lost.
- `web/src/useTaskPage.ts`: a task in a write answer shows at once, also the `current` task of a 409. The conflict message is then true when the reload fails.
- `web/src/useTaskPage.ts`: a write answers null when the page closed during its reload. Its caller then shows no notice and changes no state.
- `web/src/TaskAssignees.tsx`: the Add assignee select is disabled while a page write runs, so the answer cannot reset a newer choice.
- Generalising check: every `await` in the task page code is followed by a check that the page is open. The only 409 with `current` goes through `write()`.

## Validation
- `make lint`: ruff, ruff format, mypy (strict), import-linter (4 contracts kept), `tsc` and ESLint pass.
- `make test` (round 2): 2439 pytest tests pass. The Docker tests ran on PostgreSQL 17 testcontainers, and none skipped. `vite build` and `check:no-eval` pass.
- Vitest (round 2): 420 tests pass, also `adminAccess.test.tsx` in this run.
- `make security` and `make precommit` pass.
- `make e2e-dev` with `PM_E2E_HTTPS_PORT=28419` (rounds 0 and 1) and 28420 (round 2): 10 passed each time, including the new task page steps. The run removed every container, network, volume and image tag. `make e2e-clean` then found nothing to remove.
- `.github/scripts/validate_pr.py` passes with this draft as the PR body.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Notes:
  - Three new protected writes with deny by default, negative direct-request tests and the protected-write inventory.
  - The general update has no project field (AC-15). Assignment never gives access (AC-04).
  - The runtime role gets `DELETE` on `task_assignment` (assignee removal) and only `SELECT, INSERT` on `notification`.
  - Activity holds identifiers only. Hidden team and project labels are redacted at read time. The candidate list holds names only, never email.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Project-link change (AC-15) is not built. David's decision 2026-12-07: a separate packet builds it.
- A task move does not check whether the team is retired (packet 018 Follow-up). The new actions follow the same rule. David's decision 2026-12-07 keeps this behaviour. The spec recommends `403` for a move out of Done, for BK-02 or later.
- The workflow-change notification of NT-01 is not written. David's decision 2026-12-07: Increment 3 work.
- The user list and the member list of packet 018 look up their cursor anchor among all users. A cursor that names another user moves the start of the page. These are admin routes, so this packet does not change them.
- No live update: the open-editor notice (RT-03) and live notifications (RT-04) wait for the live hub (ADR-0008, Proposed). A conflict shows only at save.
- Notification rows have no reader and no retention job yet (NT-03, 90 days).
- `web/src/adminAccess.test.tsx` (packet 018) failed twice in 18 runs on this host, and twice more in the round 1 `make test` run. It waits on the default 1-second `findBy` timeout. This packet does not touch it.
- ARCHITECTURE.md 4.5, 5.1 and 10.2 do not yet describe the new routes, actions, tables, grants and the `if_match_required` problem type. The spec lists each line under "Follow-ups".
- Revision `0006`: a parallel packet that also adds `0006` renumbers at rebase. Hermes applies the migration to the development database after David's OK.
