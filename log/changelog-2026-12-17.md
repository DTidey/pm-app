# Packet 056, round 3

## Why a binary search and an index key
- The changes come in position order, and each position is unique. So the index of the first change after an inbox position gives exactly the old list of positions.
- A binary search costs about 12 steps for 4,000 changes. The old scan cost 4,000 steps for each inbox.

## Why a shared work budget
- A yield after each item adds one loop turn for each of 50,000 inboxes. A budget of 20,000 units yields every few milliseconds instead.
- Each loop counts its real work: one unit for each inbox or row, and one for each change, team or row that a case copies.

## Generalising check: loops whose cost grows with two sizes
| Place | Cost | Result |
|---|---|---|
| `access.py`, `_Decision._refetches` | inboxes times changes | Binary search and index key. Paced |
| `access.py`, `_Decision._frame_rows` | closures times drain rows | Paced for each row and each sort |
| `access.py`, `_Decision.examine` | subscriptions | Linear. No yield needed |
| `affected.py`, `_notified` | users times notifications | Paced for each row |
| `affected.py`, `_starts` | cases times teams and changes | Paced for each membership row and each case |
| `affected.py`, `inboxes_affected` | cases times changes and notifications | Paced for each case, with the undo and the compare |
| `set_checks.py`, `readable_tasks` and `_readable_boards` | rows of every branch | Paced for each row |
| `set_checks.py`, `batched` | branches times team IDs | Yields before each part, which holds at most 30,000 parameters |
| `set_checks.py`, `permitted_many` and `_readable_old_scopes` | pairs | Linear. No yield needed |
| `access.py`, `_apply` | closures and drain rows | Synchronous on purpose (rule R1). The per-user path had the same step |

## Why the one large branch stays
- An actor in many thousands of teams makes one branch over the parameter limit. The per-user path and `permitted()` send the same statement.
- Array parameters fix it, but they change the shared selectors of every REST read. A separate packet must review their query plans.

# Packet 056, round 4

## Why an index, not a copy
- The cases of one examination all read the same change list, from their own first change. An index gives each case its changes without a copy.
- The undo loop then runs over the shared list, newest first, and yields inside through the Pacer.

## Why the undo test counts and does not time
- A sleep of 10 microseconds in the undo took much longer on the loaded host. A time limit then failed for the wrong reason.
- The test now counts the undo steps that another task sees part done. A loop that yields only before the case shows none.

## Why the pacing is best-effort
- A yield shortens each wait of the event loop. It cannot give a fixed wait time, because one step can still be slow.
- The controls stay the check before send and the fail-closed timer. Streamed bulk reads are a Follow-up (Codex R3 finding 1).

# Packet 056, CI timing fix (PM-143)

## Why the closure test counts loop turns
- CI on `0fe4e85` failed `test_bound_fires_on_time_during_a_large_closure_set`. One loop gap was 0.512 seconds against a 0.5-second limit.
- Locally the longest gap is 0.21 to 0.29 seconds. The build, the bind count and the compile of one part of 250 branches all hold the loop. So the margin was under 2 times, and a slow shared runner can pass it.
- A ticker task now counts its loop turns. The test records the turn of each branch build. One turn builds at most 251 branches, that is one part and the branch that closes it. The machine speed does not change this count.
- With every branch built in a list first, the test fails. All 20,000 branches are then built in one turn.

## Why the 1.5-second limits stay
- AC10 and AC11 of spec 056 state "within 1.5 seconds". The test checks these words, so the limit stays.
- The bound fires at most one blocked stretch late. Locally the run takes 1.06 to 1.17 seconds, also under contention. The margin past the bound is about 3 to 8 times.

