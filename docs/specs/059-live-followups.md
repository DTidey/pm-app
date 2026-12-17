# Live follow-ups of packets 055 and 056

**Spec file:** `docs/specs/059-live-followups.md`  
**Spec slug:** live-followups  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-17

## Problem statement
- Packets 055 and 056 left open live follow-ups. David chose this packet on 2026-12-17.
- Codex F1 of `e84d109` (packet 055): the deadline timer reads the session at every deadline, also at the absolute expiry.
  - The absolute expiry never moves later. The admission read already knows it.
  - With all 15 connections of the live connection pool taken, the read waits 1 second and closes the connection with `unavailable`, not `session_ended`.
- Codex F2 of `e84d109`: the AC5 test of spec 055 cancels the timer reads after the barrier. It does not wait for the reads, so it does not show that they succeed.
- Codex R3 finding 1 of packet 056: three bulk reads of the set-based examination load and decode their full result in one step before the first row is used.
  - The reads are the notifications of up to 500 recipients, the memberships and the closure drains.
  - The async psycopg cursor of SQLAlchemy calls `fetchall()` inside `execute()`. No event loop turn comes between the rows.
- The burst tool of `api/tests/measure/` still has three counting defects:
  - Codex finding 3 of `49940e6` and F3 of `bbac238`: the child process counts an `OSError` reload under the label `status`, together with the HTTP status failures.
  - Codex finding 2 of `dee3e4b`: a late HTTP 500 reload counts twice. The cleanup counts a pending task with several column reloads as one failure.
  - Codex finding 3 of `dee3e4b`: the exhausted-pool test (AC2 of spec 055) does not trigger the queue screen.
- Goal: close each of these follow-ups with no change of an access rule or a deadline.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rule 21 | C | 03-access-control.md, section 2.5 | No change of the rule. The timer closes at the absolute expiry without a database read |
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | No change. The fail-closed results and the deadlines stay. The examination streams three bulk reads |
| AC-27 rules 17 to 20 | C | 03-access-control.md, section 2.5 | No change. The examination keeps one snapshot and the same results |
| SES-01 item 7 | C | ARCHITECTURE.md, section 5 | No change. The timer still re-reads the session at an idle deadline, because another tab can extend it |
| DEC-45.8 | C | 07-decision-register.md | No change. The reconciliation still closes a session that ends early |
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the burst cases. The burst tool counts each failed reload once, with its own label |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again (scoped rerun) |

Requirement text that this packet applies (quoted):
- AC-27 rule 21: "When the idle or absolute session deadline passes, the server must close the connection without waiting for the next event (SES-01)."
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."
- ARCHITECTURE.md 5, SES-01 item 7: "The hub re-reads the session deadlines from the database before it closes a connection, because HTTP activity in another tab can extend the idle deadline."

The absolute deadline does not move later (`refresh_activity()` changes only the idle clock). So the re-read of SES-01 item 7 adds nothing at the absolute expiry. This packet changes no confirmed (C) requirement.

## Scope
In scope:
- `api/src/pm/auth/sessions.py`: `check_session_time_left()` also returns the seconds left until the absolute expiry.
- `api/src/pm/live/router.py` and `api/src/pm/live/connection.py`: the admission gives the timer the loop time of the absolute expiry. The connection closes then without a read.
- `api/src/pm/live/set_checks.py`, `api/src/pm/live/affected.py` and `api/src/pm/live/access.py`: the three bulk reads stream through a server-side cursor.
- `api/tests/measure/clients.py`, `api/tests/measure/burst_child.py` and `api/tests/measure/phases.py`: the counting defects of the burst tool.
- Tests: `api/tests/test_live_absolute_expiry.py` (new), `api/tests/test_live_set_stream.py` (new), the AC2 and AC5 tests of `api/tests/test_live_connection_engine.py`, and the tool tests in `api/tests/test_measure_live_tool.py`.
- The live tests that expect a timer read at the absolute expiry or that return the admission pair: `test_live_timer_admission.py`, `test_live_close_first.py` and `test_live_cancel.py`.
- Docs sync: ARCHITECTURE.md 6.4 and 6.8 (CRLF kept), the Follow-ups of specs 055 and 056.
- A new round section in `docs/reviews/live-acceptance-measurement.md`. The earlier numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- Jitter on the immediate reconnect after `online`. The packet 053 tool counts without a verdict. The typed array parameter of the policy selectors.
- The topic queries of the examination (`readable_tasks()`, the board read and the scope read). Their rows are at most the IDs that the examination sends. They keep `execute()`.
- `docs/requirements/`, the ADRs, the DECs, other specs than 025, 053, 055 and 056, migrations, dependencies, `.github/` and `api/src/pm/operator/`.
- `api/tests/test_scale_load.py`, the tests of `api/tests/test_live_set_batches.py`, and AC11 and the 0.13-second line of spec 056. Packet 058 changes them.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- One API process serves every live connection (DEC-28.6).
- The absolute expiry of a session row never moves later. Only a test or an operator moves it earlier, and the reconciliation covers that case (spec 055, AC16).
- The loop clock of the API process and the clock of PostgreSQL advance at the same rate.

