# Live pool follow-ups of packet 053

**Spec file:** `docs/specs/055-live-pool-followups.md`  
**Spec slug:** live-pool-followups  
**Status:** Done (round 4)  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-16

## Problem statement
- Packet 053 gave the access check (AC-27 rule 18) and the session reconciliation (DEC-45.8) their own pool of 3 connections. The spread burst passed.
- Other checks of each live connection still read through the request pool:
  - the deadline timer (AC-27 rule 21), with a 1-second bound for each session read
  - the subscribe check (AC-27 rules 2 to 4)
  - the hand-off, with the check before send (AC-27 rule 5) and the 2-second delivery deadline of a closure (AC-27 rule 18).
- Under a full request pool these checks close single connections with `unavailable`. The all-at-once stress cases of packet 053 round 3 lost 5 and 9 of 100 connections.
- Some documents still name 2 live check connections. ARCHITECTURE.md 6.8 and spec 025 do not name the delay rule and the pools of packet 053.
- Codex found accuracy defects in the burst tool (packet 053 round 3 findings 2 to 5, round 1 finding 5, round 4 nit 1).
- Goal: a full request pool cannot close a live connection through one of its own checks.
- Goal: the documents name the real values, and the burst tool counts every failure.
- David asked for this packet on 2026-12-16.
- Round 2 (David, 2026-12-16, option A): in round 1 the deadline timer read the session when a connection opened. In the all-at-once burst these reads waited for the live connection pool and closed connections.
  - Now the handshake admission gives the timer its first deadline. The admission already reads the session on the request pool.
  - Round 2 also fixes Codex findings 1, 2 and 4 of the review of `49940e6`, and the STE errors.
- Round 3 (Codex review of `dee3e4b`, finding 1): the admission took the loop time before the pool checkout. A checkout wait then made the timer fire early.
  - Now the admission takes the clock after the checkout and before the query. The timer read at each deadline follows the same rule.
- Round 4 (Codex review of `bbac238`): AC15 states the early read that this design allows. The burst tool counts a reload that ends with `CancelledError`.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | The rule and its deadlines do not change. The closure frames leave through the live connection pool |
| AC-27 rule 21 | C | 03-access-control.md, section 2.5 | No change of the rule. The deadline timer reads through the live connection pool |
| AC-27 rules 2 to 5 | C | 03-access-control.md, section 2.5 | No change of the rules. The subscribe check and the check before send read through the live connection pool |
| DEC-45.12 | C | 07-decision-register.md | The live hub limits stay P and do not change |
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the burst cases. The stress cases record the source of each `unavailable` closure |
| Client reconnect limit | P | ARCHITECTURE.md, section 6.8 | Docs sync. The row names the delay rule of packet 053 inside the range of 1 to 30 seconds |
| RT-07 | C | 01-work-management.md | No change |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again (scoped rerun) |

Requirement text that this packet applies (quoted):
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."
- ARCHITECTURE.md 6.8, limits table: "Client reconnect | Exponential backoff with jitter, 1 to 30 seconds".
- Spec 025, section h: "New: The API then needs the SQLAlchemy pool (default size 5, overflow 10) plus one. The check before send uses the main pool for short transactions."

This packet changes no confirmed (C) requirement. It changes only P values and their documents.

## Scope
In scope:
- `api/src/pm/db/engine.py`: the new `create_live_connection_engine()` and `LIVE_CONNECTION_POOL_SIZE`. The docstring of `create_live_check_engine()` names 3 connections.
- `api/src/pm/main.py`, `api/src/pm/live/registry.py` and `api/src/pm/live/router.py`: each live connection gets the live connection engine.
- `api/tests/test_live_connection_engine.py` (new), the `app` fixture in `api/tests/conftest.py` and the comments of `api/tests/test_live_access_engine.py`.
- The loss test of packet 053 (`test_connections_reopen_after_loss`): it shows which check made each checkout.
- The burst tool in `api/tests/measure/`: the accuracy points below and the source of each `unavailable` closure.
- Docs sync: spec 053 (security notes, AC14, Open risks), `docs/ARCHITECTURE.md` 6.8 and spec 025 (Reconnect, section h limits, risks).
- A new round section in `docs/reviews/live-acceptance-measurement.md`. The earlier numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- A set-based examination across users. The per-user snapshot stays (packet 039).
- Jitter on the immediate reconnect after `online` or `visibilitychange`. Spec 025 requires it immediate.
- The handshake admission (`_admit()` in `router.py`). It is not a fail-closed check. It waits for the request pool up to the pool timeout.
- `docs/requirements/`, the ADRs, other specs than 025 and 053, migrations, dependencies and `.github/`.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- One API process serves every live connection (DEC-28.6).
- The burst tool runs 100 connections of 28 accounts, as in packet 053.
- The checks of one live connection are short transactions. The hand-off holds its connection for at most its 1-second send deadline, plus its lock waits.

