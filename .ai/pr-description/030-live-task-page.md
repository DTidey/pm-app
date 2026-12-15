## Summary
- Builds "030 Live task page and the open-editor notice" of spec 025, "Build plan". The spec quotes the section and maps each line, each AT and the New test to an AC.
- Reading of the build plan: section 030 has two "Migration:" lines. DEC-45.9 decides that packet 030 adds the column, so this packet adds migration `0010`.
- Migration `0010` (`down_revision` `0009`): `task.change_revision`, `bigint`, not null, default 1. No new grant. The runtime role already has UPDATE on `task`.
- Write table (each raise is in the `UPDATE` that already holds the task row lock):

| Write | Revisions it raises | `change_revision` |
|---|---|---|
| Move (`_apply_move()`) | `workflow_revision` | +1 |
| Edit of title or description (`_apply()` in `edit.py`) | `detail_revision` | +1 |
| Team change (`_apply()`) | `scope_revision`, `detail_revision` | +1 |
| Project-link change (`_apply()`, packet 043) | `scope_revision`, `detail_revision` | +1 |
| Assignee added or removed (`_touch()`) | none | +1 |
| Reorder, and the neighbour ranks of a drop | none | none |
| Create, and a write that changes nothing | none | none (a create starts at 1) |

- `TaskDetail` adds `change_revision` and `updated_by` (`id`, `name`). OpenAPI lists both as required. `If-Match` stays on `detail_revision`, so an assignee change or a move does not make a save stale.
- Client (`web/src/useLiveTask.ts`): the task page subscribes to `task:{id}` through `useLiveClient()` and `subscribe()` of packet 029. `live.ts` accepts `task.changed`. A frame opens a 300 ms window (DEC-31.4) that does not restart. Then one background reload of the task and the activity runs. Every `subscribed` also reloads (RT-07).
- Editor (`TaskEditForm.tsx`): the draft and the base stay. The reloaded `change_revision` can differ from the base. A polite live region then says "Changed by <name>." The form lists the current values of the changed fields. Focus does not move.
- AC-29 exceptions:
  - `subscription.closed {reason: access}`: the page purges at once. The window, the reloads in flight and a late write answer are dropped. The task, the activity, the editor with its draft and the assignee and project-link controls go. The notice names no task. One reload runs, and the page subscribes again after an ok load.
  - Round 2: every not-found answer of this task runs the same `purge()` at once. This covers either reload read, Show more activity, the candidates, the link options, the save and the assignee writes. A later write answer changes nothing.
  - The project-link write keeps its 404 as a denial (DEC-37.8). Its reload decides.
  - Round 2: `error {code: not_found}` at subscribe purges at once, also when the reload fails. Another code (for example `limit`) reloads and keeps the draft.
  - A `401` and a 4001: the session-end path of packet 051. The page unmounts, and no request of the page goes out after it.
- No change in `api/src/pm/live/` and no new dependency.

## Review
- Round 2: Codex reviewed `911905b`. Hermes found four findings valid, and all four are fixed in `f122458`, `989e9f9`, `f5b0971` and `846aa0c`:
  - Finding 1: every not-found answer of this task purges at once through `purge()`. A write that answers later changes nothing.
  - Finding 2: the live client passes the error code. `error {code: not_found}` purges at once.
  - Finding 3: the late-commit test and the Playwright case write as a third user (`admin`).
  - Finding 4: the AT-100 runs require a counter rise of exactly one in each run.
- Round 3: Codex reviewed `80732a0`. Hermes found five findings valid, and all five are fixed in `5106915`, `c00ed1a` and `8204f2a`:
  - Finding 1: every purge replaces the earlier notice and alert with "This task is no longer available." One callback of the page does it.
  - Finding 2: the same callback drops the waiting live window, so a frame before a 404 starts no reload.
  - Finding 3: an API test shows that `ETag` and `If-Match` use `detail_revision` when it differs from `change_revision`.
  - Finding 4: the migration takes a short `ACCESS EXCLUSIVE` lock on `task`. The documents say so.
  - Finding 5: one sentence of this draft is in the simple tense.
- Round 3 hand fix: Codex reviewed `bac9b2e`. Hermes found one blocking finding valid and fixed it, with the AC13 wording:
  - Finding 1: the not-found purge after `subscription.closed` replaced the editor notice. The purge now keeps that notice, and a test checks it after the reload.
  - Finding 3: AC13 names the three browser sessions of the Playwright case.

## Spec
- Spec: `docs/specs/030-live-task-page.md`
- Test plan: `docs/test-plans/030-live-task-page.md`
- PR draft path: `.ai/pr-description/030-live-task-page.md`
- Requirements covered:
  - RT-01, RT-03 with its exceptions, RT-05, RT-07, D-05 and CON-01 (C)
  - AC-27 rules 15 and 19, AC-29 rules 3, 4 and 6 (C)
  - DEC-17, DEC-29.1, DEC-31.4, DEC-45.9, DEC-45.14, DEC-47.14 and DEC-48 (C)
  - ARCHITECTURE.md 5.1, the `task` row (C / P).

