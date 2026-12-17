# Live follow-ups of packets 055 and 056

**Spec file:** `docs/specs/059-live-followups.md`  
**Spec slug:** live-followups  
**Status:** Done, except item 2 (blocked on a question for David)  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-17

## Problem statement
- Packets 055 and 056 left open live follow-ups. David chose this packet on 2026-12-17.
- Codex F1 of `e84d109` (packet 055): the deadline timer reads the session at every deadline, also at the absolute expiry.
  - With all 15 connections of the live connection pool taken, that read waits 1 second. Then it closes the connection with `unavailable`, not `session_ended`.
  - A close without that read conflicts with a confirmed (C) rule. This packet stops for this item. Refer to "Questions for David".
- Codex F2 of `e84d109`: the AC5 test of spec 055 cancels the timer reads after the barrier. It does not wait for the reads, so it does not show that they succeed.
- Codex R3 finding 1 of packet 056: three bulk reads of the set-based examination decode their full result at once. This happens before the first row is used.
  - The reads are the notifications of up to 500 recipients, the memberships and the closure drains.
  - The async psycopg cursor of SQLAlchemy calls `fetchall()` inside `execute()`. No event loop turn comes between the rows.
- The burst tool of `api/tests/measure/` still has three counting defects:
  - Codex finding 3 of `49940e6` and F3 of `bbac238`: the child process counts an `OSError` reload under the label `status`. HTTP status failures have the same label.
  - Codex finding 2 of `dee3e4b`: a late HTTP 500 reload counts twice. The cleanup counts a pending task with several column reloads as one failure.
  - Codex finding 3 of `dee3e4b`: the exhausted-pool test (AC2 of spec 055) does not trigger the queue screen.
- Goal: close each of these follow-ups with no change of an access rule or a deadline.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | No change. The fail-closed results and the deadlines stay. The examination streams three bulk reads |
| AC-27 rules 17 to 20 | C | 03-access-control.md, section 2.5 | No change. The examination keeps one snapshot and the same results |
| AC-27 rule 21 | C | 03-access-control.md, section 2.5 | No change. Item 2 waits for David (refer to "Questions for David") |
| SES-01 (implementation) item 7 | C | ARCHITECTURE.md, section 4.3 | No change. The timer still re-reads the session before it closes a connection |
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the burst cases. The burst tool counts each failed reload once, with its own label |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again (scoped rerun) |

Requirement text that this packet applies (quoted):
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."
- AC-27 rule 21: "When the idle or absolute session deadline passes, the server must close the connection without waiting for the next event (SES-01)."
- ARCHITECTURE.md 4.3, SES-01 (implementation) item 7. It is C (DEC-09, selected by DEC-31.1).
  - "The hub re-reads the session deadlines from the database before it closes a connection, because HTTP activity in another tab can extend the idle deadline."

This packet changes no confirmed (C) requirement.

## Scope
In scope:
- `api/src/pm/live/set_checks.py`, `api/src/pm/live/affected.py` and `api/src/pm/live/access.py`: the three bulk reads stream through a server-side cursor.
- `api/tests/measure/clients.py`, `api/tests/measure/burst_child.py` and `api/tests/measure/phases.py`: the counting defects of the burst tool.
- Tests: `api/tests/test_live_set_stream.py` (new), the AC2 and AC5 tests of `api/tests/test_live_connection_engine.py`, and the tool tests in `api/tests/test_measure_live_tool.py`.
- Docs sync: ARCHITECTURE.md 6.4 (CRLF kept), the Follow-ups of specs 055 and 056.
- A new round section in `docs/reviews/live-acceptance-measurement.md`. The earlier numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.
- Item 2 of the brief: the design and the question only. The code waits on a separate local branch (refer to "Questions for David").

Out of scope / non-goals:
- Jitter on the immediate reconnect after `online`. The packet 053 tool counts without a verdict. The typed array parameter of the policy selectors.
- The topic queries of the examination (`readable_tasks()`, the board read and the scope read). Their rows are at most the IDs that the examination sends. They keep `execute()`.
- `docs/requirements/`, the ADRs, the DECs, other specs than 025, 053, 055 and 056, migrations, dependencies, `.github/` and `api/src/pm/operator/`.
- `api/tests/test_scale_load.py`, the tests of `api/tests/test_live_set_batches.py`, and AC11 and the 0.13-second line of spec 056. Packet 058 changes them.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- One API process serves every live connection (DEC-28.6).
- The examination passes Core `select()` statements to the streamed reads. SQLAlchemy ignores `yield_per` for a `text()` statement.

## Proposed behavior / API
### The AC5 test of spec 055 (Codex F2 of `e84d109`)
- The test records each timer read that ends with a value.
- After the barrier, it waits until each of the five extra timers has finished its read, with the request pool still held. Only then does it cancel the timers.

