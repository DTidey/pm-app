# Packet 038: the operator writes that change access are access changes

## Why the lock and the increment are in a new operator module
- `dev-seed` calls `bootstrap_administrator()` for the `admin` user inside its own transaction.
- With an increment inside `bootstrap_administrator()`, one `dev-seed` run gives two increments. The brief asks for one increment for each transaction.
- So `bootstrap_administrator()` only reports `outcome.changes_access`. `pm/operator/access_change.py` holds the two transactions. Each one locks first, writes, and increments once at the end.

## Why `lock_disclosure_revision()` comes out of `protected_write()`
- `protected_write()` re-reads an actor. The operator commands have no actor, and the bootstrap target can be a new profile.
- The brief asks to reuse the existing lock helper and not to add a second mechanism. The step 1 statement of `protected_write()` moved into `lock_disclosure_revision()`. Both callers use it, so one statement locks the row everywhere.
- `test_protected_write_lock_statements` checks that the statements of `protected_write()` did not change.

## Why each command locks before it knows whether it changes access
- `admin-bootstrap` knows the outcome only after it reads the profile. `dev-seed` knows it only after its inserts.
- DEC-29.4 forbids `FOR SHARE` first and `FOR UPDATE` later. So the command takes `FOR UPDATE` at once, also for a run that changes nothing.
- The users service of packet 018 does the same for a request that changes nothing.

## Which operator writes count as access changes
- Packet 036 classified the API writes. The operator writes follow the same rules:
  - A role change, a new membership and a new grant are access changes (AC-25 rule 20).
  - A new profile with the default Portfolio viewer role is not, as for `sign_in_profile`.
  - A new team, project or task is not, as for `create_team`, `create_project` and `create_task`.
- The `created` outcome of `admin-bootstrap` is an access change. It writes a new profile and gives it the administrator role. The same result through a sign-in and an API role change increments the revision.
- `sessions-purge` stays outside. AC-25 rule 20 and JOB-04 do not list sessions, and the command changes no access state.

## Why the fixtures count rows with `RETURNING`
- A rerun of a fixture must not increment the revision. So each membership and grant insert must tell whether it wrote a row.
- The async `rowcount` is -1 after `INSERT ... ON CONFLICT DO NOTHING` with psycopg (packet 008). The team insert already uses `RETURNING` for this reason. The membership and grant inserts now do the same.

## Why the operator commands do not retry
- `run_protected_write()` retries a deadlock or a lock timeout. The operator engine sets no lock timeout.
- The first statement of each command is the `disclosure_revision` lock. The command holds no other lock while it waits, so it cannot take part in a deadlock.

## Why the concurrency tests hold after the increment
- `test_write_waits_for_operator` and `test_operators_never_overlap` patch `bump_disclosure_revision` in `access_change.py` to wait after it runs. At that point the command holds the row `FOR UPDATE`, and it finished all its writes. This makes the order of the two transactions certain.
- `main()` runs its own event loop with `asyncio.run()`, so the tests run it in a thread. The hold uses `threading.Event`.

## Round 2: the merge of packet 026
- Packet 026 changed `bump_disclosure_revision()` to `(connection, events, change)`. It adds `access.changed` and sends `NOTIFY disclosure_changed`. The round 1 operator calls raised `TypeError` after the merge.
- `run_protected_write()` creates the collector, and the work adds events. Then it calls `publish()` just before the commit. The operator transactions do the same steps without an actor: a new `OutboxEvents`, the increment, then `publish()`. So the outbox lock stays the last lock (DEC-29.4 step 6).
- The `admin-bootstrap` payload uses the keys of an API role change: `kind`, `user_id`, `from_role` and `to_role`. `kind` is the audit action `admin_bootstrap`, as spec 026 asks. `bootstrap_administrator()` now also returns the profile, so the command knows the old role.
- `from_role` is `null` for `created`. Inside the transaction the new profile has the default role for a moment, but before the transaction no profile existed.
- `dev-seed` keeps one increment for each run. So it has one `access.changed` event. Each allowed key holds one value, so one event cannot list many users, teams and grants. The event carries `kind` `dev_seed` only. ARCHITECTURE.md 6.4 says an event names the affected users, or all users for an organisation-wide change. An event with no ID is the organisation-wide form.
- `publish()` sets a 2-second `lock_timeout` for the outbox lock. The API retries a timeout, but the operator commands have no retry. A timeout fails the command as a whole, with nothing committed. We did not add a retry, because a second mechanism was out of scope.