## Proposed behavior / API
### The live connection pool (P)
Choice: a separate pool for the checks of each live connection. The live check pool of packet 053 does not grow.
- The live check pool keeps one connection for each of its three process-wide callers (packet 053, AC18). A per-connection check in the same pool can take that connection. Then the watcher or a reconciliation waits past its bound and closes every connection.
- `create_live_connection_engine()` builds a third engine on the same runtime URL, with the same TLS arguments, pre-ping and `hide_parameters`.
- `LiveRegistry(..., connection_engine=...)` holds it. The router gives it to each `LiveConnection`.

The callers of the live connection pool. Each live connection runs at most three of them at the same time:

| Caller | Task of the connection | Bound and fail-closed result |
|---|---|---|
| Deadline timer, `session_time_left()`, at each idle deadline only. At the absolute deadline the connection closes without a read (DEC-49). (revised 2026-12-17, DEC-49) Superseded by DEC-49: "at each deadline only" | The timer task | 1 second, then `unavailable` |
| Subscribe check, `subscribe_allowed()` | The reader task | A database error gives `unavailable` |
| Hand-off, with the check before send | The writer task | A database error gives `unavailable`. A closure that misses its 2-second delivery deadline gives `unavailable` |
| Queue screen, `screen_queue()` | The writer task, never at the same time as a hand-off | 1 second, then `unavailable` |

The handshake admission keeps the request pool. It is not a fail-closed check (refer to "Out of scope").

### The first deadline of the timer (round 2, option A)
- `check_session_time_left()` runs the query of `check_session()` with one more column: the seconds left until the earlier session deadline.
- The conditions of the query do not change. So the admission accepts and refuses the same handshakes as before.
- If the admission read fails or passes the pool timeout, the handshake fails as before. No connection and no timer exist then.
- The router takes the loop time after the pool checkout and immediately before the query. The timer sleeps until that time plus the seconds left.
  - The clock comes before the query, so the timer is never late.
  - The clock comes after the checkout, so a checkout wait does not make the timer early (round 3).
  - The clock comes before the query, so the read at the deadline can run early by at most the query time. That read finds the session valid and re-arms the timer (round 4).
- The timer read at each deadline follows the same rule. `LiveConnection._time_left()` takes the loop time after its checkout of the live connection pool (round 3).
- The timer makes no read when the connection opens. At the deadline it reads the session through the live connection pool, as before. A valid session re-arms the timer, because another tab can extend the idle clock (SES-01 item 7).
- A session can end before the admission deadline, for example after a sign-out or a revocation. Then `session_ended` and the reconciliation close the connection, as before this packet.
- The deadlines, the 1-second read bound and the fail-closed results do not change.

Why the size is not one connection for each caller:
- Packet 053 sized the live check pool with one connection for each caller. Its callers are three tasks of the process.
- The callers of this pool are tasks of each live connection. One API process can hold 1,000 live connections (ARCHITECTURE.md 6.8). One connection for each caller then needs 3,000 database connections.
- So the size is a share, not one connection for each caller. A caller that finds no free connection waits. Its own bound limits the wait.

| Value | P value | Reason |
|---|---|---|
| `LIVE_CONNECTION_POOL_SIZE` | 15 | Before this packet, these callers shared the 15 connections of the request pool with every request. Now they keep 15, and no request can take them. A test holds all 15 at once with the callers of 5 live connections |
| `max_overflow` of the live connection pool | 0 | The pool never grows past its share. A check that waits past its bound fails closed, as before |
| `pool_pre_ping` of the live connection pool | on | A connection lost to a restart or a failover is replaced at the next checkout |
| `LIVE_CHECK_POOL_SIZE` | 3 | No change (packet 053 round 4) |
| Request pool | default, 5 and overflow 10 | No change |
| Deadlines of AC-27 rules 18 and 21 | 4 seconds fail-closed limit, 1-second timer read, 2-second closure delivery, 1-second send deadline | No change |

