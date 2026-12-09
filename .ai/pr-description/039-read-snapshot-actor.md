## Hand fix (Codex review of `7e56385`, David, PM-36 A)

- `early_actor_uses()` now compares each use of `actor` with the position of the `as (connection, actor)` target, not the start of the `async with` line.
- So the check now finds a request actor in the `actor_snapshot(...)` arguments. A new adversarial case failed first and passes now.

## Round 3 (Codex review of `e41be48`)
- F1 (blocking): one rule closes the stale actor gap. Every `async with actor_snapshot(...)` must bind exactly `(connection, actor)`.
  - So the snapshot actor replaces the request actor for the rest of the function.
  - The static check fails on any other target form: another name, a single name, a starred target or no `as`.
  - The rule that only `actor.user_id` comes before the block stays.
  - All 15 read service functions bind `(connection, actor)`. Each has one `Actor` parameter. Every helper that gets the actor runs inside or after the block.
- F2: the route spy also patches the canonical `pm.policy.snapshot.actor_snapshot`. A qualified call now counts, and each entry counts once.
- F3: the spec input table now lists the board `assignee` check through `eligible_project_people()`. It also lists the board `team` check and the My tasks filters as separate rows.
- F4: the spec and this draft cite DEC-46.5 as recorded in 07-decision-register.md, section 5.25. The follow-up for its P sentence stays.
- Failing first: 5 new cases failed on `e41be48` with the tests only (`21aece9`). They pass with the fix (`a950b93`).
  - The 4 target forms of `test_adversarial_stale_actor_inside_block_detected` passed the old check, so each case failed.
  - `test_qualified_actor_snapshot_route_is_guarded` failed, because the old spy did not count the qualified call.

## Round 2 (Codex review of `2052140`)
- F1: the project list, search and the board column now decode the cursor as the first step inside `actor_snapshot()`.
  - Before, a user suspended in the window with a bad cursor got `400` and kept the cookie. Now the user gets `401`.
  - The order of the cursor error and the `404` or `403` of each route stays as on `5dcd4b0`.
  - The spec lists every request input that a read service checks. FastAPI query checks before the service are out of scope.
- F2: the static inventory also finds a qualified `module.read_snapshot` and an aliased import of either snapshot helper. The route spy counts entries into the context, not calls.
  - The static checks are best effort. The route test is the real control.
- F3: a statement trace shows that the actor query is the first statement of the snapshot transaction.
- F4: the spec, the test plan and this draft split every sentence of more than 25 words. AC4 and AC5 are the same in the spec and in this draft.
- Failing first: 8 new cases failed on `2052140` with the tests only (`32ce37e`). They pass with the fixes (`f01844c`). The test plan lists them.

## Summary
- Implements David's answer PM-19 A of 2026-12-09: every read route decides visibility with an actor that it reads in its own read snapshot.
- Codex found the problem in the packet 037 round 3 review (F1). The FastAPI dependency read the actor on its own connection. The route then opened `read_snapshot()`. An access change can commit between the two. Then one answer used the old access with the new data.
- The new helper `actor_snapshot(engine, user_id)` (`api/src/pm/policy/snapshot.py`):
  1. opens `read_snapshot()` (REPEATABLE READ, read only)
  2. runs `load_actor()` as the first statement, which fixes the snapshot
  3. raises the `401` of a suspended user when the user is suspended or missing in the snapshot
  4. yields the connection and the snapshot actor.
- The 15 read services open `actor_snapshot()` in place of `read_snapshot()`. They bind the yielded actor to `actor`, so the request actor is out of scope. Every selector, role check and view choice now runs with the snapshot actor.
- The dependency does not change. It stays the authentication and suspension gate. No write route, route signature, migration, dependency or web file changes.
- `check_team()` keeps `read_snapshot()`. It is the early check of 4 write routes, and the write re-checks with the fresh actor (AC-28).
- No answer changes when no access change happens.

## Read routes
| Route | Actor after this packet |
|---|---|
| `GET /projects`, `GET /projects/{project_id}` | Snapshot actor |
| `GET /projects/{project_id}/board`, `.../board/columns/{status}`, `.../board/people` | Snapshot actor |
| `GET /my-tasks`, `GET /my-tasks/filter-options` | Snapshot actor, also for the AC-21 role check |
| `GET /tasks/{task_id}`, `.../assignee-candidates`, `.../activity` | Snapshot actor |
| `GET /search` | Snapshot actor |
| `GET /teams`, `GET /teams/{team_id}`, `GET /teams/{team_id}/memberships` | Snapshot actor, also for the viewer view choice |
| `GET /users` | Snapshot actor, also for the administrator check |
| `GET /me` | Left out: the session only, no actor and no snapshot |

## Spec
- Spec: `docs/specs/039-read-snapshot-actor.md`
- Test plan: `docs/test-plans/039-read-snapshot-actor.md`
- PR draft path: `.ai/pr-description/039-read-snapshot-actor.md`
- Requirements covered:
  - POL-01 and POL-03 (C)
  - FL-01, the D-06 sentence (C)
  - AC-02, AC-03, AC-04, AC-12, AC-16 and AC-21 (C, rules unchanged)
  - SES-01 item 2 (C, the `401` of a suspended user)
  - ARCHITECTURE.md 4.5, the Actor object (P, the implementation changes, refer to "Follow-ups")
  - PM-19 A and DEC-46.5 (C, DEC-46, 07-decision-register.md, section 5.25). The P sentence of DEC-46.5 records the old read order.

