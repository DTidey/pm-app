## Summary
- Implements David's answer PM-19 A of 2026-12-09: every read route decides visibility with an actor that it reads in its own read snapshot.
- Codex found the problem in the packet 037 round 3 review (F1). The FastAPI dependency read the actor on its own connection. The route then opened `read_snapshot()`. An access change could commit between the two, so one answer used the old access with the new data.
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
  - PM-19 A (C, David's answer 2026-12-09) and DEC-46.5 (P, in review).

## Acceptance Criteria
- [x] AC1: `actor_snapshot()` runs `load_actor()` as the first statement of the `read_snapshot()` transaction and yields that actor with the connection. A missing or suspended user raises `UnauthenticatedError(clear_cookie=True)`.
- [x] AC2: Every read route in the "Read routes" table decides visibility, role checks and view choice with the snapshot actor. No route uses the dependency actor for a decision, except the authentication gate.
- [x] AC3: An access change that commits after the dependency read and before the first statement of the snapshot does not give a mixed response. The tests show this for the project board, My tasks, the task detail, the project list and search. Each test fails on `5dcd4b0`.
- [x] AC4: A user that is suspended in that window gets the same `401` body and the same cleared cookie as a suspended user today, on every read route in the table. The test fails on `5dcd4b0`.
- [x] AC5: The inventory tests fail when a module names `read_snapshot` outside the allowed places, when a function uses the request actor before `actor_snapshot()`, or when a `GET /api/v1` route reads without `actor_snapshot()`.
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
- A read request reads the actor twice: once in the dependency and once in the snapshot. The second read is one indexed SELECT on a connection that the route opens anyway.
- An access change that commits after the first statement of the snapshot is not in the answer. The next request sees it. This is the rule for every row of the snapshot.
- A session that is revoked in the window, with no suspension, still gets its answer. AC-25 rule 20 does not list a session revocation as an access change, and the snapshot does not re-check the session.
- `check_team()` still uses the request actor for the early check of 4 write routes. The write re-checks with the fresh actor, so the result is correct. Only the early answer can follow the old access.

## Follow-ups
- ARCHITECTURE.md 4.5, the Actor object: "Reads use it as built" is no longer true. The next docs sync records that a read route re-reads the actor as the first statement of its snapshot (`actor_snapshot()`).
- DEC-46.5 (in review): update the P sentence on the current order in the next docs sync. This packet is the follow-up that it names.
- 07-decision-register: record David's answer PM-19 A of 2026-12-09 for this packet.
- Optional: move the early check of `check_team()` into `actor_snapshot()` if David wants one rule for every `read_snapshot()` call.

## Questions for David
- None.

## Review
- Not reviewed yet.