What production must allow (ARCHITECTURE.md 6.8, OI-13):
- Each API process needs at most 34 connections to the central PostgreSQL instance.
- They are 15 for the request pool, 15 for the live connection pool, 3 for the live check pool and 1 for `LISTEN`.
- The live pools can use a transaction-pooling connection pooler, because each check is one short transaction. The `LISTEN` connection cannot (DEC-30.2).

### The burst tool
- Round 3 finding 2 (`clients.py:202`): a view reload that raises an exception counts as a failed reload, with the label `exception`.
  - A reload that has not ended 10 seconds after its socket closed counts as `unfinished`.
  - Round 2 (Codex finding 2 of `49940e6`): the 10 seconds start when the socket closes, not at the cleanup of the tool. A reload that ends after them also counts.
  - The rule applies to the in-process clients and to the clients of the child process.
- Round 3 finding 3 (`clients.py:113`): every `InvalidHandshake` in the handshake counts as a refused client. `InvalidMessage` and `InvalidStatus` are both kinds of it. The tool goes on.
- Round 3 finding 4: the drain check also waits for the handshakes that the server is still accepting. These are the connections inside `LiveRegistry.waiting()`.
- Round 3 finding 5 and round 4 nit 1: the loss test tags each pool checkout with the check that made it. It shows the pool and the backend of each query.
- Round 1 finding 5: the two reload paths stay. Each burst case records its reload path in `reload_path`, and the record labels it.
  - Reason: the same-process clients give the spread verdict. A new reload path changes the basis of every earlier round.
- New, for "record why": each burst case records the source of each `unavailable` close request in `unavailable_sources`.
  - The source is the name of the function that asked for the close, for example `_read_time_left`.
  - Round 1 named the timer `_watch_deadline`. Round 2 moved its read into `_read_time_left()`.

### Public interface
- `pm.db.engine`: `create_live_connection_engine(settings)` and `LIVE_CONNECTION_POOL_SIZE` (new).
- `pm.live.registry.LiveRegistry(..., connection_engine=None)`: the new `connection_engine` attribute. Without it, the registry engine.
- `app.state.live_connection_engine` (new).
- Round 2: `pm.auth.sessions.check_session_time_left()` (new). `LiveConnection(..., time_left=None)`: the new argument, a pair of loop time and seconds left. `LiveConnection._read_time_left()` (new).
- Round 2: `LiveClient.socket_closed()` and `LiveClient.closed_at` in the burst tool.
- `api/tests/measure/`: `LiveClient.failed_loads`, `phases.close_sources()` and the new notes `reload_path` and `unavailable_sources`.

### Inputs / outputs
- Inputs: no new input.
- Outputs: the JSON result of `make measure-live` has `reload_path` and `unavailable_sources` in each burst case. Failed reloads have the labels `exception` and `unfinished` beside the HTTP status codes.
- Error handling: no new error type. Each moved check keeps its fail-closed result.

### Examples
```text
burst_all_at_once: closures {"disconnected": 100}, unavailable_sources {}
reload_failures {"500": 1, "exception": 1, "unfinished": 2}
```

