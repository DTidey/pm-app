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
