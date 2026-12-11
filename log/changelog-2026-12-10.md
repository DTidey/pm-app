# Packet 035, round 2: Codex review of `75164d9` and David's PM-40 A

## Why AC2 stays open
- Codex finding 1: the assignee add locks two `user` rows outside ID order, through the foreign key checks of one INSERT. ARCHITECTURE.md 4.5, step 5, asks for ID order.
- David decided PM-40 A on 2026-12-10. The packet stays test-only, AC2 stays open, and a separate small packet fixes the gap.
- So the full DEC-29.4 check of the assignee add is `xfail(strict=True)`. The strict mark makes the fix visible: the test then passes, and the run fails until the mark comes off.
- A second test states the current behaviour. It checks steps 1 to 4, the absence of upgrades and the one statement with no fixed order. It claims no order for the two `user` rows.
- The PR validator requires every AC of the spec to be checked. With AC2 open, `validate_pr.py` fails on this packet. The decision comes first, and the PR draft reports the validator result.

## Why the recorder needs the ascending sort at the top level
- Codex finding 2: the old check looked for `ORDER BY task.id` anywhere in the statement. It accepted `ORDER BY task.id DESC` and a sort inside a subquery. Then the recorder sorted the keys itself, so a reverse order passed.
- PostgreSQL locks the rows of `SELECT ... FOR` in the order of the top-level `ORDER BY`. So the only accepted form ends with `ORDER BY <table>.id`, optionally `ASC`, right before the `FOR` clause.
- Another leading sort key, for example the title, also fails the rule. The ID alone gives a fixed order.
- On the old recorder, the new `desc` and `subquery-sort` cases failed. On the new one, all 5 cases pass.

## Why the respace and repair cases use an unreadable card
- Codex finding 4: the reorder test moved a card to the top of a column with distinct keys. It never ran the respace or the repair, which write other rows of the column.
- The reorder locks every task row of the column, also rows that the actor cannot read, because the rank writes can change them. An unreadable card whose key the write changes tests exactly this.
- A lock query that skipped the card leaves its first lock to the UPDATE. Its mode is then `No Key Update`, not `For No Key Update`, and the test fails. A temporary mutation of `lock_task_rows()` proved this.
- The repair case moves the card to the bottom. A Move to top of the card that is already at the top changes no visible order. So it publishes no event and takes no outbox lock.

## Why the barrier tests wait for the first arrival
- Codex finding 5: two `ensure_future()` calls in a different order do not decide which write reaches the barrier first.
- `_Overlap` records the asyncio task of each arrival and sets an event at the first one. `_in_order()` starts the first write, waits for that event, and only then starts the second.
- The tests assert the arrival order. After the barrier both writes run at the same time, which is the point of the overlap.

## Why the inventory stays as it is
- Codex finding 3: the scan keeps one entry for each function and lock kind. So a second call of the same kind in a listed function is not new. The scan also does not read `FOR` clauses in SQL text.
- David decided that the static inventory is best effort (PM-40 A). The runtime tests of each path are the real control. The two patterns are open risks.

# Packet 035, round 3: Codex review of `0509e32` and David's PM-43 A

## Why AC2 splits into AC2 and AC9
- David decided PM-43 A on 2026-12-10. AC2 covers every listed path except the assignee add. The tests prove it, so AC2 is checked.
- AC9 holds the assignee add: "the assignee add locks the actor and assignee `user` rows in ascending ID order". The fix packet of PM-40 A delivers it.
- `validate_pr.py` reads every `- ACn:` line of the spec and needs `- [x] ACn` in the PR body and the draft. It has no form for a criterion that a later packet delivers.
- A checked AC9 claims work that this packet does not do. A malformed AC9 line slips past the pattern. Both hide the gap, so neither is used. The PR draft asks David instead.

## Why every per-path test compares the full lock records
- Codex finding 4: the reopen test checked the mode of the team row only. A wrong mode on another row, for example the project `FOR UPDATE`, passed.
- `Transaction.records()` gives each lock with its first mode. Each per-path test compares the whole list, so the project `FOR SHARE` and every other mode are checked.

## Why the operational reorder on the project board is a path
- Codex finding 2: an operational task is on no project board. A reorder request for that board still locks the revision and the task row before it answers `409`.
- So it is a write path that locks a task row. The new test checks the two locks, their modes and the rollback.

