# Live follow-ups of packets 055 and 056

**Spec file:** `docs/specs/059-live-followups.md`  
**Spec slug:** live-followups  
**Status:** Done (round 4)  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-17

## Problem statement
- Packets 055 and 056 left open live follow-ups. David chose this packet on 2026-12-17.
- Codex F1 of `e84d109` (packet 055): the deadline timer reads the session at every deadline, also at the absolute expiry.
  - With all 15 connections of the live connection pool taken, that read waits 1 second. Then it closes the connection with `unavailable`, not `session_ended`.
  - Round 1 stopped at this item, because SES-01 (implementation) item 7 was C and required the read. Round 2: DEC-49 limits that re-read to the idle deadline.
- Codex F2 of `e84d109`: the AC5 test of spec 055 cancels the timer reads after the barrier. It does not wait for the reads, so it does not show that they succeed.
- Codex R3 finding 1 of packet 056: three bulk reads of the set-based examination decode their full result at once. This happens before the first row is used.
  - The reads are the notifications of up to 500 recipients, the memberships and the closure drains.
  - The async psycopg cursor of SQLAlchemy calls `fetchall()` inside `execute()`. No event loop turn comes between the rows.
- The burst tool of `api/tests/measure/` still has three counting defects:
  - Codex finding 3 of `49940e6` and F3 of `bbac238`: the child process counts an `OSError` reload under the label `status`. HTTP status failures have the same label.
  - Codex finding 2 of `dee3e4b`: a late HTTP 500 reload counts twice. The cleanup counts a pending task with several column reloads as one failure.
  - Codex finding 3 of `dee3e4b`: the exhausted-pool test (AC2 of spec 055) does not trigger the queue screen.
