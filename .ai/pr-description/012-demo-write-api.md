## Summary
- Implements David's decision of 2026-12-05 (to be recorded as DEC-36): the demo slice API comes before GATE-I2. GATE-I2 still applies to the rest of Increment 2.
- Implements the revision of that decision: "David's decision 2026-12-05 (DEC-36, revised: the slice records ACT-01 events, activity display and read API excluded)".
- The first usable slice of 06-delivery-and-acceptance, section 2.4, without its live part. Packet 013 adds the screens.
- Alembic revision `0004`:
  - `project` gains `description`, `start_date`, `target_date` and `priority` (PR-02), with the date and priority checks
  - the `task` table with `detail_revision`, `workflow_revision` and `scope_revision` (CON-01), `state_entered_at`, the display numbers `T-` (DEC-26) and the server-only ranks `project_board_rank` and `team_board_rank` (`COLLATE "C"`)
  - the append-only `activity` table (ARCHITECTURE.md 5.1) with the audience column
  - the runtime role gets `SELECT, INSERT, UPDATE` on `task`, `INSERT` on `project`, `SELECT, INSERT` on `activity` and `USAGE` on both display-number sequences. No `DELETE`, and no `UPDATE` on `activity`.
- Task activity (ACT-01, KX-08, CON-01): a create writes one `task.created` event, and a move writes one `task.workflow_changed` event with the before and after state. Both go into the same transaction as the task change. A rejected change and a move to the current state write nothing. No route reads activity yet.
- New routes, all interactive, all behind the CSRF middleware for `POST`:
  - `POST /api/v1/projects`: 201, 401, 403, 422, 503. The caller is the owner, the status is Planned.
  - `POST /api/v1/tasks`: 201, 401, 403, 422, 503. To Do, one responsible team, a project or operational work.
  - `GET /api/v1/projects/{project_id}/board`: 200, 401, 403, 404, 422. Four columns, at most 50 cards each, totals, and the 30-day Done window (KX-05).
  - `POST /api/v1/tasks/{task_id}/move`: 200, 401, 403, 404, 409, 422, 503. Expected workflow and scope revisions. A stale move gives 409 with the current card.
- The project list and detail show the PR-02 fields and the PR-03 task counts, also to Portfolio viewers (D-03.C).
- Policy: `visible_tasks()`, `counted_project_tasks()`, the actions `task.create` and `task.move`, and `lock_projects()` in the write helper. Writes take the DEC-29.4 locks: `disclosure_revision`, project, board columns (advisory locks), task.
- Viewers get no board (403) and no write. A viewer move gives the same 404 as a missing task.
- `dev-seed` writes two demo projects with tasks in all four columns.
- Review round 2:
  - Client text with a NUL character or an unpaired surrogate gives 422, not 500. One shared validator, `storable_text()`, serves the request schemas and the cursor keys.
  - The 422 body keeps `type`, `loc` and `msg`, and no longer echoes the client value.
  - The concurrent move tests force a real overlap with a bounded barrier.
  - Seeded task rows match their seeded history.
- New pinned runtime dependency: `fractional-indexing==0.1.3` (ARCHITECTURE.md 5.3, C). `uv.lock` adds `setuptools==84.2.1` as its dependency.

## Spec
- Spec: `docs/specs/012-demo-write-api.md`
- Test plan: `docs/test-plans/012-demo-write-api.md`
- PR draft path: `.ai/pr-description/012-demo-write-api.md`
- Requirements covered:
  - David's decision 2026-12-05 (to be recorded as DEC-36)
  - 06 section 2.4 (C, without the live part)
  - PR-01, PR-02 (C parts), PR-03, TK-01 (part), TK-02 and the task data table
  - KB-01, KB-03, SC-04 and section 3.1 (C)
  - KX-01, KX-02, KX-04, KX-06, KX-07 and KX-08 (parts), KX-05, D-05, LIF-01, LIF-02 (C)
  - AC-02, AC-04, AC-05, AC-06, AC-07, AC-08, AC-15 (part), AC-17, AC-18, AC-19 (C parts), VS-01, VS-02, D-02, D-03.C, D-03.P
  - POL-01, POL-02, POL-03 (part), CON-01, DEC-29.4, ARCHITECTURE.md 5.3 (C parts), DEC-26, DEC-27(7), DEC-29.5, DEC-19
  - ACT-01 (C, part: creation and workflow events)
  - AT-01, AT-03, AT-13 (C), AT-06, AT-07, AT-28, AT-38, AT-41, AT-98 (C, parts).