## Why two Codex findings stay open risks
- Finding 3: a trailing SQL comment that ends with `ORDER BY <table>.id FOR ...` can fool the suffix check. The recorder is best effort, and no statement of `api/src/pm` has such a comment.
- Finding 5: the barrier releases both writes before the first contested lock. So the column lock can see no contention in a run. A follow-up adds a hold at the first contested lock.

# Packet 035, round 4: Codex review of `b8e2aad` and David's PM-44 A

## Why AC9 leaves the spec
- David decided PM-44 A on 2026-12-10. The assignee add order is not an acceptance criterion of packet 035.
- The text moves to "Follow-ups": the fix packet for the assignee add (PM-40 A) owns this criterion.
- The validator stays as it is. With no AC9 line, every criterion of the spec is checked, and `validate_pr.py` passes.
- The strict xfail `test_assignee_add`, the test `test_assignee_add_known_gap` and the open risk stay.

## Why the stale column reorder is a path
- Codex finding 2: a reorder request can name a valid column that the target card already left.
- The reorder reads the card without a lock and locks the named column. Then it locks the target and every card of that column in one ordered statement. Only then does it see the stale column and answer `409`.
- So the path locks task rows, and the target is one of them. The test checks every lock with its mode, the order and the rollback.
- The test passed on the first run, so the app locks the target. Nothing needs a question for David.

## Why the `dev-seed` lock tests stay as they are
- Codex finding 3: the packet 038 tests keep only the first lock of each row and assert no modes. An upgrade on an existing fixture row can pass them.
- David decided that this is an open risk (PM-44 A). The fix packet can run `dev-seed` through `LockRecorder`, which reports modes and upgrades.

# Packet 040: deterministic admin access tests

## Why this is a test bug, not an app bug
- A temporary copy of the failing test logged the requests. 15 of 160 runs failed under load, all with the same order.
- At the focus, only one list read went out. The first-load effect of the Users screen ran later. The heading renders in the first commit, and the read starts in a passive effect.
- The account switch closed the request gate. The delayed effect then sent nothing.
- The second list read, which the test answers with 403, went out from the screen of user B after the clearing. User B was then signed in, so the user bar showed "Bea Admin". That is correct. The loss closes only the admin screens.
- The question for the app was: can the name of user B show after a loss before the re-check answers? No. In the order that the test intends, the generation check after the clearing stops the switch. A mutation without that check makes the fixed test fail.

## Why the wait for "Loading." was wrong
- `AdminUsers` shows its own "Loading." text before its first list answer. The App shows "Loading." while a switch waits on the clearing. The old wait matched either one.
- The fixed test waits for `caches.keys()`, which only the switch calls. It also checks that the Users heading is gone.

## Why `settle()` is one macrotask and not a sleep
- The web app has no timers. Every app step after a test-controlled answer is a promise chain. A body read through the Fetch stream is the one exception.
- So one macrotask runs the rest of the chain, and `watchBody()` covers the body reads. Neither depends on the speed of the machine.

## Why the 50 ms wait of the slow /me test stays
- It checks that nothing starts until the `/me` answer arrives. The test has no open request to wait for. It cannot fail at random. A slow machine only gives it less proof.

# Packet 040, round 2 (Codex review of `7341c2d`)

## Why the early /me test waits for the body read
- The test released the early `/me` answer and checked the screens at once. The App reads the body through the Fetch stream first. Under load, that read can end after `act()` returns.
- Then the checks ran before the stale answer reached the access check, and a broken app passed. A run with a 30 ms delay in the body read showed this.
- The test now waits for the re-check `/me`, then for the body read, then for `settle()`.

## Why the generation-check mutation alone does not fail this test
- Codex asked for a mutation without the generation check. The test still passes then, and that is correct.
- The loss sets `appliedRead.current = sentReads.current`. So the id check drops the early answer before the generation check runs.
- Without the id cancel, or without both checks, the test fails. The test plan lists the three runs.

## Why reload 3 has its own row
- Reload 3 answered the same rows as load 1. The test did not show whether reload 3 answered before reload 2 answered 403.
- Reload 3 now adds "Hedy Lamarr". The test waits for that row.

