# Reconnect spread and the live check pool

**Spec file:** `docs/specs/053-reconnect-spread.md`  
**Spec slug:** reconnect-spread  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-16

## Problem statement
- Packet 033 recorded a Fail for the reconnect burst of the live workload test (R-038). Refer to `docs/reviews/live-acceptance-measurement.md`, section 5.2.
- In the burst, 100 live connections reconnected at the same moment. Each connection then loaded its views again (RT-07).
- The access check of the hub did not confirm within 4 seconds. So the hub closed every connection with the reason `unavailable` (AC-27 rule 18).
- The web client made the burst worse. `retryDelay(0, random)` gave 1,000 ms for every value of `random`. So all clients that dropped at the same time came back at the same moment.
- Round 1 (PM-131 B): this packet spreads the reconnects of the web client. The spread alone did not fix the burst. The access check still failed closed, also with a diagnostic spread of 15 seconds.
- Round 2 (PM-135 A, David, 2026-12-16): this packet also fixes the server. The fail-closed checks of the hub get their own database connections, outside the request pool.
- Round 3 (Codex review of `188d9a2`): the burst tool counts every client and waits for each drain. The test of a lost connection observes the checks themselves.
- Goal: clients that lose their connection at the same time reconnect at different moments.
- Goal: a full request pool cannot make the hub close every connection.

## Cause (round 2)
The tool now times the access check (`api/tests/measure/watch_probe.py`). Section 12 of the record holds the numbers.
- One examination of the access check opens one snapshot for each user (`actor_snapshot()`, packet 039). Each snapshot takes its own connection from the request pool. 20 users give 20 pool checkouts for each examination.
- In the burst, the board loads after `subscribed` hold the 15 connections of the request pool. One pool checkout of the check then waited up to 684 ms (p95 about 200 to 260 ms).
- 20 such waits fill the 2-second bound of an examination. Two failed ticks reach the 4-second fail-closed limit, and every connection closes.
- The queries themselves are not the cause. A finished examination took about 80 ms for 20 users. The event loop of the server was late by at most 117 ms.
- The session reconciliation of the registry (DEC-45.8) has the same defect. It reads through the request pool with a 1-second bound and then fails closed. It failed closed once in the first round 2 baseline run, and in the new pool test.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the reconnect burst with the spread delay and the live check pool. Keeps the packet 033 burst as a stress case |
| Client reconnect limit | P | ARCHITECTURE.md, section 6.8 | Keeps "exponential backoff with jitter, 1 to 30 seconds". The new rule is a P value inside this range |
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | The rule and its limit (P: 5 seconds, 4 seconds in the code) do not change. The check reads through its own pool |
| DEC-45.8 | C | 07-decision-register.md | The 5-second reconciliation and its fail-closed rule do not change. It reads through the same own pool |
| RT-07 | C | 01-work-management.md | No change. After a reconnect, the client subscribes again and reads every open view again |
| RT-02 | C | 01-work-management.md | No change. The board shows Reconnecting during the longer wait |
| DEC-45.12 | C | 07-decision-register.md | The live hub limits stay P and do not change |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again. Records the effect on the reconnect changes and the p95 |
| AT-132 | C / P | 06-delivery-and-acceptance.md, section 5.14 | No change. The deploy case of AT-132 benefits from both changes. Increment 7 runs AT-132 |
| PM-131 B | C | Decision of David Tidey, 2026-12-16 | Spreads the reconnects of the web client |
| PM-135 A | C | Decision of David Tidey, 2026-12-16 | A server fix in this packet: own connections for the access check |

Requirement and decision text that this packet applies (quoted):
- ARCHITECTURE.md 6.8, limits table: "Client reconnect | Exponential backoff with jitter, 1 to 30 seconds".
- Spec 025, "Reconnect": "P (ARCHITECTURE.md 6.8): The client reconnects with exponential backoff and jitter, from 1 to 30 seconds."
- Spec 025, "Reconnect": "New: The client also reconnects at once when the page becomes visible or the browser comes online."
- Spec 025, the `LISTEN` connection: "The API then needs the SQLAlchemy pool (default size 5, overflow 10) plus one."
- AC-27 rule 18: "If the server cannot confirm current access within the deadline, it must close the connection."

