# Test Plan: read-snapshot-actor

Path: `docs/test-plans/039-read-snapshot-actor.md`

Spec: `docs/specs/039-read-snapshot-actor.md`

## What changed
- `api/src/pm/policy/snapshot.py` (new): `actor_snapshot(engine, user_id)` opens `read_snapshot()` and runs `load_actor()` as its first statement. A missing or suspended user raises `UnauthenticatedError(clear_cookie=True)`. It yields the connection and the actor.
- The read services of the 15 read routes in the spec open `actor_snapshot()` in place of `read_snapshot()`. They bind the yielded actor to `actor`. Every selector, role check and view choice moved inside the snapshot.
- `my_tasks/service.py`: the option statements moved into the new helper `_option_statements()`, so `my_task_options()` can build them inside the snapshot.
- `check_team()` keeps `read_snapshot()`. It is the early check of 4 write routes.
- No route signature, write route, migration, dependency or web file changes.

## How the tests run
- The tests run on PostgreSQL 17 in testcontainers (`make test`), in the identity database of the packet 007 tests, with the access fixture (`world`).
- The race tests replace `load_actor` in `pm.policy.dependencies` with a hook. The hook calls the real `load_actor()`. Then, once, it commits an access change on the owner role:
  - an increment of `disclosure_revision`
  - the change, for example a removed membership or a suspension.
- So the change commits after the dependency read and before the route opens its snapshot. The order is fixed by the code path. The tests use no sleep and no timing.
- Each race test asserts that the hook ran exactly once, so a pass is never vacuous.
- `actor_snapshot()` imports `load_actor` from `pm.policy.actor`, so the hook does not touch the snapshot read.
- Scenario for AC3: the Contributor loses the membership of Platform. Platform has a team grant on "Research pipeline". A task of that project has the team Data and is assigned to the Contributor. So only the project opens the task to the Contributor.
- Scenario for AC4: the hook suspends the Contributor. The expected answer is the answer of the fixture user `suspended` on the same path: status, body and `Set-Cookie` headers.
- The `Set-Cookie` comparison leaves out `expires`. Its value is the current time, so two requests in different seconds differ. `Max-Age=0` stays in the comparison.

## Acceptance criteria and tests
| AC | Tests |
|---|---|
| AC1 | `test_actor_snapshot.py::test_actor_is_first_statement`, `::test_missing_or_suspended_user_is_unauthenticated` (2 cases) |
| AC2 | `test_read_snapshot_inventory.py::test_no_request_actor_before_snapshot`, `::test_every_read_route_uses_actor_snapshot`, and the race tests |
| AC3 | `test_read_snapshot_race.py::test_board_after_membership_loss`, `::test_my_tasks_after_membership_loss`, `::test_task_detail_after_membership_loss`, `::test_project_list_after_membership_loss`, `::test_search_after_membership_loss` |
| AC4 | `test_read_snapshot_race.py::test_suspended_in_window` (15 cases, one for each read route) |
| AC5 | `test_read_snapshot_inventory.py::test_read_snapshot_only_in_allowed_places`, `::test_no_request_actor_before_snapshot`, `::test_every_read_route_uses_actor_snapshot`, `::test_adversarial_static_checks_detect`, `::test_adversarial_raw_read_route_detected` |
| AC6 | `make test`: every existing API test passes without change |
| AC7 | Review of `CHANGELOG.md`, `log/changelog-2026-12-09.md`, this plan and the PR draft |

## Mapping to the acceptance tests in 06
- No acceptance test in 06 covers this race. AT-106 (C, AC-28) covers protected writes only.
- The tests are mechanism evidence for POL-01 and POL-03 (C) on the read routes.
- The existing tests of AT-98 and AT-137 (search), and the packet tests of each read route, pass without change. They show that each answer stays the same when no access change happens.

## Test-first evidence
- On `5dcd4b0` with the new tests only (commit `fbeb07a`), all 24 cases of `test_read_snapshot_race.py` failed on their assertions:
  - the board and the task detail gave `200`, not `404`
  - My tasks gave the task of the lost project
  - the project list gave "Intranet refresh" and "Research pipeline"
  - search gave `T-900390`
  - the 15 suspension cases gave `200`, or `403` for `/users` and `/teams/{team_id}/memberships`, with no cleared cookie
  - the 4 adversarial cases gave the old access.
- `test_actor_snapshot.py` and `test_read_snapshot_inventory.py` failed on `5dcd4b0` at import, because `pm.policy.snapshot` did not exist.
- With the code change, all 33 new cases pass.

## Adversarial cases
- `test_project_list_after_membership_gain`: access gained in the window. The Contributor joins Data, which has a team grant on "Board pack". The list shows "Board pack" and a total of 3.
- `test_user_list_after_demotion`: an administrator demoted to Portfolio viewer in the window gets `403` on `GET /users`. Before: `200` with every user.
- `test_team_list_after_demotion`: the view choice of `GET /teams` uses the snapshot actor. The demoted administrator gets the viewer keys and no retired team.
- `test_board_after_demotion`: the demoted administrator still owns "Board pack", so the project stays visible. The board gives `403` (AC-02).
- `test_snapshot_is_read_only`: a write inside `actor_snapshot()` fails with SQLSTATE `25006`.
- `test_adversarial_static_checks_detect` and `test_adversarial_raw_read_route_detected`: the inventory finds a raw `read_snapshot()` in a function, an early use of the request actor, and a new `GET` route that reads without `actor_snapshot()`.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src uv run --no-sync pytest api/tests/test_read_snapshot_race.py api/tests/test_actor_snapshot.py api/tests/test_read_snapshot_inventory.py -q
make lint
make test
make security
make precommit
```