## Why the Bea Admin test checks the clearing and the hide together
- The switch sets the session to "loading" and then calls `caches.keys()` in the same task. React commits the hide in a later task.
- A separate check of the heading after `waitFor(firstClear)` can therefore run before the commit. One `waitFor` now checks the three conditions together.

## Why AT-108 is in the mapping
- AT-108 (C) repeats its browser-state case "with an account switch instead of sign-out". The App must clear the browser state before it renders anything.
- The Bea Admin test holds the clearing and checks that the App shows only "Loading.". That is part of AT-108.
- The full AT-108 needs a browser. Packet 034 is partial browser evidence. Its gaps are the live parts (packet 029), the focus frame (PM-23 A), hidden tabs and other browsers.

# Packet 040, round 3 (Codex review of `5c589aa`)

## Why the switch test checks the DOM, not only roles
- Role queries skip elements with the `hidden` attribute. A switch that only hides the view of user A passed the heading check.
- DEC-29.5 requires the clearing before any render of user B. The data of user A must not stay in the DOM either. Text queries find hidden elements, so the test uses them for the user bar and the list row.

## Why `expectAdminClosed()` lists more forms
- The member screen renders the bare heading "Team" while it loads and after a refused read. The old list matched only "Team <name>".
- The admin navigation, the Reactivate button and the "Retire team" panel are also parts of the admin screens. A mutation that kept the member screen mounted passed the old checks.

## Why the packet 034 text changed
- Packet 034 runs only the non-live browser cases of AT-108. Its spec lists its own gaps. "Packet 034 covers it" claimed more than that.

# Packet 041: the assignee add `user` locks in ID order (PM-40 A, PM-44 A)

## Why the lock goes into `_insert()`
- Only an add that inserts a `task_assignment` row runs the foreign key checks on `user`.
- So the lock comes right before the insert. A `422` or an existing assignee takes no `user` lock, as before.
- The authorization and eligibility checks keep their place. The answer, the events and the notification do not change.

## Why `FOR KEY SHARE`
- The foreign key checks take `FOR KEY SHARE`. The explicit lock takes the same mode, so the checks find the rows held and take no new lock.
- A stronger mode conflicts with the role and suspension writes (`FOR NO KEY UPDATE`) for no benefit.

## Why the helper stays in `assignees.py`
- `pm.operator.locks.lock_existing_rows()` runs the same statement for the operator commands.
- A module service must not depend on the operator package, so the add has its own small helper.

## Why the concurrency tests also pass on `bc9727c`
- Two `FOR KEY SHARE` locks do not conflict. So the two opposite adds did not deadlock before the fix either.
- The only `user` lock that conflicts with `FOR KEY SHARE` is `lock_profiles()` (`FOR UPDATE`). The operator commands take it after `disclosure_revision` `FOR UPDATE`, so they are ordered with every add at step 1.
- The recorder test is the evidence that fails before the fix. The concurrency tests guard the fix against a later stronger mode or a new conflict.

## Why `dev-seed` needs no change
- The recorder shows the exact modes of the spec for the first seed and for a restore run with two role writes.
- No row lock is upgraded, and every multi-row lock statement sorts by ID. So the packet 035 open risk is closed without app code changes.
- The tests call `dev_seed()` in one transaction of the owner role. `main()` makes its own engine, which the recorder cannot attach to.

# Packet 041, round 2: Codex review of `3f9b11b`

## Why three new adversarial tests
- AGENTS.md asks for at least 3 adversarial cases beyond the spec edge cases. The round 1 list only repeated the edge cases and the AC2, AC3 and AC4 scenarios.
- The new tests check paths that the criteria do not name:
  - an operational task, with no project lock before the task row
  - an actor who reads the task but has no assign right, so the add stops before any `user` lock
  - a failure after the insert, so the rollback must release the ordered `user` locks.
- The forbidden actor is a Contributor on an archived task. A Portfolio viewer reads no task record (AC-02), so a viewer gets `404` before the task row lock.
- The release check uses `FOR UPDATE NOWAIT` in a second transaction. A lock that stayed gives an error at once, so the test needs no wait.

## Why AT-05 and not AT-42
- AT-42 is the report counting test. No test of this packet reads a report.
- AT-05 is "one responsible team, equal assignees". Packet 019 maps `test_add_assignee` and `test_cards_show_assignees` to it, and they pass without change.

