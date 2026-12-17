# Packet 033, review round 3

## Why the reconnect step closes with 1000
- A browser takes a close code from a page only when it is 1000 or 3000 to 4999. Code 1001 broke the routed close.
- The live client treats 1000 as a lost connection and reconnects with its backoff (`lost()` in `web/src/live.ts`). Only 4001 and 4003 stop it.

## Why the miss deadline starts at the acknowledgement
- The watch of B starts before A saves. A timer from that moment counts the save time against B, and a delayed save shortens the time that B has.
- The watch now has no timer. The deadline is 10 seconds after the acknowledgement, the start of the interval.

## Why the burst count leaves out the viewers
- A viewer has no topic, so its open waits for no `subscribed`. Its time is only the handshake, so it made the timings look shorter.
- The viewer connections still open in the burst, so the load stays the same.

## Why only `pm_measure` databases
- A URL with no database name lets libpq take `PGDATABASE` or the role name. A shell with `PGDATABASE=pm_app_dev` then reaches the shared database.
- A fixed name pattern makes a wrong target fail before any connection.

## Why the lock timing uses a connection wrapper
- `publish()` runs the constraint check, the lock and the inserts. A failure in an insert is not a lock wait.
- The wrapper times only the statement with `pg_advisory_xact_lock`, and passes every other call through.

## Why the burst fix is a separate packet
- David chose PM-131 B on 2026-12-16. A separate packet spreads the web-client reconnects over a longer random delay, then repeats the burst.
- Packet 033 changes no production code, so the burst stays a recorded Fail.

# Packet 033, review round 4

## Why the move card comes from the server
- After a missed move, B can still show the moved card in To Do. A move of that card again fails, and three failures stopped the sample.
- A now reads the To Do column from the server. That list never holds a card that A moved.

## Why the close is confirmed in the page
- Playwright gives no event when the page side of a routed socket closes.
- An init script keeps each WebSocket of the page of B. A property hook wraps the class that the page holds, also the class that Playwright puts there for the route.
- The close time is the page time after the socket shows CLOSED. It uses the same clock as the save of A.

## Why the stall trigger reads the rows of one connection
- The hand-off counter of the live stats counts every connection. A workload hand-off can end while the stalled connection waits, so the old trigger can start late.
- The rows of the probe name their session, so the trigger counts the hand-offs of the stalled connection only.

## Why PGPASSWORD for measure-live
- libpq reads `PGPASSWORD` when the URL has no password. A test connected the same SQLAlchemy and psycopg path to a throwaway container this way.
- The AT-130 runner gives the URL to the stack in an env file, so the URL needs its password. The record states this limit.

# Packet 033, review round 5

## Why the stdin test runs a real container
- Without `--interactive`, `docker run` gives the container no standard input. psql then reads no SQL, and the external path does nothing.
- A real container shows it without a database: the runner command with `cat` returns the SQL with the flag and nothing without it.

## Why the throwaway container starts before the check
- The SQL client must join the Compose network of the run. The throwaway test container creates that network, and the API does not start yet.
- Its start writes the env file again, so the runner puts the external values back with the network prefix that it chose.

## Why a control character is refused
- A line break in the URL adds a line to the env file, for example a second `PM_DATABASE_URL` for `pm_app_dev`.
- A stripped value differs from the checked value, so the guard refuses the value and writes nothing.

# Packet 054, runtime pins

## Why one packet takes both Dependabot image updates
- Dependabot changes the `Dockerfile` only. It does not update `.python-version` or `web/.nvmrc`.
- PR #94 failed in the Docker build. The image has Python 3.14.11 only, `.python-version` asks for 3.14.10, and `UV_PYTHON_DOWNLOADS=0` stops a download.
- PR #95 failed in `test_versions_agree_with_pins`, because `web/.nvmrc` still named 22.23.5.

## Why no test ties `e2e/Dockerfile` to `web/.nvmrc`
- Packet 016 AC8 lets Dependabot update the root and the e2e Dockerfile in separate PRs.
- A test that requires the same Node tag fails every future Dependabot PR for `e2e/Dockerfile`, as PR #95 failed for the root file.

## Why `version_problems()` checks every stage
- The old helper stopped with an assertion error when the two Python stages named different tags. A Dependabot PR that changes one stage only then gives an unclear failure.
- The helper now compares the set of tags with the pin, so it reports a normal problem.

## Which uv can install Python 3.14.11
- uv reads its Python download list from `download-metadata.json` in its release. uv 0.13.15 is the first release that lists 3.14.11. The local uv is 0.13.9.
- The CI and E2E workflows use `astral-sh/setup-uv` without a version, so they get the latest uv (0.13.16 on 2026-12-16).
- The `app-build` stage keeps uv 0.13.9. It uses the Python of the base image and downloads nothing.
# Packet 053, reconnect spread

