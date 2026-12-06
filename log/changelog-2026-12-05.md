# Changelog 2026-12-05: packet 010, the ADR-0008 validation spike

Packet: `docs/specs/010-job-queue-spike.md`
Results: `docs/reviews/adr-0008-spike.md`

## Why a separate folder and a separate dependency group

- The spike proves a design. It must not become application code by accident. `spikes/adr-0008/` is outside `api/src`, and an import-linter contract forbids `pm` to import `spike0008` or `spikes`.
- Procrastinate is P (DEC-31.2). The `spike` group keeps it out of `uv sync`, the production image (`uv sync --no-dev`) and CI. `make spike-0008` selects the group with `uv run --group spike`.
- The folder name `adr-0008` has a hyphen, so it cannot be a Python package. The package inside is `spike0008`. The tests put the folder on `sys.path` in their `conftest.py`.
- `make security` now exports every group (`uv export --all-groups`). Without this option, pip-audit never checks a dependency that only the spike installs.
- The spike tests are not under mypy. `make lint` runs without the `spike` group, so mypy cannot resolve Procrastinate there. Ruff checks the spike code.

## Real processes and real signals

- The relay and the workers run as separate processes. Kills are `SIGKILL`, so no `finally` block and no clean-up runs, as with an out-of-memory kill.
- Two kill sources: the test kills a random process every 1-3 seconds, and a process kills itself at a named crash point. Random kills alone do not make sure that the kill happens inside the job-creation transaction or after a live `NOTIFY`. Named points do.
- The test sends signals only to PIDs that it started and to their descendants, from `/proc`. It never uses `pkill` or `killall`, because another job can run on the same host.
- The stand-in renderer sets `PR_SET_PDEATHSIG`, so it dies with its export worker. Validation 5 kills only the worker PID and checks that no renderer survives.

## Procrastinate details that cost time

- `with_connector()` makes a second App. Periodic tasks and `Task.configure()` still use the App that owns the tasks, so the spike points that App at the test database (`jobs.use_dsn()`) instead.
- An externally set pool stays in the connector after `close_async()`. A fresh connector for each database avoids a closed pool in the next test.
- A cron expression with six fields has the seconds field last (croniter). `*/2 * * * * *` means "every second of every even minute".
- `procrastinate_periodic_defers` keeps only the newest row of each periodic task. Validation 3 counts jobs and runs, not defer rows.
- `get_stalled_jobs()` and `retry_job()` do not apply the retry strategy. `retry_job()` always adds one attempt. The stalled-job task therefore checks the budget itself and fails the job at the budget. For an export it also marks `export_job` failed, so the failure is visible.
- An export render must not block the event loop. With `subprocess.run()` the worker's heartbeat stops during a long render, and Procrastinate retries a healthy attempt. The spike uses `asyncio.create_subprocess_exec()`.

## Choices inside the spike

- Publication runs the compare-and-set on `export_job` before it inserts the `export_file` row. Both happen in one transaction, so the result is the same as in ARCHITECTURE.md 7.3. The order takes the `export_job` row lock first. The file insert then takes no weaker lock before a stronger one (DEC-29.4, no lock upgrades).
- The live consumer sends one batch of `NOTIFY` messages in one transaction, then updates its cursor in a second transaction. This is the at-least-once design of ADR-0008. A crash between the two sends the batch again.
- The hub runs in the test process with in-process subscribers. Tasks, boards and WebSockets do not exist yet. The results record says so for each number.
- Expiry uses a controllable clock: the test sets `published_at` to 59, 61 and 0 minutes before now. The expiry job uses the production rule.
- Validation 10 runs in the application image from the repository `Dockerfile`. The probe also runs two relaxed configurations to find the control that blocks the sandbox. It also runs one `--network none` container to check the fallback mechanism. That check is not a render container.

## Test fixes during the work

- The validation 2 convergence check first waited for the highest allocated position. When the last transaction rolled back, no cursor reached it, and the test timed out. The check now waits for the highest committed position. The design was not at fault.

## Review round 2

