# Packet 036: a responsible-team change is an access change

## Why the body selects the lock mode
- The update knows the current team of the task only after its first read. That read runs after the `disclosure_revision` lock.
- A switch from `FOR SHARE` to `FOR UPDATE` later in the transaction is a lock upgrade. DEC-29.4 forbids lock upgrades, and two upgraders deadlock.
- The body is known before the transaction. A body with `team_id` therefore takes the row `FOR UPDATE`, also when it names the current team. The increment runs only for a real change.
- This follows the packet 025 design text (Decision 16 A) and `users/service.py`. There a role change to the same role also takes the exclusive lock and writes nothing.
- The brief also said that a body with the current team "keeps the FOR SHARE path". That is not possible without an upgrade or a second transaction. The PR draft asks David to confirm.
- Cost: the web form sends `team_id` only when the team differs. So in practice only a real team change, or a stale client, takes the exclusive lock.

## Why the increment comes last
- The increment runs after every check and after the task write and its events. A refused update raises before it. The whole transaction rolls back, so a refusal never increments the revision.
- The transaction already holds the row `FOR UPDATE`, so the `UPDATE disclosure_revision` takes no new lock.

## Why the tests hold after the increment
- The concurrency tests patch `bump_disclosure_revision` in `edit.py` to wait after it runs. At that point the team change holds every lock that it takes. This makes the order of the two writes certain.
- A move of an unrelated task must also wait. This shows the order through `disclosure_revision`. On the same task, the task row lock alone already orders the two writes.
- The tests cannot use the packet 019 barrier helper (`_overlap`) for team changes. The second request now waits for the `disclosure_revision` lock and never reaches the barrier.

## Audit of the AC-25 rule 20 writes
- The API writes for membership, retirement, role and suspension already run with `access_change=True` and increment the revision.
- The operator commands `admin-bootstrap` (outcome `promoted`) and `dev-seed` change roles with no increment. They run outside `run_protected_write()`. The packet records them as Follow-ups and does not change them.