- Goal: close each of these follow-ups with no change of an access rule or a deadline, except the one change that DEC-49 decides.
- Round 2 (Codex review of `f30d1a1`, David's answers of 2026-12-17):
  - DEC-49 (option A): item 2 is in scope. The code of the round 1 proposal comes in.
  - Option A for AT-130: one more run of `make measure-at130` on a quieter host.
  - Finding 4: a reload that the cleanup cancels counts as `unfinished` and then again as `oserror`.
  - Finding 5: the stream test asserts the cap through the constant of the code.
  - Finding 6: ARCHITECTURE.md 6.4 promises a fixed number of round trips.
  - Findings 7 and 8: an emoji in the PR draft, and two STE errors.
- Round 3 (Codex review of `71cb518`):
  - Finding 1: a cancel in the pacer step of the drain read left the async generator of `union_stream()` open at its `yield`. Its finalizer closed the server-side cursor later, in another task. That close can race the snapshot rollback and the return of the connection to the pool.
  - Finding 2: spec 025 and the timer row of spec 055 still state the re-read at every deadline.
  - Not changed: the lateness of the close at the idle deadline and at the absolute deadline stays inside the AC9 bound. Refer to "Follow-ups".
- Round 4 (Codex review of `eb0d6b5`):
  - Finding 1: `aclosing()` closes the generator, but not the server-side cursor. `AsyncConnection.stream()` skips `AsyncResult.close()` on `GeneratorExit`. So PostgreSQL keeps the cursor open until the rollback.
  - Finding 2: the pool row of ARCHITECTURE.md 6.8 has no "Superseded by DEC-49" note. Two rows of spec 025 still state the re-read at every deadline.
  - Finding 3: one sentence of this spec has 26 words.
  - Not changed: the timer lateness points (as in round 3) and the counting unit of a task reload in the burst tool. Refer to "Follow-ups".

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| SES-01 (implementation) item 7 | C | ARCHITECTURE.md, section 4.3 | Revised by DEC-49: the re-read before a close applies to the idle deadline only |
| DEC-49 | C | 07-decision-register.md, section 5.28 | New. Records the decision of David on 2026-12-17 |
| AC-27 rule 21 | C | 03-access-control.md, section 2.5 | No change of the rule. The connection closes at the absolute deadline without a database read |
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | No change. The fail-closed results and the deadlines stay. The examination streams three bulk reads |
| AC-27 rules 17 to 20 | C | 03-access-control.md, section 2.5 | No change. The examination keeps one snapshot and the same results |
| DEC-45.8 | C | 07-decision-register.md | No change. The sign-out signal, the reconciliation and the delivery guard stay |
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the burst cases. The burst tool counts each failed reload once, with its own label |
| AT-89 | C | 03-access-control.md | No change. The close at the absolute deadline is not early |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again (scoped rerun), twice |

Requirement text that this packet applies (quoted):
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."
- AC-27 rule 21: "When the idle or absolute session deadline passes, the server must close the connection without waiting for the next event (SES-01)."
- SES-01 (implementation) item 5: "No request resets the absolute clock."
- SES-01 (implementation) item 7 before DEC-49. It was C (DEC-09, selected by DEC-31.1).
  - "The hub re-reads the session deadlines from the database before it closes a connection, because HTTP activity in another tab can extend the idle deadline."

DEC-49 changes this one C sentence. The register records the decision, and ARCHITECTURE.md keeps the old text in a "Superseded by DEC-49" note. This packet changes no other C requirement.

## Scope
In scope:
- `docs/requirements/07-decision-register.md`: DEC-49 (section 5.28), the DEC ranges, the ledger rows (CRLF kept).
- `docs/ARCHITECTURE.md`: section 4.3, SES-01 (implementation) item 7, and the pool row of section 6.8 (DEC-49). Section 6.4: the streamed reads (CRLF kept).
- `api/src/pm/auth/sessions.py`, `api/src/pm/live/router.py` and `api/src/pm/live/connection.py`: the close at the absolute expiry without a read.
- `api/src/pm/live/set_checks.py`, `api/src/pm/live/affected.py` and `api/src/pm/live/access.py`: the three bulk reads stream through a server-side cursor.
- `api/tests/measure/clients.py`, `api/tests/measure/burst_child.py` and `api/tests/measure/phases.py`: the counting defects of the burst tool.
- Tests: `api/tests/test_live_absolute_expiry.py` and `api/tests/test_live_set_stream.py` (new), the AC2 and AC5 tests of `api/tests/test_live_connection_engine.py`, and the tool tests in `api/tests/test_measure_live_tool.py`.
- The live tests that expect a timer read at the absolute deadline or that return the admission pair: `test_live_timer_admission.py`, `test_live_close_first.py` and `test_live_cancel.py`.
- Document tests: `tests/test_absolute_expiry_docs.py` (new). `tests/test_live_pool_docs.py` and `tests/test_session_bound_docs.py` accept the new wording and the later DEC range.
- Docs sync: the Follow-ups of specs 055 and 056.
- New round sections in `docs/reviews/live-acceptance-measurement.md`. The earlier numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- Jitter on the immediate reconnect after `online`. The packet 053 tool counts without a verdict. The typed array parameter of the policy selectors.
- The topic queries of the examination (`readable_tasks()`, the board read and the scope read). Their rows are at most the IDs that the examination sends. They keep `execute()`.
- Other requirement rules, the ADRs and other DECs than DEC-49. Other specs than 025, 053, 055 and 056, migrations, dependencies, `.github/` and `api/src/pm/operator/`.
- `api/tests/test_scale_load.py`, the tests of `api/tests/test_live_set_batches.py`, and AC11 and the 0.13-second line of spec 056. Packet 058 changes them.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- One API process serves every live connection (DEC-28.6).
- The examination passes Core `select()` statements to the streamed reads. SQLAlchemy ignores `yield_per` for a `text()` statement.
- The absolute expiry of a session row never moves later (SES-01 (implementation) item 5). Only a test or an operator moves it earlier, and the reconciliation covers that case (spec 055, AC16).
- The loop clock of the API process and the clock of PostgreSQL advance at the same rate.

## Proposed behavior / API
### The absolute expiry without a read (Codex F1 of `e84d109`, DEC-49)
- `check_session_time_left()` reads one more column: the seconds left until `absolute_expires_at`. The conditions of the query do not change.
- The router takes the loop clock after the pool checkout and before the query, as in packet 055. It also takes the loop clock after the query.
- The admission gives the connection the window of the absolute expiry: each of the two clocks plus the absolute seconds left. The real deadline lies inside this window.
- At `run()`, the connection sets a loop timer for the end of the window. When it fires, it asks for a close with `session_ended`. It makes no database read.
  - The close is never early. It is late by at most the admission query time.
  - Every hand-off still locks the session row and checks both deadlines with database time. So no frame leaves after the real deadline.
- The read at a deadline stays only for the idle deadline, which another tab can extend:
  - Each read gives the window of the earlier deadline: each clock of the read plus the seconds left.
  - When the absolute window starts inside or before the end of that window, the absolute expiry comes first, or at most two query times later. The timer then makes no read.
  - Else the timer sleeps until the start of the window and reads the session, as before. A valid session re-arms the timer. The read keeps its 1-second bound and its `unavailable` close.
- A timer read at an idle deadline can still wait for the pool at the absolute expiry. The expiry timer then closes the connection with `session_ended` at its time. The first close reason wins (`request_close()`).
- A connection without an admission value (only in tests) has no expiry timer. Its timer reads at each deadline, as before.
- An earlier end (sign-out, revocation, suspension, offboarding or a moved absolute deadline) still closes through `session_ended` or the reconciliation within 5 seconds.

Choice of the close time:

| Option | Close time | Result |
|---|---|---|
| (a) Clock before the query plus the seconds left | Never late. Early by at most the admission query time | Rejected. `test_absolute_deadline` (AT-89) closed 2 ms early |
| (b) Clock after the query plus the seconds left | Never early. Late by at most the admission query time | Chosen. The delivery guard stops every frame at the real deadline |
| (c) A read at the expiry with a shorter bound | Still depends on the live connection pool | Rejected. A full pool still closes with `unavailable` |

### The AC5 test of spec 055 (Codex F2 of `e84d109`)
- The test records each timer read that ends with a value.
- After the barrier, it waits until each of the five extra timers ends its read, with the request pool still held. Only then does it cancel the timers.

### Streamed bulk reads (Codex R3 finding 1 of packet 056)
Choice: `AsyncConnection.stream()` with the execution option `yield_per`, and `AsyncResult.partitions()`.
- Source: the SQLAlchemy 2.1 documentation of `AsyncConnection.stream()` and `AsyncResult.partitions()`. The installed dialect `sqlalchemy/dialects/postgresql/psycopg.py` (2.1.10) confirms the behaviour.
- The plain async psycopg cursor calls `fetchall()` inside `execute()` ("sqlalchemy result is not async, so need to pull all rows here"). The server-side cursor does not. It sends `DECLARE`, then one `FETCH` of `yield_per` rows for each part.
- psycopg 3 runs a named cursor as a `DECLARE ... CURSOR` inside the current transaction. So every part comes from the one REPEATABLE READ snapshot.
- `STREAM_ROWS` is 500 (P). The new helper `streamed()` yields one part at a time and gives the event loop one turn after each part.
- `_notified()` and the membership read of `_starts()` read their rows through `streamed()`. Their ID lists keep their parts of 500.
- `_frame_rows()` reads the drains through `union_stream()`. It builds its parts with the same `batched()` as `union_rows()`, so the branch and bind limits do not change.
- The statement count of AC2 of spec 056 does not change: one statement for each part, as SQLAlchemy reports it. The round trips are not fixed: each further 500 rows add one fetch (round 2, finding 6).

Options compared:

| Option | What it does | Result |
|---|---|---|
| (a) `stream()` with `yield_per` | A server-side cursor fetches 500 rows at a time | Chosen. The documented path, with no new dependency |
| (b) `execute()` with a smaller `LIMIT` and keyset pages | More statements, each with all rows decoded at once | Rejected. It changes the query count of spec 056 and the drain limit |
| (c) `execute()` and the pacer only | The pacer yields between rows, but after all rows are decoded | Rejected. That is the defect of the finding |

Round 3 (finding 1): the scoped close of each stream.
- `streamed()` and `union_stream()` are async generators, and each one owns an open server-side cursor.
- Every consumer iterates them inside `contextlib.aclosing()`. A cancel then closes the cursor in the consuming task, before its transaction ends.
- `union_stream()` closes its inner `streamed()` the same way.
- The generalising check found five places. They are the drain read (`access.py`), the notification and membership reads (`affected.py`), `union_stream()` itself and the `notifies()` loop of the hub on the `LISTEN` connection.
- The snapshot helpers (`read_snapshot()`, `actor_snapshot()` and `actors_snapshot()`) are context managers. An `async with` already closes them in the task.

Round 4 (finding 1): the explicit close of the result.
- SQLAlchemy 2.1.10 `AsyncConnection.stream()` closes its `AsyncResult` only when the block ends without an exception. On `GeneratorExit` or another exception it skips the close.
- `streamed()` therefore calls `await result.close()` in a `finally` block inside the `stream()` block. An `await` in `finally` is allowed during `aclose()`.
- `AsyncResult.close()` closes the SQLAlchemy result and its psycopg `AsyncServerCursor`. psycopg takes the connection lock. Inside an open transaction it sends `CLOSE` with the cursor name.
- If the transaction is idle or broken, psycopg sends nothing. A cursor without `WITH HOLD` then has already gone with the transaction.
- The generalising check found one `stream()` in `api/src`: `streamed()`. No other code uses `stream_scalars()` or holds an `AsyncResult`.

### The burst tool
- A reload function returns True when one of its GET requests failed. It records that failure itself, with its label.
- `LiveClient._load()` counts a late reload as `unfinished` only when the reload function recorded no failure. So a late HTTP 500 reload counts once, under `500`.
- The child process labels each failed GET with its HTTP status, for example `500`, as the in-process clients do. A refused or reset GET (`OSError`) has the label `oserror`. The label `status` goes away.
- Each load task holds the number of reloads that it still owes. At the cleanup, a task that has not ended counts each owed reload as `unfinished`. A task that ended in `CancelledError` counts each owed reload as `cancelled`.
- Round 2 (finding 4): the cleanup cancels an unfinished task after it counts it. An error that this cancel raises, for example an `OSError` of the socket close, is the cancel. It does not count as `oserror` or `exception`.
- The AC2 test of spec 055 also fills the queue of the connection with 501 event frames of tasks that do not exist. The writer then runs the queue screen through the live connection pool, with the request pool held. The screen drops the frames, and the connection stays open.

### Public interface
- `pm.auth.sessions.check_session_time_left()` returns `(ActiveSession, seconds left, absolute seconds left)`.
- `pm.live.router.Admission`: `time_left` becomes `(clock before the query, seconds left, clock after the query)`. New field `expiry`.
- `pm.live.connection.LiveConnection(..., expiry=None)`: the new argument. `LiveConnection._time_left()` returns the clock after the query as a third value.
- `pm.live.set_checks.STREAM_ROWS`, `streamed()` and `union_stream()` (new).
- `api/tests/measure/clients.py`: `Refetch` returns `bool`. `LiveClient.owed` and `cancelling()` (new). `HttpReloads.failures` becomes a `Counter` of labels.

### Inputs / outputs
- Inputs: no new input.
- Outputs: no new frame, no new close reason and no new log line. The burst tool record has the label `oserror` and HTTP status labels in place of `status`.
- Error handling: no new error type. Each check keeps its fail-closed result.

### Examples
```text
absolute deadline 12:00:00.000, idle deadline 12:10:00, live connection pool full
before: read at 12:00:00.000, pool wait 1 s, close 4002 unavailable at 12:00:01.0
after:  no read, close 4001 session_ended at 12:00:00.000 plus at most the admission query time
drain read of 2,000 rows: before, 1 fetch of 2,000 decoded rows. After, 4 fetches of 500 rows
child reload failures: {"500": 1, "oserror": 2}   (before: {"status": 3})
```

## Acceptance criteria
- AC1: The AC5 test of spec 055 waits until each of the five extra timers ends its session read with a value. Only then does it cancel them. The request pool stays held during the wait.
- AC2: The notification, membership and drain reads of the examination stream their rows through a server-side cursor. Each fetch takes at most 500 rows. With more rows than one fetch, the event loop runs another task while only a part of the result is decoded. The test counts loop turns and decoded values, with no wall-clock limit.
- AC3: The streamed reads keep the one REPEATABLE READ snapshot, the batch limits and the fail-closed bound. The equivalence tests and the query count test of packet 056 pass unchanged.
- AC4: The child process of the burst tool labels a refused or reset reload `oserror` and an HTTP failure with its status. It does not use the label `status`.
- AC5: A late HTTP 500 reload counts once, in both processes. At the cleanup, a load task with several owed column reloads counts each one.
- AC6: The exhausted-pool test (AC2 of spec 055) triggers the queue screen. The screen runs on the live connection engine, with every request pool connection held, and the connection stays open.
- AC7: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (three burst cases) and `make measure-at130`. The earlier numbers stay unchanged.
- AC8: The Follow-ups of specs 055 and 056 mark each closed item as done in packet 059. ARCHITECTURE.md 6.4 names the streamed reads and promises no fixed number of round trips. It keeps its CRLF line endings.
- AC9: A connection whose absolute deadline comes before its idle deadline closes with `session_ended` at the absolute deadline that the admission gave. The timer makes no session read for it. The close is never early, and it is late by at most the admission query time.
- AC10: With all 15 connections of the live connection pool held, a connection still closes with `session_ended` at its absolute deadline, within 0.5 seconds. No read of the live connection pool takes place.
- AC11: The timer still reads the session at an idle deadline that comes before the absolute deadline. A valid session re-arms the timer, and the later absolute deadline closes the connection without a read. A failed read or a read past its 1-second bound still closes with `unavailable`. A read that waits for the pool at the absolute deadline ends with `session_ended` at that deadline. The tests of packet 055 for its AC6, AC15, AC16, AC19 and AC20 still pass.
- AC12: The register records DEC-49 in the format of DEC-48: record fields, the rule, the reason, the superseded rule text and the ledger rows. ARCHITECTURE.md 4.3 item 7 and the pool row of 6.8 follow DEC-49. Each keeps the old text in a "Superseded by DEC-49" note (round 4 for the pool row). Both files keep CRLF. The Follow-up of spec 055 marks Codex F1 as done.
- AC13: The cleanup counts a hung reload once, as `unfinished`. An `OSError` that its cancel raises does not count again, in either process.
- AC14: The record has a second `make measure-at130` run of round 2, with its p95, its verdict and the host load, beside the first run. The 1,000 ms limit does not change.
- AC15: A cancel of the examination during the drain read, in the pacer step between two fetches, closes the stream in the examination task. The stream closes before the snapshot ends. Round 4: before the rollback, `pg_cursors` on the same connection shows no open cursor. The next checkout of a pool of one connection runs a query, and the event loop reports no error of an async generator.
- AC16: Spec 025 states the idle-only re-read of DEC-49 in three places. They are the SES-01 item 7 bullet, the SES-01 summary row and the live connection pool row (round 4). The timer row of spec 055 states it too. Each keeps the old text in a "Superseded by DEC-49" note.

## Security considerations
- Auth/authz impact: DEC-49 changes when the hub reads the session before a close. At the absolute deadline the connection now closes without a read, so a full live connection pool cannot turn `session_ended` into a later `unavailable` close.
- The close at the absolute deadline is never early. It is late by at most the admission query time. Every hand-off still locks the session row and checks both deadlines with database time (DEC-45.8), so no frame leaves after the deadline.
- The idle deadline still needs a read, because another tab can extend it. That read keeps its 1-second bound and its fail-closed `unavailable` close.
- Sign-out, revocation, suspension and offboarding keep their paths: `session_ended`, the reconciliation and the delivery guard (DEC-45.8).
- Streamed reads: the same statements, the same bound parameters and the same snapshot. A server-side cursor lives only inside the snapshot transaction. A cancelled examination discards its connection, as before.
- The check before send (AC-27 rule 5) stays the primary control. The fail-closed bound of the examination does not change.
- Input handling or injection risk: none. The cursor name comes from SQLAlchemy. Every value is a bound parameter.
- Secrets or credential handling: none. The burst tool keeps its tokens on standard input.
- Data exposure or privacy impact: none. No new frame and no new field.
- File system access impact: none.
- Network or external service impact: each streamed read makes one more round trip for each 500 rows. The live pools do not change.
- Dependency or supply-chain impact: none. No new dependency and no migration.
- Security notes for reviewers/testers: `test_absolute_expiry_closes_with_the_pool_full` shows the close without the pool. `test_idle_read_still_fails_closed` shows that the read keeps its fail-closed close. `test_stream_stays_in_the_snapshot` shows that a streamed read does not see a later commit.

## Edge cases
- The idle deadline and the absolute deadline are less than one query time apart. The timer then makes no read, and the expiry timer closes the connection. The close is then at most two query times after the idle deadline.
- An operator moves `absolute_expires_at` earlier after the handshake: the reconciliation or the next timer read closes the connection, as in spec 055 AC16.
- A connection closes for another reason before its expiry: `run()` cancels the expiry timer in its cleanup.
- An examination that ends during a streamed read: the cancel reaches the fetch. The snapshot connection is discarded, and the server-side cursor ends with its transaction.
- A streamed read with no row: one `DECLARE` and one empty fetch, counted as one statement.
- A child reload whose status line has no status code: the label `0`, as before.
- A load task that is still in its 300 ms window at the cleanup: it owes one reload, as before this packet.

## Test guidance
- AC1 -> `api/tests/test_live_connection_engine.py::test_all_callers_at_once_close_nothing`
- AC2 -> `api/tests/test_live_set_stream.py`: `test_streamed_decodes_one_part_at_a_time`, `test_drains_stream_before_the_result_is_decoded`, `test_memberships_stream_before_the_result_is_decoded`, `test_inbox_reads_stream`
- AC3 -> `api/tests/test_live_set_examination.py`, `api/tests/test_live_set_checks.py`, `api/tests/test_live_set_batches.py` (unchanged), `api/tests/test_live_set_stream.py::test_stream_stays_in_the_snapshot`
- AC4 -> `api/tests/test_measure_live_tool.py::test_child_labels_oserror_apart_from_status`
- AC5 -> `api/tests/test_measure_live_tool.py`: `test_late_failed_reload_counts_once`, `test_owed_column_reloads_count_each`
- AC6 -> `api/tests/test_live_connection_engine.py::test_moved_checks_run_when_request_pool_is_exhausted`
- AC7 -> `docs/reviews/live-acceptance-measurement.md`, section 16
- AC8 -> review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators
- AC9 -> `api/tests/test_live_absolute_expiry.py`: `test_absolute_expiry_closes_without_a_read`, `test_slow_admission_query_does_not_make_the_expiry_early`. `api/tests/test_live_deadlines.py::test_absolute_deadline`
- AC10 -> `api/tests/test_live_absolute_expiry.py::test_absolute_expiry_closes_with_the_pool_full`
- AC11 -> `api/tests/test_live_absolute_expiry.py`: `test_idle_read_rearms_then_expiry_closes_without_a_read`, `test_idle_read_still_fails_closed`, `test_expiry_wins_over_a_waiting_read`. `api/tests/test_live_timer_admission.py`, `api/tests/test_live_connection_engine.py::test_deadlines_do_not_change`, `api/tests/test_live_close_first.py`, `api/tests/test_live_cancel.py`
- AC12 -> `tests/test_absolute_expiry_docs.py`
- AC13 -> `api/tests/test_measure_live_tool.py::test_cancelled_reload_counts_once`
- AC14 -> `docs/reviews/live-acceptance-measurement.md`, section 17
- AC15 -> `api/tests/test_live_set_stream.py::test_cancel_mid_stream_closes_the_cursor_in_the_snapshot`. The tests of packet 056 pass unchanged
- AC16 -> `tests/test_absolute_expiry_docs.py::test_spec_025_rows_follow_dec49`, and review of the SES-01 item 7 bullet of spec 025 and the timer row of spec 055

## Results (2026-12-17)
The record is `docs/reviews/live-acceptance-measurement.md`, sections 16 and 17.

Round 1, section 16:
- `make measure-live` (start 12:39 UTC, load average about 4.7 on 4 CPUs): exit status 0, no problem. R-038 burst: Pass.
  - Every burst case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - Both stress cases kept 100 of 100 connections. No phase had a fail-closed moment.
  - The examination of 20 users took at most 205.3 ms at the p95, against its 2-second bound.
- `make measure-at130` (run `38027e9b7cbd`): Fail for the scoped rerun. Whole sample p95 1,135.7 ms, n 200, 0 misses. Save time p95 151.6 ms.
  - The p95 is the largest normal value. One move took 1,135.7 ms. Its live frame came 116 ms after the save answer, and the paint 1,020 ms after the frame.
  - The next normal values were 830.3, 792.4 and 785.8 ms. The normal p95 was 697.3 ms.

Round 2, section 17:
- `make measure-live` (start 20:06 UTC, load average 3.7 to 4.2 on 4 CPUs): exit status 0, no problem. R-038 burst: Pass.
  - Every burst case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - Both stress cases kept 100 of 100 connections. No phase had a fail-closed moment. The examination p95 was 22.3 to 228.8 ms.
- `make measure-at130` (run `8e311c0e269f`): Pass for the second scoped rerun. Whole sample p95 772.5 ms, n 200, 0 misses. Save time p95 134.5 ms.
  - A script waited until the 1-minute load average was under 2.0. The run started at a load of 1.02.
  - The slowest normal change took 606.6 ms. The 1,000 ms limit did not change.
- So the expected result of the brief holds. The first AT-130 rerun failed at a load of about 4.7, and the second passed at a load of 1.02.

Round 3, section 18:
- `make measure-live` (start 22:07 UTC, load average about 4.8 on 4 CPUs): exit status 0, no problem. R-038 burst: Pass.
  - Every burst case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - No phase had a fail-closed moment. The slowest examination took 166.1 ms.
- `make measure-at130` did not run again, as the brief of round 3 requires.

Round 4, section 19:
- `make measure-live` (start 23:04 UTC, load average about 4.5 on 4 CPUs): exit status 0, no problem. R-038 burst: Pass.
  - Every burst case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - No phase had a fail-closed moment. The slowest examination took 278.2 ms.
  - The spread case took up to 2,994.9 ms to the last `subscribed`. The tool does not fail the run for it.
- `make measure-at130` did not run again, as the brief of round 4 requires.

## Questions for David
- Answered on 2026-12-17: item 2, option A (DEC-49). AT-130, option A (one more run on a quieter host).

## Open risks
- One measurement run is one sample of the machine load. The two AT-130 runs show that the host load changes the result.
- A streamed read makes one more round trip for each 500 rows. A very large result therefore takes longer, but the loop stays responsive and the fail-closed bound still fires.
- A named cursor uses the fast-start plan setting of PostgreSQL (`cursor_tuple_fraction`). The plans of the three reads can differ from the plans of `execute()`. Their statements and filters do not change.
- The close at the absolute deadline is late by the admission query time. Under burst load that query can take some hundred milliseconds. The delivery guard stops every frame at the real deadline.

## Follow-ups
- The out-of-scope items stay in the Follow-ups of specs 053, 055 and 056.
- Round 4 (Codex F4, `clients.py:271`): a task reload sends two GETs, but the burst tool counts one owed reload for it. The unit of the count differs from the unit of the reload. No verdict reads this count.
- Round 3 note on the AC9 bound: the timer also skips the idle read when the idle deadline lies inside the admission query window. The close then comes at most two query times after the idle deadline. The close is never early, and the delivery guard still checks both deadlines (DEC-45.8). A later packet can narrow this bound if the admission query becomes slow.

## Decision log
- 2026-12-17: item 2 stops at the spec. Reason: a close without a re-read contradicts SES-01 (implementation) item 7, which is C. The brief and AGENTS.md require a question first.
- 2026-12-17: the item 2 code waits on a local branch, not on this branch. Reason: this branch must not ship behaviour against a C rule, and the work is ready for option A.
- 2026-12-17: `AsyncConnection.stream()` with `yield_per` and `partitions()`. Reason: the documented SQLAlchemy 2.1 path to a psycopg 3 server-side cursor. The plain async cursor always fetches every row in `execute()`.
- 2026-12-17: the topic queries keep `execute()`. Reason: their rows are at most the IDs that the examination sends. The brief names three reads. The tests of `test_live_set_batches.py` fake `execute()`, and packet 058 changes that file.
- 2026-12-17: the child labels a failed GET with its HTTP status, as the in-process clients do. Reason: one name for one thing in both processes.
- 2026-12-17: a reload function reports its own failure. Reason: only the function knows that it recorded a failed request, so `_load()` cannot count it again.
- 2026-12-17, round 2: David approves DEC-49. The round 1 proposal comes in with `git cherry-pick 237c4ae`. Reason: the code and its 6 tests were ready and reviewed with the question.
- 2026-12-17, round 2: the close time is the end of the admission window (option b). Reason: never early, as AT-89 requires. The delivery guard stops every frame at the real deadline.
- 2026-12-17, round 2: an error raised during the cancel of a reload is the cancel, not a new failure. Reason: the cleanup already counted that reload as `unfinished`.
- 2026-12-17, round 2: the new ACs follow AC8, so the numbers that the review of `f30d1a1` used stay valid.
- 2026-12-17, round 3: `contextlib.aclosing()` at each consumer, not a `try`/`finally` with `aclose()`. Reason: one standard form, and the close runs also when the body raises.
- 2026-12-17, round 3: the test checks which task closes the stream. Reason: in the first run the finalizer task closed the stream before the rollback by chance. So the order alone did not fail before the fix.
- 2026-12-17, round 3: the timer logic does not change for the lateness findings. Reason: both bounds are the accepted AC9 tolerance, and the close is never early.
- 2026-12-17, round 4: `streamed()` closes its result in `finally`. Reason: `stream()` skips the close on `GeneratorExit`, and only the close sends `CLOSE` to PostgreSQL.
- 2026-12-17, round 4: the test asks PostgreSQL (`pg_cursors`), not a statement listener. Reason: psycopg sends `CLOSE` itself, outside the `before_cursor_execute` events of SQLAlchemy.
- 2026-12-17, round 4: Codex F1 and F2 again judged not valid. The timer logic does not change. The close is never early, and a read timeout in the window still fails closed.