## Acceptance Criteria
- [x] AC1: Migration `0010` (`down_revision` `0009`) adds `task.change_revision`, `bigint`, not null, default 1. An existing task gets 1. The runtime grants on `task` do not change. A downgrade to `0009` drops the column, and an upgrade adds it again. Alembic has one head.
- [x] AC2: Each write of the write table raises `change_revision` by exactly 1 and sets `updated_by` to the actor. These writes are the move, the edit, the team change, the project-link change and the assignee changes. A reorder, a drop that respaces its neighbours, a create and a write that changes nothing leave the counter of every task row unchanged. The other revisions follow packet 019 and packet 043, so an assignee change does not raise `detail_revision`. A save with the base `detail_revision` after an assignee change succeeds.
- [x] AC3: `TaskDetail` has the keys `change_revision` and `updated_by` (`id` and `name`). The GET, PATCH, project-link and assignee answers have them, and so does the `current` record of a `409`. `updated_by` names the actor of the latest committed change. OpenAPI lists both as required properties. The `ETag` stays the detail revision.
- [x] AC4: A `task:{id}` subscriber gets `task.changed` for an assignee change, an edit and a move of another user, with identifiers only. The next GET shows the raised `change_revision` and `updated_by` of that user.
- [x] AC5: A write transaction can start before the editor reads the task and commit after that read. Its activity entry then sorts before the read time. After the commit, `change_revision` is still higher than the read value, and `updated_by` names the writer. A web test shows that the notice uses `change_revision` only, with an activity list that has no new entry.
- [x] AC6: The task page subscribes to `task:{task_id}` through `useLiveClient()` while it is mounted and a client exists. The unmount sends `unsubscribe`. Without a client, the page subscribes to nothing and works as before. After each `subscribed`, also after a reconnect, the page runs one background reload of the task and the activity.
- [x] AC7: Each `task.changed` frame joins a 300 ms window that starts at the first frame and does not restart. When the window ends, the page runs one background reload of the task and the activity. The page then shows the new title, description, status, team, project, assignees and activity. Every live and reconnect reload carries no `X-PM-Interaction` header. A frame of another `sub` changes nothing.
- [x] AC8: The editor keeps its draft and its base. A reload can give a `change_revision` that differs from the base. The form then shows "Changed by <name>." with the name of `updated_by`. The text is in a polite live region that is always present. It lists the current values of the changed form fields. The draft is not replaced. A focused field keeps the focus and its text while the reload runs and after it. An assignee change shows the notice. A reload with the same `change_revision` shows no notice.
- [x] AC9: After the notice, a save sends `If-Match` with the base `detail_revision`. After an assignee change, the save succeeds. After an edit of another user, the save gets the CON-01 conflict answer. The form shows `CONFLICT_MESSAGE` and keeps the unsaved text, and the notice goes. The conflict tests of packet 019 still pass unchanged (AT-28).
- [x] AC10: `subscription.closed {reason: access}` purges the page at once. The waiting window, the reloads in flight and a late write answer are dropped. The task, the activity, the editor with its draft and the assignee and project-link controls go. The status line shows a notice that names no task. Then one background reload runs, and after an ok load the page subscribes again. Every not-found answer of this task runs the same purge at once. This covers either reload read, with no wait for the other read. It also covers Show more activity, the candidates, the link options, the save and the assignee writes. A later write answer then changes nothing and starts no reload. A 404 of the project-link write does not purge, and the reload decides. `error {code: not_found}` at subscribe purges at once, also when the reload then fails. Another error code starts one background reload and keeps the draft. Every purge drops the waiting window and replaces earlier notices and alerts with the text that names no task. A `401` of a live reload and a 4001 close take the session-end path. The page unmounts, and no request of the page goes out after it.
- [x] AC11: Every close other than 4001 drops the waiting window of the old connection. After the reconnect and `subscribed`, the page reloads once and matches the saved state. This holds after a long outage and after many changes. No change is applied from a replay. With the board and the task page open on one client, both views reload after the reconnect.
- [x] AC12: The live notices use polite live regions. A live reload, a purge and a reconnect move no focus.
- [x] AC13: The Playwright case `live-task.spec.ts` uses three browser sessions. A creates the task. B has the task open in the editor with unsaved text. W edits the task and then adds an assignee. B sees "Changed by" with the name of W, the new values and the unsaved text, without a reload. W then moves the task, and the page of B shows the new status. `make e2e-dev` passes every test.
- [x] AC14: No file in `api/src/pm/live/` changes, and no dependency changes. `CHANGELOG.md`, `log/changelog-2026-12-15.md`, the test plan and the PR draft describe the packet. The PR draft states that migration `0010` on the shared development database needs the approval of David after the merge.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `read_detail()` in `api/src/pm/modules/tasks/detail.py`: `updated_by` shows the name of the last actor to every reader of the task. The activity already names each actor to the same readers (ACT-01). No email leaves the server.
  - `purge()` and the purge generation of `write()` in `web/src/useTaskPage.ts`: no answer under the old authority applies after a purge
  - `web/src/useLiveTask.ts`: only `task.changed` of the own `sub` and the own task ID starts a reload. No frame text reaches the page
  - the purge notice names no task
  - the migration adds one column with a constant default and no grant. PostgreSQL 17 then rewrites no table. `ADD COLUMN` takes an `ACCESS EXCLUSIVE` lock on `task` for a short time, and it waits for open transactions on `task`. The task writes reuse their existing row locks, so the DEC-29.4 lock order does not change.

## Validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: pytest 3605 passed. Vitest 892 passed in 38 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make precommit`: ruff and ruff format pass.
- [x] `make e2e-dev`, then `make e2e-clean`:
  - run 1 (`a8132a4a402c`): 43 passed, 1 failed. The live path worked, but the assignee check also matched a hidden option of the picker.
  - run 2 (`9a247e50e654`): 43 passed, 1 failed. The list item holds the name and its Remove button, so an exact text match found no element. The check now reads the Remove button.
  - run 3 (`f60040668d8d`) and run 4 (`3ec111b941ca`): 44 passed (3.0 minutes each).
  - run 5 (`9ad88644b68c`), after the status check moved to a role query: 44 passed (3.0 minutes).
  - `make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- The first full `make test` found four existing checks that this packet changes. Commit `test: update head, move and AT-100 checks` updates them:
  - the Alembic head (`0010`)
  - the changed columns of a drop
  - the AT-100 comparison
  - the e2e rule "no `.locator(`".
- Mutation runs: four of five client rules fail their test when removed. The test plan lists them.

### Round 2 validation (tip `846aa0c`)
- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 make test`: pytest 3605 passed. Vitest 906 passed in 39 files (14 new: 13 in `TaskLost.test.tsx`, 1 in `live.test.ts`). The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 make precommit`: ruff and ruff format pass.
- [x] `UV_NO_SYNC=1 make e2e-dev`:
  - run A (`f856edf23dfe`, tip `f5b0971`): 44 passed (3.0 minutes).
  - run B (`4384fd0f84c5`, tip `846aa0c`): 44 passed (3.0 minutes).
- [x] `UV_NO_SYNC=1 make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- Red to green: the test plan, "Round 2", records the results. 11 new tests of findings 1 and 2 failed first. Findings 3 and 4 used mutation runs.

### Round 3 validation (tip `8204f2a`)
- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 make test`: pytest 3606 passed. Vitest 910 passed in 39 files (4 new in `TaskLost.test.tsx`). The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
- [x] `UV_NO_SYNC=1 make precommit`: ruff and ruff format pass.
- [x] `UV_NO_SYNC=1 make e2e-dev` (`dafe12d74cf7`): 44 passed (3.0 minutes).
- [x] `UV_NO_SYNC=1 make e2e-clean`: no container, network, volume, image tag or temporary folder of a run remains.
- [x] `.github/scripts/validate_pr.py` passes with a local event file of this branch.
- Red to green: the test plan, "Round 3", records the results. 3 of the 4 new web tests failed first. Finding 3 used mutation runs.

### Round 3 hand fix validation
- [x] `UV_NO_SYNC=1 make lint` passes, and Vitest passes. The new assertion fails without the fix.
- [x] The round 3 `make e2e-dev` result stands, because the fix changes one notice text only.

## Catalogue cases
The test plan maps the 15 atomic cases of packet 030 (AT-31.6, AT-62.5, AT-62.19, AT-62.20, AT-63.1 to AT-63.7, AT-65.2, AT-65.7 to AT-65.9) to tests.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.
- [x] `log/changelog-2026-12-15.md` records the reasoning.

## Follow-ups
- Docs sync: ARCHITECTURE.md section 5.1, the `task` row. Record that migration revision `0010` (packet 030) adds `change_revision`, and that the project-link change raises it.
- Docs sync: spec 025, section e, can add the project-link change to its write table. Its section 030 keeps one "Migration:" line.
- Packet 032: subscribe to `user:{id}` with the same client. The task page needs no change.
- Packet 033: measure AT-62 for the task detail (AT-130). Run the manual screen-reader sessions with a live change during an edit (AT-31, AT-136).

## Open Risks
- Applying migration `0010` to the shared development database needs the OK of David after the merge. No test touched that database.
- A user who changes the task from the same page while the editor is open sees "Changed by" with the own name. The notice is true, and it discards no text.
- A purge that removes the focused field drops the focus to the document. The page moves no focus itself, as in packet 029.
