# FIX-02 scale profile generator

**Spec file:** `docs/specs/046-fix02-generator.md`  
**Spec slug:** fix02-generator  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-12

## Problem statement
- DEC-47.9 (C, 2026-12-11) asks for a packet that builds the generator of the FIX-02 scale profile.
- The packet comes before packet 033. Packet 033 needs the FIX-02 workload for two measurements:
  - the outbox lock wait (DEC-37.10)
  - AT-130 at the AT-32 workload.
- Today the repository has only small fixtures: the access fixture (packet 008) and the demo fixture (packet 012). No command loads a database at the FIX-02 size.
- Goal: a deterministic generator and an operator command `fixture-scale`. The command loads the FIX-02 profile into an empty database, for the tables that exist on `main`.
- Expected outcome:
  - Packet 033 runs one command and gets 350 accounts, 20 teams, 500 projects and 50,000 tasks with a largest board of 5,000 tasks.
  - The command prints the counts, the seed and a stable list of 30 workload accounts.
  - Tests load a scaled copy with the same proportions and the same case classes in a few seconds.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| FIX-02 | C / P | 06-delivery-and-acceptance.md, section 4 | The scale profile for the tables on `main`. It holds accounts, teams, projects, tasks and the largest board. It also holds long text, denied and restricted paths and manual card orders on both board types. The P part (the definition of an active user) does not change |
| FIX-01 (method) | C | 06-delivery-and-acceptance.md, section 4 | "Use synthetic identities, a fixed seed and an injected reference clock." The scale profile uses the same method |
| FIX-03 | C | 06-delivery-and-acceptance.md, section 4 | The generator has a version. The command refuses a schema revision that is not the code head, and it refuses production. It computes the expected counts of the workload accounts without the production selectors |
| DEV-02 | C / P | 06-delivery-and-acceptance.md, section 3 | "C (DEC-14): Provide deterministic small and scale fixture profiles (FIX-01, FIX-02)." This packet gives the scale profile |
| DEC-47.9 | C | 07-decision-register.md | This packet is the FIX-02 generator packet. It comes before packet 033 |
| DEC-47.18 | C | 07-decision-register.md, build plan | The build-plan row "FIX-02 scale profile generator" |
| DEC-14 | C | 07-decision-register.md | "small/scale fixture profiles" |
| DEC-11 | C | 07-decision-register.md, 04-non-functional-and-operations.md | The representative workload row: "Do the tests with 350 accounts/30 mixed active users. Use 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a 5,000-task board." This packet gives the data. It does not measure |
| DEC-16 | C | 07-decision-register.md | No part. Custom fields have no tables on `main`. "Follow-ups" lists the FIX-02 custom field parts |
| DEC-22 | C | 07-decision-register.md | No part. RAG ratings have no table on `main`. "Follow-ups" lists them |
| DEC-23 | C | 07-decision-register.md, KX-04 | "Each board has its own order." Project boards and team boards have manual orders that differ for the same tasks. This includes the largest board |
| DEC-37.10 | C | 07-decision-register.md | The FIX-02 workload for the outbox lock wait. Packet 033 measures. This packet adds no measurement |
| AT-32 | C / P | 06-delivery-and-acceptance.md, section 5.6 | The dataset and the 30 workload accounts. No workload runs here |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | The dataset of "the AT-32 workload". Packet 033 measures AT-130 |
| AT-131 | C / P | 06-delivery-and-acceptance.md, section 5.14 | "Use the FIX-02 scale profile with 30 mixed active users (AT-32)." Only the data part for the tables on `main` |
| DEC-29.4 | C | ARCHITECTURE.md 4.5 | The load transaction takes `disclosure_revision` `FOR UPDATE` first and the outbox lock last, as `dev-seed` does |
| AC-25 rule 20 | C | 03-access-control.md | The load writes memberships and grants, so it increments the disclosure revision once and adds one `access.changed` event |