## Acceptance Criteria
- [x] AC1: `actor_snapshot()` runs `load_actor()` as the first statement of the `read_snapshot()` transaction and yields that actor with the connection. A missing or suspended user raises `UnauthenticatedError(clear_cookie=True)`.
- [x] AC2: Every read route in the "Read routes" table decides visibility, role checks and view choice with the snapshot actor. No route uses the dependency actor for a decision, except the authentication gate.
- [x] AC3: An access change that commits between the dependency read and the first statement of the snapshot does not give a mixed response. The tests show this for the project board, My tasks, the task detail, the project list and search. Each test fails on `5dcd4b0`.
- [x] AC4: A user that is suspended in that window gets the `401` of a suspended user today. The body and the cleared cookie are the same. This applies on every read route in the table, also with a bad cursor. The tests fail on `5dcd4b0`, and the bad cursor tests fail on `2052140`.
- [x] AC5: The inventory tests fail in each of these cases:
  - A module names `read_snapshot` outside the allowed places, also as a qualified name or under an import alias.
  - A function uses the request actor before `actor_snapshot()`.
  - An `actor_snapshot()` block does not bind exactly `(connection, actor)`.
  - A `GET /api/v1` route reads without entering `actor_snapshot()`.
- [x] AC6: The existing API tests pass without change. No write route, no migration, no dependency and no web code changes.
- [x] AC7: `CHANGELOG.md`, `log/changelog-2026-12-09.md`, the test plan and the PR draft describe the change and the follow-ups.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - The change closes a window where a read used old access with new data. Examples: a removed member read a project of the team grant, and a demoted administrator read every user.
  - The access and the data of one answer now come from one snapshot. The authentication gate does not change.
  - A user suspended in the window gets `401` and a cleared cookie, as a suspended user does today.
  - No new input, field, route or dependency. One more short SELECT on the snapshot connection for each read request.

## Validation
Round 3:
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`, pytest: 2847 passed and 0 skipped. So every Docker test ran on PostgreSQL 17 in testcontainers. Round 3 adds 5 cases.
- `make test`, web: Vitest passed 25 files and 496 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `.github/scripts/validate_pr.py` passed on this draft, with `5dcd4b0` as the base.
- `make e2e-dev` did not run. The brief excluded it.

Round 2:
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`, pytest: 2842 passed and 0 skipped. So every Docker test ran on PostgreSQL 17 in testcontainers. Round 2 adds 18 cases.
- `make test`, web: Vitest passed 25 files and 496 tests. The web build and `check:no-eval` passed. No rerun was necessary.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `.github/scripts/validate_pr.py` passed on this draft, with `5dcd4b0` as the base.
- `make e2e-dev` did not run. The brief excluded it.

Round 1:
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test`, pytest: 2824 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers.
- `make test`, web: the first run had 1 failure in `web/src/adminAccess.test.tsx` ("an account switch held behind clearBrowserState() does not reopen after a loss"). This packet changes no web code. That test waits on a timer and failed before on other branches. A rerun of the web steps passed: Vitest 25 files and 496 tests, the web build, and `check:no-eval`.
- The first full pytest run had 1 failure in a new case, `test_suspended_in_window[11]`. The cleared cookie has `expires` set to the current second, and the two requests fell in different seconds. The test now leaves out `expires` and keeps `Max-Age=0`. The second full run passed.
- `make security` passed. Bandit is clean, pip-audit found no known vulnerabilities, and npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- Test first: on `5dcd4b0` with the new tests only (`fbeb07a`), all 24 cases of `test_read_snapshot_race.py` failed on their assertions. The unit and inventory tests failed at import. With the code change, all 33 new cases pass.
- `make e2e-dev` did not run. The brief excluded it.
- `.github/scripts/validate_pr.py` passed on this draft, with `5dcd4b0` as the base.
- The tests ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, and a worktree `web/node_modules`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The static inventory is best effort. The real controls are the runtime route spy and the race tests on real PostgreSQL. A further static pattern the inventory misses is not a blocker (David, PM-36 A, 2026-12-09).
- A read request reads the actor twice: once in the dependency and once in the snapshot. The second read is one indexed SELECT on a connection that the route opens anyway.
- An access change that commits after the first statement of the snapshot is not in the answer. The next request sees it. This is the rule for every row of the snapshot.
- A session that is revoked in the window, with no suspension, still gets its answer. AC-25 rule 20 does not list a session revocation as an access change, and the snapshot does not re-check the session.
- `check_team()` still uses the request actor for the early check of 4 write routes. The write re-checks with the fresh actor, so the result is correct. Only the early answer can follow the old access.

## Follow-ups
- ARCHITECTURE.md 4.5, the Actor object: "Reads use it as built" is no longer true. The next docs sync records that a read route re-reads the actor as the first statement of its snapshot (`actor_snapshot()`).
- DEC-46.5 (07-decision-register.md, section 5.25): update the P sentence on the old read order in the next docs sync. This packet is the follow-up that it names.
- Optional: move the early check of `check_team()` into `actor_snapshot()` if David wants one rule for every `read_snapshot()` call.

## Questions for David
- None.

## Review
- `2052140` (Codex): changes requested. The cursor order before the actor check, the inventory gaps, the first-statement proof and long sentences. Fixed in round 2.
- `e41be48` (Codex): changes requested. A stale request actor inside the block, the qualified spy call, the board `assignee` input row and the DEC-46.5 status. Fixed in round 3.
