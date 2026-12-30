## Summary

- Spec: `docs/specs/156-project-access-before-state.md`
- Test plan: `docs/test-plans/156-project-access-before-state.md`
- PR draft path: `.ai/pr-description/156-project-access-before-state.md`
- Build packet I4-09a of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. It builds on packet 153 (I4-03), merged. The build plan marks I4-09a as risky, because it changes the selector that every project and task read uses. It has its own PR.
- Requirements covered:
  - AC-03, AC-04, AC-12 and AC-17
  - AC-25 rule 20, AC-27 rules 17 and 18, AC-29 rules 1 and 2 (machinery)
  - DEC-32.1, DEC-45.15, DEC-55.4 and DEC-62.18
  - ARCHITECTURE.md 4.5 and 6.3.
- Behaviour change:
  - `Actor` can carry the project access that a grant, visibility or owner change replaced.
  - `project_visible()` honours it, and so do `scope_visible()`, `_task_visible()` and every selector built on them.
  - Nothing sets the fields yet. Every read, route and live check gives the same result as before.

## Changes

- `api/src/pm/policy/actor.py`:
  - New `ProjectGrant(project_id, user_id, team_id)`.
  - New `Actor` fields, each a `frozenset` with the default `frozenset()`: `restored_grants`, `hidden_grants`, `replaced_visibility` and `replaced_owners`.
  - `Actor.__post_init__()` refuses an inconsistent before-state with `ValueError`.
- `api/src/pm/policy/selectors.py`:
  - `project_visible()` builds its routes with `_with_replaced()` (organisation and owner), `_user_grant()` and `_team_grant()`.
  - `_team_grant()` excludes hidden team grants and adds restored team grants with the same team row check. `_team_pairs()` keeps only the teams of the actor.
  - `scope_visible()` and `_task_visible()` are unchanged. They honour the fields through `project_visible()`.
- Tests: new `api/tests/test_project_access_before_state.py` and its support module `api/tests/project_before_support.py`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/156-project-access-before-state.md` and `log/156-project-access-before-state.md`.
- No migration, route, payload key, `_Before.undo()` branch, web change or new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: `Actor` has the four before-state fields with the default `frozenset()`. `load_actor()` never sets them. An inconsistent before-state raises `ValueError`.
- [x] AC2: `project_visible()` honours the fields, and `scope_visible()` and `_task_visible()` honour them through it. Grants of others open and hide nothing. A restored grant to a retired team opens nothing without `restored_team_ids`.
- [x] AC3: For each kind of change, the before-state reproduces the view before the change, and the plain actor gives the view after it. A Python model of the access rules agrees.
- [x] AC4: `permitted_many()` gives the result of `permitted()` for before-state actors.
- [x] AC5: Without a before-state, `project_visible()` compiles to the SQL of main with the same parameters. Every selector result stays the same.
- [x] AC6: No undo branch, payload key, route, live behaviour change, migration or dependency is added.

AT cases (machinery):

- AT-88: `test_before_state_reproduces_the_view_before[team-grant-removed]`, `[owner-transferred]`, `[organisation-to-restricted]`, and `test_before_state_same_in_permitted_many`.
- AT-107: `test_before_state_reproduces_the_view_before[user-grant-removed-viewer]`, `[organisation-to-restricted]`, `[team-grant-removed]` (a team board that loses the cards of one project).
- DEC-32.1: `[retired-team-grant-removed]`, `[retired-team-grant-added]`, `[grant-removal-and-retirement]` and `test_adversarial_restored_grant_of_retired_team`.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] Auth/authz behavior changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus: the items for the approver below.

## Items for the approver

The selector changes:

- Organisation and owner routes: `_with_replaced()` keeps the row route for every project that the before-state does not name. For a named project, the replaced value decides.
- Named grant: the `EXISTS` of main, plus `project_id NOT IN (hidden)` for the actor's hidden user grants. A restored user grant adds `project.id IN (restored)`.
- Team grant: the `EXISTS` of main, plus `(project_id, team_id) NOT IN (hidden)`. A restored team grant adds an `EXISTS` over `team` with `(project.id, team.id) IN (restored)` and the same `active` condition. A retired team therefore opens nothing unless `restored_team_ids` names it (DEC-32.1).
- Each new condition appears only when its field holds a part for the actor. The selectors drop the grants of other users and of teams outside `team_ids`.

The no-before-state regression proof:

- `test_no_before_state_keeps_the_main_condition` compiles `project_visible()` and a verbatim copy of the main code with the engine dialect. The SQL text and the parameters are equal for every fixture user, a missing actor and a retirement before-state of packet 028.
- `test_no_before_state_keeps_every_result` compares every view on the fixture with the Python model.
- The existing selector, live check and access tests pass unchanged in `make test`.
- Six mutations of the new branches each fail at least one test. The log file lists them.

## Not in this PR (Follow-ups)

- I4-09b: the grant routes, migration `0020`, the `access.changed` kinds and the `_Before.undo()` branches that set `restored_grants`, `hidden_grants` and `replaced_visibility`. A visibility payload names `project_id` only, so its undo must read the visibility now and set the other value.
- I4-10: the owner transfer and the undo branch that sets `replaced_owners`. `is_manager()` and the manager clause of `project_grants()` read the owner of the row. The manager view before a transfer (RAG history and grant list) needs the owner before-state there too.
- The docs work of spec 147: ARCHITECTURE.md 4.5 can name the before-state fields and their use in the selectors.

## Checks

Round 2 results, on the final tip:

- [x] `make lint`: ruff, ruff format (1,226 files), mypy (525 files), import-linter (4 contracts kept), tsc and ESLint pass.
- [x] `make test` as one command: pytest 5,660 passed. Vitest 1,630 tests in 83 files pass. The web build and the no-eval check pass.
- [x] `make security`: Bandit reports no issue. pip-audit and npm audit in `web/` and `e2e/` report no vulnerability.
- [x] `make changelog-check`: 9 fragment files and the Unreleased section pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 145 passed and 1 failed.
  - `field-admin.spec.ts:86` passed in this run.
  - The failure: `at108-two-tabs.spec.ts:46` ("sign-out in one tab clears the signed-in state in both tabs"). "Signed in as viewer" did not show within 20 seconds. Packet 153 saw the same failure in a full run.
  - A rerun of the `at108` project alone on a new stack: 52 passed, that test included.
  - Each cleanup left no container, network, volume, image tag or folder.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main` at `0acfb4c`, head `HEAD`) passes.
- The branch starts at `5768f7f`. `origin/main` now holds packet 154 (`0acfb4c`). A `git merge-tree` of the two tips has no conflict, and packet 154 changes no file of this packet. The checks above ran on the branch, not on the merged state.
