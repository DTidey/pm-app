# Set-based access examination

**Spec file:** `docs/specs/056-set-access-examination.md`  
**Spec slug:** set-access-examination  
**Status:** Done (round 4)  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-16

## Problem statement
- The access watcher re-checks every open subscription after an access change (AC-27 rules 17 to 20, packet 028).
- One examination opens one `actor_snapshot()` for each user with an open subscription (packet 039). Each snapshot is a connection checkout, a transaction and 3 to 10 queries.
- In the separate-process all-at-once burst of packet 055 round 4, one user snapshot took up to 257.9 ms. 20 users then need more than 2 seconds.
- Two examinations passed their 2-second bound. The access check failed closed (AC-27 rule 18), and all 100 connections closed with `unavailable`.
- Goal: one examination costs about the same for 1 user as for many users. The burst cases keep their connections.
- No access rule becomes weaker. The result of each examination is the same as the result of the per-user examination.
- David chose this packet on 2026-12-16.
- Round 2 (Codex review of `bd4d1f3`):
  - Finding 1: the examination built every branch before its first query. 50,000 closures held the event loop for about 8 seconds, past the fail-closed deadline.
  - Finding 2: the batch size counted only the ID list of each branch. The team IDs of the actor are bind parameters too. Actors in many teams pushed one statement over the bind parameter limit.
  - Finding 3: the stale-allow test changed a membership that the actor already held. It did not show that the topic query reads the snapshot rows.
  - Finding 4: the documents named two different branch limits.
- Round 3 (Codex review of `bdcf588`):
  - Finding 1: for each inbox, the refetch loop scanned every change with no await. 50,000 inboxes and 4,000 changes held the event loop for about 6 seconds.
  - Finding 2: AC9 did not name the one branch that goes alone over the parameter limit.
  - Finding 3: the equivalence test had no user with two inboxes at different positions.
  - Finding 4: three sentences of round 2 were longer than 25 words.
