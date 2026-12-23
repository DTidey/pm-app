# Test Plan: retire-team-closed-projects

Path: `docs/test-plans/089-retire-team-closed-projects.md`

## What changed

- `api/src/pm/modules/teams/service.py`: the new `blocks_retirement()` rule. `retire_team()` uses it.
- `api/src/pm/modules/teams/outstanding.py`: the outstanding-tasks route uses the same rule.
- `api/tests/test_retire_closed_projects.py` (new, 11 cases).
- `api/tests/test_bulk_api.py`: `test_closed_project_task_blocks_retirement` is removed. It recorded the old gap of packet 087.

## Acceptance tests (06)

No AT in 06 covers this rule. These existing cases stay green as regression:

| AT or rule | Test |
|---|---|
| AT-24 (C part): retirement removes access through the team | `test_team_writes_api.py::test_retire_team` |
| 01-work-management 5.1 (C), DEC-41.1: outstanding work blocks the retirement | `test_team_writes_api.py::test_retire_with_outstanding_work` (3 cases) |
| DEC-41.1 checklist: the bulk team change lets the retirement pass | `test_bulk_api.py::test_retirement_checklist` |
| DEC-43: a task of a retired team does not leave Done | `test_task_move_retired.py` |

## Acceptance criteria coverage

All tests are in `api/tests/test_retire_closed_projects.py`.

- AC1: `test_closed_project_task_does_not_block` (4 cases: Completed, Cancelled, archived with an Open status, archived and Completed), `test_done_and_archived_with_closed`.
- AC2: `test_closed_project_task_does_not_block` (empty list, `total` 0), `test_open_tasks_still_block` (the list holds the two open tasks only).
- AC3: `test_open_tasks_still_block`, `test_other_team_closed_project`, `test_reopened_project_after_retirement`.
- AC4: `test_non_administrator_refusals_unchanged` (3 cases: owner, contributor, viewer).

## Adversarial cases

- A Closed project of another team holds a task of that team. An operational task of Data still blocks Data (`test_other_team_closed_project`). The rule tests the project of each task, not of the team.
- The project reopens after the retirement. The task counts again, and the bulk team change moves it off the retired team (`test_reopened_project_after_retirement`).
- A Done task, an archived task and a Closed-project task together. The team retires, and no row of the three changes (`test_done_and_archived_with_closed`).
- An archived project with an Open lifecycle status (On Hold) does not block (`test_closed_project_task_does_not_block`, `archived-open-status`). The rule checks the archive flag as well as the status.

## Commands

```bash
uv run pytest api/tests/test_retire_closed_projects.py api/tests/test_bulk_api.py api/tests/test_team_writes_api.py api/tests/test_task_move_retired.py -q
make lint
make test
make security
make changelog-check
```
