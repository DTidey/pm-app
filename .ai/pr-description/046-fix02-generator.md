## Summary
- Implements DEC-47.9: a packet before packet 033 builds the generator of the FIX-02 scale profile. Packet 033 needs the data for the outbox lock wait (DEC-37.10) and for AT-130 at the AT-32 workload.
- New package `api/src/pm/operator/scale/`:
  - a deterministic generator: a fixed seed (default `46`), an injected reference time and synthetic identities (FIX-01 method, FIX-03)
  - one seeded random stream for each part, so a later table does not change the existing rows
  - a loader that writes every table with PostgreSQL `COPY ... FROM STDIN` through psycopg, in one transaction.
- New operator command `fixture-scale [--seed N] [--reference-time ISO] [--divisor N]`. The image entry point `deploy/app/entrypoint.sh` dispatches it like the other operator commands.
- The profile for the tables on `main`:
  - 350 accounts: 5 administrators, 50 Contributors, 295 Portfolio viewers. 15 are suspended
  - 20 teams, one retired, with memberships
  - 500 projects: 350 organisation, 150 restricted, all five lifecycle states, 25 archived
  - grants with the denied paths: no grant, a grant to the retired team only and a grant to a suspended account only
  - 50,000 tasks: 40,000 project tasks and 10,000 operational tasks
  - a largest board of 5,000 tasks: one restricted, Active project with 4 teams, Done tasks inside the KX-05 window. At every seed and divisor it is strictly the largest board, and at least two workload Contributors write on it
  - assignees (30% none, 50% one, 20% two to four), long text at the maximum lengths, 3% archived tasks
  - manual orders on project boards and team boards that differ for the same tasks, on the largest board too (DEC-23)
  - the task history: created, assignee added and workflow changed events that agree with each task row (ACT-01).
- The 30 AT-32 workload accounts are a stable list: `fix02-user-0006` to `fix02-user-0025` (20 Contributors) and `fix02-user-0056` to `fix02-user-0065` (10 Portfolio viewers). David chose this split after round 3. The command prints the expected visible projects and readable tasks of each. The generator computes them without the production selectors (FIX-03).
- Refusals, with exit status 1 and no write:
  - `PM_ENVIRONMENT=production` (FIX-03)
  - the database name `pm_app_dev` in the URL, before any connection, in any letter case and in a `dbname` query parameter. `current_database()` is checked again after the connection
  - a schema revision that is not the code head (FIX-03)
  - a database with rows in any table of any non-system schema, except `alembic_version`, `disclosure_revision` and `outbox`. The command locks the checked tables `IN EXCLUSIVE MODE NOWAIT` until the commit, so no insert lands between the check and the commit.
  - a busy database: another transaction already holds a lock on a checked table (round 3)
  - a database with no Alembic tables, or with a missing table or sequence of the load (round 3). These checks run before the first lock.
  - round 4: a database without the `outbox_pos` sequence or without the one `disclosure_revision` row.
- The load writes access state, so it follows `dev-seed` (DEC-29.4, AC-25 rule 20):
  - `disclosure_revision` `FOR UPDATE` first
  - one increment and one `access.changed` event (kind `fixture_scale`)
  - the outbox lock last.
- Round 4: the load transaction runs at `READ COMMITTED`. The command sets the level, so a server default cannot change it.
- The sequence restart (`ALTER SEQUENCE ... RESTART WITH n`) and `ANALYZE` of the loaded tables run in the same transaction. A failure leaves the database as it was.
- The divisor divides the task volumes only. Accounts, teams, projects, grants and memberships keep their full size. So the access paths, the workload accounts and the board-size ratios stay the same in tests.
- No migration, route, live code, Compose or web change.