## Why full jitter and not only a jittered first attempt
- The old rule took a random time from half to all of the ceiling. With a 1-second first ceiling and a 1-second floor, the first attempt had no jitter at all.
- At an API restart the first attempts of many clients can fail together. With a narrow window the second attempt is a burst again. A random time over the whole window from 1 second spreads every attempt.
- Only `retryDelay()` changes. The floor stays 1 second and the ceiling stays 30 seconds, as ARCHITECTURE.md 6.8 says.

## Why the first window is 1 to 5 seconds
- The all-at-once burst of packet 033 needed up to 3.0 seconds to subscribe. The access check of the hub fails closed after 4 seconds.
- A 4-second window spreads the arrivals over more time than the herd needed. A user who loses one connection still waits at most 5 seconds.
- A longer window brings a reconnect change of AT-130 closer to its 10-second miss limit, and makes every single reconnect slower.

## Why the spread applies to every reconnect
- At a 5% share, the 10 reconnect changes of AT-130 are the 10 largest values, before and after this packet. The p95 is the 190th of 200 values, so a longer reconnect does not change it.
- A rule for "server closes only" adds a branch with no gain. The only close that the client starts is the watchdog close, and it follows a lost connection too.

## Why `visibilitychange` and `online` keep no delay
- Spec 025 asks for an immediate reconnect. One user or one device starts these events, so they do not come together at a deploy.
- A network return for a whole site is the exception. The spec records it as an open risk.

## Why a separate process for one stress case
- In packet 033 the burst clients shared the event loop of the server. Their work counted in the server timings.
- The child process runs the same client code. It reloads through HTTP on the same Uvicorn server, because it cannot call the application in process.
- The tokens go to the child on standard input, so no process argument holds a token.

# Packet 053, round 2

## Why the access check failed closed
- One examination opens one snapshot for each user, and each snapshot takes a connection from the request pool. 20 users give 20 pool checkouts.
- In the burst, the board loads held the 15 request connections. One checkout of the check waited up to 684 ms.
- 20 waits of this size fill the 2-second bound of the examination. Two failed ticks reach the 4-second limit, and the hub closes every connection.
- The probe ruled out the other candidates. A finished examination took about 80 ms, and the event loop was late by at most 117 ms.

## Why own connections and not a reserved share
- SQLAlchemy has no reserved share inside one pool. A share needs a second pool anyway.
- A second engine on the same URL and TLS arguments is the smallest form of that second pool.

## Why 2 connections and not 1
- The session reconciliation has the same defect: one read on the request pool with a 1-second bound, then a fail-closed close of every connection.
- The new pool test showed it. With the access check fixed alone, the reconciliation still closed the connection.
- Each check runs one statement at a time. So one connection for each check is enough, and neither check waits for the other.

## Why the hand-off keeps the request pool
- A hand-off or a subscribe check that waits too long closes only its own connection. The fail-closed checks close every connection.
- Moving the hand-off is a larger change of the send path. The spec records it as an open risk.

## Why the timing is in the tool only
- The brief asks for no new production log at info level. The probe wraps the engine of the watcher from the tool, as the packet 033 probes do.
- It also records the pool waits that the bound cancels. Without them, the waits that cause the failure are not in the record.

## Why each burst case closes its own connections
- Before, each case closed the connections of the case before it. Their closures then counted in the wrong case.
- Now each case closes its connections at its end and waits until the server holds none. Then it counts its closures.

# Packet 053, round 3

## Why a client counts when it is still open at the end of the hold
- A viewer waits for no `subscribed`. A successful handshake alone does not show that the server accepted its `hello`.
- A connection that is still open after the hold passed the handshake and `hello`, and no check closed it.

## Why an undrained spread case is Inconclusive and not a Fail
- A connection that is still open can close later. Its closure is then not in the spread totals, so the tool cannot give a verdict either way.
- The tool exits with status 1 and a clear message, so an undrained run is never a Pass.

## Why the loss test watches pool events
- Before, the test opened both pool connections itself after the loss. That open can replace a stale connection that neither check used.
- Now it waits for a successful query of each check. The pool events show the backend PID of every connection that the checks took.

## Why no new AT-130 run
- Round 3 changes only the burst tool and a test. The web client and the API are the same as in the round 2 AT-130 run.

# Packet 053, round 4

## Why 3 connections and not a lock
- Three callers can use the live check pool at the same time. They are the access watcher, the periodic reconciliation and the reconciliation of the `LISTEN` reconnect hook.
- The hub runs the hook in its own task.
- With 2 connections, one caller waits. A reconciliation that waits past its 1-second bound fails closed and closes every connection.
- A lock makes the hook reconciliation wait behind the periodic one, inside the same 1-second bound. So a lock does not remove the risk.
- One more connection is a one-constant change. Each caller runs one statement at a time, so one connection for each caller is enough.

