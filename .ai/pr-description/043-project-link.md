## Summary
- Builds the project-link change of a task (AC-15), as DEC-42.2 and DEC-47.1 decide. It comes before Increment 2 acceptance and closes the R-008 gate (AT-105).
- `POST /api/v1/tasks/{task_id}/project-link` moves a task to a project, or to operational work with `{"project_id": null}`. It needs `If-Match`.
- `PATCH /api/v1/tasks/{task_id}` accepts `project_id`. The link endpoint calls the same `update_task()`, so both write paths run one check ("This applies to every write path").
- Authority (`task.link_project`):
  - The actor reads the task now (03-access-control section 2.1).
  - The actor manages every affected project: the owner with the Contributor role, or an administrator.
  - An operational source or destination also needs membership of the team (AC-17).
  - The source and the destination are Open, and the task is not archived (LIF-03).
  - Every denial gets the same `404` as a missing task (DEC-37.8).
- Effects:
  - The task keeps its ID, display ID, team, assignments and activity.
  - The card goes to the bottom of its column on the destination project board (KX-04). The team board order stays.
  - One activity entry `task.project_changed`. The read redacts a project that the reader cannot read now (ACT-01).
  - The change is an access change. It restarts with `disclosure_revision` `FOR UPDATE` first, as the team change of packet 036 does, and increments the revision once (AC-25 rule 20).
  - Events: `task.left_board` (source board), `column.changed {scope}`, `task.changed {scope}` and the internal `access.changed`.
- `GET /api/v1/tasks/{task_id}/project-link-options` lists the choices that the write allows, each with its audience.
- The web task page shows "Change project" only for an actor with choices. Before confirmation it shows:
  - the destination audience
  - "The task description, comments and activity become visible to this audience."
  - the CF-17 statement for a project source
  - the description that becomes visible.
- Migration `0009`: the activity action `task.project_changed` in `ck_activity_action`. No grant changes.
- Round 3 (Codex review):
  - Finding 1: each options answer keeps the task load that asked for it. The preview and "Move task" use only options of the current load. While newer options load, the form disables the confirmation and says so. The assignee Add follows the same rule.
  - Finding 2: AC9 now says that only the new reader tolerates unknown actions. The test name claims only that. The spec and this draft state the rollback limit.
  - Finding 3: the history entry of the task page keeps the opening board, so a remount after Back and Forward keeps "Back to board".
