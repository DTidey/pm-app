# Reconnect spread

**Spec file:** `docs/specs/053-reconnect-spread.md`  
**Spec slug:** reconnect-spread  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-16

## Problem statement
- Packet 033 recorded a Fail for the reconnect burst of the live workload test (R-038). Refer to `docs/reviews/live-acceptance-measurement.md`, section 5.2.
- In the burst, 100 live connections reconnected at the same moment. Each connection then loaded its views again (RT-07). The access check of the hub did not confirm within 4 seconds, so the hub closed connections with the reason `unavailable` (AC-27 rule 18).
- The probable cause: the board loads after `subscribed` held the 15 connections of the database pool, so the reads of the access check waited.
- The web client makes this worse. `retryDelay(0, random)` gives 1,000 ms for every value of `random`. So the first reconnect after a drop has no jitter, and all clients that drop at the same time come back at the same moment.
- David decided on 2026-12-16 (PM-131 B): spread the reconnects of the web client over a longer random delay. Do not change the server. Then repeat the burst with `make measure-live`.
- Goal: clients that lose their connection at the same time, for example at an API restart or a deploy, reconnect at different moments. The burst tool models this, and the burst passes.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | Repeats the reconnect burst of the live workload test with the spread delay. Keeps the burst of packet 033 as a stress case |
| Client reconnect limit | P | ARCHITECTURE.md, section 6.8 | Keeps "exponential backoff with jitter, 1 to 30 seconds". The new rule is a P value inside this range |
| AC-27 rule 18 | C / P | 03-access-control.md, section 2.5 | No change. The spread lowers the load at a burst, so the access check can confirm within its deadline (P: 5 seconds) |
| RT-07 | C | 01-work-management.md | No change. After a reconnect, the client subscribes again and reads every open view again |
| RT-02 | C | 01-work-management.md | No change. The board shows Reconnecting during the longer wait |
| DEC-45.12 | C | 07-decision-register.md | The live hub limits stay P and do not change |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | Runs AT-130 again with the new delay. Records the effect on the reconnect changes and the p95 |
| AT-132 | C / P | 06-delivery-and-acceptance.md, section 5.14 | No change. The deploy case of AT-132 benefits from the spread. Increment 7 runs AT-132 |
| PM-131 B | C | Decision of David Tidey, 2026-12-16 | Spreads the reconnects of the web client. No server change |

Requirement and decision text that this packet applies (quoted):
- ARCHITECTURE.md 6.8, limits table: "Client reconnect | Exponential backoff with jitter, 1 to 30 seconds".
- Spec 025, "Reconnect": "P (ARCHITECTURE.md 6.8): The client reconnects with exponential backoff and jitter, from 1 to 30 seconds." and "New: The client also reconnects at once when the page becomes visible or the browser comes online."
- Spec 025, "Risks and open items", the API restart or deploy row: "All connections drop. Clients show Reconnecting, back off and reconnect. They refetch every open view."
- `docs/reviews/live-acceptance-measurement.md`, section 9: "A separate packet after packet 033 spreads the reconnects of the web client over a longer random delay. That packet then repeats the burst with `make measure-live`."