### Streamed bulk reads (Codex R3 finding 1 of packet 056)
Choice: `AsyncConnection.stream()` with the execution option `yield_per`, and `AsyncResult.partitions()`.
- Source: the SQLAlchemy 2.1 documentation of `AsyncConnection.stream()` and `AsyncResult.partitions()`. The installed dialect `sqlalchemy/dialects/postgresql/psycopg.py` (2.1.10) confirms the behaviour.
- The plain async psycopg cursor calls `fetchall()` inside `execute()` ("sqlalchemy result is not async, so need to pull all rows here"). The server-side cursor does not. It sends `DECLARE`, then one `FETCH` of `yield_per` rows for each part.
- psycopg 3 runs a named cursor as a `DECLARE ... CURSOR` inside the current transaction. So every part comes from the one REPEATABLE READ snapshot.
- `STREAM_ROWS` is 500 (P). The new helper `streamed()` yields one part at a time and gives the event loop one turn after each part.
- `_notified()` and the membership read of `_starts()` read their rows through `streamed()`. Their ID lists keep their parts of 500.
- `_frame_rows()` reads the drains through `union_stream()`. It builds its parts with the same `batched()` as `union_rows()`, so the branch and bind limits do not change.
- The query count of AC2 of spec 056 does not change: one statement for each part, as SQLAlchemy reports it.

Options compared:

| Option | What it does | Result |
|---|---|---|
| (a) `stream()` with `yield_per` | A server-side cursor fetches 500 rows at a time | Chosen. The documented path, with no new dependency |
| (b) `execute()` with a smaller `LIMIT` and keyset pages | More statements, each with all rows decoded at once | Rejected. It changes the query count of spec 056 and the drain limit |
| (c) `execute()` and the pacer only | The pacer yields between rows, but after all rows are decoded | Rejected. That is the defect of the finding |

### The burst tool
- A reload function returns True when one of its GET requests failed. It records that failure itself, with its label.
- `LiveClient._load()` counts a late reload as `unfinished` only when the reload function recorded no failure. So a late HTTP 500 reload counts once, under `500`.
- The child process labels each failed GET with its HTTP status, for example `500`, as the in-process clients do. A refused or reset GET (`OSError`) has the label `oserror`. The label `status` goes away.
- Each load task holds the number of reloads that it still owes. At the cleanup, a task that has not ended counts each owed reload as `unfinished`. A task that ended in `CancelledError` counts each owed reload as `cancelled`.
- The AC2 test of spec 055 also fills the queue of the connection with 501 event frames of tasks that do not exist. The writer then runs the queue screen through the live connection pool, with the request pool held. The screen drops the frames, and the connection stays open.

### Public interface
- `pm.live.set_checks.STREAM_ROWS`, `streamed()` and `union_stream()` (new).
- `api/tests/measure/clients.py`: `Refetch` returns `bool`. `LiveClient.owed` (new). `HttpReloads.failures` becomes a `Counter` of labels.

### Inputs / outputs
- Inputs: no new input.
- Outputs: no new frame, no new close reason and no new log line. The burst tool record has the label `oserror` and HTTP status labels in place of `status`.
- Error handling: no new error type. Each check keeps its fail-closed result.

