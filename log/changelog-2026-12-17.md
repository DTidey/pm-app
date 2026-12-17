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

# Packet 060, Increment 2 acceptance run

## Why a separate run record
- The catalogue is the input of the run (spec 050, "Location of the catalogue"). Spec 050 says that the run adds its results "to a copy or a record".
- A record in `docs/reviews/` describes one commit and decides nothing. So the results go to `docs/reviews/increment-2-catalogue-run.md`.
- The catalogue keeps "Not run" in every case. Only its status line points at the run record.

## Why a weaker test gives a Gap, not a Pass
- Spec 050, round 3: 06, 03 and 07 decide each expected outcome. A test that asserts less is "Gap. Partial:".
- Nine cases named packet 029, but the merged tests prove only a part. For example, no test shows the new assignees or the new team on the card of B (AT-62.4, AT-62.18).

## Why no case is Deferred
- No decision after the catalogue moves a case. The questions Q3 to Q6 are open, so their nine cases stay Gap, "Pending decision".
- PM-34 A accepts AT-108.33 "for now". It is not a DEC and names no increment, so the case stays Gap.

## How the evidence was checked
- Test inventories of `9f15750`: `pytest --collect-only`, `vitest list --json` and `playwright test --list`. A script checked every citation against them.
- Four read-only reviews mapped the 154 cases that cited a packet or a gap. They read the test bodies.
- A script compared the source of each cited test at `dfc61a1` and `9f15750`. 14 tests changed. A review read the change against its 28 cases. Each still holds.

## Why the record cites the E2E run that David reported
- DEC-47.11 needs a recorded `E2E` run on the acceptance commit. The run environment denies `gh`, so the packet cannot read run 50048800750 or CI run 50048800568.
- The packet ran `make e2e-dev` on the same commit as a local check. The record cites run 50048800750 and says that David reported its result.

## Why the review record keeps its structure
- DEC-47 cites the first version, section 8, items 1 to 15. The new section 8 keeps a table of these items, with the packet or DEC that closed each one.
- The text of the first version stays in git at `8c54947`.

## Why AT-130.1 is Fail after a passing rerun
- The first `make measure-at130` run on `9f15750` gave a p95 of 1,171.8 ms with a valid sample. The rerun gave 862.2 ms.
- The brief says to record a failure on the acceptance commit as Fail with its visible cause. A passing rerun does not remove the first result.
- The visible cause: 10 reconnect changes (5%) take more than one second, so the p95 is the largest normal value. One move took 1,171.8 ms while other jobs loaded the host (load average about 5 on 4 CPUs).
- The record gives both runs. Section 8, item 13, of the review record asks David to choose a quiet-host run, a fix packet or the rerun.

# Packet 060, round 2 (Codex review of `2d11708`)

## Why a Pass needs the whole scope of the outcome
- Codex found Pass rows whose tests cover less than the outcome. Examples: one tab for "both tabs", and one column for "each column".
- A scope check read every Pass row with a scope word ("each", "every", "both", "all", "only", "before") against the test bodies. It changed 14 rows to Gap in total.
- AT-108.5 and AT-108.6 stay Pass. Every AT-108 spec records each address, each history write and the `Cache-Control` header of each `/api/v1/` answer, so the record now cites all of them.

## Why "only after the answer" needs a held answer
- "Shows only after the server answers" has two parts: absent while the answer is held, present after it. No board test and no task form test checks the first part, so AT-136.13, AT-136.16, AT-136.21 and AT-136.25 are Gap.

## Why the manual script blocks the live socket
- A role change is an access change. The live hub closes the board of B and B reloads, so B never acts on a stale page. Blocking `*/api/v1/live*` in the browser tools keeps the page stale for the denied and conflict rows.
- The owner cannot remove the access of a Contributor to an organisation-visible project. So an administrator in a third browser downgrades B.

## Why the central instance run is its own item
- DEC-37.10 (C) asks for the central instance run before the Increment 2 live-update acceptance. PM-129 A calls the open run non-blocking, but PM-129 A is not a DEC. The GitHub run results are a different question.

## Why PM-37 A and the failed `/me` read are two rows
- PM-37 A (test plan 034, spec 034) is a failed storage or Cache Storage delete that leaves "Loading." for good.
- Spec 029 names a different case: a `/me` read that fails after a 4001 leaves "Loading." until the next focus or visibility change.

# Packet 060, round 3 (Codex review of `8ea741c`)

## Why a closure clock must start at the commit
- AT-88.4 and AT-102.7, AT-102.9 and AT-102.10 measure the time from the commit to the closure.
- Each cited test takes its start time after the HTTP answer of the revocation. A slow answer then hides a late closure, so the rows are Gap.

## Why condition 2 is open
- Spec 032 says that PM-126 A accepts the missing browser end-to-end purge check for packet 032 only. A later test-harness packet adds it.
- So AT-64.8 and AT-64.10 are Gap, and condition 2 is Open with its own item for David.

## Why section 7.2 has three states
- A row was "closed" while some of its cases stayed Gap. Each row is now Closed (packet, PR), Open (remaining cases) or Moved (decision, increment).

## Why the 403 rows of M5 stay Manual pending
- On `9f15750` a move, edit, drop or reorder gets 403 only in a Completed, Cancelled or archived project, or for an archived task. The demo data has no task there, and no Increment 2 screen changes that state.
- A Portfolio viewer gets 404 for a write and 403 for the board read. That is access loss, so it has its own rows.

## Why M5 holds each request
- Without a hold, the answer comes too fast to see the pending state. A custom throttling profile with a 10-second latency gives a fixed window before the answer.

# Packet 060, round 4 (Codex review of `f3090e0`, PM-148 B)

## Why five more rows are Gap
- AT-100.2 leaves `detail_revision` out of the refetch comparison. AT-90.5 checks the 404 status, not the body.
- AT-108.23 leaves the board filter "page list" of A out of the frame check. AT-111.2 starts with an administrator that is already suspended.
- AT-65.9 uses a stubbed reconnect, not a real save during a disconnect.

## Why the conflict rows need a second device
- Each window focus reloads the board (`web/src/useBoard.ts:996`). A change in browser A takes the focus from B, so B no longer holds a stale card.
- Browser A on a second device lets B keep the focus. The held request then shows the pending state before the conflict message replaces it.

## Why the held create goes to another project
- The "Held create" card of M5 changed the To Do lists that M7 repeats. A create in the project "Keyboard check" keeps "Website relaunch" as M4 expects.

# Packet 060, round 5 (Codex review of `e29b0d2`, PM-149 A)

## Why the second computer follows the README
- The development proxy listens on `127.0.0.1:8443` of the stack host only. README.md, "Browser on another computer", gives the SSH port forward and the trust of `.dev-certs/rootCA.pem`. The manual script now uses those steps.

## Why browser B reloads after each reset
- With the live updates blocked, browser B does not see reset R. A reload and a check of the card position make each conflict row start from the same state.

## Why "Create project" has its own options
- Its 403 depends on the role of the user, not on the state of a project. So item 15 gives a role-change option and a stubbed-test option for it.

# Packet 060, round 6 (PM-150 B)

## Why option D sends the request from the console
- A role change closes the live subscription, and the screen can remount (`web/src/App.tsx:559`). An open project form can then go before the user selects "Create".
- A request from the console of the same page does not depend on that timing. It shows the 403 of the API, but not the message of the form.

## Why a spoiled conflict attempt goes through step 7
- With the live updates blocked, only a reload shows browser B the reset board. Step 7 checks the start position before each new attempt.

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