## Thresholds checked
| Test | Check | Typical | Limit | Change |
|---|---|---|---|---|
| `test_bound_fires_on_time_during_a_large_closure_set` | longest loop gap | 0.21 to 0.29 s | 0.5 s | Replaced by a turn count |
| `test_bound_fires_on_time_during_a_large_closure_set` | elapsed | 1.06 to 1.17 s | 1.5 s | None. AC10 states it |
| `test_bound_fires_on_time_with_many_inboxes_and_changes` | longest loop gap | 0.22 to 0.24 s, 0.42 to 0.44 s under contention | 0.5 s | None. The margin is 2.1 times without load. AC11 states the limit |
| `test_bound_fires_on_time_with_many_inboxes_and_changes` | elapsed | 1.05 to 1.13 s | 1.5 s | None. AC11 states it |
| `test_one_inbox_case_yields_inside_its_undo` | none. It counts undo steps | not applicable | not applicable | None |
| `test_union_rows_yields_between_parts` | none. It counts ticks | not applicable | not applicable | None |

## Stability runs
- 20 runs of both bound tests: 20 passed. The closure test built at most 251 branches in one turn. Its longest gap was 0.24 seconds.
- 10 runs with the tests and a busy loop on CPU 0 (`taskset -c 0`): 10 passed. The closure test built at most 251 branches in one turn.
- Under contention the longest gap of the many-inboxes test was 0.44 seconds. Its inbox work uses the CPU, so a slow runner stretches it. AC11 states "never waits 0.5 seconds", so this change keeps the check. A change needs a spec update. This is a question for David.

# Packet 056, CI timing fix round 2 (PM-145)

## Why the test checks the hand-off to the cleanup
- Codex finding: `result is None` and the branch count also pass when the first drain query fails. `_bounded()` then returns None too.
- `_bounded()` gives a task to `Cleanup.adopt()` only when the bound expired and the task is still pending. A failed query ends the task first, so no hand-off occurs.
- The test records each hand-off: the task, whether it was pending, and the branches built at that moment. It expects one pending task, no build after it, and a cancelled end. No wall-clock limit is added.
- A scratch run with the first drain query failing after 251 builds failed only at this check.
- Repeat runs: 20 of 20 passed. With the tests and a busy loop on CPU 0, 10 of 10 passed.

# Packet 059

## Why item 2 stops at the spec
- The brief asks for a close at the absolute session expiry with no database read (Codex F1 of `e84d109`).
- ARCHITECTURE.md 4.3, SES-01 (implementation) item 7, is C (DEC-09, selected by DEC-31.1). It says that the hub re-reads the session deadlines from the database before it closes a connection.
- A close with no read contradicts that sentence. AGENTS.md and the brief require a question before a packet changes a C rule.
- The work is finished and tested. It waits on the local branch `hermes/packet-059-absolute-expiry-proposal`, so this branch ships nothing against the C rule.

## Why the proposal closes at the end of the admission window
- The admission takes the loop clock before and after its query. The real absolute deadline lies between the two clocks plus the seconds left.
- A close at the start of that window can come before the deadline. `test_live_deadlines.py::test_absolute_deadline` (AT-89) then failed by 2 ms.
- A close at the end of the window is never early. It is late by at most the admission query time. Every hand-off still checks both deadlines with database time, so no frame leaves after the deadline.

## Why `stream()` with `yield_per`
- The async psycopg cursor of SQLAlchemy 2.1.10 calls `fetchall()` inside `execute()`, so every row is decoded before the first row reaches the caller.
- `AsyncConnection.stream()` opens a psycopg named cursor (`DECLARE ... CURSOR`) in the current transaction. `yield_per` fixes each `FETCH` at 500 rows.
- SQLAlchemy ignores `yield_per` for a `text()` statement (`DefaultExecutionContext._setup_result_proxy`, the `is_text` branch). The first helper test used `text()` and got one part of 2,000 rows. The examination uses Core selects, and the test now does too.

## How the stream tests count
- A counting psycopg loader, registered on one connection, counts each decoded value. An engine with `NullPool` keeps the loader away from other tests.
- Another task samples the count at each loop turn. A sample between none and all of the values shows a turn while the result is only part decoded.
- The membership test first passed on the old code: a later read decoded one more value. It now compares with the membership values alone.

## Why a reload function reports its own failure
- Only the reload function knows that it recorded a failed request. `_load()` therefore counts a late reload as `unfinished` only when the function reported no failure.
- The child labels each failed GET with its HTTP status, as the in-process clients do. One name for one thing in both processes.

# Packet 059, round 2

