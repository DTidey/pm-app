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