## Why the lock wait check changed and the recorder did not
- Codex finding 2: the bootstrap test accepted any backend that waited for any lock. The hold now records the backend PID of the first write. The test waits until another backend lists that PID in `pg_blocking_pids()`. The change stays in the test file.
- Codex finding 1: the recorder does not attribute each lock to a statement. David's rule: the recorder is best effort, and a further pattern is not a blocker. So `lock_support.py` does not change, and the spec lists an open risk.

# Packet 041, round 3: merge of main and the Codex nits (PM-48 A)

## Why a local `_in_order()`
- Codex nit 1: the overlap helpers joined the writes only on success. A failure left an open transaction for the fixture teardown.
- Both helpers now use an `asyncio.TaskGroup`. A task group needs coroutines, so the tests pass write factories.
- The packet 035 `_in_order()` has the same pattern. Packet 041 does not change packet 035 tests, so it uses a local copy.

## Why the test plan claims less
- Codex nit 2: the recorder keeps the first lock of each row in each mode. A second lock statement in the same mode leaves no trace.
- So the self case and AC1 prove the recorded locks, modes and order. They do not prove the number of statements. The open risk on attribution stays.

# Packet 031: notification inbox (read side)

## Why the refresh counts rows from the top
- DEC-45 build-plan condition 1: `created_at` is the start time of the writing transaction. A late commit can sort below the newest loaded row, or below the oldest loaded row.
- A "newer than the top" read misses the first case. A range read from the old bottom misses the second case, also when the inbox shows every row.
- The refresh therefore reads from the top, with no cursor, until it holds at least as many rows as the inbox shows. It replaces the list, keyed by ID.
- A row below the refreshed range stays reachable through the new `next_cursor`. No row is lost, and no row shows twice.
- A commit-ordered key exists only in the outbox (`pos`), and `pos` never leaves the server (AC-27 rule 14). So the refresh does not try to use one.

## Why the purge event holds the user ID only
- AC-27 rule 13: a notification event names only the recipient's own inbox. The client reloads the whole inbox and the count, so a task ID adds nothing.
- A task ID also needs a task check for each frame in packet 028.

## Why the purge filters by access and locks `disclosure_revision` first
- Condition 2 asks for access-filtered invalidations. A recipient whose deleted rows all belong to unreadable tasks saw no row and no count change (NT-02). An event only tells that recipient that hidden rows existed.
- The filter reads the access of each recipient. Without the `disclosure_revision` lock, an access change can commit between the filter and the commit. The filter then uses access that is no longer current. FOR SHARE is step 1 of the DEC-29.4 order, as for every protected write.

## Why 2,160 hours and not "90 days"
- The packet 026 outbox purge uses "24 hours" because "1 day" follows the session time zone and moves across a daylight-saving change. The same reason applies to 90 days.

## Why Mark read and Mark all read publish an event
- The packet brief allows it only as one call through the existing event collector. `WriteAuthority.events.add()` is that call. A mark that changes nothing publishes nothing, so it takes no outbox lock.

## Why the plan test checks a large inbox with fixed data
- With random data, a small inbox let the planner choose `uq_notification_recipient_event` (also led by `recipient_id`) and a sort. That is fine for 100 rows. The case that the index must serve is a large inbox, where a sort of every row is expensive. That plan is an "Index Scan Backward" on `ix_notification_recipient` with no sort.

## Why the 0006 migration test changed
- It asserted the head grants of `notification` as SELECT and INSERT only, and that UPDATE and DELETE fail. Migration `0008` grants `UPDATE (read_at)` and `DELETE` on purpose. The 0006 test now asserts its own part, and `test_inbox_migration.py` asserts the head state.

## Why the README grant check changed
- `tests/test_workflow_docs.py` compares the README grant list with the `RUNTIME_GRANTS` of every revision. Its pattern accepted upper-case privilege names only, so `UPDATE (read_at)` did not match.
- The pattern now accepts a column list in brackets. Migration `0008` keeps the one-string form of the other revisions, so the comparison still splits privileges on commas.

# Packet 031, round 2: Codex review of `f9e3083`

