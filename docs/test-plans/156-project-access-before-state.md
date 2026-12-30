# Test Plan: project-access-before-state

Path: `docs/test-plans/156-project-access-before-state.md`

## What changed

- `Actor` has four before-state fields for a replaced grant, visibility or owner of a project.
- `project_visible()` honours them. `scope_visible()` and `_task_visible()` honour them through it.
- No route, payload, live behaviour, migration or dependency changes.

## Acceptance tests (06)

- AT-88 (machinery): the before view of a user who loses a project through a grant removal, a visibility change or an owner transfer. The closure itself stays with `AccessWatcher` and comes through the routes of I4-09b and I4-10.
- AT-107 (machinery): the before view of a user who keeps a view but loses part of it. An example is the cards of a restricted project. The `view.refetch` comes with the undo branches of I4-09b and I4-10.

## Method

- Each access change is SQL on the owner role, as packet 120 and `test_project_link_access.py` do. No route exists yet.
- A view is the visible projects (archived ones too), the projects of the counted tasks, the readable tasks and `scope_visible()` for nine fixed scopes.
- The fixture has one task in each project and one operational task for each team.
- `api/tests/project_before_support.py` holds a Python model of AC-03, AC-04, AC-17 and DEC-32.1. It reads the rows and applies the before-state fields itself. It shares no code with the selectors.

## Acceptance criteria coverage

All tests are in `api/tests/test_project_access_before_state.py`.

- AC1:
  - `test_loaded_actor_has_no_before_state`: each fixture user from `load_actor()` and from `load_actors()` has `frozenset()` in `restored_grants`, `hidden_grants`, `replaced_visibility` and `replaced_owners`. An actor built without the fields has the same defaults.
  - `test_adversarial_inconsistent_before_state` (present and absent, no grantee, two grantees, two visibilities, two owners).
- AC2:
  - `test_before_state_reproduces_the_view_before`: the tasks and the scopes of each view
  - `test_adversarial_grants_of_others_change_nothing`
  - `test_adversarial_restored_grant_of_retired_team`
  - `test_adversarial_hidden_grant_keeps_other_routes`
  - `test_adversarial_replaced_values_stay_on_their_project`.
- AC3: `test_before_state_reproduces_the_view_before`, for the seven fixture and test users in each row:
  - `user-grant-removed-viewer` (AT-107 machinery, a Portfolio viewer with a grant)
  - `user-grant-removed-contributor`, `user-grant-added`
  - `team-grant-removed` (AT-88 machinery), `team-grant-added-viewer`, `team-grant-added-contributor`
  - `retired-team-grant-removed`, `retired-team-grant-added` (DEC-32.1: no view changes)
  - `restricted-to-organisation`, `organisation-to-restricted` (AT-107 machinery), `archived-organisation-to-restricted`
  - `owner-transferred` (AT-88 machinery), `owner-transferred-to-viewer`
  - `grant-visibility-owner-together`, `grant-removal-and-retirement`.
  - Each row also pins the users whose view changes, so no row passes with an empty change.
- AC4: `test_before_state_same_in_permitted_many` (5 rows): board, project page, task and old scope checks.
- AC5:
  - `test_no_before_state_keeps_the_main_condition`: the compiled SQL and the parameters equal a verbatim copy of the main condition. This holds for every user, a missing actor and a retirement before-state
  - `test_no_before_state_keeps_every_result`: the SQL views equal the Python model
  - the existing tests: `test_project_selectors.py`, `test_task_selectors.py`, `test_live_set_checks.py`, `test_live_access_engine.py` and the rest of `make test`.
- AC6: review of `git diff --name-only origin/main...HEAD`. No test pins this criterion. A test that pins the payload keys or the undo branches fails on purpose in I4-09b and I4-10.

## Adversarial cases

- A before-state names the grants of another user and of another team. The view does not change.
- A stale actor carries the retired Legacy team and a restored grant to it. The project stays hidden. It opens only with `restored_team_ids` as well.
- A hidden grant hides that grant only. A second route to the same project stays.
- A replaced visibility or owner of one project leaves every other project alone.
- An inconsistent before-state raises `ValueError`.

## Mutation checks

Each mutation of `selectors.py` below fails at least one test. The log file records the run.

- The replaced visibility and owner are ignored.
- The hidden team grants are ignored.
- The hidden user grants are ignored.
- The restored user grants are ignored.
- A restored team grant skips the retired check.
- A restored team grant to a team of another user counts.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest -q api/tests/test_project_access_before_state.py
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
```