## Acceptance criteria
- AC1: The deadline timer, the subscribe check, the hand-off and the queue screen of each live connection use the live connection engine. It has 15 connections, no overflow and pre-ping. The request engine and the live check engine are separate.
- AC2: With every connection of the request pool held, an open live connection still runs each moved check. The deadline timer reads the session, a new subscription gets `subscribed`, and an access change delivers `subscription.closed` within 5 seconds. The connection stays open.
- AC3: When the live connection pool cannot reach the database, each moved check still fails closed. The deadline timer, the subscribe check and the hand-off each close the connection with `unavailable` within 5 seconds.
- AC4: The database ends every connection of the live connection pool. Then the deadline timer, the subscribe check and the hand-off each run a successful query. Each query runs on a new backend of that pool. The connection stays open.
- AC5: Five live connections run their deadline timer, a subscribe check and a hand-off at the same time. All 15 callers hold a connection of the live connection pool at once, with the request pool held. No connection closes.
- AC6: The fail-closed rules and deadlines do not change. The access check has 4 seconds. A timer read and a reconciliation query have 1 second each. A closure delivery has 2 seconds, and a send has 1 second. The live check pool keeps 3 connections.
- AC7: The loss test of packet 053 tags each checkout of the live check pool with the check that made it. After the loss, the access check and the reconciliation each check out a new backend of that pool.
- AC8: In the burst tool, a view reload that raises an exception counts as a failed reload. A reload that has not ended 10 seconds after the close also counts. This holds in both processes.
- AC9: An `InvalidMessage` in the handshake counts as a refused client, and the tool goes on.
- AC10: The drain check of a burst case also waits for the handshakes that the server is still accepting.
- AC11: Each burst case records its reload path and the source of each `unavailable` close request.
- AC12: The spec 053 security notes, its AC14, the `engine.py` docstring and the live pool tests name the real pool sizes. ARCHITECTURE.md 6.8 and spec 025 name the delay rule, the three pools and 34 connections for each API process. ARCHITECTURE.md keeps its CRLF line endings.
- AC13: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.
- AC14: The deadline timer starts from the seconds left that the admission read gave. While a connection opens, the timer makes no read, and nothing checks out a connection of the live connection pool.
- AC15: The deadline timer closes the connection with `session_ended` at the deadline that the admission gave. Its read at the deadline can run early by at most the time of the admission query. An early read that finds the session still valid re-arms the timer. The read at the deadline has a bound of 1 second. If the read fails or passes this bound, the timer closes the connection with `unavailable`. A connection can therefore stay open for at most 1 second past its deadline. Main has the same bound.
- AC16: A session that ends earlier than the admission deadline still closes within the reconciliation limit of 5 seconds.
- AC17: The 10-second reload grace starts when the socket closes. A reload that ends after the grace counts as failed, also when it ends before the cleanup of the tool.
- AC18: The record has the round 2 numbers beside the round 1 numbers. It names the function that asked for each `unavailable` close, and it states only what the probes confirm.
- AC19: When the admission waits 1.5 seconds for a request pool connection, the timer does not read or close before the real deadline. It closes with `session_ended` at that deadline.
- AC20: A timer read at a deadline waits about 0.7 seconds for a connection of the live connection pool. The timer then makes no early read before the real deadline.

## Security considerations
- Auth/authz impact: no change of rules. The moved checks run the same queries with the same runtime role. They keep their fail-closed results and deadlines. A full request pool no longer makes them close a connection.
- The check before send (AC-27 rule 5) stays the primary control. It still runs in the hand-off transaction after both locks.
- The lock order of DEC-29.4 does not change. The hand-off takes the same locks in the same order on another pool.
- Input handling or injection risk: none.
- Secrets or credential handling: the live connection engine uses the same runtime URL and TLS arguments as the request engine, with `hide_parameters`. No new secret.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: each API process opens up to 15 more connections to PostgreSQL, 34 in total.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: `test_moved_checks_fail_closed_when_database_unreachable` shows that the new pool does not hide a database loss.
- Round 2: the admission query keeps its conditions and adds one column. The timer still reads the session at each deadline with database time. The reconciliation still closes a session that ends early (AC16).

## Edge cases
- More than 15 checks of live connections at the same time: the others wait for a free connection. Each wait counts inside its own bound.
- 15 stalled hand-offs at the same time: each holds its connection for up to its 1-second send deadline. A deadline timer read in that second can then fail closed for its connection only.
- A cancelled check ends in the supervised cleanup, which returns its connection to the live connection pool.
- Every connection of the pool is lost: pre-ping replaces each one at its next checkout (AC4).
- A reload that is still in its 300 ms window at the close: it has 10 seconds to end before it counts as `unfinished`.