## Why DEC-49 sits in the register and in ARCHITECTURE.md
- David approved option A on 2026-12-17. The re-read of SES-01 (implementation) item 7 now applies to the idle deadline only.
- The register records the decision in the format of DEC-48. ARCHITECTURE.md keeps the old sentence in a "Superseded by DEC-49" note.
- The marker of item 7 stays C. An inline "C (DEC-49)" marker in the middle of the item also marks the sentences after it. So the new sentence names DEC-49 in brackets.
- Two older document tests pinned the DEC range at DEC-48 and the old pool row wording. They now accept a later range and the idle deadline.

## Why a cancelled reload counted twice
- The cleanup counts a hung reload as `unfinished`, then cancels its task.
- The cancel reaches the GET while its `finally` closes the socket. An `OSError` there replaces the `CancelledError`, and the `except OSError` of the reload counted it as `oserror`.
- Now an error that comes while the task has a cancel request (`Task.cancelling()`) raises the cancel again. It does not count a second time.

## Why the stream test states 500 as a literal
- A test that reads the cap from `STREAM_ROWS` passes for any value of the constant. The literal 500 fails when the P value changes without a spec change.

# Packet 059, round 3

## Why each stream closes in `contextlib.aclosing()`
- `streamed()` and `union_stream()` are async generators that own a server-side cursor.
- A cancel in the pacer step of a consumer stops the `async for`, but not the generator. The generator stays open at its `yield`.
- When its last reference goes, asyncio schedules `aclose()` as a new task. That task closes the cursor at a later loop turn. Then it can run during the snapshot rollback or after the connection went back to the pool.
- `contextlib.aclosing()` closes the generator in the consuming task, inside the snapshot, before the transaction ends.

## Why the test checks the task, not the order
- The first form of the test asserted that the stream closed before the snapshot ended. It passed on the old code: the finalizer task ran during the await of the rollback.
- The new form records the task that closes the stream. On the old code it is the finalizer task (`async_generator_athrow`), and the test fails.

## Generalising check
| Place | Generator | Result |
|---|---|---|
| `access.py`, `_Decision._frame_rows` | `union_stream()` | `aclosing()` |
| `set_checks.py`, `union_stream` | inner `streamed()` | `aclosing()` |
| `affected.py`, `_notified` | `streamed()` | `aclosing()` |
| `affected.py`, `_starts` | `streamed()` | `aclosing()` |
| `hub.py`, the listen loop | psycopg `notifies()` on the `LISTEN` connection | `aclosing()` |
| `db/engine.py`, `policy/snapshot.py` | `read_snapshot()`, `actor_snapshot()`, `actors_snapshot()` | Context managers. `async with` already closes them in the task |
| `auth/dependencies.py` | FastAPI dependencies with `yield` | FastAPI closes them. No cursor |
| `set_checks.py`, `batched` and `_unions` | async generators of statements | No cursor. No change |

# Packet 059, round 4

## Why `aclosing()` alone left the cursor open
- SQLAlchemy 2.1.10 `AsyncConnection.stream()` ends with `try: yield ar`, `except GeneratorExit: pass` and `else: await ar.close()`.
- `aclose()` throws `GeneratorExit` into the generator, so `stream()` skips `ar.close()`. Another exception skips it too.
- So round 3 closed the Python generator in the right task, but PostgreSQL kept the cursor until the rollback. The round 3 note above names a cursor close where only the generator closed.
- `streamed()` now calls `await result.close()` in a `finally` block. psycopg `AsyncServerCursor.close()` then takes the connection lock and sends `CLOSE` for the cursor, while the transaction is still open.

## Why the test asks `pg_cursors`
- psycopg sends `CLOSE` through its own command path. SQLAlchemy `before_cursor_execute` events do not see it.
- `SELECT count(*) FROM pg_cursors` on the same connection, before the rollback, shows the cursors of that session. It gave 1 on `eb0d6b5` and 0 after the fix.

## Generalising check
- `api/src` has one `stream()` call, in `streamed()`. Nothing uses `stream_scalars()` or keeps an `AsyncResult`. The consumers of round 3 keep their `aclosing()`.
