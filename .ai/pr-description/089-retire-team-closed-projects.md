## Summary

- Spec: `docs/specs/089-retire-team-closed-projects.md`
- Test plan: `docs/test-plans/089-retire-team-closed-projects.md`
- PR draft: `.ai/pr-description/089-retire-team-closed-projects.md`
- Follow-up to packet 087 (I3-09, PR #138). It closes the team retirement gap of the 087 review (PM-274 A).
- A task of a Completed, Cancelled or archived project no longer blocks the retirement of its team. LIF-03 refuses its team move for every role, so such a team stayed active.
- The task keeps the retired team as history. No team move, no activity row and no live event for it.
- LIF-03 and the bulk team change do not change. No migration, no dependency, no screen.

## Changes

- `api/src/pm/modules/teams/service.py`: the new `blocks_retirement()` rule. A task counts when it is not Done, not archived, and has no project or an Open project that is not archived. `retire_team()` uses it.
- `api/src/pm/modules/teams/outstanding.py`: `GET /api/v1/teams/{team_id}/outstanding-tasks` uses the same rule, so the list and the refusal agree.
- `docs/specs/087-bulk-actions-api.md`: a revision line under "Outstanding tasks" and a decision log entry. `docs/test-plans/087-bulk-actions-api.md` points to the new tests.

## Tests

- `api/tests/test_retire_closed_projects.py` (new, 11 cases):
  - a team with only a task of a Completed, Cancelled or archived project retires. The route does not list the task. The task keeps its team and revisions. The outbox gets only the `access.changed` of the retirement
  - an operational task and a task of an Open project still block. The bulk team change of the Closed-project task still gives `denied` to an administrator
  - a Project owner, a Contributor and a Portfolio viewer get the same refusals with or without the Closed-project task
  - adversarial: Done and archived tasks beside a Closed-project task, a project that reopens after the retirement, and a Closed project of another team.
- `api/tests/test_bulk_api.py`: `test_closed_project_task_blocks_retirement` is removed. It recorded the old gap. Its LIF-03 assertion moved to `test_open_tasks_still_block`.

## Acceptance criteria

- [x] AC1: Take a team whose tasks that are not Done and not archived are all in Completed, Cancelled or archived projects. The team retires with `200`. The task keeps its team, its revisions and its activity. The retirement writes only its own `access.changed` to the outbox.
- [x] AC2: The outstanding-tasks route does not list a task of a Completed, Cancelled or archived project, and its `total` does not count it.
- [x] AC3: An operational task and a task of an Open project still block the retirement with `409 team_has_outstanding_work`, and the route lists them. The bulk team change of a task of a Closed or archived project still gives `denied`, also to an administrator.
- [x] AC4: A Project owner, a Contributor and a Portfolio viewer get the same retirement and outstanding-tasks refusals as before. A task of a Closed project changes nothing for them. The team stays active.

## Security review

- No meaningful security impact. The routes keep `team.manage` (AC-16), and LIF-03 is unchanged.
- The retirement is still an access change with one disclosure revision increment (DEC-32.1, DEC-33).
- The outstanding route lists fewer tasks, to administrators only.

## Items for the approver

- Decision: decided by the approver on 2026-12-22 (PM-274 A). The decision record follows in the next docs packet.
- C text to revise in that docs packet: 01-work-management, section 5.1 (C, BK-02, DEC-05, DEC-41.1). It says "The service refuses to retire a team while the team has a task that is not Done and not archived". This packet narrows that count before the register records it, as the approver ordered.
- A project that reopens after the retirement makes its task outstanding again, as a task of a retired team. The outstanding route lists it, and the bulk team change moves it. `retire_team()` locks no project row, so a reopen during the retirement gives the same state.
- Spec 087 gets a revision line and a decision log entry. The packet 087 PR draft stays as the record of that PR.

## Not in this PR (Follow-ups)

- Record the closed-project rule for team retirement in the decision register. Revise the C sentence of 01-work-management, section 5.1, in the same docs packet.
- `live-team-board.spec.ts:55`: the project-link step gets `428` without `preview_token` (refer to "Checks"). A separate packet investigates it.
- I3-10: the retirement checklist screen. It uses the outstanding route as this packet leaves it.

## Checks

The checks ran on the branch at base `origin/main` `8db610c`.

- `make lint`: passed.
- `make test`: pytest 4893 passed. Vitest 1316 passed, 4 expected fail and 1 failed, in 59 files:
  - the failure: `scripts/eslint-config.test.mjs`, "the normal lint run ignores the fixture and finds no error", timed out at 5000 ms under host load
  - that suite alone: 6 passed
  - the web build and the no-eval check, run after it: passed.
- `make security`: passed (Bandit, pip-audit, npm audit in web/ and e2e/).
- `make changelog-check`: passed.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main` `8db610c`, head `HEAD`): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`, two runs, each alone. Both cleanups reported a clean state.
  - Run 1: 113 passed, 11 skipped, 2 failed. `walk-through.spec.ts:20` waited 20 s for the "added." status of the assignee add. `live-team-board.spec.ts:55` got `428`.
  - Run 2: 114 passed, 11 skipped, 1 failed. Only `live-team-board.spec.ts:55` failed again, with the same `428`.
  - The `428` is the project-link step ("A links the task to the restricted project"). It posts without `preview_token`, which packet 077 requires from deploy step 2.
  - This packet changes no file under `e2e/`, `api/src/pm/modules/tasks/` or the settings. I did not run the e2e test on main to confirm the failure there.

Generated with [Claude Code](https://claude.com/claude-code)