- The obsolete-completion race is a strict expected failure (`xfail(strict=True)`). The gap stays visible in every run as XFAIL, and `make spike-0008` stays usable. When a later design recovers the export, the test passes, strict mode turns that into a failure, and somebody must update the record.
- The spike code does not change for this gap. The record reports it as a failing case of validation 8 and a reason for Partial in validation 5.
- The late-claim test resumes attempt 1 while attempt 2 renders for 15 seconds. Before, attempt 2 had already completed, so the state predicate alone rejected attempt 1.
- Validation 3 now checks every tick T with start + 5 seconds < T < stop - 3 seconds. The 5 seconds cover the start of the worker processes. The 3 seconds leave time for the last period to run before the stop. The run observed 11 such periods.
- Modules with several cases list their expected cases. An absent case means a test stopped before it recorded a result. It now makes the module result Fail. `summary.json` does the same for whole points.
- Commit `734dc93` holds all four test fixes, although its message names only the first two. The commits are not rewritten.

# Packet 011: the database root certificate in Compose

Packet: `docs/specs/011-compose-db-ca.md`

## Why the same path in the container

- The 2026-12-05 sign-in failed at step 6. The `dev.env` URLs name the host path of the CA file in `sslrootcert`, and no container had that path.
- A mount at the same path keeps one URL rule for `uv run` on the host and for Compose. A fixed container path needs a second URL or a second file on the host.
- `PGSSLROOTCERT` is a second mechanism next to the URL. The settings do not see it, and the URL value wins when both exist.
- David's workaround was an override file with the same mount. An override needs a second `-f` in every command, so the packet puts the mount in the main file.

## Why required, not optional

- Compose has no conditional mount. An optional variable needs a placeholder file, and a missing setting then fails late, inside psycopg.
- Compose resolves `${VAR:?}` for every command, so the message comes first and names the variable. This matches the two database URLs.
- `sslrootcert=system` does not trust a self-signed certificate. `sslmode=require` weakens `verify-full`. Neither is a default.

## Test details

- The Docker test runs the real `docker compose run --rm migrate`. `compose create` makes the project network first, so the PostgreSQL test container can join it with a network alias that matches the server certificate.
- PostgreSQL refuses a key that the server user does not own. The container command copies the key with `install -o postgres -m 600`, then starts the image entry point.
- libpq reports a file with mode 600 as "could not read root certificate file", followed by an unreadable OpenSSL reason. The test matches the first part only.
- The success test keeps the CA file in a folder with mode 700. This shows that the README rule "the folder can keep mode 700" holds. The Docker daemon resolves the bind source as root.
- The CA mutation tests run against the CA check alone. The mutation "a new database service without the mount" also fails the profile check, so the combined test alone does not prove the CA check.

# Packet 012: the demo slice write API

Packet: `docs/specs/012-demo-write-api.md`

## Why the move body has two revisions

- The brief named only `workflow_revision`. KX-08 and CON-01 (C) send the expected workflow revision and the expected scope revision.
- The scope revision changes with a project, team or archive change. No endpoint changes it yet, but a client written now keeps working when the edit endpoints come.

## Why a library for the ranks

- ARCHITECTURE.md 5.3 is C (DEC-31.4) and names one pinned Python fractional-indexing library. Our own "append" code contradicts it.
- `fractional-indexing` 0.1.3 is one pure Python module under CC0. It declares setuptools as a run-time dependency, although it does not import it. The lock file therefore holds setuptools 84.2.1.
- Only `generate_key_between(last, None)` is in use. The keys use the characters 0-9, A-Z and a-z, so the byte order of `COLLATE "C"` is the library order.

## Why the board has no Load more yet

- KX-04 (C) asks for Load more with paging guarantees. A keyset cursor holds the rank of the last card, and ranks must never leave the server.
- ARCHITECTURE.md 5.3 asks for an encrypted, authenticated cursor. That needs a key in the secret store and a design of its own. The board therefore returns the first 50 cards of each column and the totals. The demo boards hold far fewer cards.

## Why the move reads the task twice

- The write helper of packet 008 locks the projects that the caller names before the work starts. A move knows its project only after it reads the task.
- `lock_projects()` is the project step of the helper as its own function. The move reads the task without a lock, locks the project, then the board columns, then the task row. This keeps the DEC-29.4 order.
- A change between the first read and the task lock makes the locked columns possibly wrong. The move then answers 409, as for a stale revision. The client reloads.