## Proposed behavior / API
### The absolute expiry without a read (Codex F1 of `e84d109`)
- `check_session_time_left()` reads one more column: the seconds left until `absolute_expires_at`. The conditions of the query do not change.
- The router takes the loop time after the pool checkout and before the query, as in packet 055. It also takes the loop time after the query.
- The admission gives the connection the loop time of the absolute expiry: the clock before the query plus the absolute seconds left.
  - The clock comes before the query, so the expiry is never late. It can be early by at most the admission query time.
- At `run()`, the connection sets a loop timer for that time. When it fires, it asks for a close with `session_ended`. It makes no database read.
- The read at a deadline stays only for an earlier end, that is the idle deadline:
  - Each read gives a deadline window: from its clock before the query plus the seconds left, to its clock after the query plus the seconds left.
  - When the absolute expiry is at or before the end of this window, the absolute expiry is the earlier deadline, or it comes at most one query time after it. The timer then makes no read. The expiry timer closes the connection.
  - Else the timer sleeps until the start of the window and reads the session, as before. A valid session re-arms the timer. The read keeps its 1-second bound and its `unavailable` close.
- A timer read at an idle deadline can still wait for the pool at the absolute expiry. The expiry timer then closes the connection with `session_ended` at its time. The first close reason wins (`request_close()`).
- A connection without an admission value (only in tests) has no expiry timer. Its timer reads at each deadline, as before.
- An earlier end (sign-out, revocation, suspension, or a moved absolute deadline) still closes through `session_ended` or the reconciliation within 5 seconds.

Choice of the close time:

| Option | Close time | Result |
|---|---|---|
| (a) Clock before the query plus the seconds left | Never late. Early by at most the admission query time | Chosen. It follows the packet 055 rule that the timer is never late |
| (b) Clock after the query plus the seconds left | Never early. Late by at most the admission query time, with no bound | Rejected. A slow query keeps a connection open past its absolute expiry |
| (c) A read at the expiry with a shorter bound | Still depends on the live connection pool | Rejected. A full pool still closes with `unavailable` |

### The AC5 test of spec 055 (Codex F2 of `e84d109`)
- The test records each timer read that ends with a value.
- After the barrier, it waits until each of the five extra timers has finished its read, with the request pool still held. Only then does it cancel the timers.

### Streamed bulk reads (Codex R3 finding 1 of packet 056)
Choice: `AsyncConnection.stream()` with the execution option `yield_per`, and `AsyncResult.partitions()`.
- Source: the SQLAlchemy 2.1 documentation of `AsyncConnection.stream()` and `AsyncResult.partitions()`, and the installed dialect `sqlalchemy/dialects/postgresql/psycopg.py` (2.1.10).
- The plain async psycopg cursor calls `fetchall()` inside `execute()` ("sqlalchemy result is not async, so need to pull all rows here"). The server-side cursor does not. It sends `DECLARE`, then one `FETCH` of `yield_per` rows for each part.
- psycopg 3 runs a named cursor as a `DECLARE ... CURSOR` inside the current transaction. So every part comes from the one REPEATABLE READ snapshot.
- `STREAM_ROWS` is 500 (P). The new helper `streamed()` yields one part at a time and gives the event loop one turn after each part.
- `_notified()` and the membership read of `_starts()` read their rows through `streamed()`. Their ID lists keep their parts of 500.
- `_frame_rows()` reads the drains through `union_stream()`. It builds its parts with the same `batched()` as `union_rows()`, so the branch and bind limits do not change.
- The query count of AC2 of spec 056 does not change: one statement for each part, as SQLAlchemy reports it.

### The burst tool
- A reload function returns True when one of its GET requests failed. It records that failure itself, with its label.
- `LiveClient._load()` counts a late reload as `unfinished` only when the reload function recorded no failure. So a late HTTP 500 reload counts once, under `500`.
- The child process labels each failed GET with its HTTP status, for example `500`, as the in-process clients do. A refused or reset GET (`OSError`) has the label `oserror`. The label `status` goes away.
- Each load task holds the number of reloads that it still owes. At the cleanup, a task that has not ended counts each owed reload as `unfinished`. A task that ended in `CancelledError` counts each owed reload as `cancelled`.
- The AC2 test of spec 055 also fills the queue of the connection with 501 event frames of unreadable tasks. The writer then runs the queue screen through the live connection pool, with the request pool held. The screen drops the frames, and the connection stays open.

