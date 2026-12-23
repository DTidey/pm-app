# Skip closed-project tasks in team retirement

**Spec file:** `docs/specs/089-retire-team-closed-projects.md`  
**Spec slug:** retire-team-closed-projects  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-23

## Problem statement

- Packet 087 (I3-09) found a spec gap in its review (PM-274).
- `retire_team()` and the outstanding-tasks route count every task of the team that is not Done and not archived.
- That count includes a task of a Closed project (Completed or Cancelled) and a task of an archived project.
- LIF-03 refuses the team move of such a task for every role, also an administrator. The single `PATCH` and the bulk team change both refuse it.
- So a team with such a task can never retire.
- Decision: the approver chose option A of PM-274 on 2026-12-22. These tasks do not block the retirement. They keep the retired team as history.
- This spec amends spec 087, section "Outstanding tasks".

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Section 5.1, team retirement | C | `docs/requirements/01-work-management.md` | Outstanding work still blocks the retirement. A task of a Closed or archived project does not count. Refer to "Items for the approver" in the PR draft |
| DEC-41.1 | C | `docs/requirements/07-decision-register.md` | `409 team_has_outstanding_work` stays for every other outstanding task |
| LIF-03, AC-19 | C | `docs/requirements/01-work-management.md`, `03-access-control.md` | No change. The team move of a task of a Closed or archived project stays refused for every role |
| AC-16 | C | `docs/requirements/03-access-control.md` | No change. Only administrators retire a team and read the outstanding tasks |
| Outstanding task | C state set, P archive scope | `docs/requirements/00-overview.md` | The state set is unchanged. The retirement scope leaves out the tasks of a Closed or archived project |

Acceptance tests: none in 06 for this rule. AT-24 (C part, team retirement) and the packet 087 checklist cases stay green.

## Scope

In scope:

- One shared rule for `retire_team()` and `GET /api/v1/teams/{team_id}/outstanding-tasks`.
- Tests for the new rule and the unchanged refusals.
- The amendment of spec 087 and its test plan.

Out of scope / non-goals:

- No migration, no dependency, no screen, no notification kind, no custom field work and no worker.
- No change to LIF-03 or to the bulk team change.
- No change to a requirement document, the decision register or spec 065. The decision record follows in the next docs packet.

## Assumptions

- "Closed project" means the lifecycle status Completed or Cancelled (LIF-01, LIF-02). "Archived project" means `project.archived` is true. The code uses `OPEN_LIFECYCLE` and `archived`, the same test as `ProjectRecord.open_for_task_work`.
- An operational task (no project) always counts when it is not Done and not archived.

## Proposed behavior / API

### The rule

- A task blocks the retirement of its team when all of these are true:
  - its responsible team is the team
  - it is not archived
  - its state is not Done
  - it has no project, or its project is not archived and is Planned, Active or On Hold.
- `blocks_retirement()` in `api/src/pm/modules/teams/service.py` holds the rule. `retire_team()` and `outstanding.py` both use it.
- The rule reads the open projects in an `IN` subquery. It needs no join, so `retire_team()` and the outstanding route use it as it is.

### Effects

- The outstanding-tasks route does not list a task of a Closed or archived project. `total` does not count it.
- A team whose only outstanding tasks are in Closed or archived projects retires. The answer is the `200` of packet 018.
- The retirement does not change such a task. No team move, no revision, no activity row and no live event for it. The outbox gets only the one `access.changed` of the retirement.
- The bulk team change still gives `denied` for such a task, and the single `PATCH` still refuses it (LIF-03).
- A non-administrator gets the same refusals as before.

### Errors

No new error. `409 team_has_outstanding_work` stays for every task that the rule counts.

## Acceptance criteria

- AC1: Take a team whose tasks that are not Done and not archived are all in Completed, Cancelled or archived projects. The team retires with `200`. The task keeps its team, its revisions and its activity. The retirement writes only its own `access.changed` to the outbox.
- AC2: The outstanding-tasks route does not list a task of a Completed, Cancelled or archived project, and its `total` does not count it.
- AC3: An operational task and a task of an Open project still block the retirement with `409 team_has_outstanding_work`, and the route lists them. The bulk team change of a task of a Closed or archived project still gives `denied`, also to an administrator.
- AC4: A Project owner, a Contributor and a Portfolio viewer get the same retirement and outstanding-tasks refusals as before. A task of a Closed project changes nothing for them. The team stays active.

## Security considerations

- Auth/authz impact: none. The routes keep `team.manage` (AC-16). LIF-03 is unchanged.
- Input handling or injection risk: none. The rule uses SQLAlchemy expressions with constant values.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The outstanding route lists fewer tasks, to administrators only.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - The retirement is still an access change. It increments the disclosure revision once and removes access through the team (DEC-32.1, DEC-33).
  - A task of a Closed project of the retired team stays readable for its project readers. The team gives no more access through its grants or memberships.

## Edge cases

- A project reopens after the retirement. Its task counts again, as an outstanding task of a retired team. The outstanding route lists it, and an administrator moves it with the bulk team change.
- A project reopens during the retirement. `retire_team()` does not lock project rows, so the end state equals a reopen after the retirement.
- A Closed project of another team does not hide an outstanding task of this team. The rule tests the project of each task.
- A Done task or an archived task of an Open project never counted, and still does not count.

## Test guidance

- AC1 -> `api/tests/test_retire_closed_projects.py::test_closed_project_task_does_not_block` (4 cases), `test_done_and_archived_with_closed`.
- AC2 -> `test_closed_project_task_does_not_block`, `test_open_tasks_still_block`.
- AC3 -> `test_open_tasks_still_block`, `test_other_team_closed_project`, `test_reopened_project_after_retirement`, and the unchanged `test_team_writes_api.py::test_retire_with_outstanding_work`, `test_bulk_api.py::test_retirement_checklist`.
- AC4 -> `test_non_administrator_refusals_unchanged` (3 cases).

## Decision log

- 2026-12-23: One shared rule, `blocks_retirement()`, in the team service. The outstanding route and `retire_team()` cannot drift apart.
- 2026-12-23: The rule uses `OPEN_LIFECYCLE` from `pm.policy.actions`, the set that LIF-03 uses. So LIF-03 allows an administrator the team move of every task that counts.
- 2026-12-23: `test_bulk_api.py::test_closed_project_task_blocks_retirement` recorded the old gap. This packet removes it. `test_open_tasks_still_block` keeps its LIF-03 assertion.
