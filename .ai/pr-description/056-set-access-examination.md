# perf(live): examine every user in one access snapshot (packet 056)

## Summary
- The access watcher re-checks open subscriptions after an access change (AC-27 rules 17 to 20). Before, it opened one `actor_snapshot()` for each user.
- In the packet 055 round 4 burst, 20 user snapshots passed the 2-second bound. The access check failed closed, and 100 connections closed with `unavailable`.
- Now one examination opens one snapshot for every user (`actors_snapshot()`). The actors of all users are its first statement, so the packet 039 rule holds.
- Set-based queries then check every subscription, the closure drains and the inbox decisions. Each query is a `UNION ALL` of the existing policy selector of each actor.
- One examination makes 11 statements for 2 users and for 100 users.
- The rules, the deadlines (1, 2, 2 and 4 seconds), the hub wait, the drain order and the check before send do not change.
- Options compared in the spec: (a) one snapshot with set-based queries (chosen), (b) concurrent per-user snapshots, (c) examine only new registrations.
- Result: every burst case of `make measure-live` keeps 100 of 100 connections. The examination burst p95 fell from 1.1 to 1.4 seconds to 94.4 to 147.7 ms.
- Round 2 (Codex review of `bd4d1f3`): each set query now builds its branches one part at a time and yields to the event loop before each part. A part ends at 250 branches or 30,000 bind parameters, counted with the team IDs of each actor.
- Round 3 (Codex review of `bdcf588`): the inbox decision finds the first change of each inbox with a binary search. Every loop that grows with subscriptions times changes, rows or teams yields to the event loop.

## Spec
- Spec: `docs/specs/056-set-access-examination.md`
- Test plan: `docs/test-plans/056-set-access-examination.md`
- PR draft path: `.ai/pr-description/056-set-access-examination.md`
- Requirements covered:
  - AC-27 rules 14 and 17 to 20 (C, rule 18 value P): no rule changes. One snapshot re-checks every user
  - AC-29 rule 2 (C) and RT-07 (C): not changed
  - R-038 (P): repeated burst
  - AT-130 (C): scoped rerun.

## Acceptance Criteria
- [x] AC1: The new examination gives the same result as the per-user examination for the same data and subscriptions. The result is the closures, refetches, ended users, examined revision, hub wait target, inbox positions and drains. The cases are membership removed, role change, project moved between teams and user deactivated. They also include inbox affected, inbox not affected, two users sharing one topic and a user with no remaining subscriptions. The last case is two inboxes of one user with different change lists.
- [x] AC2: One examination opens one connection and one transaction for any number of users. With 100 users it makes the same number of queries as with 2 users, and at most 11. This count holds while each statement stays inside the batch limits. The limits are 250 branches, 30,000 bind parameters, 500 IDs for each IN list and 500 users for each inbox state read.
- [x] AC3: The actors of all users are the first statement of the examination snapshot. An access change that commits after that statement is in no read of the examination. This includes a revoked project grant that only the topic query reads. The examination then reports the earlier revision. The next watcher tick closes only the affected subscription.
- [x] AC4: `permitted_many()` gives the same result as `permitted()` for each pair, also for a suspended actor, a Portfolio viewer, an administrator, an old scope and more IDs than `ID_BATCH`.
- [x] AC5: The fail-closed rules do not change. A failed or stalled examination closes every connection with `unavailable` within 5 seconds. The bounds stay 1, 2, 2 and 4 seconds.
- [x] AC6: A user that is missing or suspended in the snapshot ends with `session_ended`, and the other users of the same examination are still checked.
- [x] AC7: The burst tool probe times the one snapshot of each examination. `docs/reviews/live-acceptance-measurement.md` has a new round section with `make measure-live` (three burst cases) and `make measure-at130`. It states the examination time for 20 users before and after. The earlier numbers stay.
- [x] AC8: ARCHITECTURE.md 6.4 (CRLF kept), spec 028, spec 039, spec 053 and spec 055 name the set-based examination. The Follow-ups and Open risks of specs 053 and 055 name it as done.
- [x] AC9: Each set query of the examination has at most 30,000 bind parameters, counted with the team IDs of each actor. The exception is one branch over this limit. It goes alone, and a refused statement fails the examination closed, as on the per-user path. Actors in 300 teams with 50 restored teams give the same results as `permitted()` on the real database.
- [x] AC10: The examination builds each part only when it runs, and it yields to the event loop before each part. With 20,000 closing subscriptions and a slow statement build, a 1-second bound ends the examination within 1.5 seconds.
- [x] AC11: The inbox decision finds the first change of each inbox with a binary search. It yields to the event loop as it works, also inside the undo loop of one case. Every case shares one change list. With 50,000 inbox subscriptions at 4,000 positions and 4,000 changes, a 1-second bound ends the examination within 1.5 seconds. The loop never waits 0.5 seconds.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - Authorisation: the access rules do not change. The examination now evaluates them for many actors in one statement. Each branch is the selector of one actor, with a bound column `n` for that actor. Each row goes back only to that actor.
  - `test_set_examination_matches_per_user` compares the new result with a frozen copy of the per-user examination (`api/tests/examination_reference.py`). `test_actors_do_not_mix` puts two actors with different answers in one statement.
  - A mutation that sends every board row to the first actor fails 7 of 8 equivalence cases and the query count test.
  - The snapshot: every actor and every access row come from one REPEATABLE READ snapshot. `test_write_after_actor_read_is_not_seen` shows a write after the actor read is in no read. The older revision makes the watcher examine again.
  - Fail closed: a failure of the one snapshot fails the whole examination, as before. The check before send keeps `permitted()` with one actor.
  - Every value is a bound parameter. No migration and no new dependency.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- Checks ran with `UV_NO_SYNC=1 PYTHONPATH=api/src`, so they used the sources of this worktree.
