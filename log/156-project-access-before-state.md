# Packet 156: project access before-state

## 2026-12-30: build choices

- The brief asks for "a replaced grant set". A set for each project needs the current grant rows of the project in the undo, and so one more query. Two fields of rows need none:
  - `restored_grants`: rows that a change removed. They count as present.
  - `hidden_grants`: rows that a change added. They count as absent.
  - The undo of I4-09b toggles a row between the two fields, newest change first. The final fields then describe the earliest state, as the membership undo of `_Before` does.
- `replaced_visibility` and `replaced_owners` are frozensets of pairs, not mappings. `permitted_many()` uses `Actor` as a dictionary key, so every field must be hashable. `__post_init__()` refuses two pairs for one project.
- The fields describe project rows, not one user. The selectors filter them to the actor's own grants and teams. One before-state then serves every actor of an examination, and the tests apply one before-state to all seven users of each case.
- "Python and SQL forms": the selectors decide some routes in Python before they build SQL. Examples are the administrator and suspension branches, the `if actor.team_ids` branch and the operational branch of `scope_visible()`. None of them depends on a project row, so they stay correct. The new fields act in the SQL. The tests check the SQL against an independent Python model of the access rules (`project_before_support.py`). They also check `permitted_many()` against `permitted()`, the parity test of packet 056.
- `scope_visible()` and `_task_visible()` got no code change. Both use `project_visible()` for a project task, and the operational route does not read a project.
- A restored team grant is an `EXISTS` over `team` with `(project.id, team.id) IN (...)` and the same `active` condition as the existing team route. So a stale or retired team opens nothing unless `restored_team_ids` names it (DEC-32.1).
- The no-before-state proof compiles `project_visible()` and a verbatim copy of the main condition with the engine dialect. It compares the SQL text and the parameters for every fixture user, a missing actor and a retirement before-state.

## 2026-12-30: not changed

- `is_manager()` in `pm.policy.actions` and the manager clause of `project_grants()` read the owner of the row. Spec 147 names only the three selectors. The manager view before an owner transfer (the RAG history and the grant list) needs the owner before-state there too. I4-10 owns that comparison.
- `_project_routes()` and its users evaluate each user row of the current state. They compute audiences now, not a before view.

## 2026-12-30: mutation checks

Each mutation below was applied to `selectors.py`, and `test_project_access_before_state.py` was run. Each one failed at least one test. The file was then restored from a copy.

- `_with_replaced()` ignores its entries: `test_adversarial_replaced_values_stay_on_their_project` fails.
- The hidden team grant condition removed: `test_adversarial_hidden_grant_keeps_other_routes` fails.
- The restored team route without the `active` condition: `test_adversarial_restored_grant_of_retired_team` fails.
- The hidden user grant condition removed: `test_adversarial_hidden_grant_keeps_other_routes` fails.
- The restored user grant route removed: `test_before_state_reproduces_the_view_before[user-grant-removed-viewer]` fails.
- `_team_pairs()` keeps the grants of every team: `test_before_state_reproduces_the_view_before[team-grant-removed]` fails.

## 2026-12-30: review round 2

- Finding: no test asserted the AC1 claim that `load_actor()` never sets the new fields. The compile test proved it only through a side effect.
  - Fix: `test_loaded_actor_has_no_before_state`. It reads each fixture user through `load_actor()` and `load_actors()`, and builds one actor without the fields. Each of the four fields equals `frozenset()`.
- Review of the other criteria for a direct assertion:
  - AC2: the view of `test_before_state_reproduces_the_view_before` holds the readable tasks (`_task_visible()`) and nine `scope_visible()` results. The four adversarial tests assert the filter to the actor and the retired team rule.
  - AC2: the administrator and the suspended user are among the seven users of each case. Their before-state view equals their view before the change.
  - AC3, AC4 and AC5: each has its own test, as the test plan lists.
  - AC6: a review of the diff, with no test. A test that pins the payload keys or the undo branches fails on purpose in I4-09b and I4-10.
- Checks on the final tip of round 2:
  - `make lint`, `make security` and `make changelog-check` pass.
  - `make test` passes: pytest 5,660 passed, Vitest 1,630 passed in 83 files, the web build and the no-eval check.
  - `make e2e-dev`: 145 passed and 1 failed. `field-admin.spec.ts:86` passed. `at108-two-tabs.spec.ts:46` failed, because the viewer sign-in did not show within 20 seconds.
  - A rerun of the `at108` project alone: 52 passed. Packet 153 saw the same `at108` failure in a full run. This packet changes no sign-in code.