## Why the cursor anchor uses `own_visible()`
- A cursor of a revoked row gave `200`, and a cursor of a missing row gave `400`. The difference tells the user that a hidden notification still exists (NT-02, AC-21).
- With `own_visible()`, both give the same `400`. The anchor still works in any read state, so the unread filter still pages after a Mark read.

## Why a `404` on Mark read reads again from the top
- The next cursor of the page can anchor on the removed row. After the anchor fix, that cursor gives `400`. So Load more alone is not enough.
- The reload of condition 1 reads from the top without a cursor. It returns the next rows and a fresh cursor of a readable row.

## Why the other screens keep their keys
- `MyTasks`, `TaskDetail` and `Board` also show data of the old role until their focus reload answers. The gap is older than packet 031.
- A role in the shared Screen key drops drafts and board text. RT-03 forbids the loss of unsaved text. So the PR draft asks David for a decision.

## Why the plan test asserts the row comparison
- With real anchor values, PostgreSQL 17 puts `ROW(created_at, id) < ROW(...)` into the index condition of `ix_notification_recipient`. That is the full cursor seek, so the test asserts exactly it.

# Packet 031, round 3: Codex review of `3685f2a`

## Why a test compares the operator commands with the entry point
- The operator test called Python directly, so it did not see that the image rejected `notifications-purge`.
- The new test reads the subcommands from `_parser()`. A later operator command without a dispatch entry then fails at once.

## Why a 404 always reads the active filter again
- A filter change can start a load before the Mark read answers. That older load can still hold the revoked row.
- `reload()` starts a new load generation, so every pending read is dropped. It reads the active filter, not the filter of the shown page.

## Why a 403 clears the rows at once
- A `403` on a mark means that the role changed, for example to Portfolio viewer. The shown rows belong to the old role (AC-29).
- The inbox clears them in the same render and calls the existing shell re-check, as the admin screens do on a `403`.

## Why the purge command exits 1 on a failure
- The command has no exit code for a failure. Code 1 already means "not done", and code 2 means invalid input or settings.
- `sessions-purge` keeps its traceback. It is older than this packet, so it is a follow-up.

