# Test Plan: viewer-team-read

Path: `docs/test-plans/009-viewer-team-read.md`

## What changed
- `visible_teams()` gives a Portfolio viewer the teams that are not retired.
- `authorize()` allows `team.list` to every enabled actor. It allows `team.read` on a team that is not retired to every enabled actor, and on every team to administrators.
- The team routes give a Portfolio viewer `TeamViewerView` (`id`, `name`, `retired`) and `TeamViewerPage`. Contributors and administrators keep `TeamView`.
- `EXPECTED_TEAMS` in the access fixture, and the README fixture table.

## How the tests run
- The database tests use PostgreSQL 17 in testcontainers and the `world` fixture of packet 008. The fixture holds the four synthetic users and three test-only users:
  - `stranger`: a Contributor with no relation
  - `outsider`: a Portfolio viewer with no relation
  - `suspended`: a suspended Contributor who is a member of Platform.
- The API tests make a session row directly and call the application in-process.
- Each denied case is a direct JSON API request with a known record ID (03-access-control, section 5.2).
- The retired-team tests add `outsider` or `stranger` to the retired team Legacy. Legacy holds a grant on the restricted project Finance review.

## Acceptance tests (06 and 03-access-control)
- AT-41 (C), part: `api/tests/test_authorize.py::test_viewer_member_gets_no_other_team_action` (the team board decision), `api/tests/test_viewer_team_exposure.py::test_viewer_guessed_team_routes`. There is no team board route yet. Task counts wait for Increment 2.
- AT-109 (C / P), C part for teams: `api/tests/test_viewer_team_exposure.py::test_viewer_route_walk`. No viewer response holds a grant, a member or a team board. The dashboard and report parts wait for Increment 5.
- AT-16 (P), part: `api/tests/test_retired_teams.py`. Membership of a retired team opens no project. Team boards wait for Increment 2.
- AT-24 (P), part: `api/tests/test_access_changes.py` (`test_downgrade_applies_next_request`, `test_team_retirement_hides_team_from_viewer`), `api/tests/test_actor.py::test_dependency_uses_current_role`.
- AT-39 (C / P), P part: `api/tests/test_access_changes.py::test_downgrade_applies_next_request`. A downgrade gives the viewer team schema at the next request.
- AT-43 (P), AT-83 (P) and AT-92 (C / P): not covered. They need reports, live subscriptions and boards (Increments 2, 3 and 5).

## Catalogue rows
- AC-02 (C), part: covered by AC2, AC3, AC4 and AC7. Team boards and team detail reports stay denied. Reports wait for Increment 5.
- AC-04 (C / P), part: covered by AC5 and AC6.
- AC-16 (C), part: `test_viewer_member_gets_no_other_team_action`, `test_administration_actions`.
- AC-18 (C), part: `test_team_board`, `test_retired_team_board_denied`, `test_viewer_member_gets_no_other_team_action`.
- D-03.P and POL-03, part: `test_viewer_team_pagination`, `test_team_list`.
- POL-01: covered by AC1 and AC3.
- DEC-19: covered by AC8.

## Acceptance criteria coverage
- AC1: `api/tests/test_team_selectors.py` (`test_visible_teams` with 6 users, `test_adversarial_viewer_member_of_retired_team`, `test_missing_actor_sees_no_team`).
- AC2: `api/tests/test_authorize.py`:
  - `test_team_list_and_read` (3 roles, with and without memberships)
  - `test_team_list_and_read_need_enabled_actor` (3 roles)
  - `test_viewer_member_gets_no_other_team_action` (5 cases)
  - the packet 008 tests `test_team_board`, `test_administration_actions` and `test_suspended_actor_denied`, without change.