- Round 4 `make lint`: passed. mypy found no issue in 361 source files. Import-linter kept 4 of 4 contracts.
- Round 4 `make test`: passed. pytest 3826 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- Round 4 `make security` and `make precommit`: passed.
- Round 4 `make e2e-dev`: 46 passed in 3.4 minutes. `make e2e-clean` ran after it, with no other e2e stack on the host. Nothing remains.
- Round 4 negative checks: with one pacing step before each case, the undo test failed. With no parameter limit, the lone-branch test failed.
- Round 4 `make measure-live` (start 06:41 UTC on 2026-12-17): exit status 0, no problem. R-038 spread burst: Pass. Every burst case kept 100 of 100 connections. Examination burst p95 97.5 to 143.4 ms.
- Round 4 `make measure-at130` (run `dcf30aa0c533`): Pass for the scoped rerun. Whole sample p95 811.6 ms, n 200, 0 misses. Save time p95 106.7 ms.
- Round 3 `make lint`: passed. mypy found no issue in 361 source files. Import-linter kept 4 of 4 contracts.
- Round 3 `make test`: passed. pytest 3824 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- Round 3 `make security` and `make precommit`: passed. pip-audit and both npm audits found no vulnerability.
- Round 3 `make e2e-dev`: 46 passed in 3.3 minutes. The harness cleanup left no container, network, volume, image tag or folder.
- Round 3 negative checks: with the round 2 `access.py`, the many-inboxes test took 12.4 seconds against its 1.5-second limit. With the user alone as the case key, the `two_inboxes` case failed.
- Round 3 `make measure-live` (start 00:22 UTC on 2026-12-17, load average about 1.7): exit status 0, no problem. R-038 spread burst: Pass. Every burst case kept 100 of 100 connections. Examination burst p95 75.8 to 134.2 ms. `make measure-at130` did not run again.
- Round 2 `make lint`: passed. mypy found no issue in 361 source files. Import-linter kept 4 of 4 contracts.
- Round 2 `make test`: passed. pytest 3822 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- Round 2 `make security` and `make precommit`: passed. pip-audit and both npm audits found no vulnerability.
- Round 2 `make e2e-dev`: 46 passed in 3.4 minutes. The harness cleanup left no container, network, volume, image tag or folder.
- Round 2 negative checks: with every branch built first, the bound test failed. With no parameter limit, the many-teams test failed. With the snapshot at READ COMMITTED, the revoked-grant test failed.
- Round 2 `make measure-live` (start 23:28 UTC, load average about 3.5): exit status 0, no problem. Every burst case kept 100 of 100 connections. No fail-closed moment. Examination burst p95 106.0 to 155.2 ms. `make measure-at130` did not run again: the examination sends the same 11 statements inside the batch limits.
- `make lint`: passed. mypy found no issue in 360 source files. Import-linter kept 4 of 4 contracts.
- `make test`: passed. pytest 3819 passed. Vitest 955 passed in 41 files. The build and the no-eval check passed.
- `make security`: passed. Bandit found no issue. pip-audit and both npm audits found no vulnerability.
- `make precommit`: passed.
- `make e2e-dev`: 46 passed in 3.4 minutes. The harness cleanup left no container, network, volume, image tag or folder.
- Negative checks: with board rows sent to the first actor, 7 of 8 equivalence cases and the query count test failed. With `MAX_QUERIES` 0, the count test reported 11 statements for 2 and for 100 users.
- `make measure-live` (start 22:32 UTC, load average about 4 on 4 CPUs): exit status 0, no problem. R-038 burst: Pass.
  - Spread case: 100 of 100 reconnected, 90 of 90 subscribed, no `unavailable` closure, no failed reload.
  - All at once, server process (stress): 100 of 100 reconnected, 100 `disconnected`.
  - All at once, separate process (stress): 100 of 100 reconnected, 100 `disconnected`. In packet 055 round 4 it lost all 100 through `_fail_closed`.
  - Examination of 20 users: steady p50 18.0 ms (before 82.5 ms). Burst p95 94.4 to 147.7 ms (before 1,135.6 to 1,385.8 ms). No fail-closed moment.