## Why no new burst run
- A larger pool cannot make a check wait longer. The burst does not reconnect `LISTEN`, so the hook does not run in it.

# Packet 055, live pool follow-ups

## Why a third pool and not a larger live check pool
- The live check pool has one connection for each of its three process-wide callers (packet 053, round 4).
- A per-connection check in that pool can take the connection of the access watcher or of a reconciliation. That caller then waits past its bound and closes every connection.
- A separate pool keeps that guarantee. A full live connection pool can close one connection at most, never all of them.

## Why 15 connections
- The callers of the new pool are tasks of each live connection: the deadline timer, the reader and the writer. Up to three run at once for each connection.
- One API process can hold 1,000 live connections. One connection for each caller then needs 3,000 database connections, so the packet 053 rule cannot apply here.
- Before this packet, these callers shared the 15 connections of the request pool with every request. 15 of their own keep at least that capacity.
- A test holds all 15 at once with the callers of 5 live connections. With 14 connections the same test fails.

## Why the queue screen moves too
- It runs in the writer task, as the hand-off does, and it fails closed after 1 second.
- It reads through the engine of the connection, so it moves with the hand-off without a separate change.

## Why the handshake admission stays on the request pool
- It is not a fail-closed check. It waits for the request pool up to the pool timeout. After that timeout the handshake fails.
- It runs before the connection exists, so a failure costs one reconnect, not a closed connection.

## Why the two reload paths stay, with a label
- The same-process clients give the spread verdict. A new reload path changes the basis of that verdict and of every earlier round.
- Each burst case now records its reload path. A reader can then see that the two stress cases differ in the process and in the path.

## Why the tool records the source of each `unavailable` close
- Packet 053 could only name a "probable source" for the stress-case closures.
- The probe keeps the name of the function that asked for the close. Only the request that decides the reason counts.

## Why an unfinished reload gets 10 seconds after the close
- A reload can be inside its 300 ms window, or still loading, when the case closes its clients. That is not a failure.
- A reload that runs 10 seconds after the close has hung. The tool counts it as failed and cancels it.

## Why the stress cases lost more connections, and why no second design
- The new close-source probe shows that every lost connection came from the deadline timer. The timer reads the session when a connection opens.
- In an all-at-once burst, the timer reads and the other checks of 100 connections wait for the same 15 connections. The timer read has a 1-second bound.
- The pool probe also saw 34 and 42 waits that ended without a connection. It does not name their caller (round 2, Codex finding 4).
- The brief says to record the cause and not to try a second design. The record and spec 055 ask David to choose: the first deadline from the admission query, a larger pool, or accept the stress result.

# Packet 055, round 2

## Why the first deadline comes from the admission query
- David chose option A. The admission already reads the session on the request pool, so one more column costs no extra round trip.
- A new function `check_session_time_left()` runs the same query with that column. `check_session()` stays as it is, because every HTTP request uses it and needs no time left.
- The router takes the loop time before the read. The timer sleeps until that time plus the seconds left, so it never fires late.
- A session that ends early, for example by sign-out, still closes through `session_ended` and the reconciliation. The timer read at connect time could not see that case either.

## Why the reload grace starts at the socket close
- Codex finding 2: a server close in the middle of the hold gave a hung reload a second grace at the cleanup.
- The client now notes the first close of its socket. A reload that ends after the grace counts as failed, and the cleanup waits only for the rest of the grace.

## Why the record no longer ties the stalled checkouts to the timer
- Codex finding 4: the pool probe sees a wait that ends without a connection, but not its caller. A close request can also end a wait.
- Only the close-source probe names a caller. The record now keeps the two statements apart.

## Why the pool stays at 15
- In round 2 no case lost a connection, and the stress cases had no checkout wait that ended without a connection. The spread case pool wait stayed at most 296.4 ms.

# Packet 055, round 3

## Why the clock comes after the checkout
- PostgreSQL measures the time left when the query runs. A clock taken before the pool checkout adds the checkout wait to the timer start.
- Then the timer fires early while the session is still valid, and it adds a read on the live pool under load.
- A clock taken after the checkout and before the query is never later than the database measure, so the timer is still never late.
- The same rule applies to the timer read at each deadline. Its clock now comes from `_time_left()`, after the checkout of the live connection pool.

## What the generalising check found
- The hand-off takes its clock after its checkout and before the session step, so it needs no change.
- The reconciliation reads valid session IDs, not a time left. The access watcher keeps its own fail-closed clock, with no database time.
- `pm.auth.sessions` reads no loop clock.

# Packet 055, round 4

## Why AC15 allows an early read
- The router takes its clock before the admission query, and PostgreSQL measures the time left during it. So the timer fires early by at most the query time.
- That early read finds the session valid and re-arms the timer. A connection never stays open past its deadline, so the design stays (option A).