## Scope
In scope:
- `web/src/live.ts`: `retryDelay()` and the new constant `FIRST_RETRY_CEILING_MS`. The comments that name the rule.
- `web/src/live.test.ts`, `web/src/NotificationLive.test.tsx` and `web/src/AppLive.test.tsx`: the delay rule and the tests that depend on it.
- Round 2: `api/src/pm/db/engine.py` (`create_live_check_engine()`), `api/src/pm/main.py`, `api/src/pm/live/access.py` (the watcher engine) and `api/src/pm/live/registry.py` (the reconciliation engine).
- Round 2: `api/tests/test_live_access_engine.py` and the `app` fixture in `api/tests/conftest.py`.
- The burst tool in `api/tests/measure/`: the three burst cases, the access check timings and the Codex round 1 findings.
- A new round section in `docs/reviews/live-acceptance-measurement.md`. The packet 033 numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- Other server changes: the hand-off, the deadline timer, the subscribe check, the limits and the close codes. They keep the request pool.
- A set-based examination across users. Refer to "Follow-ups".
- `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs and other specs. The docs sync of the new P values is a follow-up.
- A change to the immediate reconnect on `visibilitychange` and `online`.
- New dependencies, migrations and `.github/`.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- An API restart, a deploy and a hub-wide close are the cases where many clients lose their connection at the same moment.
- A user who loses one connection alone accepts a wait of up to 5 seconds before the first reconnect. The board shows Reconnecting during the wait (RT-02).
- The share of reconnect changes in the AT-130 sample stays 5% (David, 2026-12-16).
- The burst tool runs 100 connections of 28 accounts. 20 users have a topic. The production number of users at a deploy is not known.

## Proposed behavior / API
### The delay rule (P, round 1)
The wait before reconnect attempt `n` (0, 1, 2, and so on) is a uniform random time between 1 second and a ceiling:
- ceiling(n) = min(30 seconds, 5 seconds x 2^n)
- delay(n) = 1 second + random x (ceiling(n) - 1 second), with `random` in [0, 1), in whole milliseconds

| Attempt | Before (packet 029) | After (packet 053) |
|---|---|---|
| 0 (the first reconnect after a drop) | 1 second exactly | 1 to 5 seconds |
| 1 | 1 to 2 seconds | 1 to 10 seconds |
| 2 | 2 to 4 seconds | 1 to 20 seconds |
| 3 | 4 to 8 seconds | 1 to 30 seconds |
| 4 and later | from half of the ceiling to the ceiling, at most 30 seconds | 1 to 30 seconds |

The rule:
- applies to every scheduled reconnect: after a server close, a network loss, a watchdog close and a refused handshake. The 4001 and 4003 rules do not change.
- keeps the range of ARCHITECTURE.md 6.8: every delay is from 1 to 30 seconds.
- keeps the exponential backoff: the ceiling doubles at each failed attempt, up to 30 seconds. This form is "full jitter": the whole window from 1 second to the ceiling is random.
- resets as before. The first valid frame on a connection sets the attempt back to 0.

Why the first window is 1 to 5 seconds:
- The all-at-once burst of packet 033 needed up to 3.0 seconds to the last `subscribed`. The hub closes when its access check cannot confirm within 4 seconds.
- A window of 4 seconds spreads the arrivals over more than the 3 seconds that the herd needed. About a quarter of the clients arrive in each second.
- A reconnect after a short network loss still takes at most about 5 seconds. A longer first window makes every single reconnect slower for the user.

Why full jitter for the later attempts:
- At an API restart, the first attempts of many clients can fail together while the server starts. The second attempt is then a burst again.
- The old rule gave a first window of 1 second only. So every later attempt of the herd also stayed close together.

### Immediate reconnect on `visibilitychange` and `online`
- No change, no jitter. Spec 025 requires it.
- A user action or a change of the network of one device starts these events. At an API restart they do not come at the same moment for many clients.

### The live check pool (P, round 2)
Choice: own connections for the fail-closed checks, not a reserved share of the request pool.
- SQLAlchemy has no reserved share inside one pool. A share needs a second pool anyway, so own connections are the smaller change.
- `create_live_check_engine()` builds a second engine on the same runtime URL, with the same TLS arguments and pre-ping.
- Two checks use it: the access watcher (AC-27 rule 18) and the session reconciliation (DEC-45.8). Both fail closed when their reads do not answer in time.
- Round 4: three callers can use it at the same time:
  - the access watcher (`access.py`, its revision read and its examination)
  - the periodic reconciliation (`run_reconciliation()` in `registry.py`)
  - the reconciliation of the `LISTEN` reconnect hook (`listening()` in `registry.py`). The hub runs the hook in its own task.
- Round 4: the pool has one connection for each caller. A lock is not chosen. Under a lock, the hook reconciliation waits behind the periodic one inside its own 1-second bound, and can fail closed.
- The hand-off, the deadline timer and the subscribe check keep the request pool. They close one connection each, never all of them.

| Value | P value | Reason |
|---|---|---|
| `LIVE_CHECK_POOL_SIZE` | 3 | One connection for each caller. Each caller runs one statement at a time (round 4, before: 2) |
| `max_overflow` of the live check pool | 0 | The pool never grows. A check that waits past its bound fails closed, as before |
| `pool_pre_ping` of the live check pool | on | A connection lost to a restart or a failover is replaced at the next check |
| Request pool | default, 5 and overflow 10 | No change |
| Fail-closed limit of the access check | 4 seconds (P 5 seconds with the close frame) | No change |
| Reconciliation query bound | 1 second | No change |

What production must allow (ARCHITECTURE.md 6.8, OI-13):
- Each API process now needs at most 19 connections to the central PostgreSQL instance.
- They are 15 for the request pool, 1 for `LISTEN` and 3 for the live checks.
- Spec 025 counts "the SQLAlchemy pool ... plus one". The new count is the pool plus four.
- The live check pool can use a transaction-pooling connection pooler, because each check is one short transaction. The `LISTEN` connection still cannot (DEC-30.2).

### The burst tool (`make measure-live`)
The burst phase of packet 033 becomes three cases, in this order:

| Case | Phase name | Clients | Verdict |
|---|---|---|---|
| Spread | `burst` | Each client waits `retry_delay(0)` of the rule above, from a seeded random source, then opens | Yes: the R-038 burst check |
| All at once, same process | `burst_all_at_once` | All open at once, as in packet 033 | No: a labelled stress case |
| All at once, separate process | `burst_all_at_once_process` | All open at once from a child process. The child reloads the views through HTTP | No: a labelled stress case |

- `api/tests/measure/backoff.py` holds the Python copy of the rule. A tool test reads `web/src/live.ts` and checks that the constants agree.
- The oversized-message and rate checks run in the spread case, so they stay a verdict.
- The tool fails the run for a spread-case problem: fewer reconnects than connections, a `503`, a subscription `error` or an `unavailable` closure. The stress cases print their numbers only.
- Round 2, Codex finding 1: the subscription errors of a stress case go into its own record. They do not count for the exit status.
- Round 2, Codex finding 2: a connection that closes during `hello` or `subscribe` counts as a failed open. The tool goes on and writes its result.
- Round 2, Codex finding 3: each case closes its own connections and waits until the server holds none. Then it counts its closures. So each case counts only its own closures.
- Round 3, Codex finding 1: `reconnected` counts all 100 clients of a case, viewers too. A client counts when its handshake succeeded and its connection was still open at the end of the hold.
- Round 3: `subscribed` counts the 90 clients with a topic. The timings to `subscribed` count only these clients, because a viewer waits for no `subscribed`.
- Round 3, Codex finding 2: a case starts only after the connections before it drain. The server counts each closure before it removes the connection, so a drained server holds every closure.
- Round 3: when the spread case, or the drain before it, does not end within 10 seconds, the burst is Inconclusive. The tool exits with status 1 and never reports a Pass.
- Round 3: when a stress case does not drain, its report says so, and the next case does not run.
- Round 3, generalising check: the spread case also fails for a failed view reload and for a closure reason other than `disconnected` and `rate_limit`.
- Round 2, Codex finding 4: the tool rounds each delay to whole milliseconds, as `Math.round` does in the web client.
- Round 2: `watch_probe.py` times the access check in every phase. It records:
  - the pool wait and the revision read
  - each examination, its query time and the time for each connection
  - the user snapshots, the event loop lag and each fail-closed moment.

### Public interface
- `web/src/live.ts`: `retryDelay(attempt, random)` (changed), `FIRST_RETRY_CEILING_MS` (new export, 5,000).
- `pm.db.engine`: `create_live_check_engine(settings)` and `LIVE_CHECK_POOL_SIZE` (new).
- `pm.live.access.AccessWatcher(registry, engine=None)`: the new `engine` attribute. Without an engine it uses the registry engine.
- `pm.live.registry.LiveRegistry(..., check_engine=None)`: the new `check_engine` attribute for the reconciliation. Without it, the registry engine.
- `app.state.live_check_engine` (new).
- `api/tests/measure/`: `backoff.py`, `burst_child.py` and `watch_probe.py` (new). `clients.reload_paths()`, `phases.open_all()` with delays, `phases.child_burst()` and `phases.settled()`.

### Inputs / outputs
- Inputs: no new input for the web client or the API. The tool takes `--burst-seed` (default 53).
- Outputs: the JSON result and the text report of `make measure-live` show the three burst cases and an `access_check` block for each phase.
- Error handling: a child process that fails or writes no valid JSON makes its case report `child_failed`. The run continues. The child output never holds a token.

### Examples
```text
retryDelay(0, () => 0)    -> 1,000 ms
retryDelay(0, () => 0.5)  -> 3,000 ms
retryDelay(0, () => 1)    -> 5,000 ms (a draw of 0.9999 also rounds to 5,000 ms)
retryDelay(3, () => 1)    -> 30,000 ms
```

## Acceptance criteria
- AC1: `retryDelay(0, random)` covers the whole first window. It gives 1,000 ms for `random` 0, 3,000 ms for 0.5 and 5,000 ms for 1. The window holds 4,001 possible delays, from 1,000 to 5,000 ms in whole milliseconds.
- AC2: For every attempt, the delay is from 1,000 ms to min(30,000 ms, 5,000 ms x 2^attempt). The ceiling doubles at each attempt and never passes 30,000 ms.
- AC3: The live client waits the new delay before each scheduled reconnect, and the first valid frame resets the attempt to 0. Fake-timer tests show the waits.
- AC4: The 4001 close and the 4003 close keep their rules. A 4001 close never reconnects. A 4003 close reconnects only on `visibilitychange` to visible or `online`, at once.
- AC5: `visibilitychange` to visible and `online` still end a reconnect wait at once, with no delay.
- AC6: `api/tests/measure/backoff.py` gives the same delays as `retryDelay()`. A tool test reads the constants of `web/src/live.ts` and fails when they differ.
- AC7: The burst phase of `make measure-live` has three labelled cases. The spread case gives the verdict. The two all-at-once cases are stress cases, one with the clients in a separate process. Each case records its reconnects of all clients, its subscriptions, its timings and its closures.
- AC8: The tool fails the run for a problem of the spread case. Every client counts, viewers too: one refused handshake fails the case. The tool reports the stress cases and does not fail the run for them.
- AC9: `docs/reviews/live-acceptance-measurement.md` has new round sections with the numbers of `make measure-live` and `make measure-at130`. The packet 033 numbers stay unchanged.
- AC10: The spec states the effect of the new delay on the AT-130 p95 at a 5% share of reconnect changes. The record holds the measured value.
- AC11: The access watcher and the session reconciliation read through their own engine of 3 connections with no overflow. The hand-off and the deadline timer keep the request engine.
- AC12: With every connection of the request pool held, the access check still reads a new revision and examines every subscription. The reconciliation closes nothing, and the live connection stays open.
- AC13: When the live check pool cannot reach the database, the access check still fails closed with `unavailable` within 5 seconds.
- AC14: The database ends every connection of the live check pool (3 connections, round 4). Then the access check and the reconciliation each run a successful query on a new backend. They give the connection back before the test opens any connection itself, and the live connection stays open.
- AC15: `make measure-live` times the access check in each phase. It records the pool wait, the queries, the time for each connection and the fail-closed moments. The record holds these numbers at 30 and at 100 connections.
- AC16: In the burst tool, the errors of the stress cases do not decide the exit status. A close during `hello` or `subscribe` does not stop the tool. Each case counts only its own closures. A case starts only after the connections before it drain.
- AC17: When the spread case does not drain, the burst is Inconclusive and the tool exits with status 1. When a stress case does not drain, its report says so and the next case does not run.
- AC18: The three callers of the live check pool run at the same time and each holds a connection at once. No reconciliation fails closed, and no valid connection closes.

## Effect on AT-130 (AC10)
- The sample holds 200 changes. 10 of them (5%) are reconnect changes.
- The p95 is the nearest-rank value: the 190th of 200 values.
- Each reconnect change waits for the reconnect delay, at least 1 second, and then for the reload.
- In the measured runs, each reconnect change took more than one second (packet 033: 1,004.7 to 1,168.0 ms). Every normal change took at most 698.6 ms.
- So in the measured runs the 10 reconnect changes were the 10 largest values. The p95 is then the largest of the other 190 values. A longer reconnect delay does not change it.
- When a reconnect change is shorter than a normal change, the p95 can only fall.
- Limit: a reconnect change that paints more than 10 seconds after the acknowledgement is a miss (AT-130.4). With a first window of at most 5 seconds, the paint comes after at most about 5.5 seconds.
- So the spread applies to every reconnect. A rule for "only the closes that the client did not cause" is not necessary.

## Security considerations
- Auth/authz impact: no change of rules. The access check and the reconciliation run the same queries with the same runtime role. They keep their fail-closed rules and limits. They now confirm under a full request pool, so a burst no longer closes every connection.
- The 4001 session rule, the `/me` check after a refused handshake and the CSRF `hello` do not change (DEC-48, packet 029).
- Input handling or injection risk: none. The delay uses only `Math.random` or the injected source.
- Secrets or credential handling: the live check engine uses the same runtime URL and TLS arguments as the request engine, with `hide_parameters`. No new secret.
- The burst child gets the tokens of synthetic test sessions on its standard input, never as process arguments. Its output holds no token.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: each API process opens up to 3 more connections to PostgreSQL. The live check pool has one for each caller (round 4). Packet 055 corrected this value from 2. The child process of the tool connects only to 127.0.0.1.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: the check before send (AC-27 rule 5) stays the primary control. A client sees no event that it cannot read.

## Edge cases
- `random` gives 0: the delay is 1,000 ms, the floor of ARCHITECTURE.md 6.8.
- `random` gives a value close to 1: the delay is close to the ceiling. `Math.random` never gives 1.
- A very large attempt number: the ceiling stays 30,000 ms, with no overflow to `Infinity` in the result.
- A close before the first valid frame: the `/me` check runs first, then the new delay applies.
- A wake event during the delay: the client connects at once (AC5).
- A late examination: the bound cancels it, and the cleanup returns its connection to the live check pool. The next check waits for at most its own bound.
- Every live check connection is lost: pre-ping replaces each one at its next checkout (AC14).
- The child process exits with an error: the stress case reports it and the run continues.

## Test guidance
- AC1 -> `web/src/live.test.ts`: "the first retry delay covers the whole window from 1 to 5 seconds"
- AC2 -> `web/src/live.test.ts`: "retryDelay stays from 1 second to the doubled ceiling, at most 30 seconds"
- AC3 -> `web/src/live.test.ts`: the backoff ceiling test, "after a close the client reconnects with backoff" and "the first reconnect waits the drawn delay, not 1 second"
- AC4 -> `web/src/live.test.ts`: the existing 4001 and 4003 tests, unchanged
- AC5 -> `web/src/live.test.ts`: "a visibility change to visible and an online event end a reconnect wait at once"
- AC6 -> `api/tests/test_measure_live_tool.py`: `test_backoff_matches_the_web_client`, `test_retry_delay_window`
- AC7 -> `api/tests/test_measure_live_tool.py`: `test_spread_delays_are_seeded`, `test_reload_paths`, `test_child_job_round_trip`. The `make measure-live` run
- AC8 -> `api/tests/test_measure_live_tool.py`: `test_stress_case_does_not_fail_the_run`, `test_spread_case_failure_fails_the_run`, `test_unavailable_in_stress_does_not_fail_the_run`, `test_refused_handshake_is_not_open`, `test_refused_viewer_fails_the_spread_case`
- AC9 -> `docs/reviews/live-acceptance-measurement.md`, sections 11 and 12
- AC10 -> the section "Effect on AT-130" and section 12 of the record
- AC11 -> `api/tests/test_live_access_engine.py::test_checks_have_their_own_pool`
- AC12 -> `api/tests/test_live_access_engine.py::test_check_runs_when_request_pool_is_exhausted`
- AC13 -> `api/tests/test_live_access_engine.py::test_fails_closed_when_database_unreachable`
- AC14 -> `api/tests/test_live_access_engine.py::test_connections_reopen_after_loss`
- AC15 -> `api/tests/measure/watch_probe.py`, `api/tests/test_measure_live_tool.py::test_watch_probe_report`. Section 12 of the record
- AC16 -> `api/tests/test_measure_live_tool.py`: `test_stress_errors_do_not_count`, `test_close_during_hello_is_a_failed_open`, `test_case_counts_only_its_closures`
- AC17 -> `api/tests/test_measure_live_tool.py`: `test_spread_drain_timeout_is_inconclusive`, `test_drain_timeout_before_spread_is_inconclusive`, `test_stress_drain_timeout_stops_the_next_case`
- AC18 -> `api/tests/test_live_access_engine.py::test_three_callers_at_once_close_nothing`

## Results (2026-12-16)
The record is `docs/reviews/live-acceptance-measurement.md`. Round 1 is section 11. Round 2 is section 12. Round 3 is section 13.
- Round 1: AT-130 passed in the scoped rerun. The spread burst failed. The access check failed closed in each burst case.
- Round 2, before the fix: the burst failed in the same way. The probe showed the pool waits of the access check as the cause.
- Round 2, after the fix (`make measure-live`): Pass.
  - The spread case subscribed 90 of 90 clients with a topic, with no `unavailable` closure and no fail-closed moment. The round 2 count left out the 10 viewers.
  - The time to the last `subscribed`: p95 846.3 ms. The write response p95: 894.3 ms.
  - The stress cases had no fail-closed moment either. They had 3 and 2 `unavailable` closures of single connections.
- Round 2 AT-130 (`make measure-at130`, run `75732a1e32c8`): Pass for the scoped rerun, with project board and task detail changes only. AT-130.11 to AT-130.13 stay open.
  - The p95 is 698.6 ms, the largest normal change.
  - The 10 reconnect changes took 1,569.9 to 5,229.2 ms, with no miss.
- Round 3, with the corrected counts (`make measure-live`, start 13:02 UTC): Pass.
  - The spread case reconnected 100 of 100 clients and subscribed 90 of 90. Every case drained.
  - No `unavailable` closure, no failed reload and no write with `503` in the spread case. The time to the last `subscribed`: p95 355.2 ms.
  - The stress cases reconnected 91 and 95 of 100. Each lost connection closed alone with `unavailable`.
- Round 3 changes only the burst tool, so the scoped AT-130 result of round 2 stays valid.

## Open risks
- The hand-off, the deadline timer and the subscribe check still use the request pool. Under a full pool they can close single connections with `unavailable`. The all-at-once stress cases lost 5 to 9 of 100 connections in round 3. A closure frame that misses its 2-second delivery deadline also closes its connection.
  - Packet 055 moves these checks to their own pool, the live connection pool.
- The examination opens one snapshot for each user. In the burst its p95 was about 1.1 to 1.4 seconds for 20 users, against a 2-second bound. Many more users with open subscriptions can reach the bound.
  - Packet 056 closes this risk. One examination now opens one snapshot for every user and makes the same number of queries for 2 or 100 users.
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025).
- One measurement run gives one sample of the random delays. A different seed gives a different spread.

## Generalising check (round 3)
The check searched the burst tool for two defects:
- other counts and verdicts on part of the clients
- other waits that time out and let the tool go on.

| Place | Defect | Result |
|---|---|---|
| `burst_case()`: the reconnect count | Counted only the clients with a topic | Fixed (finding 1). All clients count |
| `burst_phases()`: the drain before the spread case and after each case | A timeout let the next case start | Fixed (finding 2) |
| `Context.refetch()`: the in-process reloads | A reload that did not answer 200 counted as done | Fixed. The spread case fails for a failed reload |
| `HttpReloads.refetch()` in the child | A refused or reset reload was not counted | Fixed. It counts as a failed reload |
| `LiveClient.close()`: the reader wait | A timeout raised and stopped the tool before the result | Fixed. The drain check decides |
| `child_burst()`: the child process | No time limit, so a hung child stopped the tool | Fixed. The tool ends the child after the hold and 60 seconds |
| The spread closures | Only `unavailable` failed the case | Fixed. Every reason other than `disconnected` and `rate_limit` fails it |
| `limit_checks()`: the 5-second close wait | A timeout gives no close code | No change. A missing code already fails the spread case |
| The steady phase: `live_connections` | Counts a viewer as open after `hello`, without a check | Follow-up. No verdict reads it |
| The slow-client phase: its closures | Counted without a drain | Follow-up. The phase gives no verdict |
| The stall phase: `until()` waits | A timeout stops the tool before the result | Follow-up. It never gives a false Pass |

## Follow-ups
- Round 4, Codex findings 2 to 5 of `ab6aa47` (tool and test accuracy, no verdict change):
  - A view reload that hangs or fails with an exception is not counted (`clients.py:202`).
  - An unexpected `InvalidMessage` in the handshake stops the tool (`clients.py:113`).
  - The drain check skips connections that the server is still accepting.
  - The loss test cannot tell which check made each query.
- Docs sync: ARCHITECTURE.md 6.8 and spec 025. Add the delay rule (first window 1 to 5 seconds, full jitter) and the live check pool (3 connections, pool plus four).
- A set-based examination across users, if the number of users with subscriptions grows. One snapshot for each user is the binding rule of packet 039, so this is not a small change.
  - Done in packet 056 (`docs/specs/056-set-access-examination.md`). The actors of all users are the first statement of one snapshot, so the packet 039 rule holds.
- Codex finding 5: the separate-process clients reload through HTTP on Uvicorn. The same-process clients call the application directly. The two cases therefore differ in the reload path. A later tool packet can give the same-process clients the HTTP path too.
- The hand-off and the subscribe check on the request pool. Refer to "Open risks".
- Round 3: the three tool points of the generalising check that give no verdict: the steady count, the slow-client closures and the stall waits.

## Decision log
- 2026-12-16: David decided PM-131 B. Spread the reconnects of the web client.
- 2026-12-16: full jitter with a first ceiling of 5 seconds. Reason: the window is wider than the 3 seconds of the packet 033 herd, and a single reconnect waits at most 5 seconds.
- 2026-12-16: the spread applies to every scheduled reconnect. The AT-130 p95 does not change at a 5% share.
- 2026-12-16: the immediate reconnect on `visibilitychange` and `online` keeps no delay. Spec 025 requires it.
- 2026-12-16, round 1: the spread burst failed, also with a diagnostic window of 1 to 15 seconds. The packet stopped before any server change.
- 2026-12-16, round 2: David decided PM-135 A. A server fix in this packet.
- 2026-12-16, round 2: own connections, not a reserved share. SQLAlchemy has no share inside one pool, so a share needs a second pool anyway.
- 2026-12-16, round 2: the session reconciliation also moves to the live check pool. It has the same defect, and the new pool test showed it failing closed.
- 2026-12-16, round 2: no set-based examination. The examination time for each connection falls as connections grow, because it runs once for each user. Refer to "Follow-ups".
- 2026-12-16, round 3: a client counts as reconnected when its connection is still open at the end of the hold. The handshake alone does not show a refused `hello` of a viewer.
- 2026-12-16, round 3: an undrained spread case is Inconclusive, not a Fail. The tool cannot know its closures, so it gives no verdict and exits with status 1.
- 2026-12-16, round 3: the AT-130 Pass is the scoped rerun. AT-130.11 to AT-130.13 stay open.
- 2026-12-16, round 4: David decided PM-137 B, a final narrow round.
- 2026-12-16, round 4: the live check pool has 3 connections, one for each caller. A lock is not chosen, because it can make a reconciliation miss its 1-second bound.
- 2026-12-16, round 4: no new `make measure-live` run. A larger pool cannot make a check wait longer, and the burst does not reconnect `LISTEN`, so the hook does not run.