## Why the merge keeps packet 041 first
- Packet 041 merged into `main` first (PR #74). Its sections come before the packet 031 sections, in merge order.

# Packet 031, round 4: Codex review of `f4c3581` and David's PM-50 A

## Why a successful mark reads the inbox again
- In the Unread view, a marked row stayed with the old total. A filter load that started before the mark also brought back the unread state in a test.
- `reload()` already starts a new load generation and reads the active filter. It is background traffic, so it carries no activity marker (SES-01 item 3).

## Why the shell holds the denial
- The `403` starts the shell re-check, which remounts the screen. A state inside the inbox is lost, and the new inbox reads the list under the cached role.
- The shell state `inboxDenied` survives the remount. It holds the denial and a count-free link, and it mounts no inbox reader until a `/me` answer applies.

# Packet 031, round 5: Codex review of `eb062db` and David's PM-51 B

## Why one 403 rule
- A list `403` cleared the rows but kept the count. A count `403` cleared the count but kept the rows and task labels.
- Every `useInbox` request passes through `request()`, so the rule lives there. `InboxLink` has its own one read, so it reports its `403` itself.
- The shell denial of round 4 already clears both parts and waits for `/me`. One path is simpler to check than six.

## Why the count test answers the newest read
- Opening the inbox reads the count a second time. `InboxLink` ignores a read that a newer read replaced. A newer read gets the same `403` from the server, so it reports the denial.

# Packet 042: deterministic late-answer App tests

## Why this is a test bug, not an app bug
- The failed run stopped at `App.test.tsx:206`, the click on the row link "Website relaunch". The DOM showed the open create form and "Loading." in place of the list.
- `ProjectList` renders the heading and the "Create project" button before its list read answers. The test waited only for the button.
- The late create answer reaches `onCreated()` of the unmounted list. Its `reload()` returns at once, because the unmount guard of `useApiData.ts` is set. A mutation without that guard makes the fixed test fail with 3 list reads.
- So the app sends no list read and changes no newer form. Nothing in the app needs a change.

## Why a fixed count of 2 list reads
- The old test took a baseline after the heading showed. A baseline hides an extra read on mount and depends on the moment of the count.
- The list mounts twice: at the start and after Back. Each mount sends one read. The test waits for the row of the newer list, so both reads have answered.

## Why the move test changes too
- The move test clicked no list row. Its gap was different: its checks ran without a wait for the body read of the late move answer. On a slow run they passed before the App had the answer.
- With `watchBody()` and `settle()`, a mutation without the closed-board guard of `useBoard.ts` makes the test fail.

## Why the helpers are copies
- `settle()` and `watchBody()` move to `testSupport.ts` for `App.test.tsx`. `adminAccess.test.tsx` is out of scope for this packet, so it keeps its own copies. A later packet can remove them.

# Packet 042, round 2 (Codex review of `7eb2f9b`)

## Why every held answer of the file
- Codex finding 2: the sign-out test and the stale board answer test checked that nothing changed without a wait for the body read. Round 1 listed the `/me` tests only as an open risk.
- A check that nothing changed passes trivially before the App handles the answer. So each such check now waits.
- The test plan lists each held answer of `App.test.tsx`. A test whose next step waits for a positive result needs no change, because that wait follows the answer.

## Why two helpers
- `answerJson()` wraps the answer with `watchBody()`, waits for the body read and runs `settle()`.
- `answerWithoutBody()` runs `settle()` alone. The App reads no body for a 401, a 500, a network error or a Cache Storage step. A body wait there never ends, because the App never calls `json()`.

## Why the history changed
- Codex finding 1: the test code commit came before the spec commit. The branch was not pushed, so its commits were rebuilt in spec-first order.
- `git rebase -i` is not available to Hermes. A soft reset to `4841254` and new commits give the same result.

# Packet 042, round 3 (Codex review of `ef5d2ec`)

## Why the screen 401 test sets new values
- The first purge empties the storage and the history state. A second purge by the late `/me` 401 left the same empty values, so the old checks could not fail.
- The test now sets new values after the first purge and checks that they survive. Without the stale-read check of `App.tsx`, the late 401 purges again and the test fails.
- The other "changes nothing" tests check a value that a wrong late answer changes. Examples are a name, a notice, an alert or a request count. They need no new value.

## Why AT-01 and AT-06 are in the PR draft now
- Codex finding 1 asked for the same acceptance test mapping in the spec, the test plan and the PR draft. The PR draft named only AT-108. It now also names AT-01 and AT-06, as the other two documents do.

# Packet 042, round 4 (Codex review of `3ba0021`, David, PM-55 A)

## Why AC8 is narrower and the older tests wait
- Codex findings 1 to 3 ask to harden three older account switch and resume tests. Their setup is the same on main `4841254`. They do not touch the flaky create test.
- David chose PM-55 A on 2026-12-10: one docs-only round, the last one. So no test file changes in this round.
- AC8 now applies only to the checks that this packet adds or changes. The PR draft lists the three older tests as a follow-up.
- The run counts for `9f58726` stay valid, because this round changes no code.

# Packet 027: the WebSocket endpoint and the session rules

## Why `connection.closed` is the WebSocket close frame
- Spec 025 lists `connection.closed {reason}` among the control frames. It also says that the delivery guard stops every frame, control frames too, after a session deadline.
- A JSON frame after the deadline breaks the guard. A close without a reason leaves the client unsure why it closed.
- The close frame meets both rules. Its code and reason text carry the reason, and it holds no data. Packet 029 reads the close code.

## Why the writer sends the close frame too
- Spec 025 section d2 item 5: every send has the same limits. So the writer task is the only sender, also of the heartbeat and the close frame.
- A close frame to a stalled socket waits for the transport forever. It gets the same 1-second deadline, and the writer then aborts.

## How the abort reaches the socket
- ASGI has no abort message. A graceful close keeps the socket until a stalled client reads its data.
- The `receive` callable of the Uvicorn protocol is a bound method, and the protocol holds the asyncio transport. The writer calls `transport.abort()` on it.
- This depends on Uvicorn internals. The back-pressure test with a real Uvicorn server finds a change. Without the transport, the application returns, and Uvicorn closes the socket itself.

## Why `disclosure_changed` starts the reconciliation
- A suspension revokes the sessions in the access-change transaction, but sends no `session_ended`.
- The reconciliation is one cheap `SELECT`. Started by `disclosure_changed`, it closes the user's connections within the `NOTIFY` latency, not after up to 5 seconds.

## Why the guard clock starts before the session step
- The database measures the time left with `clock_timestamp()` during the session step.
- The writer reads its monotonic clock before it sends the step. So the guard ends at or before the real deadline, never after it.

## Why a database error closes the connection
- ARCHITECTURE.md 6.3 drops a frame when the check cannot run. In this packet most frames are heartbeats.
- A silent drop of heartbeats leaves the client in doubt. Closing with `unavailable` (4002) fails closed, and the client reconnects.

## Why the process limit answers `503`
- ARCHITECTURE.md 6.8 (P) names `503` with `Retry-After`. The check runs before every session check, so it discloses nothing about a session.
- The `403` form stays for the origin, subprotocol and session refusals.

## Test notes
- The `websockets` asyncio client kept reading although `max_queue` was 1, so the socket buffers never filled. The back-pressure test uses a raw socket with a 4 KiB receive buffer. The sans-I/O `ClientProtocol` does the handshake, then the socket never reads.
- The `websockets` server protocol refuses a repeated `Origin` header with `400` before the application runs. The test records this.

# Packet 027, round 2 (Codex review of `e6c25f2`)

## Why the send budget starts before the session step
- Round 1 started the 1-second budget after `lock_session()` returned. An event loop stall after the step then gave the frames a new budget.
- With a stall of more than 2 seconds, PostgreSQL ends the transaction and frees the locks. A sign-out can then commit, and the frames still went out.
- The budget now starts at the clock reading before the session step, the same reading as the guard.

## What the Uvicorn send path does
- Uvicorn 0.55 selects `WebSocketsSansIOProtocol` when `websockets` is installed (`uvicorn/protocols/websockets/auto.py`).
- Its `send()` first runs `await self.writable.wait()`. Then it writes to the transport at once. There is no drain step, no lock and no other yield.
- Starlette's `WebSocket.send()`, the exception middleware and the project middleware add no yield.
- A deadline check before `send()` is therefore not enough: the wait on `writable` can end after a deadline. So the writer waits on that event itself, under both deadlines, checks both again and then calls `send()`. The write then follows without a yield.

## Why a passed budget without a socket wait retries
- After a stall in the event loop, the client is not slow. An abort as `slow_client` names the wrong cause.
- The transaction commits the frames that went out in time. The next transaction takes the rest, with a new session step.

## Why the registry holds the connection from the upgrade
- Round 1 registered the connection after `hello`. For up to 5 seconds, one session could hold many upgraded sockets, and no session end reached them.
- The connection now enters the registry at the upgrade, and its deadline timer starts there. A close request ends the `hello` wait at once.

## How the handshake log filter stays in place
- Uvicorn configures logging in `Config.__init__()`, before it calls the application factory.
- `dictConfig` removes the handlers of a logger, but it keeps its filters (`logging/config.py`, `common_logger_config()`). So the filter that `create_app()` adds stays.
- A test that attaches its own handler must do it after the server starts, because the server start removes it.

## Why the `hello` token gets an alphabet check
- `same()` encodes both values to UTF-8. A JSON escape such as `\ud800` gives an unpaired surrogate, and the encoding raises.
- On Python 3.14.10, `json.loads()` parses 8,192 levels of nesting without a `RecursionError`. It raises only far past 16 KiB, which the message gate refuses first. The catch stays as a safeguard.

## Generalising check
- Every `await` of the writer, the hand-off and the `hello` path:
  - The pool checkout, the backstop and the `disclosure_revision` lock come before the clock reading, so they cannot extend the budget.
  - A lock wait in the session step moves the measured time left later, so the guard ends earlier, not later.
  - The wait on `writable` is the only yield before a write, and both deadlines bound it.
  - The commit comes after the sends. A failed commit closes the connection.
  - The close frame has its own 1-second bound and holds no data.
  - The deadline timer re-reads the session after each sleep.
  - Similar case found: a sign-out between the handshake session check and the upgrade. Its signal can reach the registry before the connection. The first timer read after the upgrade closes the connection, and only the `101` answer goes out. No change.
  - Similar case found and fixed with finding 2: the deadline timer did not run during the `hello` wait.
- Every parser of client input:
  - `hello_token()`: fixed (finding 4).
  - The message gate encodes with `surrogatepass`, so no text raises.
  - `canonical_origin()` raises `ValueError` for a broken IPv6 literal or an invalid port, and `_origin_matches()` catches it. New tests confirm the `403` form.
  - The session cookie comes from a header that Uvicorn decodes as Latin-1, so its hash never raises.

# Packet 027, round 3 (Codex review of `ee4e3ef`)

## How a cancel ends a hand-off that waits in PostgreSQL
- psycopg 3.3 (`connection_async.py`, `wait()`): on `CancelledError` with a query running, it sends a cancel request. It waits up to 5 seconds for the query to end, then raises the cancel. When the server does not answer, it closes the connection.
- SQLAlchemy 2.1 (`util/concurrency.py`, `engine/base.py`): a cancel is an exit exception. The connection then counts as a disconnect and is discarded, not returned to the pool.
- So a cancelled hand-off ends its transaction, and PostgreSQL frees its locks. `test_close_cancels_a_lock_wait` checks `pg_stat_activity` for this.

## Why the frames are counted as they leave
- A cancelled hand-off returns no result. A counter in the send function keeps the number of frames that the socket took, so the queue and the summary stay correct.

## Why the timer read has a bound
- The generalising check found the same delay as finding 1 in the deadline timer. With a full pool, its session read waited, and the closure at the deadline came late.
- A read now has 1 second. After that the connection closes with `unavailable`. The guard already stops every frame, so only the closure time changes.

## Why `create_app()` configures the `pm` logger
- Uvicorn's default configuration has no root logger entry. The root logger keeps WARNING and no handler, so INFO records of `pm.live` were lost with the deployed command.
- The handler goes on `pm` only when neither `pm` nor the root logger has one. The pytest runner adds handlers to the root logger, so the tests see the records once.

## Why the listen hooks run before the catch-up read
- The hooks only start the reconciliation. Packet 027 sends no event frames, so the order of event delivery does not change.
- With a backlog of 3,000 rows, the old order delayed the re-examination until the whole backlog was read.

## What the client gets at the deployed message limit
- `--ws-max-size 16384` makes the `websockets` protocol in Uvicorn close an oversized message with 1009 and the reason `frame exceeds limit of 16384 bytes`. The application never sees that message.
- A message of exactly 16 KiB passes the server limit, so the two limits agree.

# Packet 027, round 4 (Codex review of `ac338e0`, David PM-52 A)

## The merge of main
- `origin/main` held packets 040 and 041. Only this log conflicted. It keeps main's entries first, then the packet 027 entries, each once.

## How the session check keeps 5 seconds
- ADR-0009 says that a lost sign-out closes within 5 seconds. With a 5-second cadence, the next run alone took 5 seconds, so the query and the close came on top.
- The worst case is a session end just after a snapshot: one cadence, one query and one close frame. So the cadence is 3 seconds, the query limit 1 second and the close frame 1 second.
- When the query does not answer in time, the check fails closed (David, PM-52 A). Every connection that it covers closes with `unavailable`, and clients reconnect.

## Why the socket closes before the cleanup
- psycopg 3.3 (`connection_async.py`, `wait()`) handles a cancel with a cancel request of up to 5 seconds and another wait of up to 5 seconds. A writer that waited for the cancelled task closed the socket up to 10 seconds late.
- `pm.live.cleanup.Cleanup` now holds the cancelled task and logs an unexpected error class. The writer, the timer and the session check go on at once. The API lifespan waits for the cleanup at shutdown, at most 11 seconds.
- `task.cancel()` throws the cancel into the hand-off at its current wait. So no frame leaves after the cancel, and the frame count stays correct.

## Why the slot waits for the transport
- After the close frame, Uvicorn (`websockets_sansio_impl.py`) keeps the transport until the client acknowledges, or for 10 seconds (`close_timeout`). Its `disconnected` flag turns true in `connection_lost()`.
- The route now waits for that flag before it removes the connection from the registry. So the process limit counts every open transport.

## What packet 028 must order
- The listen hook only sets an event, and the session check runs in its own task. So the check can run after the catch-up read starts. Packet 027 sends no event frames, so nothing leaves early now.