Requirement text that this packet quotes:
- FIX-02 (C): "Provide a separate scale profile: 350 accounts, 20 teams, 500 projects, 50,000 tasks, 250,000 comments and a largest board of 5,000 tasks. The tests use 30 mixed active users."
- FIX-02 (C): "Distribution: 40,000 project tasks, 10,000 operational tasks, 1,000 risks/issues and 1,000 updates. Include long text, denied/restricted paths and export/revocation cases. These are workload assumptions, not business limits."
- FIX-02 (C, DEC-22, DEC-23): "The scale profile also contains RAG ratings in all four states with history, and manual card orders on project boards and team boards, including the largest board."
- FIX-01 (C): "Use synthetic identities, a fixed seed and an injected reference clock."
- FIX-03 (C): "Version the generator/schema and refuse production fixture loading. Compute expected actor-specific counts independently of production selectors."
- FIX-03 (C): "No real people, credentials or external messages are required."
- AT-32 (C): "Do tests on the representative workload dataset ... with 30 active users total across contributors and viewers. Use realistic reads/writes and large/restricted boards."
- 04-non-functional-and-operations, representative workload (C): "About 50 contributors, 200–300 portfolio readers and 20–30 active users combined."

AT mapping:
- AT-32, AT-130 and AT-131 use this data. This packet runs none of them. Their execution state stays Not run (TEST-01).

## Scope
In scope:
- A generator package `api/src/pm/operator/scale/`. It is deterministic: a fixed seed, an injected reference time and synthetic identities.
- Rows for the tables on `main`: `user`, `team`, `team_membership`, `project`, `project_access_grant`, `task`, `task_assignment` and `activity`.
- A bulk loader that writes the rows with PostgreSQL `COPY ... FROM STDIN` through psycopg, in one transaction.
- The image entry point `deploy/app/entrypoint.sh` dispatches `fixture-scale` to `python -m pm.operator`, like the other operator commands.
- The operator command `fixture-scale`. It refuses production, the database name `pm_app_dev`, a schema that is not at the code head and a database that is not empty.
- A scale divisor for tests. It divides the task volumes and keeps every proportion and every case class.
- The stable list of 30 workload accounts, with the expected counts of each account.
- Tests on testcontainers, one recorded full-size run, `README.md`, `CHANGELOG.md`, the log, the test plan and the PR draft.