## Full-size run
- PostgreSQL 17.12 in testcontainers, on this machine, while other jobs ran. Seed 46, divisor 1, reference time `2026-12-12T00:00:00+00:00`.
- Round 5, generator version 4: in the final `make test` run, the command reported `loaded in 9.6 s`. The whole test took 11.2 seconds. The row counts and the digest did not change.
- Generator version 4 (round 4). In the final `make test` run, the command reported `loaded in 9.7 s`. The whole test took 11.3 seconds. A separate run of the scale tests reported `loaded in 9.7 s` (11.4 seconds for the test).
- Round 3, generator version 3: in the final `make test` run, the command reported `loaded in 10.3 s`: generation (about 3 seconds), `COPY`, the index updates and `ANALYZE`. The whole test took 12.0 seconds. A separate run reported `loaded in 9.7 s` (11.3 seconds for the test).
- Round 2, generator version 2: `loaded in 9.4 s`, 10.9 seconds for the test.
- Round 1, generator version 1: `loaded in 10.7 s`, 12.6 seconds for the test.
- Row counts:

| Table | Rows |
|---|---|
| `user` | 350 |
| `team` | 20 |
| `team_membership` | 334 |
| `project` | 500 |
| `project_access_grant` | 296 |
| `task` | 50,000 (40,000 project tasks, 10,000 operational tasks) |
| `task_assignment` | 54,997 |
| `activity` | 139,997 |

- Round 4: the row counts are the same as in round 3, because the rows of seed 46 did not change.
- Largest board: 5,000 tasks. Digest `52dc15aa4b67c16d4861ef811d0d076802a47f19fcc441c3a1463b60cf807603` (generator version 4, the issuer of the tests). It covers the rows and the workload list.
- The full-size run is part of the default `make test` (`test_full_size_run`), because it finishes well below 60 seconds.

## Spec
- Spec: `docs/specs/046-fix02-generator.md`
- Test plan: `docs/test-plans/046-fix02-generator.md`
- PR draft path: `.ai/pr-description/046-fix02-generator.md`
- Requirements covered:
  - FIX-02 (C / P): the parts for the tables on `main`
  - FIX-01 (C): the method (fixed seed, injected reference clock, synthetic identities)
  - FIX-03 (C): generator version, schema check, production refusal, expected counts without the production selectors
  - DEV-02 (C / P), DEC-14 (C): the scale fixture profile
  - DEC-47.9 and DEC-47.18 (C): the build-plan packet before packet 033
  - DEC-11, DEC-23, DEC-37.10, DEC-29.4, AC-25 rule 20 (C)
  - AT-32, AT-130, AT-131: data only. Their execution state stays Not run.

## Acceptance Criteria
- [x] AC1: The full profile has exactly 350 accounts, 20 teams, 500 projects and 50,000 tasks. 40,000 are project tasks and 10,000 are operational tasks. The largest board has 5,000 tasks. A full-size run loads the profile into PostgreSQL 17. The PR draft records the run time and every row count.
- [x] AC2: The divisor 10 profile has 5,000 tasks (4,000 and 1,000) and a largest board of 500 tasks. Accounts, teams, projects, grants and memberships are the same as the full profile. Every class share of the "Profile" table is exact. A load into PostgreSQL 17 matches these counts.
- [x] AC3: The same seed, reference time, issuer and divisor give the same digest, in memory and in the database after a second load. Another seed gives another digest. The digest covers the workload list too. A pinned digest for seed 46 at divisor 10 guards the generator version.
- [x] AC4: The loaded data passes every constraint and foreign key, because the load uses the real schema. Every timestamp is before the reference time, and each project is older than its tasks. Each task row agrees with its history (ACT-01). Each assignee is eligible (TK-03.P, AC-17).
- [x] AC5: The largest board is one restricted, Active, unarchived project with 4 active teams. Each of the 4 teams has tasks on it. Its tasks are all unarchived, and its Done tasks are inside the KX-05 window of the reference time. Every other project board and every team board is smaller, with and without the older Done cards. This holds at every seed and every divisor.
- [x] AC6: Project boards and team boards have different manual orders for the same tasks. Take every project, team and state with more than one task in a board view. Their order on the project board differs from their order on the team board. The views are the default view, the expanded Done view and all tasks. This includes the largest board. Every board column has unique keys.
- [x] AC7: The denied and restricted paths exist. Restricted projects have no grant, a grant to the retired team only or a grant to a suspended account only. For each of the 30 workload accounts, the expected counts of the generator equal the counts of `visible_projects()` and `visible_tasks()`. Workload viewers `0056`-`0060` read organisation projects only. At every seed, at least two workload Contributors read the largest board and are eligible people of it, so they can write on it.
- [x] AC8: The command `fixture-scale` loads an empty database and exits with `0`. The image entry point dispatches it too. It prints the generator version, the schema revision, the seed, the divisor and the reference time. It also prints the counts, the digest, the run time and the 30 workload lines. It increments the disclosure revision once and writes one `access.changed` event.
- [x] AC9: The command refuses four targets with exit status `1`, a clear message and no write:
  - production
  - the database name `pm_app_dev`, before it connects
  - a schema that is not at the code head, with no Alembic tables, with a missing relation or sequence, or without the `disclosure_revision` row
  - a database that is not empty, in any schema, or busy with another write.
  It exits with `2` for invalid input. While the load runs, an insert into a checked table waits for the commit. The load runs at `READ COMMITTED`, whatever the server default is.