## Acceptance Criteria
- [x] AC1: Revision `0004` adds the project columns, the `task` table, the sequence, the checks and the board indexes. Upgrade and downgrade pass. The runtime role gets exactly the listed privileges. `compare_metadata` finds no difference.
- [x] AC2: `visible_tasks()` follows the policy rules for each role and relation. The cases include grants, operational tasks, a retired team, a viewer, a suspended actor and a missing actor.
- [x] AC3: `authorize()` follows the `task.create` and `task.move` rules. It denies viewers, suspended actors, retired teams and archived tasks. It denies closed or archived projects, non-members on operational tasks and wrong record types.
- [x] AC4: `POST /api/v1/projects` creates a project with the PR-02 defaults and the caller as owner. Viewers get 403. Bad input and extra fields give 422. The project appears in each list that can see it.
- [x] AC5: `POST /api/v1/tasks` creates a task in To Do with a `T-` display ID. Viewers get 403. Missing and invisible projects give the same 422 body, and so do missing and retired teams. Closed or archived projects give 403. Operational tasks need team membership or the administrator role.
- [x] AC6: The board returns four columns in the fixed order, in `(rank, id)` order, with totals before the limit and exact card keys. Viewers get 403. Missing and invisible projects give the same 404. Person and team grants open a restricted project.
- [x] AC7: The Done column follows KX-05 with the UTC cutoff, `recent_total` and `all_total`. `done=all` shows every Done task.
- [x] AC8: The move works between any two states. It adds 1 to `workflow_revision`, sets `state_entered_at` and keeps `detail_revision` and `scope_revision`. The card goes to the bottom of the destination column on both boards.
- [x] AC9: A stale workflow or scope revision gives 409 with the current card, and nothing changes. Of two concurrent moves with the same revision, exactly one succeeds.
- [x] AC10: A viewer move and a move on an invisible task give the same 404 as a missing task. Archived tasks and closed projects give 403.
- [x] AC11: Create, move, then a new board request shows the saved state.
- [x] AC12: No response holds a rank. The tests check exact key sets and search every body for the stored rank values.
- [x] AC13: The project list and detail show the PR-02 fields and the task counts for every role. Archived, operational and invisible tasks add nothing. The list total stays the same.
- [x] AC14: Every new route is in OpenAPI, has one activity class, answers 401 without a session and 403 `csrf_rejected` without the CSRF token. The route inventory lists every route.
- [x] AC15: `dev-seed` writes the demo fixture. A rerun changes nothing. The demo board has cards in all four columns and one Done task older than 30 days.
- [x] AC16: `README.md` lists the routes and the demo data. `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet.
- [x] AC17: A create writes exactly one `task.created` event, and each move writes exactly one `task.workflow_changed` event. Each event has the exact keys, the actor, the server time and the safe identifiers.
- [x] AC18: A rejected create or move (403, 404, 409 or 422) and a move to the current state write no event.
- [x] AC19: The task change and its event commit together or not at all. Two concurrent moves with the same revision give exactly one workflow event.
- [x] AC20: The runtime role cannot update, delete or truncate `activity`. The demo fixture writes the history of each task once.
- [x] AC21: Every client string that reaches the database refuses NUL and unpaired surrogates with 422. No row changes, and the 422 body echoes no client value.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `api/src/pm/modules/tasks/service.py`: every write runs in `run_protected_write()`, checks the role before the references, and calls `authorize()` with the fresh actor. The move locks project, columns and task in the DEC-29.4 order.
  - `api/src/pm/policy/selectors.py`: `visible_tasks()` gives viewers nothing and keeps the AC-17 rule for operational tasks.
  - `api/src/pm/policy/actions.py`: the `task.create` and `task.move` rules, with LIF-01 and LIF-02.
  - `api/src/pm/modules/tasks/schemas.py` and `api/src/pm/modules/boards/schemas.py`: no rank field. Requests refuse extra fields.
  - `api/src/pm/db/migrations/versions/0004_demo_slice.py`: no `DELETE` grant, and only `SELECT, INSERT` on `activity`.
  - `api/src/pm/modules/activity/service.py`: event details hold identifiers and states only, never text.
  - `api/src/pm/common/text.py` and `api/src/pm/main.py`: the NUL rule and the 422 handler without `input` and `ctx`.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- Results:
  - pytest: 1566 passed, 0 skipped in the full run after review round 2. The PostgreSQL 17, Dex, image and proxy Docker tests ran.
  - The new test files hold 228 tests: 14 in `test_task_activity.py` and 17 in `test_storable_text.py`. The first round found 8 failures in older tests: the runtime library list and the Dex sign-in project list. Both now know the new library and the demo projects.
  - `lint-imports`: 4 contracts kept. Vitest: 4 files, 54 tests passed.
  - `make security`: pip-audit found no known vulnerabilities, also in fractional-indexing and setuptools.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - The tests ran in a private virtual environment. The shared `.venv` did not change.
- Not checked:
  - Migration `0004` on the shared development database. Hermes applies it after David's OK.
  - A sign-in on the dev stack in a real browser. Packet 013 adds the screens.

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
- DEC-36 is not in the decision register yet. The parallel docs packet records it. Until then, the spec cites David's decision of 2026-12-05.
- The slice skips C rules that wait for Increment 2. These are live updates, reading task activity (ACT-01, AC-22), notifications and assignees. Filters, Load more, reorder and Sort by also wait. The spec lists each one under "Follow-ups".
- The board shows the first 50 cards of each column only. Load more needs the encrypted cursor of ARCHITECTURE.md 5.3.
- A new restricted project has no grants, and there is no grant endpoint yet. Only its owner and administrators see it.
- `fractional-indexing` 0.1.3 is a small library from 2023. It pulls `setuptools` into the production image.
- David's shared `.venv` does not hold the new dependency until `make sync` runs.
- ARCHITECTURE.md 4.5, 5.1, 5.3 and 10.2 do not describe this packet yet. The spec lists the lines under "Follow-ups".