## Why a cancelled reload counts
- A reload task that ended with `CancelledError` was done, so the cleanup did not count it. It loaded nothing, so it is a failed reload.

## Why the rerun ran, and what it showed
- The new `cancelled` count changes how a burst case counts its reloads, so `make measure-live` ran once.
- The spread case passed. One stress case lost all 100 connections, because two examinations of the access check passed their 2-second bound.
- The examination opens one snapshot for each user. A set-based examination is a Follow-up, so the packet records the result and tries no other design.

# Packet 057

## Why test 1 checks one purge, not two
- Codex asked for separate promises for the account-switch purge and the screen-401 purge. That finding came before packet 051.
- After packet 051 (DEC-48), a 401 of the old session changes nothing during a switch. The tab holds no current session, so no second purge starts.
- So the separate promises now prove that exactly one purge runs. With the old shared promise, a wrong `session_changed` recovery also showed B, so the test passed.

## Why test 1 needed two mutations
- A change to `onSignedOut()` alone did not reach the test. The `api.ts` check maps a 401 of a session that is not current to `failed`, so no screen calls `onSignedOut()`.
- The mutation that removes both guards starts a second purge. Only the new test detects it.

## Why test 3 keeps the old order
- In the old order, the apply of the newer `/me` answer advances the generation. That alone stops the switch, so the old order passes without the resume boundary.
- The new order detects a missing boundary. The old order still covers a purge that ends after the newer answer applied, so it stays as a separate test.

# Packet 057, round 2

## Why an `answerJson()` step counts as proven
- `answerJson()` waits until the App calls `json()` on the held response. That only happens after the request went out and the App handled its answer.
- So the older tests that use it need no extra call count. The Follow-ups list only steps that use `answerWithoutBody()` or a bare release.

## Why a `/me` 401 keeps `answerWithoutBody()`
- `fetchMe()` returns on a 401 without a body read. `answerJson()` would then wait forever.
- A screen 401 goes through `failureOf()`, which reads the body. That step needs `answerJson()`.

# Packet 057, round 3

## Why the resume `/me` answer now uses `answerJson()`
- `fetchMe()` reads the body of a 200 answer with `response.json()`. So `answerJson()` ends, and the checks run after the App handled the answer.
- An answer inside `act()` alone has no such proof. The round 2 rule in the spec decision log already asked for `answerJson()`.

## Why the release checks count the `/me` requests
- A wrong session decision reads `/me` again. An extra `/me` that returns A again leaves the user names unchanged.
- A count of exactly 3 `/me` requests detects that extra read in both orders.

# Packet 056, set-based access examination

## Why one snapshot with set-based queries
- In the burst, one user snapshot took up to 257.9 ms (packet 055 round 4). The time was in the round trips, not in the pool wait.
- One snapshot for every user makes the number of round trips fixed. 2 and 100 users both make 11 statements.
- Concurrent per-user snapshots keep the same database work. They also take the connections of the reconciliation and the revision read in the live check pool.

## Why a UNION ALL of the existing selectors
- Each branch is `visible_tasks(actor)` or `visible_projects(actor)` of one actor, with a literal column `n` for that actor. So no second form of the access rules exists.
- A rewrite with SQL columns for the actor inputs needs its own review of every rule. The brief allows no weaker rule.

## Why the branch batch is 250
- The inbox decision reads the state before and the state after, so it has 2 branches for each user. 100 users then fit in one statement.
- The ID batch of 500 stays, so one statement stays far inside the bind parameter limit of PostgreSQL.

## Why the test reference is a copy
- The equivalence test needs the per-user examination as it was. A copy in `api/tests/examination_reference.py` cannot change with the new code.
- `inbox_affected()` left the package, because only the per-user examination used it.

# Packet 056, round 2

## Why the branches are built lazily
- Codex measured 8.3 seconds of statement building for 50,000 closures, all before the first await. The fail-closed bound cannot fire while the loop is held.
- Now a generator gives the branches, and each part waits one loop turn first. The longest wait of the loop is one part of at most 250 branches.

## Why the limit counts the real parameters
- Each branch also binds the team IDs of its actor, two or three times. An ID count alone let one statement reach 66,250 parameters.
- A traversal of the statement counts the same parameters as the compiled statement. A check on three selectors gave 256, 136 and 129 in both counts.
- An array parameter (`= ANY(:ids)`) also bounds the count. It changes the SQL of every REST read, so its query plans need a new review.

## Why the stale-allow test revokes a grant
- The actor holds its memberships, so a membership change after the actor read never reaches the topic query. A project grant row is read only by the topic query.
- With the snapshot at READ COMMITTED, the new test fails: the first tick sees the revoked grant.