### Examples
```text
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
- AC8: The Follow-ups of specs 055 and 056 mark each closed item as done in packet 059. Codex F1 of `e84d109` stays open and names the question of this spec. ARCHITECTURE.md 6.4 names the streamed reads and keeps its CRLF line endings.

## Security considerations
- Auth/authz impact: no rule changes. The examination runs the same statements in the same snapshot. The deadline timer does not change.
- Streamed reads: the same statements, the same bound parameters and the same snapshot. A server-side cursor lives only inside the snapshot transaction. A cancelled examination discards its connection, as before.
- The check before send (AC-27 rule 5) stays the primary control. The fail-closed bound of the examination does not change.
- Input handling or injection risk: none. The cursor name comes from SQLAlchemy. Every value is a bound parameter.
- Secrets or credential handling: none. The burst tool keeps its tokens on standard input.
- Data exposure or privacy impact: none. No new frame and no new field.
- File system access impact: none.
- Network or external service impact: each streamed read makes one more round trip for each 500 rows. The live pools do not change.
- Dependency or supply-chain impact: none. No new dependency and no migration.
- Security notes for reviewers/testers: `test_stream_stays_in_the_snapshot` shows that a streamed read does not see a row committed after its snapshot started.

## Edge cases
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

## Results (2026-12-17)
The record is `docs/reviews/live-acceptance-measurement.md`, section 16.
- `make measure-live` (start 12:39 UTC, load average about 4.7 on 4 CPUs): exit status 0, no problem. R-038 burst: Pass.
  - Every burst case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - Both stress cases kept 100 of 100 connections. No phase had a fail-closed moment.
  - The examination of 20 users took 106.7 to 205.3 ms at the p95, against its 2-second bound.
- `make measure-at130` (run `38027e9b7cbd`): Fail for the scoped rerun. Whole sample p95 1,135.7 ms, n 200, 0 misses. Save time p95 151.6 ms.
  - The p95 is the largest normal value. One move took 1,135.7 ms. Its live frame came 116 ms after the save answer, and the paint 1,020 ms after the frame.
  - The next normal values were 830.3, 792.4 and 785.8 ms. The normal p95 was 697.3 ms.
  - This packet changes nothing on the path from a save to its paint. The host load is a possible cause. The probe does not prove it.
- So the expected result of the brief holds for `make measure-live`. AT-130 did not pass in its one run. Refer to "Questions for David".

## Questions for David
- **Item 2: the absolute expiry without a database read (Codex F1 of `e84d109`).**
  - The brief asks for a close at the absolute expiry from the admission value, with no read.
  - ARCHITECTURE.md 4.3, SES-01 (implementation) item 7, is C (DEC-09, selected by DEC-31.1). It says: "The hub re-reads the session deadlines from the database before it closes a connection".
  - A close with no read at the absolute expiry contradicts that sentence. AGENTS.md requires a decision before a packet changes a C rule. So this packet does not ship item 2.
  - The reason of the C sentence is the idle deadline: "because HTTP activity in another tab can extend the idle deadline". Item 5 (C) says: "No request resets the absolute clock". So a read at the absolute expiry cannot keep the connection open.
  - Options:
    - A (recommended). A decision register entry that limits the re-read of item 7 to the idle deadline. The absolute expiry then closes from the database value of the admission read. The code is ready on the local branch `hermes/packet-059-absolute-expiry-proposal` (commit `237c4ae`), with 6 tests. A later round of this packet adds it.
    - B. Keep the re-read. A full live connection pool at the absolute expiry then still closes with `unavailable` after 1 second. Close the follow-up as accepted.
    - C. Keep the re-read and make the live connection pool larger, for example 30. Each API process then needs up to 49 database connections.
  - The design of option A, in short:
    - `check_session_time_left()` also reads the seconds left until `absolute_expires_at`. The router takes the loop clock before and after the query.
    - The admission gives the connection the window of the absolute expiry. A loop timer closes the connection with `session_ended` at the end of the window, so the close is never early. It is late by at most the admission query time.
    - Every hand-off still locks the session row and checks both deadlines with database time. So no frame leaves after the real deadline.
    - The timer reads the session only when the idle deadline can come before the absolute expiry. That read keeps its 1-second bound and its `unavailable` close.
- **The AT-130 rerun failed by one change.** The whole sample p95 was 1,135.7 ms, against 1,000 ms. The brief allows one run.
  - The slow change got its live frame 116 ms after the save. The paint came 1,020 ms later. This packet changes nothing on that path.
  - Options:
    - A (recommended). Allow one more `make measure-at130` run in a later round, on a quieter host. Record both runs.
    - B. Record the Fail as it is, and open a packet that measures the client paint time under load.

## Open risks
- One measurement run is one sample of the machine load.
- The AT-130 rerun failed by one normal change of 1,135.7 ms. A second run can show whether the host load caused it.
- A streamed read makes one more round trip for each 500 rows. A very large result therefore takes longer, but the loop stays responsive and the fail-closed bound still fires.
- A named cursor uses the fast-start plan setting of PostgreSQL (`cursor_tuple_fraction`). The plans of the three reads can differ from the plans of `execute()`. Their statements and filters do not change.
- Item 2 stays open. Under a full live connection pool, a connection at its absolute expiry still closes with `unavailable` after 1 second, as on `main`.

## Follow-ups
- Item 2 (Codex F1 of `e84d109`), after the answer of David. Refer to "Questions for David".
- The out-of-scope items stay in the Follow-ups of specs 053, 055 and 056.

## Decision log
- 2026-12-17: item 2 stops at the spec. Reason: a close without a re-read contradicts SES-01 (implementation) item 7, which is C. The brief and AGENTS.md require a question first.
- 2026-12-17: the item 2 code waits on a local branch, not on this branch. Reason: this branch must not ship behaviour against a C rule, and the work is ready for option A.
- 2026-12-17: `AsyncConnection.stream()` with `yield_per` and `partitions()`. Reason: the documented SQLAlchemy 2.1 path to a psycopg 3 server-side cursor. The plain async cursor always fetches every row in `execute()`.
- 2026-12-17: the topic queries keep `execute()`. Reason: their rows are at most the IDs that the examination sends. The brief names three reads. The tests of `test_live_set_batches.py` fake `execute()`, and packet 058 changes that file.
- 2026-12-17: the child labels a failed GET with its HTTP status, as the in-process clients do. Reason: one name for one thing in both processes.
- 2026-12-17: a reload function reports its own failure. Reason: only the function knows that it recorded a failed request, so `_load()` cannot count it again.