- [x] AC10: `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft lists the deferred FIX-02 parts and the docs changes under "Follow-ups".

## Tests
- `api/tests/test_scale_profile.py` (new, no Docker):
  - counts of the full and the scaled profile, exact class shares and structure classes
  - digest determinism with a pinned value, and digest changes for each argument
  - UUIDv7 IDs, times before the reference and time zone normalisation
  - the largest board, the denied paths and the workload list
  - the argument checks and the URL refusal.
- `api/tests/test_scale_load.py` (new, PostgreSQL 17 in testcontainers):
  - the command output and its access-state change
  - history agreement, the largest board and the board orders
  - the selector comparison for the 30 workload accounts, and assignee eligibility through `eligible_assignees()`
  - the database digest after a reload
  - every refusal, a rollback after a constraint failure and the full-size run.
- `tests/test_entrypoint.py`: the image entry point passes `fixture-scale` and its arguments to `python -m pm.operator`.
- Adversarial cases:
  - one login request refuses the load
  - a broken title rolls the whole load back
  - `pm_app_dev` in upper case and as a query parameter
  - a non-ASCII digit as seed
  - a refusal before any connection to a host that does not exist.
- Round 2 tests:
  - `test_largest_board_at_every_seed` (divisors 100 and 10, seeds 0-49 and 8): the designated board is strictly the largest, with and without the older Done cards.
  - `test_workload_writers_on_largest_board_at_every_seed` (seeds 0-49 and 48) and `test_workload_writers_on_largest_board` (seed 48, production selectors `visible_projects()` and `eligible_project_people()`).
  - `test_denied_paths_at_every_seed` and `test_board_orders_differ_at_every_seed` (seeds 0-49).
  - `test_load_blocks_concurrent_insert`: inserts into `login_request` and `"user"` wait for the open load. A read does not wait.
  - `test_command_refuses_other_schema`: one row in `p046_extra.notes` refuses the load.
  - `test_failure_after_copy_rolls_back`: `publish` raises after `COPY`. Every table stays empty, and the two display number sequences and the revision keep their values.
  - Round 5: `test_revision_row_deleted_while_load_waits` (two connections), `test_command_checks_names_with_colons`, and all 30 workload lines in `test_command_loads_and_prints`.
  - Round 4: `test_load_runs_at_read_committed`, `test_digest_covers_the_workload_list`, and two more cases of `test_command_refuses_wrong_schema` (no `outbox_pos`, no `disclosure_revision` row).
  - Round 3: `test_command_refuses_busy_database`, `test_command_refuses_wrong_schema` (5 cases in fresh databases), `test_largest_board_has_every_home_team` and the three board views in `test_board_orders_differ` and `test_board_orders_differ_at_every_seed`.
  - `test_history_matches_rows` needs exactly one creation event with the actor and the details of the task row. Deleting one creation event gives one mismatch.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - A new operator command writes accounts, memberships and grants. It runs as the migration role, like the other operator commands (OI-12). It bumps the disclosure revision once and publishes `access.changed`, so live connections re-check access.
  - It refuses production (FIX-03) and the shared development database `pm_app_dev`. It refuses a database that has data, so it never mixes the fixture into real data.
  - The identities are synthetic, with `example.invalid` e-mail addresses. No credential, session or token is created.
  - Input: three validated arguments. The `COPY` statements compose constant table and column names with `psycopg.sql.Identifier`. Round 5: the emptiness check, `LOCK TABLE`, `ALTER SEQUENCE` and `ANALYZE` compose their names with `psycopg.sql.Identifier` too, on the driver connection. So no name goes through SQLAlchemy `text()`. Bandit: one reasoned `nosec B311` (the seeded generator is the purpose, no secret). Round 5 removed the `nosec B608` marker.
  - A database failure prints the error class only (OPS-04). No new dependency.

## Validation
Round 5:
- The checks ran on the round 5 tip, with `main` at `fe01851`. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. The shared `.venv` did not change.
- `make lint` passed: Ruff, `ruff format --check`, mypy strict (320 files), import-linter with 4 contracts kept, `tsc` and ESLint.
- `make test`, pytest: 3429 passed, 0 failed, 0 skipped, in 17 minutes 7 seconds. So every Docker test ran on PostgreSQL 17 in testcontainers, the full-size run and the two new round 5 tests included.
- `make test`, web: Vitest passed 27 files and 574 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- Test first: the two new round 5 tests failed on the round 4 tip. In both, the command exited with `0`.
- `.github/scripts/validate_pr.py` passed on this draft, with `fe01851` as the base.

Round 4:
- The checks ran on the round 4 tip, with `main` at `fe01851`. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. The shared `.venv` did not change.
- `make lint` passed: Ruff, `ruff format --check`, mypy strict (320 files), import-linter with 4 contracts kept, `tsc` and ESLint. The first run found one mypy error in the new isolation test. The fix is in this branch.
- `make test`, pytest: 3427 passed, 0 failed, 0 skipped, in 16 minutes 43 seconds. So every Docker test ran on PostgreSQL 17 in testcontainers, the full-size run and the seven fresh-database cases included.
- `make test`, web: Vitest passed 27 files and 574 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- Test first: the new tests failed on the round 3 code, as the test plan records.
- `.github/scripts/validate_pr.py` passed on this draft, with `fe01851` as the base.

Round 3:
- The checks ran on the round 3 tip, with `main` at `fe01851`. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. The shared `.venv` did not change.
- `make lint` passed: Ruff, `ruff format --check`, mypy strict (320 files), import-linter with 4 contracts kept, `tsc` and ESLint.
- `make test`, pytest: 3423 passed, 0 failed, 0 skipped, in 18 minutes 33 seconds. So every Docker test ran on PostgreSQL 17 in testcontainers, the full-size run and the five fresh-database cases included.
- `make test`, web: Vitest passed 27 files and 574 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `docker compose -f deploy/compose/compose.yaml --env-file <temporary scale.env> --profile operator config` passed with the README example and placeholder values.
- `.github/scripts/validate_pr.py` passed on this draft, with `fe01851` as the base.

Round 2:
- The checks ran on the round 2 tip, with `main` at `fe01851`. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. The shared `.venv` did not change.
- `make lint` passed: Ruff, `ruff format --check`, mypy strict (320 files), import-linter with 4 contracts kept, `tsc` and ESLint.
- `make test`, pytest: 3415 passed, 0 failed, 0 skipped, in 14 minutes 43 seconds. So every Docker test ran on PostgreSQL 17 in testcontainers, the full-size run included.
- In that run, `test_full_size_run` took 12.0 seconds, and the command reported `loaded in 10.4 s`. A separate run reported `loaded in 9.4 s` (10.9 seconds for the test).
- `make test`, web: Vitest passed 27 files and 574 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `.github/scripts/validate_pr.py` passed on this draft, with `fe01851` as the base.

Round 1:
- The checks ran on the final branch tip, with `main` at `fe01851`. Every command ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. The shared `.venv` did not change. `web/node_modules` came from `npm ci` in the worktree.
- `make lint` passed: Ruff, `ruff format --check`, mypy strict (320 files), import-linter with 4 contracts kept, `tsc` and ESLint.
- `make test`, pytest: 3406 passed, 0 failed, 0 skipped, in 13 minutes 13 seconds. So every Docker test ran on PostgreSQL 17 in testcontainers, the full-size run included.
- In that run, `test_full_size_run` took 11.2 seconds, and the command reported `loaded in 9.6 s`. The first separate run reported `loaded in 10.7 s` (12.6 seconds for the test).
- `make test`, web: Vitest passed 27 files and 574 tests. The web build and `check:no-eval` passed.
- `make security` passed. Bandit is clean, with the two reasoned markers. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- `.github/scripts/validate_pr.py` passed on this draft, with `fe01851` as the base.
- Two `make test` runs before the final run found two gaps. The fixes are in this branch:
  - The image entry point dispatches only listed operator commands (`tests/test_entrypoint.py`). `fixture-scale` is now in the list.
  - Only `operator/database.py` reads the migration URL (OI-12, `api/tests/test_settings.py`). The `pm_app_dev` check now gets the database names from there.
- `make e2e-dev` did not run. The brief excluded it.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## What packet 033 can use
- `fixture-scale` on an empty database at head, on the central PostgreSQL 17 instance (DEC-37.10). Use the default reference time on the day of the measurement.
- The 30 workload accounts and their expected counts from the command output.
- The largest board (a restricted project with 5,000 tasks) for the large/restricted board reads of AT-32 and AT-130.
- The digest, to record which data the measurement used.

## Open Risks
- Packet 033 signs the workload accounts in through its own harness. The accounts have the issuer of `PM_OIDC_ISSUER` and synthetic subjects. This packet does not decide how a load driver gets sessions.
- The KX-05 Done window counts from the real time of a board read. A load with an old reference time shows fewer Done cards. The README says to load on the day of the measurement.
- The load locks every checked table `IN EXCLUSIVE MODE NOWAIT` until the commit. A sign-in or any other write that starts during the load waits for about 10 seconds at full size. The target is a dedicated, empty database, so no user waits in practice.
- Round 3: a writer that already holds a lock on a checked table makes the command refuse as busy, with no write. The operator runs it again later. The command never waits at `LOCK TABLE`, so no deadlock with a sign-in exists.
- The capacity cap changes the project weights a little near the cap. At divisor 100 and the full size, the cap rarely applies.
- The pinned digest depends on Python's seed version 2 and the Mersenne Twister algorithm. A future Python change to `random` fails the pinned test. Then the generator version goes up.
- The measured run time comes from a local container on a shared machine. The central instance can be slower or faster.
- Round 5: further race and naming edge cases in the preflight checks are best-effort. The controls are the `pm_app_dev` refusal and the refusal of a database that is not empty.
- The packets 044 and 045 add migrations `0010` and `0011`. The schema check compares with the code head, so the generator keeps working when their columns have defaults. A new required column without a default fails the scale tests on merge.

## Follow-ups
- FIX-02 parts with no table on `main`. Each part becomes a new part module with its own random stream in `api/src/pm/operator/scale/`:
  - The increment numbers come from 06-delivery-and-acceptance.md, section 2.3.
  - 250,000 comments: Increment 3 ("comments").
  - 1,000 risks/issues and 1,000 written updates: Increment 4 ("risks/issues and written updates").
  - Custom fields (DEC-16). The split follows the record type:
    - Increment 3: organisation task fields and project custom fields on tasks, all nine types
    - Increment 3: the CF-11 maximums and a select field with 100 options, for tasks
    - Increment 4: organisation project fields, organisation risk/issue fields and project custom fields on risks/issues
    - Increment 4: the separate CF-02 check that no project custom field targets a project record, when project and risk/issue fields exist.
  - RAG ratings in all four states with history (DEC-22): Increment 4 ("manual RAG rating with reason and history").
  - Export workloads (EX-02) and revocation cases of exports: Increment 6 ("revoked access" and the load tests).
  - The skewed "very large team" of EX-02: Increment 6, with the export workloads.
- Docs sync (proposed wording, for a later docs packet):
  - 06-delivery-and-acceptance.md, FIX-02: "Added (packet 046): `python -m pm.operator fixture-scale` generates the scale profile for the tables of Increments 1 and 2. The workload assumptions of packet 046 are recorded in `docs/specs/046-fix02-generator.md`."
  - 07-decision-register.md, build plan of DEC-47.18: "FIX-02 scale profile generator: packet 046."
  - `CLAUDE.md`: name `fixture-scale` with the other operator commands. `CLAUDE.md` counts as code, so this needs a spec packet.
- Codex round 3, non-blocking, deferred:
  - check the payloads of every history event in the database test, not only the creation event
  - decide how the command treats a very early ISO reference time, for example a year before 1970.
- Codex review of the round 3 tip `29e31e7`, findings 5 and 6. David kept both under Follow-ups in round 4:
  - finding 5: the contents of the history events
  - finding 6: the README example.
- `dev-seed` has the gap of round 4 item 2 (Codex finding 3 on `29e31e7`). Without the `disclosure_revision` row, its `FOR UPDATE` locks nothing and its increment updates nothing, and it exits with `0`. A later packet adds the same preflight check there. This packet does not change `dev-seed`.
- The definition of an active user (00-overview, P) stays open. Packet 033 needs it for the AT-32 load.

## Review round 2 (Codex, tip `d1882df`)
- Finding 1 (the empty check): fixed. The check covers every ordinary and partitioned table of every non-system schema, with `schema.table` names. Before the check, `LOCK TABLE ... IN EXCLUSIVE MODE` blocks inserts until the commit. PostgreSQL 17 docs: EXCLUSIVE "allows only concurrent ACCESS SHARE locks".
- Finding 2 (`ANALYZE` and `setval()` outside the rollback): fixed. `ANALYZE` of the loaded tables runs before the commit. `ALTER SEQUENCE ... RESTART WITH n` replaces `setval()`. PostgreSQL 17 docs: "In contrast to a setval call, a RESTART operation on a sequence is transactional".
- Finding 3 (seed 8, divisor 100): fixed with a capacity cap on every other project board and every team board.
- Finding 4 (seed 48, no workload writer on the largest board): fixed. The generator adds user grants for workload Contributors until two read the largest board. The 30-account list and the 10/20 split do not change.
- Finding 5 (history test): fixed with `IS DISTINCT FROM` and an exact count. The test also deletes one creation event and expects one mismatch.
- Finding 6 (README example): fixed. The example sets `PM_ENVIRONMENT=development` and the issuer.
- Finding 7 (follow-up placeholders): fixed with the increments of 06, section 2.3.
- Finding 8 (STE): fixed. The FIX-02 row has short sentences.
- General check: the denied paths, the organisation-only viewers and the two orders now have seed-range tests. One more claim was wrong: the spec said that every project has tasks at divisor 10. At divisor 10, 5 to 21 projects have no task, so the spec now says that.
- The generated rows changed, so the generator version is 2 with a new pinned digest (FIX-03).

## Review round 3 (Codex, tip `4e48082`)
- Finding 1 (lock order and deadlock): fixed. `LOCK TABLE ... IN EXCLUSIVE MODE NOWAIT`. SQLSTATE `55P03` becomes the refusal "the database is busy: another transaction writes to it", with exit status 1.
- Finding 2 (raw errors before the checks): fixed. The command checks the name, then `alembic_version` with `to_regclass`, then the revision, then every relation of the load. Only then does it lock `disclosure_revision`, still the first lock of the load.
- Finding 3 (home teams of the largest board): fixed. The first 4 tasks of the largest board go to its 4 home teams, one each.
- Finding 4 (orders in the board views): fixed. The inverted pair comes from the smallest board view with two tasks, so it inverts every larger view too. The first fix covered the default and expanded views only. The database test then found a group with one unarchived and one archived task, so the full view is the third level.
- Finding 5 (README example): fixed. The example sets `PM_DATABASE_URL`. `docker compose -f deploy/compose/compose.yaml --env-file <temporary scale.env> --profile operator config` passed with placeholder values (exit 0). Without `PM_DATABASE_URL` it stopped (exit 1). The temporary files are deleted.
- Finding 6 (security notes): fixed in the spec, the README and this draft.
- General check: a missing table, a missing sequence and another schema now give a refusal. A lock conflict gives the busy refusal. Every guarantee of the generator has a seed-range test with the board views.
- Not changed, as Hermes decided: forced row-level security and REPEATABLE READ. The operator engine sets no isolation level, so the load runs at READ COMMITTED. Only the read snapshots of the API use REPEATABLE READ (`api/src/pm/db/engine.py`).
- The generated rows changed, so the generator version is 3 with a new pinned digest.

## Review round 4 (Codex, tip `29e31e7`)
David chose one more round. The items follow the list of David.
- Item 1, isolation level (Codex finding 2): fixed. The command sets `READ COMMITTED` on its connection before `BEGIN`. `test_load_runs_at_read_committed` sets the database default to `serializable` and reads `SHOW transaction_isolation` inside the load. The value is `read committed`. Before the fix it was `serializable`.
- Item 2, missing `disclosure_revision` row (Codex finding 3): fixed. The preflight counts the rows of `disclosure_revision` and refuses unless it finds exactly one. The message is "the table disclosure_revision has 0 rows, and the load needs its one row", with exit status 1. Before the fix, the load exited with `0`. `dev-seed` is not changed. "Follow-ups" lists the same gap there.
- Item 3, `outbox_pos` (Codex finding 4): fixed. The preflight checks `outbox_pos` with the other relations. Before the fix, the load failed after `COPY` with `failed (ProgrammingError)`.
- Item 4, the `FOR UPDATE` wait (Codex finding 1): not changed, as David decided. The wait cannot deadlock:
  - `disclosure_revision` `FOR UPDATE` is the first row lock of the load. While it waits, the load holds only the `ACCESS SHARE` locks of its preflight reads: the catalogue, `alembic_version` and `disclosure_revision`.
  - `ACCESS SHARE` conflicts only with `ACCESS EXCLUSIVE`, that is DDL (PostgreSQL 17, "Table-Level Locks"). No application write waits for these locks.
  - A deadlock needs a cycle. The writer that holds the row never waits for the load, so no cycle exists. The load waits until that writer commits.
  - The other writers that lock the row take it as their first lock too (DEC-29.4, `api/tests/test_lock_order_*.py`).
- Codex findings 5 and 6 (history event contents, README example): deferred under "Follow-ups", as David decided.
- Item 5, workload account split (David): done. The 30 accounts are `fix02-user-0006` to `fix02-user-0025` (20 Contributors) and `fix02-user-0056` to `fix02-user-0065` (10 Portfolio viewers):
  - The total stays 30. The account totals of FIX-02 stay 350 accounts, with 50 Contributors and 295 Portfolio viewers.
  - All 30 accounts are enabled. Viewers `0056`-`0060` still read organisation projects only.
  - At every seed, at least two workload Contributors write on the largest board (`test_workload_writers_on_largest_board_at_every_seed`).
  - The command output, the README and the spec name the new list.
- Generalisation: the load uses three sequences and one singleton row. The preflight now checks all of them:
  - `project_display_number_seq` and `task_display_number_seq` (round 3), which the load restarts
  - `outbox_pos` (round 4), which `publish()` uses
  - the `disclosure_revision` row (round 4), which the load locks and increments.
  - The schema at `0009` has no other sequence and no identity or serial column. `COPY` writes every ID and display number. `disclosure_revision` is the only table with a single-row check.
- Generator version 4 and a new pinned digest:
  - The new split changes the generated rows only at the seeds where the largest board needs extra writer grants. Among seeds 0-49 at divisor 100, these are seeds 1, 15, 17, 19, 35, 41, 43 and 48.
  - At seed 46 the rows stay the same, and the row digest did not change. Packet 033 records the digest to name its data, and the 30 accounts are part of that data.
  - So the digest now covers the rows, then the workload list. `test_digest_covers_the_workload_list` sets the round 3 list: the rows are equal, and the digest differs.
  - The new pinned digest for seed 46 at divisor 10 is `6ffc2fc792a3ac5c6676de678a6f16c63416fb663a60ee9dbc22d47b087bdc2a`.

## Review round 5 (Codex, tip `69c7afc`)
David chose one final round for these four findings only.
- Finding 1 (blocking, `load.py:135`): fixed. The load no longer counts the `disclosure_revision` row before the lock:
  - `SELECT value FROM disclosure_revision FOR UPDATE` is the check. It must return exactly one row. Otherwise the command refuses with "the table disclosure_revision has 0 rows, and the load needs its one row", exit status 1 and a rollback.
  - Under `READ COMMITTED`, a row that another transaction deletes during the lock wait is not returned. So the load cannot commit without a revision bump.
  - It is the same lock as `lock_disclosure_revision(exclusive=True)`, still the first lock of the load (DEC-29.4).
  - `test_revision_row_deleted_while_load_waits` uses two connections. One holds the row, the load waits, then the first connection deletes the row and commits. Before the fix, the load exited with `0`.
- Finding 2 (blocking, `load.py:99` and `load.py:107`): fixed. SQLAlchemy `text()` reads `\:` as an escaped colon:
  - `LOCK TABLE` and the emptiness checks now compose each name with `psycopg.sql.Identifier` and run on the driver connection, in the same transaction.
  - Generalisation: `ALTER SEQUENCE` and `ANALYZE` use the same path. They name only constants. `to_regclass()` gets its name as a bound value, so `text()` does not parse it. No other statement of the load puts an identifier in SQL text.
  - `test_command_checks_names_with_colons` creates `"p046\:odd"` with one row and an empty `"p046:odd"`. The command refuses and names `public.p046\:odd`. Before the fix, the load exited with `0`.
  - The busy refusal now catches `psycopg.errors.LockNotAvailable` (SQLSTATE `55P03`). `test_command_refuses_busy_database` still passes.
- Finding 3 (non-blocking): fixed. `test_command_loads_and_prints` checks all 30 workload lines in order, and the split of 20 Contributors and 10 Portfolio viewers.
- Finding 4 (non-blocking): fixed. The spec now says that a failure after `COPY` keeps the two display number sequences and the revision. A failure after `nextval('outbox_pos')` leaves a gap in `outbox_pos`. The live hub skips such a gap (DEC-37.10). The test plan and this draft name the display number sequences too.
- Open Risks has the new bullet on best-effort preflight edge cases.
- The generated rows, the workload list and the digest do not change, so the generator version stays 4. The full-size digest is still `52dc15aa4b67c16d4861ef811d0d076802a47f19fcc441c3a1463b60cf807603`.

## Questions for David
- None. David decided the workload split after round 3 (20 Contributors, 10 Portfolio viewers).
