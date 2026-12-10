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