## Test guidance
- AC1 -> `api/tests/test_live_connection_engine.py::test_connection_checks_have_their_own_pool`
- AC2 -> `api/tests/test_live_connection_engine.py::test_moved_checks_run_when_request_pool_is_exhausted`
- AC3 -> `api/tests/test_live_connection_engine.py::test_moved_checks_fail_closed_when_database_unreachable` (three cases)
- AC4 -> `api/tests/test_live_connection_engine.py::test_moved_checks_reopen_after_loss`
- AC5 -> `api/tests/test_live_connection_engine.py::test_all_callers_at_once_close_nothing`
- AC6 -> `api/tests/test_live_connection_engine.py::test_deadlines_do_not_change`
- AC7 -> `api/tests/test_live_access_engine.py::test_connections_reopen_after_loss`
- AC8 -> `api/tests/test_measure_live_tool.py`: `test_reload_exception_is_counted`, `test_unfinished_reload_is_counted`, `test_child_counts_reload_exceptions`
- AC9 -> `api/tests/test_measure_live_tool.py::test_invalid_message_is_a_refused_client`
- AC10 -> `api/tests/test_measure_live_tool.py::test_drain_waits_for_handshakes`
- AC11 -> `api/tests/test_measure_live_tool.py`: `test_close_sources_are_recorded`, `test_burst_case_names_its_reload_path`
- AC12 -> review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators
- AC13 -> `docs/reviews/live-acceptance-measurement.md`, the new section
- AC14 -> `api/tests/test_live_timer_admission.py::test_timer_starts_from_admission_without_pool_checkout`
- AC15 -> `api/tests/test_live_timer_admission.py`: `test_timer_closes_at_the_admission_deadline`, `test_slow_admission_query_rearms_and_closes_at_the_deadline`
- AC16 -> `api/tests/test_live_timer_admission.py::test_early_expiry_still_closes_on_time`
- AC17 -> `api/tests/test_measure_live_tool.py`: `test_reload_grace_starts_at_socket_close`, `test_late_reload_counts`
- AC18 -> `docs/reviews/live-acceptance-measurement.md`, sections 14.2, 14.3 and 14.6
- AC19 -> `api/tests/test_live_timer_admission.py::test_admission_checkout_wait_does_not_make_the_timer_early`
- AC20 -> `api/tests/test_live_timer_admission.py::test_timer_checkout_wait_does_not_make_the_next_read_early`

## Results (2026-12-16)
The record is `docs/reviews/live-acceptance-measurement.md`, section 14.
- `make measure-live` (start 16:37 UTC): exit status 0, no problem. R-038 burst: Pass.
  - The spread case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - The all-at-once stress cases lost 18 and 27 of 100 connections, one at a time. In round 3 of packet 053 they lost 9 and 5.
  - The close-source probe names the deadline timer (`_watch_deadline`) for every lost connection. The subscribe check and the hand-off asked for no `unavailable` close.
  - The timer read the session when a connection opened. In the burst, the pool wait p95 was about 660 ms and the maximum 1.7 seconds.
  - The pool probe also saw 34 and 42 checkout waits that ended without a connection. The probe does not name the caller of these waits.
- `make measure-at130` (run `5be89558bb4f`): Pass for the scoped rerun. Whole sample p95 676.7 ms, n 200, 0 misses.
- So the expected result of the brief holds only in part. The spread case passes, but the stress cases lose connections through a moved check, the deadline timer.
- This packet tries no second design. Refer to "Questions for David".

Round 2 (option A), record section 14.6:
- `make measure-live` (start 18:15 UTC): exit status 0, no problem. R-038 burst: Pass.
- Every case reconnected 100 of 100 clients and subscribed 90 of 90. The close-source probe recorded no `unavailable` close request in any case.
- Spread case margins: pool wait maximum 296.4 ms against the 1-second timer bound. Write response p95 473.7 ms against 1,000 ms.
- The live connection pool stays at 15. The stress cases had no checkout wait that ended without a connection.
- `make measure-at130` (run `2299ab20ce2c`): Pass for the scoped rerun. Whole sample p95 634.2 ms, n 200, 0 misses.

Round 3: the change moved the clock only. The pool callers did not change, so no new measurement ran. The round 2 numbers stay the result.

Round 4, record section 14.8:
- The `cancelled` reload count changes how a burst case counts, so `make measure-live` ran once (start 20:23 UTC). Exit status 0, no problem. R-038 burst: Pass.
- The spread case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
- The spread margins were smaller: pool wait maximum 1,559.2 ms, write response p95 1,944.7 ms.
- The separate-process stress case lost all 100 connections. The access check failed closed once (`_fail_closed`), because two examinations passed their 2-second bound.
- The examination opens one snapshot for each user. Its snapshots took up to 257.9 ms each for 20 users. This is the open risk of the set-based examination.

## Questions for David
- Answered on 2026-12-16: option A. Round 2 builds it.
- **The deadline timer in an all-at-once burst.** Options:
  - A (recommended). The handshake admission already reads the session. The same query also reads the time left, and the timer starts from that value. A burst then makes 100 fewer reads in the live connection pool at the worst moment.
  - B. A larger live connection pool, for example 30. Each API process then needs up to 49 connections.
  - C. Accept the stress result. The spread case passes, and the web client spreads every reconnect since packet 053.

