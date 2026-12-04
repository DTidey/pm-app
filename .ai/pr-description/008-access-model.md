## Summary
- Adds the local access model in Alembic revision `0003`: `team`, `team_membership`, `project` (access columns only), `project_access_grant` and `disclosure_revision`, and the project display-number sequence (DEC-26).
  - A grant has exactly one grantee, a user or a team. Partial unique indexes stop duplicate grants.
  - The runtime role only reads. It also has `UPDATE` on `project` and `disclosure_revision`, because `SELECT ... FOR SHARE` needs it.
- Adds the policy package `pm.policy` (POL-01, POL-02, POL-03):
  - The `Actor` is built once per request from the session user and passed explicitly.
  - `visible_projects()` and `visible_teams()` return SQLAlchemy `Select` objects. Services add the archive scope, the order and the page.
  - `authorize(actor, action, record)` has an explicit action list for projects, teams and users. Unknown actions, a missing or disabled actor and a record of the wrong type deny.
  - `protected_write()` takes `disclosure_revision` `FOR SHARE`, re-reads the actor and locks project rows in ID order (DEC-29.4). `run_protected_write()` retries a deadlock or a lock timeout up to 3 times, then answers 503.
- Adds the read API: `GET /api/v1/projects`, `GET /api/v1/projects/{project_id}`, `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}`.
  - Totals come from the same selector before pagination, in one `REPEATABLE READ` snapshot.
  - An invisible record gives the same 404 as a missing one. A Portfolio viewer gets 403 on the team list.
  - Only the owner and administrators get the revision and the grant list of a project.
- `dev-seed` also writes a small access fixture for the synthetic Dex users. The tests use the same fixture. The README lists what each user sees.
- Adds three import-linter contracts. `make lint` runs them, so CI does too. Route modules import no table module and no SQLAlchemy. Only `pm.policy` and module services import the protected tables.

## Spec
- Spec: `docs/specs/008-access-model.md`
- Test plan: `docs/test-plans/008-access-model.md`
- PR draft path: `.ai/pr-description/008-access-model.md`
- Requirements covered:
  - AC-01 (C), AC-02 (C, part), AC-03 (C), AC-04 (C / P)
  - AC-05, AC-10, AC-12, AC-13 and AC-16 (C, decision parts), AC-18 (C, part), AC-19 (C part), AC-28 (P, helper)
  - VS-01 (C), VS-02 (C, part), D-02 (C / P), D-03.P (C / P, part)
  - PR-01 (C), PR-02 (C / P, part), D-04 (C / P, part), D-06 (P part), LIF-02 (C part)
  - POL-01, POL-02, POL-03 (C), ARCHITECTURE.md 4.5 "Implementation" (P), ARCHITECTURE.md 5.1 (C / P), DEC-01, DEC-07, DEC-19, DEC-26 and DEC-29.4 (C)
  - AT-14 (C, part), AT-15 (P, part), AT-16 (P, part), AT-24 (P, part), AT-38 (C, part), AT-39 (C / P, part), AT-41 (C, part).