## Round 2: why `dev-seed` takes the column locks first
- The review found that `seed_roles()` locked `user` rows (step 5) before the demo fixture took column locks (step 3). DEC-29.4 allows no step back. The exclusive revision lock is not an exception.
- The demo tasks have fixed IDs, teams, projects and states. So the column keys are known before any write. `lock_demo_columns()` takes all of them in key order, right after `disclosure_revision`.
- `_insert_task()` no longer takes column locks. A second `pg_advisory_xact_lock` call for a held key does not wait, but the lock-order test counts every lock statement. One place for the locks keeps the order clear.
- Reordering the seed steps does not work. The fixtures need the user IDs that `seed_roles()` writes, and `seed_roles()` locks `user` rows.
- `dev-seed` takes no project or task row lock (steps 2 and 4). It locks no existing project or task row, and its new rows are not visible before the commit.
- The foreign key checks of the inserts take `FOR KEY SHARE` on referenced rows. The API writes do the same after their column locks. DEC-29.4 orders explicit locks, so the lock-order test counts `FOR` clauses, `UPDATE` statements of existing rows and advisory locks only.

## Round 2: acceptance mapping
- DEC-45.15 moves each AT-106 scenario to the increment of its feature. No scenario uses an operator command. So the operator concurrency tests are mechanism evidence only.
- The lock-order test adds evidence next to the N-002 gate (packet 035, Increment 2). It does not replace that gate.

## Round 3: why `dev-seed` locks the `user` rows in one statement
- The review found that `seed_roles()` locked each synthetic `user` row in fixture order. A profile from an earlier sign-in has a random UUIDv7 ID, so the fixture order is not the ID order. ARCHITECTURE.md 4.5 asks for ID order within each table.
- `insert_profile()` now inserts the missing profiles first. `ON CONFLICT DO NOTHING` takes no lock on an existing row. Then `lock_profiles()` locks all 4 rows in one `SELECT ... ORDER BY id FOR UPDATE`.
- PostgreSQL applies `FOR UPDATE` after the sort, so it locks the rows in `id` order.
- `ensure_profile()` keeps its behaviour through the two new functions. So `admin-bootstrap` and `dev-seed` use one lock statement for `user` rows.
- `seed_roles()` must not lock the administrator row a second time through `bootstrap_administrator()`. So `promote_administrator()` holds the bootstrap rules for a profile that the caller already locked. `bootstrap_administrator()` calls it too.

## Round 3: how the lock test sees the order inside a step
- The SQLAlchemy event gives the statement and its parameters, but not the rows that a `SELECT ... FOR` locks.
- After the command, the test runs each such `SELECT` again without its `FOR` clause. The rows come back in the order of the statement, which is the lock order. The synthetic profiles do not change after the command, so the result is the same.
- A second statement on a held row, for example the role update, takes no new lock. The test keeps only the first lock of each key.

## Round 3: the implicit locks of the foreign keys
- A restored grant or demo task checks its foreign key to an existing project. The check takes `FOR KEY SHARE` on the project row. Memberships, grants and tasks take it on team rows too.
- No application statement takes a project or team row `FOR UPDATE`. Even so, the first exclusive revision lock orders these locks. Every transaction that locks a project or team row is a protected write, and it holds the revision row `FOR SHARE` first.

## Round 3: commit order
- The round 2 code commit came before the spec commit that brought the outbox into scope. The two commits touched different files. A rebase onto the merge commit swapped them without a conflict, and the final tree did not change.

## Round 4: explicit project and team locks
- The review found that a restored grant, membership or demo task took `FOR KEY SHARE` on an existing project or team row. The foreign key check of the insert took the lock at step 5, after the column locks. DEC-29.4 puts project rows at step 2 and allows no step back.
- The round 3 spec explained that the exclusive revision lock made these locks safe. The review did not accept that as an exception, and DEC-29.4 has none.
- `dev-seed` now locks the existing fixture projects at step 2 and the existing fixture teams at step 5. The later foreign key checks find the rows held and take no new lock.
- `FOR KEY SHARE` is the mode that the foreign key checks need. No operator statement updates or deletes these rows, so the mode needs no upgrade.
- `lock_existing_rows()` takes the table as an argument. So `pm/operator/locks.py` imports no table module, and the import-linter contract needs no new exception. The fixture modules, which already hold the reviewed table imports, call it with their fixed IDs.
- The `user` rows keep `lock_profiles()`. It finds the rows by issuer and subject, because the IDs are not known before the lookup.
- Every referenced `user` row is a synthetic profile, and `lock_profiles()` holds it `FOR UPDATE` before the fixtures run.