## Open risks
- The size of 15 is a share. Many live connections that open at the same moment wait for each other in this pool.
  - Round 1: the all-at-once stress cases lost 18 and 27 of 100 connections through the timer read at connect time.
  - Round 2 removes that read. The stress cases lost no connection. The stress pool wait still reached 1.3 to 1.6 seconds.
  - A timer read at a deadline that waits more than 1 second still closes its connection. In a burst, few deadlines come at the same moment.
- The stress cases slow the writes: a write response p95 of 1,888.7 ms in round 2. They give no verdict.
- In the round 2 server-process stress case, the slowest examination took 2,003.7 ms. It finished, but at its 2-second bound.
- In round 4 the examination passed its bound twice in a stress case. The access check failed closed and closed all 100 connections of the case.
  - Packet 056 replaces the per-user snapshots with one snapshot for each examination. Its record is section 15 of the measurement record.
- In round 4 the spread case write response p95 was 1,944.7 ms. The tool reports it, but no verdict reads it.
- One measurement run is one sample of the machine load.
- The handshake admission still waits for the request pool. Under a full request pool a handshake can take longer, but it does not fail closed.
- The examination opens one snapshot for each user. Under burst load its p95 was 1.1 to 2.0 seconds for 20 users, against a 2-second bound (packets 053 and 055).
  - Closed by packet 056: one snapshot and set-based queries for every user of an examination.
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025).

## Follow-ups
- Codex F1 of `e84d109`: enforce the absolute expiry without a database read, and test a live pool with all 15 connections taken. Done in packet 059 (round 2), after DEC-49 limited the re-read of SES-01 (implementation) item 7 to the idle deadline. The connection closes at the absolute deadline without a read.
- Codex F2 of `e84d109`: make the AC5 test wait for the timer reads before it cancels them. Done in packet 059.
- Codex finding 3 of `49940e6`: the child process gives an `OSError` reload the status 0. A later tool packet labels it. Done in packet 059: the label `oserror`.
- Codex finding 2 of `dee3e4b`: a late HTTP 500 reload counts twice. The cleanup counts a pending task with several column reloads as one failure. Done in packet 059.
- Codex finding 3 of `dee3e4b`: the exhausted-pool test (AC2) does not trigger the queue screen. Done in packet 059.
- Codex F3 of `bbac238` (`burst_child.py:52`): the child process still counts an `OSError` reload under the label `status`. Done in packet 059.
- A set-based examination across users, if the number of users with subscriptions grows. Done in packet 056 (`docs/specs/056-set-access-examination.md`).
- Jitter on the immediate reconnect after `online`, if the site-wide risk shows in production.
- Packet 053 round 3: the steady count, the slow-client closures and the stall waits of the tool. None of them gives a verdict.

## Decision log
- 2026-12-16: a separate live connection pool, not a larger live check pool. A per-connection check must not take the connection of a process-wide check.
- 2026-12-16: 15 connections, no overflow. One connection for each caller needs up to 3,000 connections. 15 keeps the capacity that these callers had in the request pool.
- 2026-12-16: the queue screen moves with the hand-off. It runs in the writer task and fails closed after 1 second, as the deadline timer does.
- 2026-12-16: the handshake admission stays on the request pool. It is not a fail-closed check.
- 2026-12-16: the two reload paths of the burst tool stay, with a label. A new path for the same-process clients changes the basis of the spread verdict and of every earlier round.
- 2026-12-16: the measurement showed more stress-case losses, all through the deadline timer. The packet records the cause and asks David. It tries no second design, as the brief requires.
- 2026-12-16, round 2: David chose option A. The admission read gives the first deadline. The live connection pool stays at 15.
- 2026-12-16, round 2: a new function `check_session_time_left()`, not a new field of `ActiveSession`. Every HTTP request uses `check_session()`, and it does not need the time left.
- 2026-12-16, round 2: the reload grace starts at the first close of the socket. The reader sees a server close, and `close()` marks a close by the tool.
- 2026-12-16, round 3: the admission and the timer read at each deadline take the loop clock after the pool checkout and before the query.
- 2026-12-16, round 3: the generalising check found no other pair of a loop clock and a database time left. The hand-off already takes its clock after the checkout. The reconciliation and the access watcher read no time left.
- 2026-12-16, round 4: the timer design stays (David, option A). AC15 allows an early read by at most the admission query time, followed by a re-arm.
- 2026-12-16, after round 4: AC15 states the 1-second bound of the deadline read and the `unavailable` close (David). A close without a database read is a Follow-up.
- 2026-12-16, round 4: the stress-case loss of the rerun comes from the per-user examination. The packet records it and tries no other design.