- `make measure-at130` (run `74c80cac6a9a`): Pass for the scoped rerun. Whole sample p95 625.2 ms, n 200, 0 misses. Save time p95 79.5 ms.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Codex review of `bd4d1f3`
- Finding 1 (blocking): every branch was built before the first await. Fixed: a generator builds each part when it runs, and each part waits one loop turn first. `test_bound_fires_on_time_during_a_large_closure_set` ends a 20,000-closure examination with a slow build inside its 1-second bound.
- Finding 2 (blocking): the batch counted only the ID lists. Fixed: a part ends at 30,000 bind parameters, counted on the real statement with the team IDs. `test_many_teams_stay_under_the_parameter_limit` runs 250 actors with 350 team IDs each on the real database. The scope conditions use the same rule, and the inbox state reads split their ID lists.
- Generalising check: every `union_all` and `in_()` of the examination now has a bound on its total parameters. The actor read stays one statement of at most 1,000 user IDs (`MAX_CONNECTIONS`), because it is the first statement of the snapshot.
- Finding 3: the stale-allow test now revokes a project grant after the actor read of two actors, and runs two real watcher ticks. The first tick closes nothing. The second closes only the contributor's Research board.
- Finding 4: the spec, the test plan, this draft and ARCHITECTURE.md 6.4 name the same limits: 250 branches and 30,000 bind parameters. ARCHITECTURE.md states that a very large set adds one query for each further batch.

## Codex review of `bdcf588`
- Finding 1 (blocking): the refetch loop scanned every change for each inbox with no await. Fixed: a binary search finds the first change of each inbox. The user and that index name the case. A shared `Pacer` yields every 20,000 units of work. `test_bound_fires_on_time_with_many_inboxes_and_changes` ends an examination of 50,000 inboxes and 4,000 changes inside its bound.
- Generalising check: every loop whose cost grows with subscriptions times changes, rows or teams now yields. The list is in the log entry of 2026-12-17.
- Finding 2: AC9 now names the one branch over the parameter limit. It goes alone and fails closed, as on the per-user path. Array parameters in the shared selectors are a Follow-up.
- Finding 3: the new equivalence case `two_inboxes` gives one user two inboxes with different change lists. Only the affected inbox refetches, and both positions advance.
- Finding 4: the three long sentences are split. ARCHITECTURE.md keeps CRLF.

## Codex review of `1138993` (round 4, option B)
- Finding 1 is a Follow-up: the bulk reads do not change. The spec now states that event-loop pacing is best-effort. The controls stay the check before send and the fail-closed timer.
- Finding 2: every inbox case shares one change list by index, and the undo loop yields inside. `test_one_inbox_case_yields_inside_its_undo` sees the undo of one case part done from another task.
- Finding 3: the mixed-recipient test of `test_query_count_is_fixed` compares the exact closures, refetches, inbox positions, ended users and target with the per-user path.
- Finding 4: ARCHITECTURE.md 6.4 names the one branch that runs alone over the limit. `test_one_branch_over_the_limit_runs_alone` covers it.
- Finding 5: AC2 names the batch limits of its query count.

## Open Risks
- One measurement run is one sample of the machine load. The host load was about 4 on 4 CPUs.
- The spread case write response p95 was 1,704.0 ms, over the 1,000 ms that the tool reports. The tool does not fail the run for it. The access check is not its cause.
- More than 250 branches or 30,000 bind parameters add one statement for each further part. All parts run in the same snapshot.
- A very large closure set can pass the 2-second bound. The examination then fails closed on time (AC-27 rule 18).
- Round 2: the spread write response p95 was 3,278.6 ms under a host load of about 3.5. The examination took at most 155.2 ms.
- Event-loop pacing is best-effort. It shortens each wait of the loop, but it guarantees no wait time.
- One branch over the bind parameter limit fails the examination closed. This needs an actor in many thousands of teams. The per-user path on `main` and `permitted()` on the REST reads have the same limit.

## Follow-ups
- The other Follow-ups of packet 055: the absolute expiry without a database read, the AC5 test and the labels of the burst tool.
- Bind the team ID lists of the shared policy selectors as one typed array parameter, in a separate packet with a query plan review.
- Codex R3 finding 1: stream the bulk reads of the examination in batches. Each read now loads all its rows before the decision uses them.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
