# Lock-order tests for board column and task rows (N-002)

**Spec file:** `docs/specs/035-lock-order-tests.md`  
**Spec slug:** lock-order-tests  
**Status:** Done. The fix packet of PM-40 A owns the assignee add order (David, PM-44 A, 2026-12-10). Packet 041 closes it  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-09

## Problem statement
- N-002 is a High finding of the review re-check. DEC-30.1 (C) puts it in GATE-I2. DEC-29.4 (C) decides it: one lock order and no lock upgrades.
- The order (ARCHITECTURE.md 4.5, C):
  1. the `disclosure_revision` row
  2. project rows, in ID order
  3. board column locks, in key order
  4. task rows, in ID order
  5. other rows, in ID order within each table
  6. the outbox lock.
- DEC-37.13 (C, revised by DEC-45) deferred the N-002 evidence for column and task rows. Main had no column or task locks then. The replacement gate is Increment 2 acceptance, for the lock-order tests for column and task rows.
- Packet 017 added the column and task row locks. Packet 036 made a responsible-team change an access change (spec 025, section d3). Packet 026 added the outbox lock.
- The existing lock-order tests cover the helper (`test_protected_write.py`, packet 008) and the operator commands (`test_operator_access.py`, packet 038). No test records the locks of the task writes.
- Goal: tests on real PostgreSQL for every write that locks a board column or a task row. They prove the DEC-29.4 order and the absence of upgrades.
- Expected outcome: the N-002 Increment 2 evidence. No application code changes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| N-002 | C (DEC-30.1) | 06-delivery-and-acceptance.md, GATE-I2 | The Increment 2 evidence: lock-order tests for board column and task rows |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | Tests prove the order of every listed write path and the absence of lock upgrades |
| DEC-37.13 (N-002 row) | C, revised by DEC-45 | 07-decision-register.md | Delivers the replacement gate "the lock-order tests for column and task rows" |
| DEC-45.15 | C | 07-decision-register.md, spec 025 Decision 15 | The AT-106 scenarios stay with the increments of their features |
| AC-28 | C (DEC-37.3) | 03-access-control.md, section 2.8 | Tests prove that a team change and a move of the same task are ordered in both orders |
| AC-25 rule 20 (team change) | C | 03-access-control.md, section 2.4 | Tests prove the lock order of the team change of packet 036. The behaviour does not change |
| DEC-45.16 | C | 07-decision-register.md | The team change takes `disclosure_revision` `FOR UPDATE` first. The tests check it |

AT mapping:
- AT-106 (C, AC-28): this packet adds the lock-order evidence only. By DEC-45.15, each AT-106 scenario is a gate of the increment that delivers its feature:
  - the project-link move: no increment yet (AC-15 has no packet)
  - the bulk team change (BK-01): Increment 3 acceptance
  - the owner-only RAG change: Increment 4 acceptance.

## Scope
In scope:
- A lock recorder on real PostgreSQL that reports the locks of each transaction in order, with their modes.
- One test for each write path that locks a board column or a task row. Each test compares the recorded locks with the exact list in "Write paths".
- Tests for the team change of spec 025, section d3.
- Concurrency tests with barriers or holds, not sleeps. Two writes run in opposite request order on the same column and task.
- Adversarial tests that prove the recorder fails on a wrong order, on an upgrade and on a statement with no fixed lock order.
- An inventory test of every statement in `api/src/pm` that locks a column or a task row.
- Move `_assert_lock_order` from `test_operator_access.py` into the new support module, so both tests use one helper.