### Public interface
- `pm.auth.sessions.check_session_time_left()` returns `(ActiveSession, seconds left, absolute seconds left)`.
- `pm.live.router.Admission`: `time_left` becomes `(clock before the query, seconds left, clock after the query)`. New field `expires_at`.
- `pm.live.connection.LiveConnection(..., expires_at=None)`: the new argument. `LiveConnection._time_left()` returns the clock after the query as a third value.
- `pm.live.set_checks.STREAM_ROWS`, `streamed()` and `union_stream()` (new).
- `api/tests/measure/clients.py`: `Refetch` returns `bool`. `HttpReloads.failures` becomes a `Counter` of labels.

### Inputs / outputs
- Inputs: no new input.
- Outputs: no new frame, no new close reason and no new log line. The burst tool record has the label `oserror` and HTTP status labels in place of `status`.
- Error handling: no new error type. Each check keeps its fail-closed result.

### Examples
```text
absolute expiry at 12:00:00.000, idle deadline at 12:10:00, pool full
before: read at 12:00:00.000, pool wait 1 s, close 4002 unavailable at 12:00:01.0
after:  no read, close 4001 session_ended at 12:00:00.000 (early by at most the admission query)
child reload failures: {"500": 1, "oserror": 2}   (before: {"status": 3})
```

## Acceptance criteria
- AC1: A connection whose absolute expiry comes before its idle deadline closes with `session_ended` at the absolute expiry that the admission gave. The timer makes no session read for it. The close is never late, and it is early by at most the admission query time.
- AC2: With all 15 connections of the live connection pool held, a connection still closes with `session_ended` at its absolute expiry, within 0.5 seconds. No read of the live connection pool takes place.
- AC3: The timer still reads the session at an idle deadline that comes before the absolute expiry. A valid session re-arms the timer, and the later absolute expiry closes the connection without a read. A failed read or a read past its 1-second bound still closes with `unavailable`. A timer read that waits for the pool at the absolute expiry ends with `session_ended` at the expiry.
- AC4: The deadlines and fail-closed rules do not change. A session that ends earlier than the admission deadline still closes within the reconciliation limit. The tests of packet 055 for AC6, AC15, AC16, AC19 and AC20 still pass, with the read expectations of AC1.
- AC5: The AC5 test of spec 055 waits until each of the five extra timers has ended its session read with a value, before it cancels them. The request pool stays held during the wait.
- AC6: The notification read, the membership read and the drain read of the examination stream their rows through a server-side cursor, at most 500 rows for each fetch. With more rows than one fetch, the event loop runs another task while only a part of the result is decoded. The test counts loop turns and decoded values, with no wall-clock limit.
- AC7: The streamed reads keep the one REPEATABLE READ snapshot, the batch limits and the fail-closed bound. The equivalence tests and the query count test of packet 056 pass unchanged.
- AC8: The child process of the burst tool labels a refused or reset reload `oserror` and an HTTP failure with its status. It does not use the label `status`.
- AC9: A late HTTP 500 reload counts once, in both processes. At the cleanup, a load task with several owed column reloads counts each one.
- AC10: The exhausted-pool test (AC2 of spec 055) triggers the queue screen. The screen runs on the live connection engine, with every request pool connection held, and the connection stays open.
- AC11: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.
- AC12: The Follow-ups of specs 055 and 056 mark each closed item as done in packet 059. ARCHITECTURE.md 6.4 and 6.8 name the expiry timer and the streamed reads, and they keep their CRLF line endings.

## Security considerations
- Auth/authz impact: no rule changes. AC-27 rule 21 still closes the connection at the earlier deadline. The absolute expiry now closes it without a read, so a full live connection pool cannot turn `session_ended` into a later `unavailable` close.
- The close at the absolute expiry is never late. It can be early by the admission query time. An early close is safe: the client reads `/me` and gets the real session state (DEC-48, packet 029).
- The idle deadline still needs a read, because another tab can extend it (SES-01 item 7). That read keeps its 1-second bound and its fail-closed `unavailable` close.
- The hand-off keeps its delivery guard. It locks the session row and checks both deadlines before each send (spec 025, section d2). This packet does not change it.
- Streamed reads: the same statements, the same bound parameters and the same snapshot. A server-side cursor lives only inside the snapshot transaction. A cancelled examination discards its connection, as before.
- Input handling or injection risk: none. The cursor name comes from SQLAlchemy. Every value is a bound parameter.
- Secrets or credential handling: none. The burst tool keeps its tokens on standard input.
- Data exposure or privacy impact: none. No new frame and no new field.
- File system access impact: none.
- Network or external service impact: each streamed read makes one more round trip for each 500 rows. The live pools do not change.
- Dependency or supply-chain impact: none. No new dependency and no migration.
- Security notes for reviewers/testers: `test_absolute_expiry_closes_with_the_pool_full` shows the close without the pool. `test_idle_read_still_fails_closed` shows that the read keeps its fail-closed close.