- Round 4 (Codex review of `1138993`, David's answer: option B, a final narrow round):
  - Finding 1 (the bulk reads load every row at once) becomes a Follow-up. The bulk reads do not change.
  - Finding 2: each inbox case held a copy of its changes, and its undo loop yielded only before the case.
  - Finding 3: the mixed-recipient test compared only the counts of closures and refetches.
  - Finding 4: ARCHITECTURE.md 6.4 did not name the one branch that runs alone over the parameter limit.
  - Finding 5: AC2 did not name the batch conditions of its query count.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rules 17 to 20 | C / P | 03-access-control.md, section 2.5 | No change of the rules. One snapshot re-checks the subscriptions of every user |
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | The fail-closed limit (4 seconds, P 5 seconds) and the check before send do not change |
| AC-27 rule 14 | C | 03-access-control.md, section 2.5 | No change. No new frame and no new signal goes to a client |
| AC-29 rule 2 | C | 03-access-control.md, section 2.6 | No change. `view.refetch` goes only to an affected inbox |
| RT-07 | C | 01-work-management.md | No change |
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the burst cases |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again (scoped rerun) |

Requirement text that this packet applies (quoted):
- AC-27 rule 17: "These events must cause the server to re-check every open subscription of the affected users".
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."
- AC-27 rule 20: "Removing one access route keeps a subscription that another valid route still allows (D-02)."

No requirement, ADR or DEC names one snapshot for each user. Specs 028, 053 and 055 name it. This packet amends spec 028 for the examination only. Spec 039 keeps its rule for read routes.

## Scope
In scope:
- `api/src/pm/policy/actor.py`: `load_actors()`, the actors of many users in one statement. `load_actor()` uses the same statement.
- `api/src/pm/policy/snapshot.py`: `actors_snapshot()`, the actors of many users as the first statement of one REPEATABLE READ snapshot.
- `api/src/pm/live/set_checks.py` (new): the topic checks of many actors in a few queries.
- `api/src/pm/live/affected.py`: `inboxes_affected()`, the inbox decision of many actors in a few queries.
- `api/src/pm/live/access.py`: the examination uses one snapshot, and the closure drains read in one query.
- Tests, and the burst tool probe in `api/tests/measure/watch_probe.py`.
- Docs sync: `docs/ARCHITECTURE.md` 6.4, specs 028, 039, 053 and 055 (Follow-ups and Open risks).
- A new round section in `docs/reviews/live-acceptance-measurement.md`. The earlier numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- The other Follow-ups of packet 055: the absolute expiry without a database read, the AC5 test and the labels of the burst tool.
- The subscribe check and the check before send. They keep `permitted()` with one actor.
- `docs/requirements/`, the ADRs, the DECs, other specs than 025, 028, 039, 053 and 055, migrations, dependencies and `.github/`.
- `web/src/App.test.tsx` (packet 057 changes it).
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- One API process serves every live connection (DEC-28.6).
- The policy selectors (`visible_tasks()`, `visible_projects()` and `scope_visible()`) take the actor as Python values. So the same selector can run for many actors in one statement, one branch for each actor.
- The examination is read only. One REPEATABLE READ snapshot can serve every user.

## Proposed behavior / API
### Options compared

| Option | What it does | Queries for 20 users | Result |
|---|---|---|---|
| (a) One snapshot, set-based | The first statement reads the actors of all users. A `UNION ALL` of the selector of each actor then checks every topic. The inbox and the drain reads also cover all users at once | About 10, independent of the user count up to the batch sizes | Chosen |
| (b) One snapshot for each user, concurrent | The per-user snapshots run at the same time on the 3 connections of the live check pool | The same 60 to 200 queries, on 3 connections | Rejected |
| (c) Examine only new registrations | A tick that only a new subscription started examines only that subscription | Fewer, but a revision change still examines every user | Rejected |

Why (a):
- The cost is a few round trips, whatever the number of users. The burst load showed slow round trips, not a slow pool (packet 055 round 4: pool wait at most 140.2 ms).
- It uses the same policy selectors as before. Each branch of a `UNION ALL` is the selector of one actor, with a column that names the actor. No second form of the access rules exists.
- One snapshot is a stronger guarantee than one snapshot for each user: every actor and every access row comes from one state.

Why not (b):
- The database work stays the same. Under burst load each query is slow, so 3 parallel lanes still take about 1.4 seconds for 20 users. More users reach the bound again.
- The live check pool has one connection for each of its three callers (packet 053). Three parallel snapshots take the connections of the reconciliation and the revision read.

Why not (c):
- A change of the disclosure revision must examine every subscription (AC-27 rule 17). So the slow case stays.
- It adds state for each tick, and the burst still examines all users when one access change commits.

### The examination (option a)
`AccessWatcher._examine()` keeps its signature and its result type (`Examination`). In order, it:
1. groups the entries by user, in the order of the entries, as before
2. opens `actors_snapshot(engine, user_ids)`. The actors of all users are the first statement of one read-only REPEATABLE READ transaction (packet 039 rule)
3. adds every user that is missing or suspended in the snapshot to `ended_users`, as before
4. reads the highest outbox position once. This is the hub wait target, and the position each inbox records
5. reads the hub cursor once, for the closure drains
6. checks every subscription of every other user with `permitted_many()` (a `UNION ALL` for the tasks and one for the boards)
7. for each subscription that fails: adds it to `closures`, in the same order as before. One `UNION ALL` reads the frame events of all closing subscriptions, at most 200 for each one
8. for the readable inbox subscriptions: one query reads the `access.changed` rows after the lowest `examined_up_to` of all of them. Each inbox counts only the changes after its own `examined_up_to`, as before
9. decides every pair of a user and a change list with `inboxes_affected()` in a few queries.

The examined revision is the disclosure revision of the snapshot. With no enabled user, it is the revision that the tick read, as before.

The rest of the watcher does not change:
- the 1-second revision read, the 2-second examination bound and the 4-second fail-closed deadline (P 5 seconds)
- the 2-second hub wait, the closure delivery deadline of 2 seconds and the drain order
- `_apply()`, `examined_up_to` and the check before send as the primary control.

### Query count of one examination
- 1 actor read, 1 highest position read, up to 2 topic queries (tasks and boards), 1 drain query and 1 access-change read.
- The inbox decision: 1 notification read, 1 membership read, 1 retired team read, 1 task read and at most 1 scope read.
- So at most 11 queries for any number of users inside the batch limits below. The per-user examination made 3 to 10 queries for each user, each user in its own transaction.

### Batches (round 2)
- Round 4: the event-loop pacing of this section and of round 3 is best-effort. It shortens each wait of the event loop, but it guarantees no wait time.
- The real controls do not change: the check before send (AC-27 rule 5) and the fail-closed timer (AC-27 rule 18).
- Round 4 (Codex R3 finding 2): every inbox case shares one change list. A case is an actor and the index of its first change. Its undo loop yields inside the loop.
- Each set query takes its branches from a generator. A branch is built only when its part runs (Codex finding 1).
- Before each part, the examination waits one turn of the event loop. So one part, not the whole set, is the longest time that the loop waits. The fail-closed bound fires on time.
- A part ends before the branch that passes 250 branches or 30,000 bind parameters (Codex finding 2).
- The count is the real count of the statement: one for each value of an IN list, one for each other bind. It includes the team IDs and the restored team IDs of each actor.
- 30,000 is a margin under the 32,767 parameters of asyncpg. PostgreSQL allows 65,535. The application uses psycopg.
- The scope conditions use the same rule, with at most 100 conditions for each statement.
- The inbox state reads (notifications, memberships and retired teams) split their ID lists into parts of 500.
- One branch over 30,000 parameters goes alone. This needs an actor in about 15,000 teams. The per-user examination sent the same statement for that actor.
  - Round 3 (Codex finding 2): the limit of the database still applies to that one statement. Over it, the statement fails, and the examination fails closed. The per-user path on `main` and `permitted()` on the REST reads have the same limit.
- The actor read stays one statement, because it is the first statement of the snapshot. It binds at most one ID for each open connection, so at most 1,000 (`MAX_CONNECTIONS`).

Batch sizes (P):

| Value | P value | What it limits |
|---|---|---|
| `ID_BATCH` | 500 | The IDs of one IN list, as before (packet 028 round 4) |
| `BRANCH_BATCH` | 250 | The branches of one `UNION ALL`: one actor each, or one closing subscription each. An inbox read has 2 branches for each user, so 100 users fit in one statement |
| `PARAM_BATCH` | 30,000 | The bind parameters of one statement, counted on the real branches (round 2) |
| `SCOPE_BATCH` | 100 | The scope conditions of one statement, as before |
| `DRAIN_ROWS` | 200 | The queued frame events of one closing subscription, as before |

Above a batch limit, the examination makes one more query for each further part. All parts run in the same snapshot.

### Public interface
- `pm.policy.actor.load_actors(connection, user_ids) -> dict[uuid.UUID, Actor]` (new). An unknown user has no entry.
- `pm.policy.snapshot.actors_snapshot(engine, user_ids)` (new): yields the connection and the enabled actors. A missing or suspended user has no entry. It raises nothing for them.
- `pm.live.set_checks.permitted_many(connection, pairs) -> list[bool]` (new): one result for each pair of an actor and a check. The same result as `permitted()` for each pair.
- `pm.live.affected.inboxes_affected(connection, cases) -> list[bool]` (new): one result for each pair of an actor and a change list. The same result as the per-user decision. It replaces `inbox_affected()`.
- `load_actor()`, `actor_snapshot()` and `permitted()` keep their behaviour.

### Inputs / outputs
- Inputs: no new input.
- Outputs: no new frame, no new close reason and no new log line.
- Error handling: a database error or the bound gives no result, and the tick does not confirm, as before. A missing or suspended user ends the connections of that user with `session_ended`, as before.

### Examples
```python
async with actors_snapshot(engine, [alice, bob]) as (connection, actors):
    # actors: {alice: Actor(...)}. Bob is suspended in this snapshot, so he has no entry.
    allowed = await permitted_many(connection, [(actors[alice], topic_check(topic))])
```

## Acceptance criteria
- AC1: The new examination gives the same result as the per-user examination for the same data and subscriptions. The result is the closures, refetches, ended users, examined revision, hub wait target, inbox positions and drains. The cases are membership removed, role change, project moved between teams and user deactivated. They also include inbox affected, inbox not affected, two users sharing one topic and a user with no remaining subscriptions. The last case is two inboxes of one user with different change lists.
- AC2: One examination opens one connection and one transaction for any number of users. With 100 users it makes the same number of queries as with 2 users, and at most 11. This count holds while each statement stays inside the batch limits. The limits are 250 branches, 30,000 bind parameters, 500 IDs for each IN list and 500 users for each inbox state read.
- AC3: The actors of all users are the first statement of the examination snapshot. An access change that commits after that statement is in no read of the examination. This includes a revoked project grant that only the topic query reads. The examination then reports the earlier revision. The next watcher tick closes only the affected subscription.
- AC4: `permitted_many()` gives the same result as `permitted()` for each pair, also for a suspended actor, a Portfolio viewer, an administrator, an old scope and more IDs than `ID_BATCH`.
- AC5: The fail-closed rules do not change. A failed or stalled examination closes every connection with `unavailable` within 5 seconds. The bounds stay 1, 2, 2 and 4 seconds.
- AC6: A user that is missing or suspended in the snapshot ends with `session_ended`, and the other users of the same examination are still checked.
- AC7: The burst tool probe times the one snapshot of each examination. `docs/reviews/live-acceptance-measurement.md` has a new round section with `make measure-live` (three burst cases) and `make measure-at130`. It states the examination time for 20 users before and after. The earlier numbers stay.
- AC8: ARCHITECTURE.md 6.4 (CRLF kept), spec 028, spec 039, spec 053 and spec 055 name the set-based examination. The Follow-ups and Open risks of specs 053 and 055 name it as done.
- AC9: Each set query of the examination has at most 30,000 bind parameters, counted with the team IDs of each actor. The exception is one branch over this limit. It goes alone, and a refused statement fails the examination closed, as on the per-user path. Actors in 300 teams with 50 restored teams give the same results as `permitted()` on the real database.
- AC10: The examination builds each part only when it runs, and it yields to the event loop before each part. With 20,000 closing subscriptions and a slow statement build, a 1-second bound ends the examination within 1.5 seconds.
- AC11: The inbox decision finds the first change of each inbox with a binary search. It yields to the event loop as it works, also inside the undo loop of one case. Every case shares one change list. With 50,000 inbox subscriptions at 4,000 positions and 4,000 changes, a 1-second bound ends the examination within 1.5 seconds. Amended 2026-12-17 (packet 058): the bound expires inside a step of the paced inbox work. The watcher hands the pending examination to the cleanup once. The cancel ends it there. No work unit runs after the hand-off. Between two turns of the event loop, the paced work does at most two budgets of 20,000 units plus one step. The inbox scan reads at most 20,000 inboxes in a turn. The change scan reads at most 20,000 changes in a turn.

## Security considerations
- Auth/authz impact: no rule changes. Each branch of a set query is the policy selector of one actor (POL-01). The equivalence test (AC1) and the batch check test (AC4) compare the results with the per-user path.
- The actor of each user comes from the same snapshot as every access row (packet 039 rule). One snapshot for all users is a stronger guarantee: no two users of one examination see different states.
- A defect in a set query can possibly mix actors. Each branch carries the index of its actor, and each result goes back only to that index. The tests use two users on one topic with different results.
- The check before send (AC-27 rule 5) stays the primary control. It still uses `permitted()` with the actor of its own transaction.
- Fail closed: no change. A failure of the one snapshot fails the whole examination, as a failure of one user snapshot did before.
- Input handling or injection risk: none. Every value is a bound parameter. No text is joined into SQL.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. No new frame and no new field.
- File system access impact: none.
- Network or external service impact: fewer connection checkouts of the live check pool.
- Dependency or supply-chain impact: none. No new dependency and no migration.
- Security notes for reviewers/testers: `test_set_examination_matches_per_user` keeps a copy of the per-user examination as its reference.

## Edge cases
- No enabled user in the snapshot: no topic query runs. The examined revision is the read revision, as before.
- A user with several inboxes with different `examined_up_to` values: each list of changes gets its own decision, as before.
- Many closures at once: the drain query splits into parts of 250 subscriptions. Each subscription keeps its limit of 200 events.
- More than 250 branches or more than 30,000 bind parameters: more statements, inside the same snapshot.
- An actor in many teams: fewer branches go into one statement.
- A user that has subscriptions on several connections: one actor, the same as before.

## Test guidance
- AC1 -> `api/tests/test_live_set_examination.py::test_set_examination_matches_per_user` (eight cases)
- AC2 -> `api/tests/test_live_set_examination.py::test_query_count_is_fixed`. It also compares the exact closures, refetches and inbox positions with the per-user path
- AC3 -> `api/tests/test_live_set_examination.py::test_grant_revoked_after_actor_read_is_not_seen`, `api/tests/test_actor_snapshot.py::test_actors_query_is_traced_first`
- AC4 -> `api/tests/test_live_set_checks.py`
- AC5 -> `api/tests/test_live_access_watch.py`, `api/tests/test_live_watch_order.py`, `api/tests/test_live_access_engine.py` (unchanged tests)
- AC6 -> `api/tests/test_live_set_examination.py::test_set_examination_matches_per_user[deactivated]`, `api/tests/test_live_set_examination.py::test_only_ended_users`, `api/tests/test_actor_snapshot.py::test_actors_snapshot_leaves_out_ended_users`
- AC7 -> `api/tests/test_measure_live_tool.py::test_watch_probe_times_the_snapshot`, the record section
- AC8 -> review of the changed documents. `file docs/ARCHITECTURE.md` reports CRLF line terminators

- AC9 -> `api/tests/test_live_set_checks.py::test_many_teams_stay_under_the_parameter_limit`, `api/tests/test_live_set_batches.py::test_one_branch_over_the_limit_runs_alone`
- AC10 -> `api/tests/test_live_set_batches.py`: `test_union_rows_yields_between_parts`, `test_bound_fires_on_time_during_a_large_closure_set`
- AC11 -> `api/tests/test_live_set_batches.py`: `test_bound_fires_on_time_with_many_inboxes_and_changes`, `test_one_inbox_case_yields_inside_its_undo`

## Results (2026-12-16)
The record is `docs/reviews/live-acceptance-measurement.md`, section 15.
- `make measure-live` (start 22:32 UTC): exit status 0, no problem. R-038 burst: Pass.
  - Every burst case reconnected 100 of 100 clients and subscribed 90 of 90, with no `unavailable` closure and no failed reload.
  - The separate-process stress case keeps all 100 connections. In packet 055 round 4 it lost all of them through a fail-closed moment.
  - The examination of 20 users took 18.0 ms at the p50 in the steady phase (before: 82.5 ms). Its burst p95 was 94.4 to 147.7 ms (before: 1.1 to 1.4 seconds, and 2 unfinished examinations).
  - No phase had a fail-closed moment.
- `make measure-at130` (run `74c80cac6a9a`): Pass for the scoped rerun. Whole sample p95 625.2 ms, n 200, 0 misses.
- The expected result of the brief holds. The spread case has more margin in the access check, and the stress cases keep their connections.
- The spread write response p95 was 1,704.0 ms, over the 1,000 ms that the tool reports. The access check is not its cause. Refer to "Open risks".

Round 2, record section 15.5:
- `make measure-live` (start 23:28 UTC): exit status 0, no problem. R-038 burst: Pass.
- Every burst case kept 100 of 100 connections. No phase had a fail-closed moment. The examination burst p95 was 106.0 to 155.2 ms.
- The spread write response p95 was 3,278.6 ms. The host load was about 3.5 on 4 CPUs.
- `make measure-at130` did not run again. Inside the batch limits the examination sends the same 11 statements, and its time stayed below 160 ms.

Round 3, record section 15.6:
- `make measure-live` (start 00:22 UTC on 2026-12-17): exit status 0, no problem. R-038 burst: Pass.
- Every burst case kept 100 of 100 connections. No phase had a fail-closed moment. The examination burst p95 was 75.8 to 134.2 ms.
- `make measure-at130` did not run again. Round 3 changed only the CPU work of the inbox decision and its yield points.

Round 4, record section 15.7:
- `make measure-live` (start 06:41 UTC on 2026-12-17): exit status 0, no problem. R-038 burst: Pass.
- Every burst case kept 100 of 100 connections. No phase had a fail-closed moment. The examination burst p95 was 97.5 to 143.4 ms.
- `make measure-at130` (run `dcf30aa0c533`): Pass for the scoped rerun. Whole sample p95 811.6 ms, n 200, 0 misses. Save time p95 106.7 ms.

## Questions for David
- None.

## Open risks
- One measurement run is one sample of the machine load.
- The burst write times are not part of this packet. In round 10 the spread write response p95 was 1,704.0 ms, and the stress cases were 1,301.2 and 1,904.3 ms. The host load was about 4 on 4 CPUs.
  - Round 2: the spread write response p95 was 3,278.6 ms. The examination took at most 155.2 ms, so the access check is not the cause.
- Many closures at the same moment make more drain queries, one for each part of 250. A very large set can still pass the 2-second bound. The examination then fails closed on time, as AC-27 rule 18 requires.
- One part holds the event loop while its branches are built. In the AC10 test, with a slow build, one part of 250 branches took 0.21 to 0.29 seconds. This value comes from pvectaidev in the CI fix round (corrected in packet 058). The time depends on the machine speed.
- One branch over the bind parameter limit fails the examination closed. This needs an actor in about 15,000 to 33,000 teams, by the database. The per-user path on `main` has the same limit.

## Follow-ups
- The other Follow-ups of packet 055: the absolute expiry without a database read, the AC5 test and the labels of the burst tool. The AC5 test and the labels: done in packet 059. The absolute expiry: done in packet 059 (round 2, DEC-49).
- Bind the team ID lists of the shared policy selectors as one typed array parameter. A separate packet must review the query plans of every REST read.
- Codex R3 finding 1: stream the bulk reads of the examination in batches. Today each read loads all its rows before the decision uses them. Done in packet 059: the notification, membership and drain reads use a server-side cursor with 500 rows for each fetch.

## Decision log
- 2026-12-16: option (a), one snapshot and set-based queries. Reason: the cost of an examination no longer grows with the users. Option (b) keeps the same database work and takes the connections of the other live checks.
- 2026-12-16: each set query is a `UNION ALL` of the existing selector of each actor. Reason: no second form of the access rules. A rewrite of the selectors with SQL columns for the actor inputs needs its own review.
- 2026-12-16: the subscribe check and the check before send keep `permitted()`. Reason: they check one actor. The brief keeps the check before send as it is.
- 2026-12-16: `inbox_affected()` becomes `inboxes_affected()`. The test reference keeps a copy of the old function. Reason: no unused code in the package, and a fixed reference for the equivalence test.
- 2026-12-16, round 2: each part closes on the real bind parameter count, not on an array parameter. Reason: an array parameter changes the SQL of the policy selectors, which every REST read shares. Their query plans then need a new review.
- 2026-12-16, round 2: a part waits one loop turn before it runs. Reason: a query await alone does not always give the loop a turn, and the fail-closed bound needs one.
- 2026-12-16, round 2: the stale-allow test revokes a project grant. Reason: the actor does not hold that row, so only the snapshot of the topic query can hide it.
- 2026-12-17, round 3: the user and the index of the first change name an inbox case. Reason: the changes are in position order, so the index gives the same change list as the tuple of positions.
- 2026-12-17, round 3: a shared work budget yields every 20,000 units. Reason: a fixed yield after each item adds a loop turn for each of 50,000 inboxes.
- 2026-12-17, round 3: the one branch over the parameter limit stays. Reason: array parameters change the shared selectors of every REST read. Refer to "Follow-ups".
- 2026-12-17, round 4: the event-loop pacing is best-effort. Reason: the check before send and the fail-closed timer are the controls. Pacing only shortens each wait.
- 2026-12-17, round 4: an inbox case holds the index of its first change, not a copy. Reason: one list serves every case, and the undo loop can yield inside.
- 2026-12-17, packet 058: AC11 counts the work units between two loop turns and checks the hand-off to the cleanup. The old text was "The loop never waits 0.5 seconds". Reason: the longest gap reached 0.44 seconds under CPU contention. So the check depended on the machine speed.