Out of scope / non-goals:
- FIX-02 parts with no table on `main`: 250,000 comments, 1,000 risks/issues, 1,000 updates, custom fields, RAG ratings, export workloads and revocation cases of exports. "Follow-ups" lists each part.
- The workload driver, the measurements and AT-130 itself (packet 033).
- The definition of an active user (00-overview, P).
- Changes in `api/src/pm/live/`, in the API routes and in the web app.
- A migration. The generator writes the columns that exist at revision `0009`.
- Edits of `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs, other specs and `.github/`.
- A Compose change. The `operator` service runs any operator command that the image entry point dispatches.

## Assumptions
- The database is at the Alembic head of the code. On this branch the head is `0009`.
- The generator writes only the tables above. Sessions, login requests, audit rows and notifications stay empty. The load adds one `outbox` row, the `access.changed` event.
- Packet 033 signs the workload accounts in through its own harness. The accounts have the issuer of `PM_OIDC_ISSUER` and synthetic subjects. This packet creates no session and no credential.
- The KX-05 Done window is 30 days from the real time of a board read. So packet 033 loads the data with the default reference time (the start of the current UTC day) shortly before it measures.

## Proposed behavior / API
### Public interface
- `api/src/pm/operator/scale/` (new package):
  - `profile.py`: `ScaleProfile`, the full profile `FULL` and `ScaleProfile.scaled(divisor)`.
  - `rows.py`: `TableRows` (a table name, its column names and its rows) and `ScaleData`.
  - `identity.py`: deterministic UUIDv7 values and the per-part random streams.
  - `text.py`: deterministic synthetic text, short and at the maximum lengths.
  - `people.py`: accounts, teams and memberships.
  - `projects.py`: projects and grants.
  - `tasks.py`: tasks, board ranks, assignments and the task activity.
  - `access.py`: the project readers and the expected counts of the workload accounts.
  - `generate.py`: `generate(seed, reference, issuer, profile)` and `digest(data)`.
  - `load.py`: `prepare_load(connection)` (the first lock and the checks), `write_scale_fixture(connection, data)` (the `COPY` writes) and `refuse_dev_database(names)`. `pm/operator/database.py` gives the names of the URL (`target_database_names()`), because only that module reads the migration URL (OI-12).
  - `command.py`: the arguments, the load transaction and the report of `fixture-scale`.
- `api/src/pm/operator/__main__.py`: the new command `fixture-scale`.
- `deploy/app/entrypoint.sh`: `fixture-scale` joins the operator case branch and the usage text.
- No import-linter change. The generator imports no table module. The loader names the tables in `COPY` statements. No new dependency.

### CLI
```
python -m pm.operator fixture-scale [--seed N] [--reference-time ISO-8601] [--divisor N]
```
- `--seed`: the seed. The default is `46`.
- `--reference-time`: the injected reference time, with a time zone. The default is the start of the current UTC day.
- `--divisor`: the scale divisor. The default is `1`, the full profile. The tests use `10`.

### Profile
The FIX-02 counts (C) and the workload assumptions of this packet. The assumptions are not business limits (FIX-02).

| Part | Full profile | Divisor 10 | Basis |
|---|---|---|---|
| Accounts | 350: 5 administrators, 50 Contributors, 295 Portfolio viewers | the same | FIX-02 (C). The role mix follows "About 50 contributors, 200–300 portfolio readers" (04) |
| Suspended accounts | 5 Contributors, 10 Portfolio viewers | the same | Assumption. A denied path |
| Workload accounts | 30: 20 Contributors, 10 Portfolio viewers, all enabled | the same | AT-32 (C): "30 active users total across contributors and viewers". David chose the 20/10 mix after round 3, so 20 accounts read task boards |
| Teams | 20: 19 active, 1 retired | the same | FIX-02 (C). The retired team is a denied path (DEC-32.1) |
| Memberships | each Contributor in 2 or 3 active teams, about 60% of viewers in 1 or 2 active teams, 6 members in the retired team | the same | Assumption |
| Projects | 500: 350 organisation, 150 restricted | the same | FIX-02 (C). The restricted share is an assumption |
| Lifecycle | 75 Planned, 275 Active, 50 On hold, 60 Completed, 40 Cancelled. 25 archived (Completed or Cancelled) | the same | Assumption |
| Grants | restricted: 50 team grants only, 40 user grants only, 30 both, 10 retired team only, 5 suspended user only, 15 no grant. 20 organisation projects also have a team grant | the same | FIX-02 (C) "denied/restricted paths". The class sizes are assumptions |
| Tasks | 50,000: 40,000 project tasks, 10,000 operational tasks | 5,000: 4,000 and 1,000 | FIX-02 (C) |
| Largest board | one restricted project with 5,000 tasks, none archived, Done tasks inside the KX-05 window. At least 2 workload Contributors read it | 500 | FIX-02 (C). AT-32 (C) "large/restricted boards" |
| Workflow states | 30% To do, 25% In progress, 10% Blocked, 35% Done | the same | Assumption |
| Assignees | 30% none, 50% one, 20% several (2 to 4) | the same | FIX-02 (C) through the brief. The shares are assumptions |
| Long text | 2% of tasks: title of 250 and description of 20,000 characters. 10 projects: name of 200 and description of 20,000 characters. One team name of 100 characters | the same | FIX-02 (C) "long text". The limits are the section 12.1 maximums |
| Archived tasks | 3% of the tasks outside the largest board | the same | Assumption |

Each class count is its share of its task group, rounded with the largest remainder method. A seeded shuffle places the classes. The task groups are the largest board, the other project tasks and the operational tasks. At divisors 1 and 10 every share is exact.

### Generated data rules
- Identities: issuer `PM_OIDC_ISSUER`, subject `fix02-user-NNNN`, name `Scale user NNNN`, e-mail `fix02-user-NNNN@example.invalid` (RFC 2606). Account `NNNN` runs from `0001` to `0350`.
- Roles by account number: `0001`-`0005` administrators, `0006`-`0055` Contributors, `0056`-`0350` Portfolio viewers. Suspended: `0051`-`0055` and `0341`-`0350`.
- Workload accounts (round 4): Contributors `0006`-`0025` and Portfolio viewers `0056`-`0065`. The list does not depend on the seed or the divisor.
- Workload viewers `0056`-`0060` get no membership and no user grant. They read organisation projects only.
- IDs are UUIDv7 values. The time part is the time of the row, and the random part comes from the seeded stream of its table.
- Every timestamp is before the reference time. Each project is older than its tasks.
- Display numbers are explicit: projects `1`-`500`, tasks `1`-`N`. The load restarts both sequences with the next number.
- Readers of a project: the rules of AC-03 and AC-04, computed in Python. Administrators, the owner, organisation visibility, a user grant, or a membership of an active granted team. A suspended account reads nothing.
- Each project task has a creator and assignees who are enabled Contributors or administrators who read the project (TK-03.P, `eligible_project_people`). Each operational task has a creator and assignees who are enabled Contributors or administrators and members of its active team (AC-17).
- History (ACT-01): each task has a `task.created` event and one `task.assignee_added` event for each assignee. A task outside To do also has a `task.workflow_changed` event from To do.
- Board orders (DEC-23): each board column gets fresh fractional keys from the pinned `fractional_indexing` library. The team board order follows the display numbers. The project board order is a seeded shuffle.
- Where the shuffle keeps the team board order of the tasks of one team, the generator swaps the first and the last of them. Round 3: it takes them from the smallest board view with two tasks: the default view, then the expanded Done view, then all tasks. So the two orders differ in every view.
- The largest project has tasks on 4 active teams. Round 3: its first 4 tasks go to the 4 teams, one each, and the seed places the rest. Every other project board and every team board has fewer tasks than the largest board.
- Placement cap (round 2): every other project and every team gets at most the largest board size minus one tasks. The cap counts archived and older Done tasks too. A seeded choice that hits a full project is drawn again. A full team gives way to a team of the project with room, then to any active team with room.
- Workload writers (round 2): two workload Contributors must read the largest board. When fewer read it, the generator adds user grants for the missing ones, chosen by the seed.

### Command output
The command prints lines like these:
```
fixture-scale: generator 4, schema 0009, seed 46, divisor 1, reference time 2026-12-12T00:00:00+00:00
fixture-scale: user 350
fixture-scale: team 20
...
fixture-scale: largest board <project ID> 5000 tasks
fixture-scale: digest <sha256>
fixture-scale: loaded in 12.3 s
fixture-scale: workload fix02-user-0006 contributor projects=... tasks=...
...
```
- The workload lines give the subject, the role and the expected counts. `projects` counts the visible projects, archived projects included, as `visible_projects()` with no filter. `tasks` counts the readable task records, as `visible_tasks()` with no filter.
- The digest is a SHA-256 value of the generated rows, then of the workload list (round 4). The same seed, reference time, issuer and divisor give the same digest.

### Error handling
- Exit status `1`, refused, with one line on standard error that names the reason:
  - `PM_ENVIRONMENT=production` (FIX-03).
  - The database name in `PM_MIGRATION_DATABASE_URL` is `pm_app_dev`, in any letter case. The command refuses before it connects.
  - `current_database()` is `pm_app_dev`, in any letter case. The command refuses before it writes.
  - The Alembic revision of the database is not the code head (FIX-03).
  - Round 3: the database has no `alembic_version` table, or a relation of the load is missing at the code head. The relations are the eight loaded tables, the two display number sequences, `disclosure_revision` and `outbox`.
  - Round 4: the `outbox_pos` sequence is missing. `publish()` takes `nextval('outbox_pos')` after `COPY`.
  - Round 4: the `disclosure_revision` table does not have exactly one row. Without the row, the lock and the increment change nothing.
  - Round 3: the name, revision and relation checks run before the first lock. They read only the catalogue and `alembic_version`. Then the command takes `disclosure_revision` `FOR UPDATE` as its first lock (DEC-29.4).
  - Round 5: the `FOR UPDATE` query is the row check. It must return exactly one row. Under `READ COMMITTED`, a row that another transaction deletes while the load waits is not returned. So the load refuses and rolls back.
  - A table has rows. The command checks every ordinary and partitioned table in every schema except `pg_catalog`, `information_schema` and the `pg_toast` and `pg_temp` schemas. The message names the tables as `schema.table`.
  - Only `alembic_version`, `disclosure_revision` and `outbox` of the current schema can hold rows. `disclosure_revision` always has its one row, and `outbox` holds internal events only.
  - Before the check, the command locks every checked table `IN EXCLUSIVE MODE` until the commit. This mode blocks every insert and row lock of other transactions and allows reads (PostgreSQL 17, "Table-Level Locks"). So no row arrives between the check and the commit.
  - Round 3: the lock uses `NOWAIT`. When another transaction already holds a lock on a checked table, the command refuses with "the database is busy: another transaction writes to it". A wait there can deadlock, because `LOCK TABLE` takes the tables in name order.
  - Packet 058 note: an autovacuum worker can hold a lock on a freshly written table. So the command tries the `NOWAIT` lock 5 times, with waits of 0.1, 0.2, 0.4 and 0.8 seconds. When the lock stays unavailable, a table with committed rows gives the "not empty" refusal. Only an empty database without the lock gives the "busy" refusal. The busy refusal also applies when another session holds `ACCESS EXCLUSIVE` on a checked table or on one of its indexes. It also applies when a read reaches its lock timeout of 100 milliseconds. Refer to `docs/specs/058-ci-reliability.md`.
  - A database or network failure. The message names the error class only (OPS-04, as `notifications-purge`).
- Exit status `2`, invalid input:
  - invalid settings
  - a seed that is not a non-negative integer
  - a reference time without a time zone
  - a divisor that does not divide 5,000 or is larger than 100.
- A refusal writes nothing. The load is one transaction.
- Round 4: the load transaction runs at `READ COMMITTED`. The command sets the level on its connection, so a server default (`default_transaction_isolation`) cannot change it.
- Round 4: the load uses three sequences and one singleton row. These are the two display number sequences, `outbox_pos` and the `disclosure_revision` row. The preflight checks each sequence, and the `FOR UPDATE` lock checks the row (round 5). The schema has no other sequence, no identity column and no other singleton row. `COPY` writes every ID.
- Every step of the load is transactional (round 2):
  - The display number sequences restart with `ALTER SEQUENCE ... RESTART WITH n`. PostgreSQL 17 docs: "a RESTART operation on a sequence is transactional". `setval()` is not undone on rollback, so the load does not use it.
  - `ANALYZE` of the loaded tables runs before the commit.
  - A failure after `COPY` leaves every table empty. The two display number sequences and the disclosure revision keep their values.
  - Round 5 correction: `outbox_pos` is not transactional. A failure after `publish()` took `nextval('outbox_pos')` leaves a gap in the outbox positions. The live hub skips a missing position as a permanent gap (DEC-37.10, `api/src/pm/live/hub.py`).

## Acceptance criteria
- AC1: The full profile has exactly 350 accounts, 20 teams, 500 projects and 50,000 tasks. 40,000 are project tasks and 10,000 are operational tasks. The largest board has 5,000 tasks. A full-size run loads the profile into PostgreSQL 17. The PR draft records the run time and every row count.
- AC2: The divisor 10 profile has 5,000 tasks (4,000 and 1,000) and a largest board of 500 tasks. Accounts, teams, projects, grants and memberships are the same as the full profile. Every class share of the "Profile" table is exact. A load into PostgreSQL 17 matches these counts.
- AC3: The same seed, reference time, issuer and divisor give the same digest, in memory and in the database after a second load. Another seed gives another digest. The digest covers the workload list too. A pinned digest for seed 46 at divisor 10 guards the generator version.
- AC4: The loaded data passes every constraint and foreign key, because the load uses the real schema. Every timestamp is before the reference time, and each project is older than its tasks. Each task row agrees with its history (ACT-01). Each assignee is eligible (TK-03.P, AC-17).
- AC5: The largest board is one restricted, Active, unarchived project with 4 active teams. Each of the 4 teams has tasks on it. Its tasks are all unarchived, and its Done tasks are inside the KX-05 window of the reference time. Every other project board and every team board is smaller, with and without the older Done cards. This holds at every seed and every divisor.
- AC6: Project boards and team boards have different manual orders for the same tasks. Take every project, team and state with more than one task in a board view. Their order on the project board differs from their order on the team board. The views are the default view, the expanded Done view and all tasks. This includes the largest board. Every board column has unique keys.
- AC7: The denied and restricted paths exist. Restricted projects have no grant, a grant to the retired team only or a grant to a suspended account only. For each of the 30 workload accounts, the expected counts of the generator equal the counts of `visible_projects()` and `visible_tasks()`. Workload viewers `0056`-`0060` read organisation projects only. At every seed, at least two workload Contributors read the largest board and are eligible people of it, so they can write on it.
- AC8: The command `fixture-scale` loads an empty database and exits with `0`. The image entry point dispatches it too. It prints the generator version, the schema revision, the seed, the divisor and the reference time. It also prints the counts, the digest, the run time and the 30 workload lines. It increments the disclosure revision once and writes one `access.changed` event.
- AC9: The command refuses four targets with exit status `1`, a clear message and no write:
  - production
  - the database name `pm_app_dev`, before it connects
  - a schema that is not at the code head, with no Alembic tables, with a missing relation or sequence, or without the `disclosure_revision` row
  - a database that is not empty, in any schema, or busy with another write.
  It exits with `2` for invalid input. While the load runs, an insert into a checked table waits for the commit. The load runs at `READ COMMITTED`, whatever the server default is.
- AC10: `README.md`, `CHANGELOG.md`, `log/changelog-2026-12-12.md`, the test plan and the PR draft describe the packet. The PR draft lists the deferred FIX-02 parts and the docs changes under "Follow-ups".

## Security considerations
- Auth/authz impact:
  - The command writes accounts, memberships and grants. These are access state. So it takes `disclosure_revision` `FOR UPDATE` first, increments it once and writes one `access.changed` event (AC-25 rule 20, DEC-29.4).
  - The accounts have synthetic subjects at the configured issuer. They get access only through a real sign-in at that issuer. No credential, session or token exists.
  - The `operator` image runs the command as the migration role, as the other operator commands do (OI-12).
- Input handling or injection risk:
  - The arguments are a seed, a time and a divisor. `argparse` and explicit checks validate them.
  - The table and column names in the `COPY` statements are constants in the code, composed with `psycopg.sql.Identifier`. No input reaches SQL text.
  - Round 5: every statement with a table or sequence name uses `psycopg.sql.Identifier` and runs on the driver connection. These are `LOCK TABLE`, the emptiness checks, `ALTER SEQUENCE` and `ANALYZE`. SQLAlchemy `text()` reads `\:` in a name as an escaped colon, so it is not used for them.
- Secrets or credential handling: none. The command prints no URL and no password. A database failure prints the error class only.
- Data exposure or privacy impact:
  - Synthetic identities only, with `example.invalid` e-mail addresses (FIX-03 "No real people").
  - The refusals protect production (FIX-03) and the shared development database `pm_app_dev`.
- File system access impact: none.
- Network or external service impact: only the database of `PM_MIGRATION_DATABASE_URL`.
- Dependency or supply-chain impact: none. psycopg and `fractional_indexing` are pinned already.
- Security notes for reviewers/testers:
  - The empty-database check and the load run in one transaction after the `disclosure_revision` lock.
  - The loader writes the protected tables directly, as the access and demo fixtures do. This is the reviewed operator exception of POL-01 (ARCHITECTURE.md 4.5). It imports no table module, so import-linter needs no new exception.
  - The load locks every checked table `IN EXCLUSIVE MODE NOWAIT` until the commit. A sign-in or any other write that starts during the load waits for the commit. Reads go on.
  - A writer that already holds a lock on a checked table makes the command refuse as busy, with no write. So no row of another transaction arrives between the check and the commit.
  - Packet 058: the command loads only after it holds the lock. Without the lock it always refuses, as "not empty" or as busy.

## Edge cases
- A database with only the `disclosure_revision` row and old `outbox` events counts as empty.
- A `dbname` query parameter in the URL that names `pm_app_dev` is refused too.
- A divisor of `100` works: some small projects then have no task, and every class stays.
- A seed of `0` is valid.
- A reference time in another time zone is converted to UTC.
- Account numbers and the workload list do not change with the seed or the divisor.

## Test guidance
- AC1 -> `test_full_profile_counts`, `test_full_size_run` (part of the default run, about 13 seconds)
- AC2 -> `test_scaled_profile_counts`, `test_class_shares_are_exact`, `test_structure_classes`, `test_command_loads_and_prints`
- AC3 -> `test_digest_is_deterministic` (with the pinned digest), `test_digest_changes`, `test_digest_covers_the_workload_list`, `test_reference_time_zone_is_normalised`, `test_database_digest_repeats`
- AC4 -> `test_history_matches_rows`, `test_times_before_reference`, `test_ids_are_uuid7_and_unique`, `test_assignees_are_eligible`, `test_failed_load_writes_nothing`, `test_failure_after_copy_rolls_back`
- AC5 -> `test_largest_board`, `test_largest_board_in_memory`, `test_largest_board_at_every_seed` (seeds 0-49 and 8, divisors 100 and 10), `test_largest_board_has_every_home_team`
- AC6 -> `test_board_orders_differ` (three views), `test_board_orders_differ_at_every_seed` (three views, seeds 0-49 and 46, divisors 100 and 10)
- AC7 -> `test_denied_paths_exist`, `test_workload_accounts`, `test_expected_counts_match_selectors`, `test_denied_paths_at_every_seed`, `test_workload_writers_on_largest_board_at_every_seed`, `test_workload_writers_on_largest_board` (seed 48)
- AC8 -> `test_command_loads_and_prints` (all 30 workload lines), `tests/test_entrypoint.py` (`test_operator_commands[fixture-scale]`, `test_every_operator_command_is_dispatched`)
- AC9 -> `test_command_refuses_production`, `test_command_refuses_dev_database`, `test_refuse_dev_database`, `test_command_refuses_non_empty`, `test_command_refuses_one_login_request`, `test_command_refuses_old_schema`, `test_command_refuses_other_schema`, `test_load_blocks_concurrent_insert`, `test_command_refuses_busy_database`, `test_command_refuses_wrong_schema` (7 cases), `test_load_runs_at_read_committed`, `test_revision_row_deleted_while_load_waits`, `test_command_checks_names_with_colons`, `test_command_rejects_invalid_input` and the argument tests
- AC10 -> review of the documents and `validate_pr.py`

## Decision log
- 2026-12-12: The divisor divides only the task volumes. Accounts, teams, projects and grants keep their full size. So the access paths, the 30 workload accounts and the ratio of the largest board to the team boards stay the same in tests. The brief names 1/100 as an example. The tests use 1/10, so most projects have tasks. At 1/10, 5 to 21 projects have no task, by seed.
- 2026-12-12: The generator compares the schema with the code head, not with a constant. A later migration that adds a column with a default keeps the generator working. A migration that breaks it fails the scale tests.
- 2026-12-12: The load follows the `dev-seed` transaction pattern. It increments the disclosure revision once, because it writes access state.
- 2026-12-12: The full-size run takes about 13 seconds in the tests, so it is part of the default `make test`. The brief allows this below 60 seconds.
- 2026-12-12: The first `make test` run found that the image entry point dispatches only listed operator commands (`test_every_operator_command_is_dispatched`). The packet adds `fixture-scale` there.
- 2026-12-12 (round 2, Codex finding 3): with seed 8 at divisor 100, a team board had 52 cards and the largest board 50. The placement now caps every other project board and every team board at the largest board size minus one. The cap counts every task, archived and older Done tasks included. A full board is drawn again by the seed.
- 2026-12-12 (round 2, Codex finding 4): with seed 48, no workload Contributor read the largest board. The generator now adds user grants on the largest board for workload Contributors until two read it. The 30-account list and the 10/20 split do not change.
- 2026-12-12 (round 2, Codex findings 1 and 2): the empty check covers every schema and locks the tables until the commit. The sequences and `ANALYZE` are part of the load transaction.
- 2026-12-12 (round 2): the generated rows changed, so the generator version is 2 and the pinned digest is new (FIX-03).
- 2026-12-12 (round 3, Codex findings 1-4): four fixes.
  - `NOWAIT` with a busy refusal
  - the schema checks before the first lock
  - one task on each home team of the largest board
  - the inversion inside each board view. The generated rows changed again, so the generator version is 3.
- 2026-12-12: The first test run found one Blocked column of the largest board where the shuffle kept the team board order (4 tasks). The generator now swaps two tasks in that case, so AC6 holds for every seed.
- 2026-12-12 (round 4, Codex findings 2-4 of round 3): three fixes.
  - The load sets `READ COMMITTED` on its connection.
  - The preflight refuses a database without the one `disclosure_revision` row. Before, the load exited with `0` and changed no access state.
  - The preflight checks `outbox_pos` too.
- 2026-12-12 (round 4): Codex finding 1 of round 3 (the `FOR UPDATE` wait) does not change. Every other writer takes `disclosure_revision` first too (DEC-29.4), so the wait cannot deadlock.
- 2026-12-12 (round 4, David): the 30 workload accounts are 20 Contributors and 10 Portfolio viewers. At seed 46 the rows stay the same, so the digest now covers the workload list too. The generator version is 4.
- 2026-12-12 (round 5, Codex): four fixes. The generated rows and the digest do not change, so the generator version stays 4.
  - The `FOR UPDATE` lock of `disclosure_revision` is the row check. The count before the lock is removed.
  - Every statement with a table or sequence name uses `psycopg.sql.Identifier`.
  - The command test checks all 30 workload lines.
  - A failure after `COPY` can leave a gap in `outbox_pos`. The spec now says so.