## Edge cases
- The idle deadline and the absolute expiry are less than one query time apart: the timer makes no read, and the expiry timer closes the connection. The close is then at most one query time after the idle deadline.
- An operator moves `absolute_expires_at` earlier after the handshake: the reconciliation or the next timer read closes the connection, as in spec 055 AC16.
- A connection closes for another reason before its expiry: `run()` cancels the expiry timer in its cleanup.
- An examination that ends during a streamed read: the cancel reaches the fetch. The snapshot connection is discarded, and the server-side cursor ends with its transaction.
- A streamed read with no row: one `DECLARE` and one empty fetch, as one statement in the query count.
- A child reload whose status line has no status code: the label `0`, as before.

## Test guidance
- AC1 -> `api/tests/test_live_absolute_expiry.py::test_absolute_expiry_closes_without_a_read`, `api/tests/test_live_timer_admission.py::test_timer_closes_at_the_admission_deadline`
- AC2 -> `api/tests/test_live_absolute_expiry.py::test_absolute_expiry_closes_with_the_pool_full`
- AC3 -> `api/tests/test_live_absolute_expiry.py`: `test_idle_read_rearms_then_expiry_closes_without_a_read`, `test_idle_read_still_fails_closed`, `test_expiry_wins_over_a_waiting_read`
- AC4 -> `api/tests/test_live_timer_admission.py`, `api/tests/test_live_connection_engine.py::test_deadlines_do_not_change`, `api/tests/test_live_deadlines.py`, `api/tests/test_live_close_first.py`, `api/tests/test_live_cancel.py`
- AC5 -> `api/tests/test_live_connection_engine.py::test_all_callers_at_once_close_nothing`
- AC6 -> `api/tests/test_live_set_stream.py`: `test_streamed_decodes_one_part_at_a_time`, `test_drains_stream_before_the_result_is_decoded`, `test_inbox_reads_stream`
- AC7 -> `api/tests/test_live_set_examination.py`, `api/tests/test_live_set_checks.py`, `api/tests/test_live_set_batches.py` (unchanged), `api/tests/test_live_set_stream.py::test_stream_stays_in_the_snapshot`
- AC8 -> `api/tests/test_measure_live_tool.py::test_child_labels_oserror_apart_from_status`
- AC9 -> `api/tests/test_measure_live_tool.py`: `test_late_failed_reload_counts_once`, `test_owed_column_reloads_count_each`
- AC10 -> `api/tests/test_live_connection_engine.py::test_moved_checks_run_when_request_pool_is_exhausted`
- AC11 -> `docs/reviews/live-acceptance-measurement.md`, the new section
- AC12 -> review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators

## Results (2026-12-17)
The record is `docs/reviews/live-acceptance-measurement.md`, section 16.

## Questions for David
- None.

## Open risks
- One measurement run is one sample of the machine load.
- The close at the absolute expiry can be early by the admission query time. Under burst load that query can take some hundred milliseconds. The client then reads `/me`, which still finds the session valid for that short time.
- A streamed read makes one more round trip for each 500 rows. A very large result therefore takes longer, but the loop stays responsive and the fail-closed bound still fires.
- A named cursor uses the fast-start plan setting of PostgreSQL (`cursor_tuple_fraction`). The plans of the three reads can differ from the plans of `execute()`. Their indexes and filters do not change.

## Follow-ups
- None new. The out-of-scope items stay in the Follow-ups of specs 053, 055 and 056.

## Decision log
- 2026-12-17: the absolute expiry closes through a loop timer from the admission value, not through a read. Reason: the absolute expiry never moves later, so a read adds nothing, and a full pool cannot delay the close.
- 2026-12-17: the expiry time is the clock before the admission query plus the seconds left (option a). Reason: never late, as the packet 055 timer rule requires.
- 2026-12-17: the timer skips a read when the absolute expiry is inside or before the deadline window of the last read. Reason: two clocks give no exact equality, and the window bounds the error by one query time.
- 2026-12-17: `AsyncConnection.stream()` with `yield_per` and `partitions()`. Reason: the documented SQLAlchemy 2.1 path to a psycopg 3 server-side cursor. The plain async cursor always fetches every row in `execute()`.
- 2026-12-17: the topic queries keep `execute()`. Reason: their rows are at most the IDs that the examination sends. The brief names three reads.
- 2026-12-17: the child labels a failed GET with its HTTP status, as the in-process clients do. Reason: one name for one thing in both processes.