## Scope
In scope:
- `web/src/live.ts`: `retryDelay()` and the new constant `FIRST_RETRY_CEILING_MS`. The comments that name the rule.
- `web/src/live.test.ts`: the delay rule and the reconnect tests that depend on it.
- The burst tool in `api/tests/measure/`: the spread case, the all-at-once stress case and the all-at-once stress case with the clients in a separate process.
- The tool tests in `api/tests/test_measure_live_tool.py`.
- A new round section in `docs/reviews/live-acceptance-measurement.md`, with the numbers of `make measure-live` and `make measure-at130`. The packet 033 numbers stay.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- Server changes: the hub, the access check, the database pool, the limits and the close codes.
- `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs and other specs. The docs sync of the new P value is a follow-up.
- A change to the immediate reconnect on `visibilitychange` and `online`. Refer to "Proposed behavior".
- New dependencies, migrations and `.github/`.
- Any connection to `pm_app_dev` or to a database on the shared PostgreSQL server.

## Assumptions
- The API restart or deploy and the burst of the hub (for example `unavailable` or `slow_client` closes) are the cases where many clients lose their connection at the same moment.
- A user who loses one connection alone (for example a short network loss) accepts a wait of up to 5 seconds before the first reconnect. The board shows Reconnecting during the wait (RT-02).
- The share of reconnect changes in the AT-130 sample stays 5% (David, 2026-12-16).
- The burst tool runs its clients in the same process as the server, as in packet 033. The separate-process case shows how much of the delay comes from the tool.

## Proposed behavior / API
### The delay rule (P, packet 053)
The wait before reconnect attempt `n` (0, 1, 2, and so on) is a uniform random time between 1 second and a ceiling:
- ceiling(n) = min(30 seconds, 5 seconds x 2^n)
- delay(n) = 1 second + random x (ceiling(n) - 1 second), with `random` in [0, 1)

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
- The all-at-once burst of packet 033 needed up to 3.0 seconds from the new connection to the last `subscribed` (p95 2.3 seconds). The hub closes when its access check cannot confirm within 4 seconds.
- A window of 4 seconds (1 to 5 seconds) spreads the arrivals over more than the 3 seconds that the herd needed. About a quarter of the clients arrive in each second, not all in the same moment.
- A reconnect after a short network loss still takes at most about 5 seconds. A longer first window makes every single reconnect slower for the user.
- With 5 seconds, a reconnect change of AT-130 still paints well within the 10-second miss limit of AT-130.4.

Why full jitter for the later attempts:
- At an API restart, the first attempts of many clients can fail together while the server starts. The second attempt is then a burst again. A spread over the whole window also spreads these retries.
- The old rule (half to all of the ceiling) gave a first window of 1 second only, so every later attempt of the herd also stayed close together.

### Immediate reconnect on `visibilitychange` and `online`
- No change, no jitter. Spec 025 requires it ("New: The client also reconnects at once when the page becomes visible or the browser comes online").
- A user action or a change of the network of one device starts these events. At an API restart they do not come at the same moment for many clients.
- Open risk: a network return for a whole site can send `online` to many browsers at once. Refer to "Open risks".

### The burst tool (`make measure-live`)
The burst phase of packet 033 becomes three cases, in this order:

| Case | Phase name | Clients | Verdict |
|---|---|---|---|
| Spread | `burst` | Each client waits `retry_delay(0)` of the rule above, from a seeded random source, then opens. Same process as the server | Yes: the R-038 burst check |
| All at once, same process | `burst_all_at_once` | All open at once, as in packet 033 | No: a labelled stress case |
| All at once, separate process | `burst_all_at_once_process` | All open at once from a child process. The child reloads the views through HTTP on the same Uvicorn server | No: a labelled stress case |

- `api/tests/measure/backoff.py` holds the Python copy of the rule. A tool test reads `web/src/live.ts` and checks that the constants agree.
- The oversized-message and rate checks run in the spread case, so they stay a verdict.
- Each case records its own closures by reason, the reconnect count and the time from the start of each new connection to its last `subscribed`. The spread case also records the delays.
- The tool fails the run for a spread-case problem: fewer reconnects than connections, a `503`, or an `unavailable` closure before the stress cases start. The stress cases print their numbers. They do not fail the run.

### Public interface
- `web/src/live.ts`: `retryDelay(attempt, random)` (changed), `FIRST_RETRY_CEILING_MS` (new export, 5,000).
- `api/tests/measure/backoff.py` (new): `retry_delay(attempt, random)`, and the constants `MIN_RETRY_SECONDS`, `MAX_RETRY_SECONDS` and `FIRST_RETRY_CEILING_SECONDS`.
- `api/tests/measure/burst_child.py` (new): `python -m measure.burst_child`. It reads one JSON job on standard input and writes one JSON result on standard output.
- `api/tests/measure/clients.py`: `reload_paths(topic, column)` (moved from `Context.refetch`, so both processes use one rule).
- `api/tests/measure/phases.py`: `open_all()` takes optional delays. New `burst_case()` and `child_burst()`.
- `api/tests/measure/__main__.py`: the three burst cases, the new `--burst-seed` option and the verdict rules.

### Inputs / outputs
- Inputs: no new input for the web client. The tool takes `--burst-seed` (default 53).
- Outputs: the JSON result and the text report of `make measure-live` show the three burst cases.
- Error handling: a child process that fails or writes no valid JSON makes its case report `child_failed` with the exit status. The run continues. The child output never holds a token.

### Examples
```text
retryDelay(0, () => 0)    -> 1,000 ms
retryDelay(0, () => 0.5)  -> 3,000 ms
retryDelay(0, () => 1)    -> 5,000 ms (the upper end, not reached by Math.random)
retryDelay(3, () => 1)    -> 30,000 ms
```

## Acceptance criteria
- AC1: `retryDelay(0, random)` covers the whole first window. It gives 1,000 ms for `random` 0, 3,000 ms for 0.5 and 5,000 ms for 1. Each value of `random` gives a different delay.
- AC2: For every attempt, the delay is from 1,000 ms to min(30,000 ms, 5,000 ms x 2^attempt). The ceiling doubles at each attempt and never passes 30,000 ms.
- AC3: The live client waits the new delay before each scheduled reconnect, and the first valid frame resets the attempt to 0. Fake-timer tests show the waits.
- AC4: The 4001 close and the 4003 close keep their rules. A 4001 close never reconnects. A 4003 close reconnects only on `visibilitychange` to visible or `online`, at once.
- AC5: `visibilitychange` to visible and `online` still end a reconnect wait at once, with no delay.
- AC6: `api/tests/measure/backoff.py` gives the same delays as `retryDelay()`. A tool test reads the constants of `web/src/live.ts` and fails when they differ.
- AC7: The burst phase of `make measure-live` has three labelled cases: the spread case (verdict), the all-at-once stress case in the server process and the all-at-once stress case with the clients in a separate process. Each case records its reconnects, its timings and its closures by reason.
- AC8: The tool fails the run for a problem of the spread case. It reports the stress cases and does not fail the run for them. Tool tests show both rules.
- AC9: `docs/reviews/live-acceptance-measurement.md` has a new round section with the numbers of `make measure-live` (all three cases) and `make measure-at130`. The packet 033 numbers stay unchanged.
- AC10: The spec states the effect of the new delay on the AT-130 p95 with the 5% share of reconnect changes, and the record holds the measured value.

## Effect on AT-130 (AC10)
- The sample holds 200 changes. 10 of them (5%) are reconnect changes.
- The p95 is the nearest-rank value: the 190th of 200 values.
- Each reconnect change waits for the reconnect delay, at least 1 second, and then for the reload. So each reconnect change takes more than one second, as before (packet 033: 1,004.7 to 1,168.0 ms). Every normal change took at most 633.5 ms.
- So the 10 reconnect changes are the 10 largest values, before and after this packet. The p95 is the largest of the other 190 values. A longer reconnect delay does not change it.
- If a reconnect change were shorter than a normal change, the p95 can only fall.
- Limit: a reconnect change that paints more than 10 seconds after the acknowledgement is a miss (AT-130.4). With a first window of at most 5 seconds, the paint comes after at most about 5.5 seconds.
- So the spread can apply to every reconnect. A rule for "only the closes that the client did not cause" is not necessary. The client causes only the watchdog close, which also follows a lost connection.

## Security considerations
- Auth/authz impact: none. The 4001 session rule, the `/me` check after a refused handshake and the CSRF `hello` do not change (DEC-48, packet 029).
- Input handling or injection risk: none. The delay uses only `Math.random` or the injected source.
- Secrets or credential handling: the burst child gets the session tokens of synthetic test sessions on its standard input, never as process arguments. Its output holds no token. The tool masks the database URL as before.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: the child process connects only to the local Uvicorn server of the tool (127.0.0.1).
- Dependency or supply-chain impact: none. No new dependency. The child uses `websockets` (already a dependency) and the standard library.
- Security notes for reviewers/testers: a longer reconnect delay keeps a dropped client from live events for up to 5 seconds on the first attempt. The check before send (AC-27 rule 5) does not depend on the client delay. A client sees no event that it may not read.

## Edge cases
- `random` gives 0: the delay is 1,000 ms, the floor of ARCHITECTURE.md 6.8.
- `random` gives a value close to 1: the delay is close to the ceiling. `Math.random` never gives 1.
- A very large attempt number: the ceiling stays 30,000 ms, with no overflow to `Infinity` in the result.
- A close before the first valid frame: the `/me` check runs first, then the new delay applies (round 2 rule of packet 029).
- A wake event during the delay: the client connects at once (AC5). During the `/me` check, a wake event opens no socket (round 3 rule of packet 029).
- The child process exits with an error: the stress case reports it and the run continues.

## Test guidance
- AC1 -> `web/src/live.test.ts`: "the first retry delay covers the whole window from 1 to 5 seconds"
- AC2 -> `web/src/live.test.ts`: "retryDelay stays from 1 second to the doubled ceiling, at most 30 seconds"
- AC3 -> `web/src/live.test.ts`: "the backoff ceiling doubles from 5 to 30 seconds, and the first valid frame resets it", "after a close the client reconnects with backoff", "the first reconnect waits the drawn delay, not 1 second"
- AC4 -> `web/src/live.test.ts`: the existing 4001 and 4003 tests, unchanged
- AC5 -> `web/src/live.test.ts`: "a visibility change to visible and an online event end a reconnect wait at once"
- AC6 -> `api/tests/test_measure_live_tool.py`: `test_backoff_matches_the_web_client`, `test_retry_delay_window`
- AC7 -> `api/tests/test_measure_live_tool.py`: `test_spread_delays_are_seeded`, `test_reload_paths`, `test_child_job_round_trip`. The `make measure-live` run
- AC8 -> `api/tests/test_measure_live_tool.py`: `test_stress_case_does_not_fail_the_run`, `test_spread_case_failure_fails_the_run`, `test_unavailable_in_stress_does_not_fail_the_run`
- AC9 -> `docs/reviews/live-acceptance-measurement.md`, section 11
- AC10 -> this section "Effect on AT-130" and section 11 of the record

## Results (2026-12-16)
The record is `docs/reviews/live-acceptance-measurement.md`, section 11.
- AT-130 (`make measure-at130`, run `af04729b468d`): Pass. The p95 is 607.6 ms, the largest normal change. The 10 reconnect changes took 1,867.7 to 4,911.9 ms, with no miss.
- R-038 burst (`make measure-live`): Fail.
  - The spread case reconnected 90 of 90. The time to the last `subscribed` fell to a p95 of 1,274.1 ms (all at once: 2,219.5 ms).
  - The access check of the hub still failed closed once and closed all 100 connections with `unavailable`.
  - A diagnostic run with a tool window of 1 to 15 seconds failed in the same way.
  - The separate-process case gave times like the same-process case. So most of the delay comes from the server, not from the tool.
- The brief says: if the spread burst still fails, stop and report. This packet builds no server fix.

## Questions for David
- **The fail-closed access check at 100 connections.** The client spread does not fix the burst. We recommend option A of section 11.4 of the record: a server packet that gives the access check of the hub its own database connection or a reserved part of the pool, and measures the examination time at 100 connections. Option B measures first. Option C accepts the Fail for Increment 2.

## Open risks
- A network return for a whole site can send `online` to many browsers at once. They reconnect with no delay (spec 025). This packet does not change it.
- The burst tool runs 100 connections. The production number of tabs at a deploy is not known (the definition of an active user stays P).
- One measurement run gives one sample of the random delays. A different seed gives a different spread.

## Follow-ups
- A server packet for the fail-closed access check at 100 connections, after the answer to the question above.
- Docs sync: ARCHITECTURE.md 6.8 and spec 025 keep "1 to 30 seconds with jitter". Add the P detail of this packet (first window 1 to 5 seconds, full jitter, ceiling 5 seconds x 2^n) in a docs packet.

## Decision log
- 2026-12-16: David decided PM-131 B. Spread the reconnects of the web client. No server change.
- 2026-12-16: full jitter with a first ceiling of 5 seconds. Reason: the window is wider than the 3 seconds of the packet 033 herd, and a single reconnect waits at most 5 seconds.
- 2026-12-16: the spread applies to every scheduled reconnect. The AT-130 p95 does not change at a 5% share (section "Effect on AT-130").
- 2026-12-16: the immediate reconnect on `visibilitychange` and `online` keeps no delay. Spec 025 requires it.
- 2026-12-16: the spread burst failed, also with a diagnostic window of 1 to 15 seconds. The packet keeps the 5-second window and stops before any server change, as the brief says.