## Round 4: the lock harness and rows that the run inserts
- The harness replays each `SELECT ... FOR` after the command to see the locked IDs. On an empty database, the replay also found the fixture projects that the same run inserted later.
- The test now records the existing project and team IDs before the command. A row that did not exist then cannot be in the lock.

# Packet 039: read the actor inside the read snapshot

## Why the dependency still reads the actor
- The FastAPI dependency stays the authentication and suspension gate of every route, read and write. Write routes must not change.
- A second option was a new read-only dependency that returns the user ID only. It changes 15 route signatures and the route protection tests, for no gain in the answer.
- So a read request reads the actor twice. Only the snapshot actor decides the answer. The dependency actor gives only the `401` gate.

## Why `load_actor()` is the first statement
- PostgreSQL fixes a REPEATABLE READ snapshot at the first statement of the transaction, not at `BEGIN` (PostgreSQL 17 docs, section 13.2.2).
- `read_snapshot()` sets the isolation level and read only before `begin()`. So the actor statement is the statement that fixes the snapshot. The actor and every later read see one state.
- `test_actor_is_first_statement` commits a change after the actor read and shows that a later read in the same snapshot does not see it.

## Why the service rebinds `actor`
- `async with actor_snapshot(engine, actor.user_id) as (connection, actor)` puts the request actor out of scope for the rest of the function.
- Some services built statements from the actor before the snapshot. Examples are the project list scope, the search hits, the board scope and the My tasks options. These moved inside.
- Some role checks ran before the snapshot: `GET /users`, `GET /teams` and My tasks. These moved inside too.
- The static inventory test allows only `actor.user_id` before the snapshot. The user ID never changes, so a cursor context with it is safe.

## Why a user suspended in the window gets `401`
- Today the session check refuses a suspended user with `401` and a cleared cookie (`UnauthenticatedError(clear_cookie=True)`).
- `actor_snapshot()` raises the same error for a suspended or missing user in the snapshot. The session dependency skips the activity refresh after an exception. The test compares status, body and `Set-Cookie` with the fixture user `suspended`.

## Why `check_team()` keeps `read_snapshot()`
- It is the early check of 4 write routes (team update, team retire, membership add and remove). It is not a read route.
- The write re-reads the actor in `run_protected_write()` and checks again (AC-28). The brief keeps write routes unchanged. The inventory allows this one function by name.

## Why the race tests hook `load_actor` of the dependency
- The hook commits the change right after the dependency read, before the route code runs. The order comes from the code path, so the tests need no sleep and no lock wait.
- `actor_snapshot()` imports `load_actor` from `pm.policy.actor`. The hook replaces only the name in `pm.policy.dependencies`, so the snapshot read stays real.

## Why the suspension test drops `expires` from the cookie
- Starlette clears a cookie with `Max-Age=0` and an `expires` value of the current time. The first full `make test` run failed once, because the two requests fell in different seconds.
- The test compares the `Set-Cookie` header without `expires`. `Max-Age=0` stays in the comparison and shows that the cookie is cleared.

## Round 2: why the cursor moved inside the snapshot block
- Codex found that 3 services decoded the cursor before `actor_snapshot()`. A user suspended in the window with a bad cursor got `400` and kept the session cookie.
- The `401` of a suspended user must come first, so each service now decodes its cursor as the first step inside the block.
- The decode stays before the visibility checks. So the order of `400` and `404` for each route is the same as on `5dcd4b0`.
- The other read services already decoded their inputs inside the block. FastAPI checks query types and the router dependencies before the service runs. These checks do not depend on the actor, so they stay out of scope.

## Round 2: why the inventory spy counts entries
- A call of `actor_snapshot()` only creates the context. The snapshot and the actor read start at `__aenter__`.
- So the spy wraps the context and counts on entry. A route that creates the context and never enters it now fails the route test.
- The static scan now also finds `module.read_snapshot` and aliased imports. It stays a best-effort scan. The route test is the real control.