Out of scope / non-goals:
- Application code changes. A test that finds a break reports it under "Questions for David".
- Migrations, the live hub, the outbox, web code.
- The AT-106 scenarios (DEC-45.15).
- Documents under `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. "Follow-ups" lists them.

## Assumptions
- The tests run on PostgreSQL 17 in testcontainers, like the other database tests.
- The `postgres:17.12` test image has the contrib extension `pgrowlocks`. The container superuser can create it.
- A write path is a protected write through `run_protected_write()`, or an operator command. The packet 018 inventory test proves that every unsafe route uses the helper.

## Write paths
Every write path that locks a board column or a task row. "Step" is the DEC-29.4 step. FOR KEY SHARE locks come from foreign key checks. The outbox lock comes last in every path with an event.

| Path | Entry function | Locks in order | Tests |
|---|---|---|---|
| Create | `create_task()` in `tasks/service.py` | 1. `disclosure_revision` `FOR SHARE`<br>2. the project `FOR SHARE` (project task only)<br>3. the To Do column of the team board and of the project board, in key order<br>4. none: the new task row is a new row<br>5. the team and the actor `user` row, `FOR KEY SHARE`<br>6. the outbox lock | `test_create_project_task`, `test_create_operational_task` |
| Move | `move_task()` in `tasks/service.py` | 1. `FOR SHARE`<br>2. the project `FOR SHARE`<br>3. the old and the new column on both boards, in key order (4 locks for a project task)<br>4. the task `FOR NO KEY UPDATE`<br>5. the actor `user` row `FOR KEY SHARE`<br>6. the outbox lock | `test_move`, `test_opposite_moves_across_two_columns`, `test_move_against_team_change` |
| Move out of Done | `move_task()` | As "Move", and at step 5 the team row `FOR SHARE` before the `user` row (packet 023) | `test_move_out_of_done` |
| Reorder | `reorder_task()` in `tasks/reorder.py` | 1. `FOR SHARE`<br>2. the project `FOR SHARE`<br>3. the named column of the named board<br>4. the moved task and every task of the named column, `FOR NO KEY UPDATE`, in one statement with `ORDER BY id`<br>6. the outbox lock | `test_reorder` (both boards), `test_reorder_against_move_on_one_column` |
| Reorder of an operational task on the project board | `reorder_task()`, `board` `project`, a task with no project | 1. `FOR SHARE`<br>4. the task `FOR NO KEY UPDATE`, in the same one-row statement<br>Then a `409` (`ReorderConflictError`) and a rollback. No project, column or outbox lock | `test_reorder_operational_on_project_board` |
| Reorder in a stale column | `reorder_task()`, a valid named column that the target card left | 1. `FOR SHARE`<br>2. the project `FOR SHARE`<br>3. the named column<br>4. the target and every card of the named column, `FOR NO KEY UPDATE`, in one ascending `ORDER BY id` statement<br>Then a `409` (`ReorderConflictError`) and a rollback. No outbox lock (David, PM-44 A, 2026-12-10) | `test_reorder_stale_column` |
| Reorder with a respace | `reorder_task()`, a neighbour with an equal key | As "Reorder". The respace UPDATE rewrites rows that the step 4 statement already holds, also an unreadable card of the column | `test_reorder_respace` |
| Reorder with a rank repair | `reorder_task()`, a key longer than 64 characters in the column | As "Reorder". The repair UPDATE rewrites every key of the column. The step 4 statement already holds every row, also an unreadable card | `test_reorder_repair` |
| Text edit | `update_task()` in `tasks/edit.py`, no other team | 1. `FOR SHARE`<br>2. the project `FOR SHARE`<br>4. the task `FOR NO KEY UPDATE`<br>5. the actor `user` row<br>6. the outbox lock | `test_text_edit` |
| Team change | `update_task()`, another team | First attempt: 1. `FOR SHARE`, then a rollback before any other lock.<br>Second attempt:<br>1. `FOR UPDATE`<br>2. the project `FOR SHARE` (project task only)<br>3. the four columns of the new team board, in key order<br>4. the task `FOR NO KEY UPDATE`<br>5. the new team and the actor `user` row, `FOR KEY SHARE`<br>6. the outbox lock.<br>The increment of `disclosure_revision` takes no new lock. | `test_team_change` (project and operational task), `test_move_against_team_change` |
| Assignee add | `add_assignee()` in `tasks/assignees.py` | 1. `FOR SHARE`<br>2. the project `FOR SHARE`<br>4. the task `FOR NO KEY UPDATE`<br>5. the actor and the assignee `user` rows, `FOR KEY SHARE`, in one statement with no fixed order. Known gap ("Known gap: assignee add")<br>6. the outbox lock<br>Packet 041 closes the gap. Spec 041 holds the new lock list | `test_assignee_add` (`xfail(strict=True)`), `test_assignee_add_known_gap`. Packet 041 removes the mark and the second test |
| Assignee remove | `remove_assignee()` | 1. `FOR SHARE`<br>2. the project `FOR SHARE`<br>4. the task `FOR NO KEY UPDATE`<br>5. the `task_assignment` row (the DELETE), then the actor `user` row<br>6. the outbox lock | `test_assignee_remove` |
| `dev-seed` | `dev_seed()` in `operator/access_change.py` | Spec 038, "Lock order (DEC-29.4)". The demo column locks and the demo task inserts | Packet 038: `test_operator_lock_order`, `test_dev_seed_restore_lock_order` |

Paths left out, and why:
- `dev-seed`: packet 038 tests already record its locks with the same step rules. This packet lists it and does not test it again.
- Team retirement (`teams/service.py`): it counts the outstanding tasks of the team. It locks no task row and no column.
- Project, team, membership and user writes: they lock no task row and no column.
- Reads (boards, task detail, My tasks, search): they take no row lock and no column lock.
- The purges of the outbox, the sessions and the notifications: they lock no task row and no column. A DELETE of a row that references a task takes no lock on the task row.

## Proposed behavior / API
### Public interface
- No application interface changes.
- New test support module `api/tests/lock_support.py`:
  - `LockRecorder` and `recording(observer, *engines)`: record the locks of each transaction of the watched engines.
  - `Transaction`: the locks of one transaction in order, the upgrades, the statements with no fixed lock order, and the end (`commit` or `rollback`).
  - `assert_lock_order(locks)`: moved from `test_operator_access.py`, unchanged.
  - `assert_dec_29_4(transaction)`: the order, no upgrade, and no statement with no fixed order.
- New tests:
  - `api/tests/test_lock_order_board.py`: one test for each write path, and the recorder adversarial tests.
  - `api/tests/test_lock_order_concurrency.py`: the opposing writes.
  - `api/tests/test_lock_inventory.py`: the inventory of lock statements.

### How the recorder works
- It listens to the SQLAlchemy events `begin`, `after_cursor_execute`, `commit` and `rollback` of the watched engine.
- After each statement, a second connection (the container superuser) runs `pgrowlocks` on every table of the schema. It keeps the row locks of the backend of the statement, with their modes.
- A row lock that is new, or stronger than before, is a lock of that statement. A stronger mode on a held row is an upgrade.
- The strength order is `For Key Share`, `For Share`, `For No Key Update` (and `No Key Update`), `For Update` (and `Update`).
- The column and outbox locks are `pg_advisory_xact_lock(key)` statements. The recorder takes their keys from the bound parameters. The outbox key is step 6. Every other key is step 3.
- One statement can lock several rows. PostgreSQL locks them in the order of the top-level `ORDER BY`.
- Round 2 (Codex finding 2): a multi-row lock has a fixed ascending ID order only in one form. The statement ends with `ORDER BY <table>.id`, optionally `ASC`, directly before its `FOR` clause.
- The recorder reports a statement as having no fixed order when it newly locks either of these:
  - two or more rows of one table, without that form. `DESC`, another leading sort key and a sort inside a subquery do not count.
  - rows at two or more steps.
- Implicit locks count. An UPDATE locks its row. A foreign key check locks the referenced row `FOR KEY SHARE`.
- The second connection cannot see a row that the transaction inserted. The recorder does not report locks on such a row. No other transaction can see that row, so none can wait for it.
- `pgrowlocks` exists only while a test that needs it runs. The fixture creates the extension and drops it after the test.

### Concurrency tests
- `run_protected_write()` retries a deadlock (SQLSTATE `40P01`) and a lock timeout silently. A spy on its retry check records the SQLSTATE of every database error. Each test asserts an empty list.
- A barrier (`asyncio.Barrier`) or a hold (`asyncio.Event`) makes the two writes overlap. There are no sleeps. `_wait_for_any_lock_wait()` reads `pg_stat_activity` to see that the second write waits for a lock.
- Round 2 (Codex finding 5): the barrier tests start the first write and wait until it waits at the barrier. Only then do they start the second write. Each test asserts the arrival order at the barrier.
- Each test runs in both request orders. The final state must be the serial result of one order.

### Inventory test
- The test parses every module of `api/src/pm` with `ast` and lists each call that takes a column or task row lock. It uses no text match on source lines.
- It finds these calls:
  - `pg_advisory*` functions, and SQL text arguments that name one
  - `.with_for_update()`, on any table
  - `task.update()`, `task.insert()` and `task.delete()`, also in the form `update(task)`
  - calls of the helpers `lock_columns()`, `lock_task_rows()` and `_lock_task()`
  - inserts into a table with a foreign key to `task`. The test reads these tables from the metadata.
- Each site must be in the list `SITES`, with its write paths. Each path names its tests, and the test checks that they exist.
- A docstring that names a lock function is not a site.
- Limits:
  - The list holds the direct call sites, not every caller of a caller. The runtime tests cover the callers.
  - The insert check finds `insert(name)` and `name.insert()` where `name` is the table name. Every table module of `api/src/pm` uses this convention.
  - A new site that only changes a name also fails the test. This is intended: a reviewer then checks the spec table.
  - The scan is best effort (David, PM-40 A, 2026-12-10). "Open risks" names two patterns that it misses.

## Acceptance criteria
- AC1: This spec lists every write path that locks a board column or a task row, with its locks in order and its tests. It names every path that it leaves out, with the reason.
- AC2: For each write path in "Write paths" except the assignee add, a test on PostgreSQL 17 records the locks of the write transaction. The locks equal the list of the spec, in order, with the first mode of every lock. They follow the DEC-29.4 steps, with ID or key order inside each step and table. No row is locked again in a stronger mode. Every statement that locks several rows has a fixed ascending ID order. The reorder cases include a respace and a rank repair, each with an unreadable card in the team column.
  - The reorder cases also include an operational task on the project board. It locks the revision and the task row, answers `409` and rolls back.
  - The reorder cases also include a stale column. The reorder locks the named column, the target and every card of that column, then answers `409` and rolls back (David, PM-44 A, 2026-12-10).
  - Revised by David, PM-43 A, 2026-12-10: AC2 leaves out the assignee add. The fix packet of PM-40 A owns that criterion (David, PM-44 A, 2026-12-10).
- AC3: The team change rolls back its shared attempt after the `disclosure_revision` `FOR SHARE` lock alone. Its second attempt takes `disclosure_revision` `FOR UPDATE` first. Then it takes the project, the four columns of the new team board and the task row, in that order. The increment takes no new lock and upgrades nothing.
- AC4: The recorder fails a transaction with a project row after a task row. It fails task rows in falling ID order and a column lock after a task row. It fails `FOR SHARE` followed by an UPDATE of the same row, on `disclosure_revision` and on `task`. It fails one statement that locks two task rows without a top-level ascending `ORDER BY` on the ID alone. The failing forms are no sort, `DESC`, another leading key and a sort inside a subquery. It passes the ascending form.
- AC5: At least two concurrency tests with barriers run two writes in both request orders on the same column and task rows. One test runs two moves in opposite directions across the same two columns. One test runs a reorder and a move on the same column. The second write starts only after the first one waits at the barrier, and the test asserts the arrival order. Each write finishes, no database error reaches the retry check, and the final board columns equal the serial result. An adversarial test proves that the same barrier with two column locks in opposite order gives a deadlock error.
- AC6: A move and a team change of the same task run in both orders. The first write holds its locks up to the task row. The second waits for a lock, then runs. No database error reaches the retry check. Team change first: the move gets a revision conflict, and the task stays in To Do on the new team. Move first: both succeed.
- AC7: An inventory test scans the syntax tree of `api/src/pm` for these call forms:
  - a `pg_advisory*` function, or an SQL text argument that names one
  - `.with_for_update()`
  - `task.update()`, `task.insert()` and `task.delete()`, also as `update(task)`
  - a call of `lock_columns()`, `lock_task_rows()` or `_lock_task()`
  - an insert into a table with a foreign key to `task`.
  - Each (module, function, form) site that it finds must be in its list, with its write paths and tests. A new site fails the test.
  - An adversarial test proves that the scan finds a new `.with_for_update()` and an advisory lock in SQL text. It also finds a task delete and a task child insert.
  - AC7 does not cover two limits (David, PM-40 A). The first is a second call of the same form in a listed function. The second is a row lock in SQL text.
- AC8: No application code, migration or web file changes. `CHANGELOG.md`, `log/changelog-2026-12-09.md`, `log/changelog-2026-12-10.md`, the test plan and the PR draft describe the packet. The PR draft states where the AT-106 scenarios go and lists the docs sync under "Follow-ups".

## Security considerations
- Auth/authz impact: none. No application code changes. The tests check the order that protects AC-28 authority.
- Input handling or injection risk: none. The recorder builds its query from table and column names that PostgreSQL returns, quoted with `quote_ident`. It runs in tests only.
- Secrets or credential handling: none. The tests use the throwaway container credentials of `conftest.py`.
- Data exposure or privacy impact: none. The tests use synthetic data in a throwaway container.
- File system access impact: none.
- Network or external service impact: none. The tests use the testcontainers PostgreSQL only.
- Dependency or supply-chain impact: none. `pgrowlocks` is a contrib extension of the pinned PostgreSQL test image. No new package.
- Security notes for reviewers/testers: the `pgrowlocks` extension needs superuser rights. Only the test container superuser creates it, and the fixture drops it after each test. The application never uses it.

## Edge cases
- A transaction that locks a row again in the same mode or a weaker mode takes no new lock. The recorder reports nothing.
- An UPDATE of a row held `FOR UPDATE` or `FOR NO KEY UPDATE` is not an upgrade. The `disclosure_revision` increment of an access change is this case.
- A foreign key check on a row that the transaction already holds in a stronger mode takes no new lock.
- A row that the transaction inserted is not visible to the recorder (see "How the recorder works").
- The team change of an operational task has no project lock. The test runs both kinds.
- The reorder locks every task row of the named column, also rows that the actor cannot read. `test_reorder_respace` and `test_reorder_repair` put an unreadable card in the team column, and the rank write changes its key. A lock query that skipped the card fails: the card is then first locked by the UPDATE, with mode `No Key Update`.

## Test guidance
- AC1 -> review of "Write paths", `test_every_path_has_tests`
- AC2 -> `test_create_project_task`, `test_create_operational_task`, `test_move`, `test_move_out_of_done`, `test_reorder` (2 boards), `test_reorder_operational_on_project_board`, `test_reorder_stale_column`, `test_reorder_respace`, `test_reorder_repair`, `test_text_edit`, `test_assignee_remove`. Each compares the full lock records with their modes
- AC3 -> `test_team_change` (project and operational task)
- AC4 -> `test_recorder_fails_on_project_after_task`, `test_recorder_fails_on_key_order`, `test_recorder_fails_on_upgrade` (2 cases), `test_recorder_requires_ascending_id_sort` (4 reported forms, 1 good form)
- AC5 -> `test_opposite_moves_across_two_columns` (2 orders), `test_reorder_against_move_on_one_column` (2 orders), `test_adversarial_opposite_column_order_deadlocks`
- AC6 -> `test_move_against_team_change` (2 orders)
- AC7 -> `test_every_lock_site_is_listed`, `test_every_path_has_tests`, `test_adversarial_new_sites_found`
- AC8 -> review of the diff, `CHANGELOG.md`, the log entries and the PR draft

## Known gap: assignee add
- Closed by packet 041 (`docs/specs/041-assignee-user-lock-order.md`). The add now locks both `user` rows in ID order before the insert. The text below records the state of packet 035.
- Decision: David, PM-40 A, 2026-12-10. Packet 035 stays test-only. A separate small fix packet closes the gap.
- Decision: David, PM-43 A, 2026-12-10. AC2 leaves out the assignee add.
- Decision: David, PM-44 A, 2026-12-10. The assignee add order is not an acceptance criterion of packet 035. "Follow-ups" names it for the fix packet.
- Packet 035 keeps `test_assignee_add`, the full check, as `xfail(strict=True)`, and the documented test `test_assignee_add_known_gap`.
- Evidence: `test_assignee_add` and `test_assignee_add_known_gap`. The `INSERT INTO task_assignment` checks two foreign keys to `user`: `user_id` (the assignee) and `created_by` (the actor).
- PostgreSQL runs the checks in constraint trigger order. Each check takes `FOR KEY SHARE` on its row. So the two `user` rows are not locked in ID order.
- ARCHITECTURE.md 4.5 (C) says "in ID order within each table" for step 5.
- Risk today: low. `FOR KEY SHARE` conflicts only with `FOR UPDATE`, a key change and a DELETE. No code deletes a `user` row.
  - Only `lock_profiles()` takes `user` rows `FOR UPDATE`. Only the operator commands call it, and they hold `disclosure_revision` `FOR UPDATE` first. So they never run beside an assignee add.
  - The sign-in upsert, the role change and the suspension change no key column. They take `FOR NO KEY UPDATE`, which does not conflict with `FOR KEY SHARE`.
- The tests:
  - `test_assignee_add` runs the full DEC-29.4 check. It is `xfail(strict=True)` with the reason "known gap, PM-40 A, separate fix packet". When the fix lands, the test passes, so the strict mark fails the run until somebody removes it.
  - `test_assignee_add_known_gap` states the current behaviour. Steps 1 to 4 hold, and nothing is upgraded. The two `user` rows come from the one `task_assignment` insert, with no claimed order.

## Open risks
- The recorder sees the locks after each statement. It cannot see the order inside one statement. It reports a statement with no fixed order instead.
- The concurrency tests prove the absence of a deadlock for their interleavings only. The lock order is the general argument. The per-path tests prove it.
- The inventory finds direct call sites only. A new caller of an existing helper does not fail it. The runtime tests of each path cover the callers.
- The assignee add locks two `user` rows outside ID order, against ARCHITECTURE.md 4.5, step 5. The fix packet of PM-40 A owns its criterion (David, PM-44 A, 2026-12-10). Packet 041 closes it.
- The suffix check of the recorder is best effort (Codex finding 3, round 3). A trailing SQL comment with `ORDER BY <table>.id FOR ...` can fool it. No statement of `api/src/pm` has such a comment.
- The service concurrency tests release both writes at the barrier before the first contested lock (Codex finding 5, round 3). So a run can pass without real contention at the column lock. The per-path order tests still prove the order. The adversarial deadlock test proves that the barrier can create contention.
- The static inventory is best effort (David, PM-40 A, 2026-12-10). Codex found two patterns that it misses:
  - a second lock call of the same kind in a function that the list already holds. The scan keeps one entry for each function and kind.
  - a row lock in SQL text, for example `text("SELECT ... FOR UPDATE")`. The scan finds advisory locks in SQL text, but not `FOR` clauses.
- The `dev-seed` lock tests of packet 038 keep only the first lock of each row. They assert no modes (Codex finding 3, round 4). So an upgrade on an existing fixture row can pass them (David, PM-44 A, 2026-12-10). Packet 041 closes it with recorder tests.
- The suffix check and the concurrency hold stay open risks, as above (Codex findings 4 and 5, round 4, David, PM-44 A, 2026-12-10).

- Round 4 review findings 1, 3, 4 and 5 are open risks (David, PM-45 A, 2026-12-10):
  - Finding 1: the inventory does not list the operational move and the move to the current state. Their lock sequences have no recorder test.
  - Finding 3: `writes()` drops a transaction whose first lock is not in step 1. A separate preflight transaction would not be checked.
  - Finding 4: the reorder tests compare a flat lock list. They do not prove that one statement locks the target and the column rows.
  - Finding 5: the inventory misses a module-qualified helper call such as `ranks.lock_columns(...)`.

## Follow-ups
- Next docs sync: record the N-002 Increment 2 evidence in 06-delivery-and-acceptance (GATE-I2 evidence) and in 07-decision-register (DEC-37.13, N-002 row). Also update `docs/reviews/gate-i2-evidence.md`.
- The AT-106 scenarios stay with their features (DEC-45.15):
  - the project-link move: no increment yet
  - the bulk team change (BK-01): Increment 3
  - the owner-only RAG change: Increment 4.
- The fix packet for the assignee add (PM-40 A) owns this criterion. The assignee add locks the actor and assignee `user` rows in ascending ID order.
  - Decision: David, PM-44 A, 2026-12-10.
  - Before the `task_assignment` insert, the fix locks the actor and the assignee `user` rows `FOR KEY SHARE` in one statement with `ORDER BY id`.
  - It removes the `xfail` mark of `test_assignee_add`.
  - Done in packet 041.
- The same fix packet runs the `dev-seed` lock order through `LockRecorder`, with the modes and the upgrade check. Source: Codex finding 3, round 4 (David, PM-44 A, 2026-12-10). Done in packet 041.
- A hold at the first contested lock for the service concurrency tests. The first write then holds the column lock while the second write waits for it.
- ARCHITECTURE.md 4.5: possibly name the foreign key checks as step 5 locks.

## Decision log
- 2026-12-09: the recorder reads row locks from PostgreSQL (`pgrowlocks`) after each statement, not from the SQL text. Reason: it also sees implicit locks (UPDATE and foreign key checks) and the real modes, so it can report upgrades. The packet 038 replay of the statement cannot.
- 2026-12-09: the tests call the services directly on the runtime role. Reason: the HTTP layer adds session transactions with no column or task lock. The packet 018 inventory proves that every unsafe route uses the write helper.
- 2026-12-09: the inventory uses the syntax tree, not a text match. Reason: a text match also finds comments and docstrings. Renamed functions still fail the test, which is intended.
- 2026-12-09: `_assert_lock_order` moves to `lock_support.py`. Reason: two test files need it. The hold and lock-wait helpers stay where they are. Other test files already import them from there.
- 2026-12-09: the assignee add order gap goes to "Questions for David". Reason: the brief allows no application change. The risk today is low.
- 2026-12-10: David decided PM-40 A. The packet stays test-only, AC2 stays open, and a separate packet fixes the assignee add. The full check of that path is `xfail(strict=True)`.
- 2026-12-10: the recorder accepts a multi-row lock only with a top-level ascending sort on the ID alone (Codex finding 2). Reason: a `DESC` sort or a sort in a subquery passed the old check, and the recorder then sorted the keys itself.
- 2026-12-10: the static inventory stays best effort (PM-40 A). The two missed patterns are open risks.
- 2026-12-10: David decided PM-43 A. AC2 covers every listed path except the assignee add, and the tests prove it. AC9 holds the assignee add and moves to the fix packet.
- 2026-12-10: every per-path test compares the full lock records with modes (Codex finding 4). AC7 names only the forms that the scan detects (Codex finding 6).
- 2026-12-10: David decided PM-44 A. AC9 leaves the acceptance criteria. Its text moves to "Follow-ups" for the fix packet. The validator passes without a change.
- 2026-12-10: a reorder in a stale column is a listed path (Codex finding 2, round 4). Its test proves that the target row is locked before the `409`.