## Why viewers get 404 on a move and 403 on a board

- AC-02 denies task records to viewers. `visible_tasks()` returns no row for a viewer, so a move finds no task: 404, the same as a missing task.
- A viewer can read the project. The board of a visible project is a visible record with a denied action: 403, as packet 008 does for `project.board.read`.

## Why references in a create body give 422

- `POST /api/v1/tasks` names a project and a team in the body, not in the URL. A 404 answer tells the caller that the route does not exist.
- One fixed `invalid_reference` body covers a missing project, an invisible project, a missing team and a retired team. A caller cannot tell them apart.
- The role check comes before the reference checks. A viewer always gets 403 and learns nothing about the IDs.

## Test details

- The concurrent move test sends both moves with `asyncio.gather` through the in-process application. Each request has its own database connection. The board column locks serialise them, and the second sees the new workflow revision.
- The rank leak test reads the stored ranks from the database and searches every response body of the slice for them.
- `test_route_protection.py` checks GET and POST on `/api/v1/projects` separately. The packet 007 helper `activity_class()` expects one route for each path, and this packet does not change the session module.

## Revised DEC-36: task activity in the demo slice

- David revised DEC-36 on 2026-12-05: the slice records the ACT-01 events. Activity display and the read API stay out.
- The `activity` table goes into revision `0004`. That revision is not merged anywhere, so a separate revision adds no value.
- ARCHITECTURE.md names no event codes. `task.created` and `task.workflow_changed` follow the `<record>.<change>` form of the policy action names.
- Append-only comes from the grants: the runtime role has `SELECT, INSERT` only. A trigger also blocks the migration role, which must stay able to repair data.
- `details` holds identifiers and states only. Titles and descriptions never go into activity, so an old event cannot show old text (ACT-01).
- A move to the current state changes nothing and records nothing. ACT-01 records changes, not requests.
- The atomicity tests replace the activity writer: once it writes and then raises, once it writes a row that a database check refuses. Both leave no task change and no event.

## Packet 012 review round 2

- A NUL in a project name, a task title or either description passed Pydantic. PostgreSQL then refused it, and the request ended with a 500.
- `pm.common.text.storable_text()` now holds the rule "text that a PostgreSQL text column can hold". The request schemas and `pagination.text_key()` share it.
- The new test sent an unpaired surrogate escape. The validator refused it, but the FastAPI default 422 handler echoed the value and failed to encode it. That was a second 500 with the same cause.
- The application now has its own 422 handler. It keeps the FastAPI `detail` list with `type`, `loc` and `msg`, and drops `input` and `ctx`.
- A walk over every route checks each client string. Body strings must refuse NUL. String query parameters must be on a reviewed list. The pagination code decodes `cursor` and refuses a bad one with 400. The `/auth/callback` values never reach the database as text.
- The ID token claims `name` and `email` reach the `user` table. They come from the issuer, not from the client request, and the sign-in code is outside this packet. They are not checked here.
- The concurrent move tests now wait at an `asyncio.Barrier` before the column locks. The barrier proves that both moves read the task first. Its timeout stops a hang.
- Seeded tasks now match their seeded events: `created_at` at the creation event, `updated_at` and `state_entered_at` at the last event, `workflow_revision` 2 after one move.

# Packet 014: the check-before-send spike

Packet: `docs/specs/014-check-before-send-spike.md`

## Why the real pm entitlement

- The brief prefers the real `pm` access tables and selector, if they run with no change to `api/src/pm`. They do. `load_actor()`, `visible_projects()` and `authorize()` take a SQLAlchemy `AsyncConnection`, so the writer runs them inside its own transaction after the row lock.
- Packet 010 AC11 said "No spike file imports `pm`". Packet 014 narrows this rule to one named module, `spike0008/entitlement.py`. The direction `pm` to spike stays forbidden by the import-linter contract. A default test allows only that module, and only the read-side names.
- The point 11 database drops the packet 010 stand-ins (`disclosure_revision`, `spike_user`, `access_grant`) and the export tables, then runs the `pm` migrations. Two `disclosure_revision` tables cannot exist in one schema, and the writer must lock the real row.
- The writers connect as a runtime role that the migrations grant (OI-12). `FOR SHARE` needs `UPDATE` on `disclosure_revision`, and revision 0003 grants it. The test shows that the grant is enough.