- AC3: `api/tests/test_teams_api.py` (`test_team_list` with 5 users, `test_viewer_team_list_fields`, `test_viewer_team_pagination`, `test_viewer_with_admin_cursor`, `test_viewer_empty_team_page`).
- AC4: `api/tests/test_teams_api.py` (`test_viewer_team_detail_fields` with 2 users, `test_team_detail_access` with 5 cases). Each 404 compares the status, the body and the headers with a missing team.
- AC5: `api/tests/test_teams_api.py` (`test_team_list`, `test_team_detail`, `test_team_pagination`), `api/tests/test_access_changes.py::test_downgrade_applies_next_request`, `api/tests/test_actor.py::test_dependency_uses_current_role`.
- AC6: `api/tests/test_retired_teams.py` (5 tests, each for a viewer and a Contributor):
  - `test_actor_holds_no_retired_team`
  - `test_retired_grant_opens_no_project`, also with a stale actor
  - `test_retired_grant_absent_from_api`: the project list, its total and the detail
  - `test_retired_team_absent_from_team_routes`: the team list, its total and the detail
  - `test_retired_team_board_denied`, also with a stale actor.
  - Also `api/tests/test_access_changes.py::test_team_retirement_hides_team_from_viewer` and the packet 008 test `test_team_retirement_applies_next_request`.
- AC7: `api/tests/test_viewer_team_exposure.py` (`test_route_inventory`, `test_viewer_route_walk` with 2 users, `test_viewer_guessed_team_routes` with 5 paths).
- AC8: `api/tests/test_teams_api.py::test_openapi_team_schemas`.
- AC9: `tests/test_workflow_docs.py::test_readme_access_fixture`, `api/tests/test_teams_api.py::test_fixture_teams_per_user` (4 users).

## Adversarial cases (AGENTS.md: at least 3 beyond the spec edge cases)
- A response model that leaks fields to a viewer: `test_team_list`, `test_viewer_team_list_fields` and `test_viewer_team_detail_fields` assert the exact key set. `test_viewer_route_walk` looks for member, grant and board keys in every API GET response.
- A selector that forgets the retired filter for viewers: `test_adversarial_viewer_member_of_retired_team`, also with a stale actor that carries the retired team ID.
- A count after pagination: `test_viewer_team_pagination`. With `limit=1` the total stays 2, and a count without the retired filter gives 3.
- A cursor from an administrator, who sees the retired team: `test_viewer_with_admin_cursor`. It moves the start only and never adds Legacy.
- A new route that returns team data without review: `test_route_inventory` fails for every route that the test file does not list.
- Guessed member, membership, board, grant and report routes: `test_viewer_guessed_team_routes`.

## Mutation checks
We made each fault below in the code and ran the new tests. Each fault failed tests, and we then restored the code.
- The service gives `TeamView` to every actor: 6 tests failed.
- `visible_teams()` drops the retired filter for every role: 22 tests failed.
- The total counts the page and not the selector: 3 tests failed.

## Edge cases from the spec
- A viewer member and a viewer with no membership: `viewer` and `outsider` in `test_team_list` and `test_viewer_team_detail_fields`.
- A retired team and a missing team for a viewer: `test_team_detail_access`.
- `limit=1` for a viewer: `test_viewer_team_pagination`.
- Role changes in both directions: `test_downgrade_applies_next_request`, `test_dependency_uses_current_role`.
- A team retired between two requests: `test_team_retirement_hides_team_from_viewer`.
- An empty viewer page: `test_viewer_empty_team_page`. Both page schemas give the same JSON for an empty page.

## Commands
```bash
make lint
make test
make security
make precommit
uv run pytest api/tests/test_teams_api.py api/tests/test_retired_teams.py api/tests/test_viewer_team_exposure.py -q
```

## Result
- `make lint`: passed. ruff, ruff format, mypy (102 files), `lint-imports` (3 contracts kept), `tsc` and ESLint.
- `make test`: 1267 pytest tests passed, 0 skipped. The Docker tests ran, including PostgreSQL 17, the Dex sign-in and the image tests. Vitest: 54 passed. The web build and the `eval` check passed.
- `test_viewer_empty_team_page` came after the full run started. A separate run of `api/tests/test_teams_api.py` passed 23 tests, so the suite now has 1268 tests.
- `make security`: bandit, pip-audit and npm audit found no issues.
- `make precommit`: ruff and ruff-format passed.
- The tests ran in a private virtual environment in `/dev/shm`. No dependency changed.