- Round 2 (Codex review, David's AT-106 decision):
  - Finding 1: the grant-removal pair of AT-106 proves the commit order only. The test also checks that the grantee loses read access in both orders. The spec records the reading and proposes the DEC wording.
  - Finding 2: the options reload after every task load, also a focus reload, and discard stale answers. The assignee candidates had the same flaw and reload in the same way.
  - Finding 3: the audience uses the read-policy rule `task_reader()` in the options snapshot. A suspended or Portfolio viewer owner and a retired team are left out.
  - Finding 4: the page shows the answer of a refused move, so an empty or failed refresh does not hide it.
  - Finding 5: the new activity read leaves out unknown actions. Round 3 corrects the claim: a rollback to an earlier image still fails ("Rollback limit").
  - Finding 6: "Back to board" keeps the board that opened the task, with its filters, after a move or a detachment.
  - Finding 7: every denied request with `project_id` gets `404`, also with the current project on an archived task. A text-only update keeps `403`.
  - Finding 8: the comment parts of AT-105 and AT-18 wait for Increment 3. A test now moves the task to every offered destination. The long spec sentence is split.

## Spec
- Spec: `docs/specs/043-project-link.md`
- Test plan: `docs/test-plans/043-project-link.md`
- PR draft path: `.ai/pr-description/043-project-link.md`
- Requirements covered:
  - AC-15, section 2.1, AC-17, AC-08, AC-25 rule 20 and AC-28 (C)
  - 01-work-management "Change task project link" (C parts), KX-04, KX-07, LIF-03, TK-03.P and ACT-01 (C)
  - DEC-29.4, DEC-37.9, DEC-26, DEC-42.2, DEC-47.1, DEC-47.2 and DEC-47.18 (C).
- Acceptance tests: AT-17, AT-18, AT-105 (both cases), the AT-106 project-link scenario, the AT-95 bullet 6 project-link part and the AT-98 project-link move.

## Acceptance Criteria
- [x] AC1: The link endpoint changes the project link in all three AC-15 directions for an actor who passes every rule.
- [x] AC2: AT-17. A Contributor who does not manage every affected project gets `404`. Target owner attaches, source owner detaches, A to B needs both or an administrator.
- [x] AC3: The general update with `project_id` runs the same checks and answers. A body with `project_id` and `team_id` gets `422`.
- [x] AC4: AT-105. Each denial gets the missing-task `404` on both write paths. An administrator can attach.
- [x] AC5: AC-17. A detachment and an attachment of an operational task need membership of the team or the administrator role.
- [x] AC6: LIF-03. A Closed or archived source or destination, and an archived task, give `404`.
- [x] AC7: AT-18 and AT-98. ID, display ID, team, assignments and activity stay. Destination visibility applies at once.
- [x] AC8: KX-04 and AT-95 bullet 6. Bottom of the column on the destination board. A return also goes to the bottom.
- [x] AC9: ACT-01. One `task.project_changed` entry with redacted labels. Migration `0009`.
- [x] AC10: AC-25 rule 20. One increment for a link change. None for a refused change or the current project.
- [x] AC11: DEC-29.4. The shared attempt rolls back, the restart takes `FOR UPDATE` first, no lock upgrade. The lock inventory lists the new site.
- [x] AC12: AT-106 project-link scenario and AC-28, in both orders against each revocation. A concurrent move waits, then gets `409`.
- [x] AC13: The events of spec 025 section c, in order, identifiers only.
- [x] AC14: The options route returns the allowed choices with their audience, and `404` for an unreadable task.
- [x] AC15: KX-07. The web control shows only with choices, shows the preview, and handles saved, denied, conflict and failure answers.
- [x] AC16: The write, route and read snapshot inventories list the new routes. `CHANGELOG.md`, the log, the test plan and this draft describe the change.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The link endpoint and the general update call one function (`edit.update_task()`).
  - The authorisation comes before the `If-Match` check, so a denied caller never gets the `409` body.
  - Every denial of a project-link request raises `NotFoundError` (`edit._check()`, `link.check_link()`).
  - The shared attempt raises before any lock after `disclosure_revision`, and the restart runs every check again.
  - The options route lists grants only for projects that the actor manages (AC-12), with names only.

## Validation
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make lint`: ruff, ruff format, mypy (275 files), import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 PYTHONPATH=api/src make test`: Round 3: pytest 3227 passed, 0 skipped (the Docker and testcontainers tests ran). Vitest 573 passed in 27 files. The web build and the no-eval check pass.
- [x] `UV_NO_SYNC=1 make security`: Bandit clean, pip-audit no known vulnerabilities, npm audit 0 vulnerabilities in `web/` and `e2e/`.
- [x] `UV_NO_SYNC=1 make precommit`: ruff and ruff-format hooks pass.
- [x] `.github/scripts/validate_pr.py` passes with this draft as the PR body.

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
- Rollback limit (round 3). Before a rollback to an image before packet 043, count the `task.project_changed` rows in `activity`. If there are any, roll forward with a fix instead. The other option is expand and contract: ship the tolerant activity reader alone in an earlier release. Migration `0006` has the same limit for its actions.
- Follow-up: decide whether the tolerant activity reader ships in a release before the project-link write (expand/contract), or the documented rollback limit is accepted.
- Packet 028 runs in parallel and changes `api/src/pm/live/`. This packet does not change that module. If packet 028 adds a migration, two heads (`0009`) need a re-point of `down_revision` by the packet that merges second.
- The `access.changed` payload has no source project key. `task.left_board` carries the source. The spec proposes `from_project_id` and `to_project_id` for packet 028.
- Every project-link denial gives `404`, also for a reader of the task who does not own the destination (section 2.1, C). The ARCHITECTURE.md 4.5 `403` rule is P.
- The P revalidation of the preview at save and the P flag on ineligible retained assignees are not built (spec Follow-ups).
- AT-106 grant removal (David, 2026-12-11): a grant gives no project-link authority (AC-15). So the pair proves the commit order and the loss of read access only. The next DEC records this reading.
- `test_task_edit_api.py::test_invalid_body` changes two packet 019 cases, because AT-18 makes `project_id` a field of the general update.
- Web preview timing after a failed move (Codex round 4, David PM-86 A). If the task reload fails after a failed move, a later options load can show fresh options next to old task details. Confirming then sends the old revision, and the server rejects it with `409`.
- The move handler waits for the task and activity reloads before it clears the options and shows the error. On a slow reload, the old audience stays on screen for that time.
- The round 4 Vitest test does not prove the new clear, because the options request in the test also fails.
- The real control for these three cases is on the server: the expected revision check (`409`) and the access check on every write. Follow-up: a small web packet clears the options when the move answer arrives. It reloads the options only after a successful task reload, and tests a held response.