## Why READ COMMITTED for the check

- The check runs in the default isolation level, READ COMMITTED. When a revocation holds the row, `FOR SHARE` waits, then locks the new row version. The next statements take a new snapshot, so they see the revocation.
- `pm.db.engine.read_snapshot()` uses REPEATABLE READ. A production check must not reuse it without thought: in REPEATABLE READ, the snapshot can come before the lock. We did not test that mode. The PostgreSQL documentation states that a locking read in REPEATABLE READ raises a serialisation error when a concurrent transaction updated the row. The check then fails closed, but frames drop needlessly.

## Why four race criteria

- The brief criterion is "check started after the revocation commit". It cannot catch a writer that checks before the commit and hands over after it.
- The AT-102 criterion is "handed over after the commit". It catches that case only when the delay between check and hand-off is long enough.
- The design criterion is "handed over after the revocation took the row". With `FOR SHARE`, this cannot happen: the `UPDATE` waits for the writer's commit, and the hand-off comes before that commit. It catches mutation M1 (no `FOR SHARE`) in the race loop.
- The revision criterion compares the revision that the check read with the revision of the revocation. It needs no clock.
- All times are `time.monotonic()` in the test process. The access change stand-in measures its own times around the `UPDATE` and after `COMMIT`. It does not use the wall-clock times of `append_and_commit()`.

## Why the race loop overloads the writers

- The default producer offers frames faster than 30 writers can check them in one Python process. Frames therefore queue, which is AT-102 point 2 ("while events are queued").
- Under this overload, the access change waits seconds for the row: new `FOR SHARE` lockers join the share lock while the `UPDATE` waits. This is a liveness result, not a boundary violation. Case f measures the same wait under a paced load for comparison.

## Adversarial runs

- The three design breaks (M1-M3) were temporary edits to `sendcheck.py`. `git checkout` was not allowed in this run, so we restored each edit with the editor. `git status` was clean after each one.
- M1 and M2 pass the brief and AT-102 criteria of the race loop. The in-process hand-off follows the check within microseconds, so the window is too small. The forced cases b and the batch case catch both breaks every time. The results record states this limit.

## Review round 2 (packet 014)

### Why a confirmation, and what it does not close

- Codex found that a writer whose backend died after the entitlement check still handed the frame over. PostgreSQL releases the row when the backend dies, so a revocation can commit first. Nothing asked the database between the check and the hand-off.
- The writer now runs one more statement in the same transaction immediately before the hand-off. A reply proves that the transaction was alive when PostgreSQL sent it, so the row was still held then.
- A hand-off cannot be undone. A backend can die after it sends the reply and before the writer appends the frame. A revocation can then commit first. No ordering of statements closes this window: the hand-off is outside the database. The confirmation only makes the window as small as one reply and the client step after it.
- The COMMIT after the hand-off is the proof that the row was held through the hand-off. When it fails, the frame is marked `delivered_then_commit_failed`. The writer closes every subscription of the connection, because it cannot confirm current access (AC-27 rule 18). The client reloads through REST, which applies current access. The frame carries identifiers only (DEC-29.1).
- Cost: one more round trip for each transaction, 6 instead of 5.

### Why positive controls

- A case that only checks that no violation exists passes when nothing ran. The race loop now checks its frame and revocation counts, the control deliveries and zero errors. It also checks one dropped post-commit frame for each revocation, and it sends one extra frame after each revocation so that this frame exists.
- Mutation M6 (deny every frame) shows the difference. Round 1 case d found zero violations and passed. Round 2 case d is Partial with "control user got none".
- Case g in round 1 queued its frame after the closure. The frame now waits in the queue while the subscription is open, with the writer paused before it takes the row.
- Case b now pauses at `after_confirm`, the last point before the hand-off. With mutation M2 (hand-off after the transaction), the revocation then does not wait, so case b fails. At `before_handoff`, the row is still held under M2, and case b missed M2.