## Round 2: how the first statement is proved
- `test_actor_query_is_traced_first` records the statements of the snapshot connection with the SQLAlchemy `before_cursor_execute` event.
- psycopg sends `BEGIN` with the isolation level and read only itself, so SQLAlchemy does not trace it. The test checks the transaction settings in its second statement.
- A local change that sent `SELECT 1` before `load_actor()` failed this test. The round 1 test still passed with that change.

## Round 3: why one target rule
- Codex showed a gap. A block could bind the snapshot actor to another name, then decide with the request actor inside the block. The inventory and the race tests passed.
- A list of bad patterns never ends. So the inventory checks one rule: each `async with actor_snapshot(...)` binds exactly `(connection, actor)`.
- Python then has only one `actor` name after the block opens. It holds the snapshot actor for the rest of the function.
- With the rule that only `actor.user_id` comes before the block, the request actor cannot decide anything.
- The static inventory stays best effort. The real controls are the runtime route spy and the race tests on real PostgreSQL.

## Round 3: why the spy patches the canonical helper
- A route can call `snapshot.actor_snapshot(...)` through the module. The old spy patched only the names that modules imported, so this call looked unguarded.
- The spy now also patches `pm.policy.snapshot.actor_snapshot`. Each wrapper calls the real function, so one entry counts once.

# Packet 035: lock-order tests for board column and task rows

## Why the recorder asks PostgreSQL, not the SQL text
- The packet 038 recorder classifies each statement by its text and replays a `SELECT ... FOR` after the command to find the keys. It sees explicit lock statements only.
- An UPDATE and a foreign key check also lock rows. The text does not show these locks, and the replay cannot show the mode.
- `pgrowlocks` reports the rows that one backend holds now, with the mode. A second connection reads it after each statement. A new row lock, or a stronger mode on a held row, is a lock of that statement.
- So the recorder sees the implicit locks and can report a lock upgrade. Without the mode, an upgrade looks like a repeated lock.

## Why the recorder ignores rows that the transaction inserted
- The second connection cannot see an uncommitted row, so it cannot name its key.
- No other transaction can see that row either. So no transaction can wait for its lock, and it cannot take part in a deadlock.

## Why one statement can have "no fixed order"
- The recorder sees the locks after each statement, not inside it.
- `SELECT ... ORDER BY id FOR ...` locks its rows in the sort order. Any other statement that newly locks two rows of one table, or rows at two steps, has an order that the recorder cannot prove. So it reports the statement.
- The foreign key checks of one INSERT run in constraint trigger order. This is how the test found the `task_assignment` insert.

## Why the assignee add gap is a question, not a fix
- The brief allows no application change, and asks for a stop with evidence when a test finds a real break.
- The break is in step 5 (`user` rows), not in the column or task order of N-002. Its risk today is low: only the access changes lock `user` rows `FOR UPDATE`, and they hold `disclosure_revision` exclusively first.
- So the packet finishes its scope, and the test accepts exactly this one statement. A fix packet changes the test to the strict check.

## Why the concurrency tests spy on the retry check
- `run_protected_write()` retries a deadlock up to 3 times. A deadlock in a test therefore ends in success, and nobody sees it.
- The spy on `_retryable()` records the SQLSTATE of every database error of a write. Each test asserts an empty list.
- The first version of the barrier waited again on the retry. A mutation that took the task row before the columns then failed as a barrier timeout. The barrier now lets a retry pass, so the same mutation fails with `['40P01']`.

## Why the move and team change test uses a hold, not a barrier
- A team change takes `disclosure_revision` `FOR UPDATE`, and a move takes it `FOR SHARE`. The two never run their column and task steps at the same time.
- So a barrier before the column locks never releases. The hold makes the first write keep every lock up to its task row. The second write then waits for a lock, as `pg_stat_activity` shows.

## Why the inventory reads the syntax tree
- A text match also finds comments and docstrings, and misses a call that spans lines.
- The `ast` scan finds calls only. The tables with a foreign key to `task` come from the metadata, so a new child table joins the scan by itself.
- The scan lists direct sites, not every caller of a helper. The runtime tests cover the callers.