## Acceptance Criteria
- [x] AC1: Revision `0003` creates the five tables and the sequence with their checks, unique indexes and single revision row. Upgrade and downgrade pass. The runtime role gets exactly the listed privileges.
- [x] AC2: `load_actor()` returns the role, the enabled state, the memberships of teams that are not retired and the disclosure revision. The dependency builds it once per request.
- [x] AC3: `visible_projects()` follows AC-03 and AC-04 for each role and relation. A suspended or missing actor gets no row. A retired team grant opens nothing. Administrators see every project.
- [x] AC4: `visible_teams()` returns no team to viewers, the teams that are not retired to Contributors and every team to administrators.
- [x] AC5: `authorize()` follows the action table. It denies unknown actions, missing or disabled actors and wrong record types. A viewer who owns a project or has a grant gets no write and no board.
- [x] AC6: The project list returns visible projects for the archive scope, in display-number order, with cursor and limit. The total comes before pagination and never counts an invisible project. A bad cursor, or a key that PostgreSQL cannot compare, gives the 400 `invalid_cursor` body.
- [x] AC7: The project detail returns a visible project. An invisible project gives the same 404 status, body and headers as a missing one. Only managers get the revision and the grants.
- [x] AC8: The team routes follow AC4. A viewer gets 403 on the list and 404 on a team. A bad team cursor gives 400. Every server `next_cursor` is valid.
- [x] AC9: Grant, membership, role and suspension changes apply at the next request. One removed route keeps access while another remains. The last removed route gives 404.
- [x] AC10: `protected_write()` takes `disclosure_revision` `FOR SHARE`, re-reads the actor and locks projects in ID order. It waits for a concurrent access change and then uses the new state. Opposite orders do not deadlock.
- [x] AC11: `run_protected_write()` retries deadlocks and lock timeouts up to 3 times, then the application answers 503 with the fixed body and `Retry-After`. A failed attempt rolls back.
- [x] AC12: The import-linter contracts pass, and `make lint` runs them. A test shows that a forbidden import fails `lint-imports`.
- [x] AC13: `dev-seed` writes the access fixture by (issuer, subject). A rerun changes nothing. Each synthetic user sees the projects in the spec table.
- [x] AC14: Every new route is in OpenAPI, has the session dependency with one activity class and answers 401 without a session.
- [x] AC15: The README describes the fixture and what each user sees. `CHANGELOG.md` and the log record the packet.
- [x] AC16: A fresh Alembic process loads `env.py` with exactly the nine tables. The registry imports every table module. `compare_metadata` finds no difference after `upgrade head`.
- [x] AC17: The README manual grants are exactly the union of `RUNTIME_GRANTS` of every revision.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `api/src/pm/policy/selectors.py`: the visibility condition, the retired-team check and the `EXISTS` correlation.
  - `api/src/pm/policy/actions.py`: the action table, deny by default and the record type check.
  - `api/src/pm/policy/write.py`: the lock order, the lock modes and the retry rule.
  - `api/src/pm/modules/projects/service.py`: the total and the page use the same selector and one snapshot.
  - `pyproject.toml`: the import-linter contracts and the two reviewed exceptions, `pm.operator.access_fixture` and `pm.db.tables`.
  - `api/src/pm/common/pagination.py`: the typed cursor key checks.
  - Revision `0003`: the runtime role has no `INSERT` or `DELETE` on the new tables.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- Results:
  - pytest: 1225 passed, 0 skipped. The PostgreSQL 17, Dex, image and proxy Docker tests ran.
  - `api/tests/test_dex_sign_in.py` signs in each synthetic user through the pinned Dex image after `dev-seed`, and checks the project list of each user.
  - `lint-imports`: 3 contracts kept.
  - Vitest: 4 files, 54 tests passed.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - The tests ran in a private virtual environment, so the shared `.venv` did not change. `make sync` installs import-linter and grimp.
- Not checked:
  - A sign-in on the dev stack in a real browser. The run needs migration `0003` on the shared development database. We did not change that database without approval.
  - AT-106 (P): it needs write endpoints (Increment 2).

## Review rounds
- Round 2 (Codex, tip `c3c483c`, 6 findings, all valid):
  - `env.py` now takes its metadata from `pm.db.tables`, which imports every table module. Before, autogenerate proposed to drop the access tables.
  - Typed cursor key helpers refuse an int outside BIGINT, a NUL and an unpaired surrogate. These keys gave 500 before, and now give 400.
  - The README manual grants include revision `0003`. A test keeps them equal to the migrations.
  - The spec names the modules of the route contract. `pm.auth.router` and `pm.health` are a documented exception with a Follow-up.
  - The spec example takes `LockMode.UPDATE` before an update. Two sentences in the spec follow the STE limits now.
- Round 3 (Codex, tip `d0ee580`, 2 findings, both valid):
  - Cursors use compact UTF-8 JSON. A 100-character team name of non-BMP characters gave a 1,682-character cursor before, so the next page answered 400.
  - The largest valid cursor has 882 characters, below the 1024 limit. A test checks the worst key of every list context.
  - A Docker test shows that a real lock timeout rolls back the failed attempt, and the retry commits once.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- A retired team gives no access, and a Portfolio viewer cannot list teams. The documents do not decide either point. The spec lists both under "Follow-ups" for the decision register.
- The runtime grants depend on `PM_RUNTIME_DATABASE_ROLE` at migration time. Without it, the operator grants the privileges by hand (OI-12 stays open).
- Increment 2 must add the runtime write privileges with the write endpoints, and every access change must start with `UPDATE disclosure_revision`.
- The import-linter contracts list the source packages by name. `pm.live` and `pm.worker` must join them when they exist.
- The project list orders by display number. Display numbers show how many projects exist in total. This is accepted risk AR-01 (DEC-28.4).
