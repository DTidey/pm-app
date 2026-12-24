# Live acceptance measurement (packet 033)

Status: the automated measurements of round 4 ran once on 2026-12-16. The manual items (section 8) are not run. The run on the central PostgreSQL 17 instance is open (decision PM-129 A, section 2).

Spec: `docs/specs/033-live-measurement.md`. Test plan: `docs/test-plans/033-live-measurement.md`.

Data next to this record:

- `live-acceptance-measurement/at130-sample.json`: one row for each saved change of the AT-130 run (AT-130.14). No row holds a token, a cookie or a CSRF value.
- `live-acceptance-measurement/live-result.json`: the result of the API run.

## 1. Purpose and scope

This record holds the Increment 2 live measurements of spec 025, "Build plan", section 033:

- AT-130 at the AT-32 workload, with client reconnects (C, the live update delivery row of 04-non-functional-and-operations)
- the outbox lock wait at the FIX-02 workload (C, DEC-37.10)
- the live workload test of ARCHITECTURE.md 6.8 with slow clients and a reconnect burst (P, R-038)
- the hand-off bounds of DEC-45.12 at a real stall (DEC-47.12)
- the access-change wait at the workload (C, DEC-37.15)
- the manual items of AT-31 and the Increment 2 part of the UX-01 checklist (AT-136, DEC-47.7).

The dated results of the manual sessions of 2026-12-18 are in `docs/reviews/increment-2-manual-sessions.md`, "Results (2026-12-18, DEC-50.8)".

Not in this record:

- Exports do not exist yet. The part "with an export running" runs in Increment 6 (C, DEC-47.5). No run of this record had an export running.
- AT-130.11 to AT-130.13 (team boards, project pages and changes that affect two boards) wait for the pending decision Q3. Section 7 lists them as open.
- The WCAG 2.2 evaluation and the AT-31 screen sizes are final in Increment 7 (C, DEC-47.7).

## 2. Environment

Decision PM-129 A (David Tidey, 2026-12-15):

- The outbox lock wait (DEC-37.10) and the other measurements run on a throwaway PostgreSQL 17.12 test container with TLS, as in the ADR-0008 spike.
- The run on the central instance stays open until the central PostgreSQL 17 instance of the organisation exists (OI-12, OI-13).
- This open run is not a blocker.

| Item | Value |
|---|---|
| Host | One Linux host (kernel 7.0.14), 4 CPUs, 8 GB memory, Docker Engine 29.10.0. Other jobs ran on the host at the same time |
| Database | Throwaway only. No run used `pm_app_dev` or the shared PostgreSQL server |
| Central PostgreSQL 17 instance | Not run yet. It stays open under decision PM-129 A. Section 6 gives the command |
| Data | FIX-02 at full size, generator of packet 046, seed 46: 350 accounts, 20 teams, 500 projects, 50,000 tasks, a largest board of 5,000 tasks |
| Workload | The 30 workload accounts of packet 046: Contributors `fix02-user-0006` to `fix02-user-0025` and Portfolio viewers `fix02-user-0056` to `fix02-user-0065` |
| Active user (P) | David confirmed the value on 2026-12-16 (section 9). Spec 033 uses it: one request every 5 seconds on average (random think time from 2.5 to 7.5 seconds). Contributors read 70% and write 30% (move, reorder, title edit). Viewers read only. 60% of the requests of an account go to the board that it views. This is not a decision |

The two runs:

| Run | Command | Environment |
|---|---|---|
| E2E | `make measure-at130` | A throwaway stack of the `make e2e-dev` harness: `api-dev` (Uvicorn), `proxy-dev` (Nginx) and Dex. A PostgreSQL 17.12 test container with TLS (`sslmode=verify-full`) on the Compose network of the run. Chromium of Playwright 1.65.2 in the runner image. The workload driver ran on the host over HTTPS. All parts on the same host |
| API | `make measure-live` | The application in the tool process: HTTP through the ASGI interface, the live endpoint through a real Uvicorn socket (`--ws-max-size 16384`, as deployed). A PostgreSQL 17.12 test container with TLS (`sslmode=require`) in local Docker. The clients and the server share one process and one event loop |

## 3. AT-130: the live-update metric (E2E run)

### 3.1 Method

- Browser A (`fix02-user-0008`) and browser B (`fix02-user-0013`) are two workload Contributors that read the largest board. They have new sessions from the database. The other 28 workload accounts ran the workload from the host during the whole run. Round 4: every account must take part. An account whose `/me` fails, or that sends no request, makes the sample invalid.
- Reserved cards (round 2): before the run, the runner reserved the first 120 cards of the To Do column of the largest board. Only A changes them. The workload reads them but never writes them. The workload never reorders the largest board.
- B viewed the largest board for the board changes, and a task page of a reserved card for the task changes.
- Round 4: A picks each card from the server state, as A reads the To Do column. After a missed move, B can still show the moved card, so the view of B never chooses a card.
- A saved each change with `fetch` in its application page. The saved acknowledgement is the moment the successful answer reached the page of A (AT-130.9).
- The paint is the first animation frame in B after its document showed the change. The checks are pure functions (`e2e/tests/measure/predicates.mjs`). Each check is true only for the change of its own step:
  - a move: A moves the card to the top of In Progress. The card shows in In Progress and no longer in To Do.
  - a reorder: A moves the last reserved card that B shows to the top of To Do. It shows as the first card.
  - a title edit: the task heading of B shows the exact new title.
- Both ends read `performance.timeOrigin + performance.now()` in their pages, on the same host.
- Each interval is the paint time minus the acknowledgement time. A paint before the acknowledgement counts as 0 ms (AT-130.5). No paint within 10 seconds after the acknowledgement counts as a miss over one second (AT-130.4). A miss is a sample entry, and the run goes on (round 3). No request start, commit or frame time enters the interval (AT-130.10).
- The pass value is the nearest-rank 95th percentile of the whole sample, at most 1,000 ms. The tool applies the raw value once (AT-130.1).
- Sample mix (spec 033, "Assumptions"). The documents fix no shares. David confirmed the 5% share of reconnect changes on 2026-12-16 (section 9):

| Part | Changes |
|---|---|
| Project board, moves (To Do to the top of In Progress) | 60 normal, 5 during a reconnect, 3 with a delayed request, 2 with a delayed response |
| Project board, reorders (to the top of To Do) | 30 normal |
| Task detail, title edits | 90 normal, 5 during a reconnect, 3 with a delayed request, 2 with a delayed response |

- A reconnect change: the test closes both ends of the live socket of B with code 1000 (round 3). The browser allows this normal close. Round 4: the test waits until the page of B shows its socket as closed. The close time is the page time after that, on the clock of the save of A. Then A saves. The reconnect time ends at the first `subscribed` of the board or task topic under test, not of another topic. The change counts only when A saved after the close and before the new `subscribed` on the next connection (AT-130.7).
- A delayed request: the request of A waits 750 ms before it reaches the server (AT-130.10). A delayed response: the answer reaches A 750 ms after the server sent it, so B can paint first (AT-130.5).
  - the sample is empty, or Playwright skipped or failed the test.
- Round 3: an invalid sample gets no verdict (`pass` is empty). The runner exits with status 1 for an invalid sample and for a valid sample over a threshold. The cases of an invalid sample:
  - a planned change type or mode is missing, or A did not save one step in 3 tries
  - the saved changes and the sample entries do not match one to one
  - a delayed-response change did not paint before its acknowledgement
  - a reconnect change saved outside its reconnect window.
- The `at130` project keeps no trace and no screenshot, because a trace holds the session cookie. No project records a video (round 2).

### 3.2 Results

Run on 2026-12-16, run ID `e301154a975c`. The Playwright test passed in 3.0 minutes. Every workload account took part. The runner found no problem. The cleanup left no container, network, volume, image tag or folder.

| Measurement | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Threshold | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 200 | 385.7 | 633.5 | 1,168.0 | 0 | p95 at most 1,000 ms | Pass |
| Save time, every change (AT-130.14) | 200 | 42.6 | 131.6 | 807.4 | 0 | p95 at most 1,000 ms (write response row) | Pass |

Breakdown of the same sample. These rows are not pass criteria:

| Part | n | p50 (ms) | p95 (ms) | Maximum (ms) |
|---|---|---|---|---|
| Moves (AT-130.2) | 70 | 552.2 | 1,135.8 | 1,168.0 |
| Reorders (AT-130.2) | 30 | 420.2 | 512.5 | 522.2 |
| Title edits (AT-130.3) | 100 | 313.7 | 355.0 | 1,104.9 |
| Normal changes | 180 | 352.0 | 575.8 | 633.5 |
| During a reconnect (AT-130.7) | 10 | 1,099.3 | 1,168.0 | 1,168.0 |
| Delayed request (AT-130.10) | 6 | 340.2 | 585.7 | 585.7 |
| Delayed response (AT-130.5) | 4 | 0.0 | 0.0 | 0.0 |
| Without the reconnect changes | 190 | 345.4 | 585.2 | 633.5 |
| Save time without the injected delays | 190 | 42.6 | 77.8 | 131.6 |

Other results:

- Completeness (AT-130.8): A saved 200 changes. The sample holds 200 entries, matched one to one. 200 paints, 0 misses. No write of A was refused.
- 0 ms (AT-130.5): 4 changes painted before the acknowledgement. All 4 are the delayed-response changes.
- Delayed save (AT-130.10): the delayed-request changes have intervals like the normal changes (p50 340.2 ms). The interval starts at the later acknowledgement, so the delay does not shorten it. The unit test `test_delayed_save_does_not_shorten_the_interval` shows the rule.
- Reconnect window (AT-130.7): 10 of 10 planned reconnect changes saved inside their window. A started each save 1.5 to 2.9 ms after the confirmed close. The new `subscribed` of the topic under test came 862 to 1,053 ms after the acknowledgement.
- In this run, every change during a reconnect took more than one second (1,004.7 to 1,168.0 ms). The client waits at least 1 second before it reconnects (P, ARCHITECTURE.md 6.8), so a reconnect change takes about one second or more. Section 9, question 1.
- The 10 reconnect changes are 5% of the sample. The p95 is the 190th of 200 values, so it is the largest normal value. With more than 5% reconnect changes, the p95 is more than one second.

Component timings, diagnostics only (AT-130.6). They are not pass criteria:

| Component | n | p50 (ms) | p95 (ms) | Maximum (ms) |
|---|---|---|---|---|
| Acknowledgement in A to the first event frame of B | 190 | 0.0 | 9.9 | 108.2 |
| First event frame of B to the paint in B | 190 | 366.2 | 579.4 | 634.1 |

- The 10 reconnect changes have no frame on the routed socket, because B reloads after its new `subscribed`. So the table holds 190 changes.
- The frame time is the time that the test saw the frame on the routed socket of B. A frame can arrive before the answer reaches A, so the first row is often 0 ms. On the board, a workload change can send the first frame, so the board values are approximate.
- Most of the time after the frame is the 300 ms refetch debounce (C, DEC-31.4) and the column reload.
- The server summary lines (packet 027) of the run: 361 outbox lock waits in 3 minutes, maximum 3.8 ms.

The workload of the E2E run: 1,159 requests in 179 seconds (6.5 requests a second), 193 writes. 1,136 answers were `200` and 23 were `403`. No `/me` call failed. The `403` answers are writes that the access and lifecycle rules refused. The write response of the workload: p50 25.7 ms, p95 43.6 ms, maximum 98.4 ms.

## 4. Outbox lock wait (DEC-37.10, API run)

### 4.1 Method

- `publish()` already times `pg_advisory_xact_lock` for the summary line (packet 027). A test-only probe keeps every value. The value includes one database round trip.
- The probe also keeps each attempt that ends with an error, for example a lock timeout. Round 3: it times only the lock statement of that attempt.
- The `SELECT 1` round trip on the same pool: p50 0.3 ms, p95 0.4 ms, maximum 0.8 ms.
- The review trigger is a raw p95 of more than 50 ms (P). It is not a pass criterion. A phase with no lock wait is "not measured" and fails the run (round 2).

### 4.2 Results

Run on 2026-12-16 at 07:04 UTC.

| Phase | Seconds | Lock waits | p50 (ms) | p95 (ms) | Maximum (ms) | Failed attempts | Review trigger (50 ms) |
|---|---|---|---|---|---|---|---|
| Steady | 120.0 | 125 | 0.6 | 2.1 | 7.1 | 0 | Not reached |
| Slow clients | 60.1 | 83 | 0.6 | 1.7 | 5.6 | 0 | Not reached |
| Controlled stall | 1.6 | 5 | 0.6 | 0.7 | 0.7 | 0 | Not reached |
| Reconnect burst | 30.0 | 33 | 0.9 | 7.9 | 8.7 | 0 | Not reached |

- E2E run (section 3.2): the summary lines showed a maximum of 3.8 ms in 361 waits.
- Central PostgreSQL 17 instance: not run yet (decision PM-129 A). A test container on the same host has a shorter round trip than a central instance.

## 5. Live workload test and access-change wait (R-038, DEC-37.15, API run)

### 5.1 Method

- One live connection for each workload account. A Contributor subscribes to two topics:
  - the largest board when it reads it (5 Contributors), else the first project of its list
  - its own `user` topic.
- A viewer has no topic (AC-21).
- Round 2: only `subscribed` counts as ready. An `error` answer makes the open fail and fails the run.
- Round 2: each client reloads as the web client does (`web/src/useLiveBoard.ts`, `web/src/useLiveTask.ts`):
  - after each `subscribed`, the whole view loads again (RT-07)
  - an event frame opens a 300 ms window that does not restart (C, DEC-31.4)
  - at its end, each named column reloads once, or the task and its activity reload once.
- An administrator (`fix02-user-0001`) changes the team memberships of spare Contributors (`fix02-user-0026` to `fix02-user-0050`) every 5 seconds: a removal, then the same membership again. Each change is an access change (ARCHITECTURE.md 4.5).
- The access-change wait is the time of the `disclosure_revision FOR UPDATE` lock of each access change (probe). The record also shows the whole request time.
- Phases after a 10-second warm-up:
  - steady: 120 seconds
  - slow clients: 60 seconds, with 10 extra connections on the largest board that never read after `hello` and `subscribe`
  - controlled stall (round 2): one more client that never reads. The tool queues frames on its connection, as the packet 027 test does. First the socket buffers take them: 60 small frames, then 20 frames of 32 KiB, then one frame of 300 KiB. Then the tool queues frames of 32 KiB until the socket stalls and the hub closes the connection. When the send stalls, one access change starts.
  - reconnect burst: every live connection closes at once. Then 100 connections open at once: the 30 workload connections and 70 more on Contributor sessions. Then 2 clients send a message of 17 KiB, and 2 clients send 30 messages at once.
  - Round 3: the 10 viewer connections have no topic, so they wait for no `subscribed`. They are part of the burst load, but not of the burst timings or the count. So the count is out of 90.
  - Round 3: the stall verdict uses the hand-off rows and the close reason of the stalled connection only.
  - Round 4: the access change of the stall phase starts when no hand-off of the stalled connection ended for 0.3 seconds. The record calls it "during the stall" only when it started inside the stalled hand-off of that connection. When the hub closes first, the access change runs after the close, and the record says so.
  - Round 4: every workload account must take part, as in the AT-130 run.
- DEC-37.15 decides no value of a long wait. So the access-change rows have no threshold.

### 5.2 Results

| Phase | Requests | Writes | Write response p95 (ms) | Access changes | Lock wait p50 / p95 / max (ms) | Request p50 / p95 / max (ms) |
|---|---|---|---|---|---|---|
| Steady | 796 | 105 | 79.9 (max 235.0) | 24 | 0.6 / 8.7 / 18.9 | 23.5 / 119.9 / 234.1 |
| Slow clients | 394 | 73 | 136.7 (max 237.0) | 12 | 0.6 / 4.2 / 4.2 | 23.8 / 78.1 / 78.1 |
| Controlled stall | 11 | 2 | 27.7 (max 27.7) | 3 | 177.3 / 690.1 / 690.1 | 205.2 / 715.4 / 715.4 |
| Reconnect burst | 187 | 30 | 1,136.0 (max 1,874.6) | 5 | 0.6 / 13.2 / 13.2 | 28.4 / 826.9 / 826.9 |

- Every access change succeeded (`201` and `204`). No write got `503`. No lock attempt failed.
- The write response p95 stayed within the one-second target in the steady and slow-client phases. In the reconnect burst, the p95 was 1,136.0 ms and the maximum 1,874.6 ms. That is over the target, as a part of the burst failure.
- The access change of the stall phase started during the stall: inside the stalled hand-off of the stalled connection. It took 715.4 ms. Its lock wait was the largest value of the phase, 690.1 ms (DEC-37.15).
- The clients reloaded 2,598 views in the run. No subscription got `error`. Every workload account took part, and no `/me` call failed.

R-038 checks:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Slow clients (representative phase) | 10 of 10 connected. All 10 closed during the phase, with the reason `disconnected`. No send of the hub stalled, so the hand-off bounds were not reached | A record of what happened | Observed, no verdict |
| Batch budget, 50 frames | The 60 small frames left in 2 transactions: 50 and 11 frames | At most 50 frames | Applied |
| Batch budget, 256 KiB | The frames of 32 KiB left in transactions of 7, 7 and 6 frames. The largest held 229,625 bytes | At most 256 KiB in a transaction of more than one frame | Applied |
| One frame over 256 KiB (DEC-47.12) | The frame of 300 KiB (307,235 bytes) left alone in its own transaction | One frame alone | Applied |
| Send deadline, 1 second | The stalled hand-off of the stalled connection ended after 1.004 seconds. The hub closed that connection as `slow_client` 1.063 seconds after that hand-off started | The hand-off of this connection stalls for 1 to 1.5 seconds, and the connection closes as `slow_client` within 1.5 seconds of its start | Applied |
| Reconnect burst | 89 of 90 connections with a topic reconnected and subscribed. Time from the start of each new connection to its last `subscribed`: p50 1,282.3 ms, p95 2,305.4 ms, maximum 2,978.6 ms. During the burst, the access check of the hub did not confirm in time. In this run it closed 3 connections with the reason `unavailable` | Every connection reconnects. No write gets `503` | Fail |
| Oversized message (17 KiB) | 2 of 2 connections closed with code 1009 | Each closes with code 1009 | Pass |
| Too many messages (30 at once) | 2 of 2 connections closed with code 1008, reason `rate_limit` | Each closes with code 1008 | Pass |

Notes:

- The representative slow clients got few small frames. Their socket buffers took them, so no send stalled. The probable closer is the WebSocket keepalive of Uvicorn: a ping every 20 seconds and a 20-second timeout, the defaults of the deployed command. A client that never reads never answers a ping.
- The controlled stall shows each bound of DEC-45.12 at a real stall. The values stay P.
- The oversized messages closed at the Uvicorn limit (`--ws-max-size 16384`) before the application saw them, so the application recorded `disconnected`.
- Reconnect burst failure (section 9, decision PM-131 B):
  - The hub logged "Live access check failed closed: connections close". The rule closes every connection when the access check cannot confirm within 4 seconds (AC-27 rule 18, P 5 seconds).
  - The failure came in the two runs of round 2, the run of round 3 and the run of round 4. Rounds 2 and 3 had 100 `unavailable` closures, round 4 had 3. Round 1 had no view reload after `subscribed`, and its burst passed.
  - Probable cause: 100 board loads after `subscribed`, many of the 5,000-task board, at the same time. They hold the 15 connections of the database pool, so the reads of the access check wait.
  - The clients share the event loop of the server in this tool. So the tool alone cannot rule out a part of the delay.
  - A closed connection reconnects and loads again. So in production a burst can repeat itself, for example after a deploy (RT-07).
- The burst values include the work of 100 clients in the same event loop as the server. The numbers are an upper bound for the server.

## 6. How to run the measurements again

- `make measure-at130`: the AT-130 run. Docker is necessary. It removes everything except `e2e/test-results/<run id>/`, which holds `at130-result.json` and `stack.log`. Run `make e2e-clean` after an interrupted run.
- `make measure-live`: the API run on a new test container. It exits with status 1 when a check fails or a phase has no lock wait.
- On another throwaway database, for example a database on the central PostgreSQL 17 instance (DEC-37.10, decision PM-129 A):
  1. Create an empty database and migrate it with `migrate`.
  2. Load the data with `fixture-scale` (packet 046). The command refuses a database that is not empty and `pm_app_dev`.
  3. Run the tool with the runtime role URL as one argument. Put the URL in single quotes inside the double quotes:

     ```bash
     make measure-live MEASURE_ARGS="--database-url 'postgresql+psycopg://<role>:<password>@<host>:5432/<database>?sslmode=verify-full&sslrootcert=<CA file>' --environment 'central PostgreSQL 17 instance, throwaway database'"
     ```

  4. The database name must be `pm_measure` or `pm_measure_<suffix>`, in the path of the URL (round 3). The tool refuses a URL with no database name, any other name, and a database without FIX-02 at full size.
  5. The recipe starts with `@`, so `make` prints no command line. The output of both tools masks the password of a URL (round 3).
  6. Limit (round 4): the saved stack logs (`e2e/test-results/<run id>/stack.log`) are not masked. Treat them as secret when a run uses a real password.
  7. Round 4: `measure-live` takes the password from `PGPASSWORD`. Then the URL and the process arguments hold no password. libpq reads it when the URL has no password. A test on 2026-12-16 connected the same SQLAlchemy and psycopg path to a throwaway container this way:

     ```bash
     export PGPASSWORD='<password>'
     make measure-live MEASURE_ARGS="--database-url 'postgresql+psycopg://<role>@<host>:5432/pm_measure?sslmode=verify-full&sslrootcert=<CA file>'"
     ```

- A test on 2026-12-15 ran this command with the database name `pm_app_dev`. The tool refused it before any connection: "measure: refused: the database pm_app_dev is the shared development database".
- Round 3 repeated the test on 2026-12-16, with a password in the URL:
  - The name `pm_app_dev` gave "measure: refused: the database pm_app_dev is the shared development database".
  - A URL with no database name gave "measure: refused: the URL names no database, so PGDATABASE or the role name would choose it".
  - `make` printed no command line. No output line held the password.
- `make measure-at130` uses its own test container by default. Round 4: it also takes `--database-url` and `--database-ca`, with the same guard as `measure-live`:
  - The URL is the runtime role of a prepared `pm_measure` database at the Alembic head, loaded with `fixture-scale`. It must be reachable from the Compose network of the run.
  - `--database-ca` is the absolute host path of the root certificate of the database.
  - The runner refuses a URL with no database name, any name that is not `pm_measure` or `pm_measure_<suffix>`, and a database without FIX-02 at full size. A refused URL stops the run before any Docker step.
  - Limit: the URL is a process argument of the runner, so it needs its password. The runner passes it to the stack and to its SQL client only through env files (mode 600).

## 7. Catalogue map

The 20 cases of packet 033 in `docs/acceptance/increment-2-catalogue.md`:

| Case | Evidence | Result |
|---|---|---|
| AT-130.1 | Section 3.2, whole sample | Pass: p95 633.5 ms |
| AT-130.2 | Section 3.2: 70 moves and 30 reorders | Present |
| AT-130.3 | Section 3.2: 100 title edits | Present |
| AT-130.4 | Section 3.1 rule. `test_missing_paint_is_a_miss` | 0 misses in the run |
| AT-130.5 | Section 3.1 rule. `test_paint_before_acknowledgement_is_zero` | 4 changes at 0 ms |
| AT-130.6 | Section 3.2, component timings | Diagnostics only |
| AT-130.7 | Section 3.2: 10 changes inside the reconnect window | Present |
| AT-130.8 | Section 3.2, completeness | 200 of 200, one to one |
| AT-130.9 | Section 3.1 method | Acknowledgement in A to paint in B |
| AT-130.10 | Section 3.2: 6 delayed-request changes. `test_delayed_save_does_not_shorten_the_interval` | Not shortened |
| AT-130.14 | Section 3.2, save time. `at130-sample.json` holds each save | Pass: p95 131.6 ms |
| AT-31.1 | Manual item M1 | Not run |
| AT-31.2 | Manual item M2 | Not run |
| AT-31.4 | Manual item M3 | Not run |
| AT-31.7 | Manual item M4 | Not run |
| AT-136.1 | Manual item M5 | Not run |
| AT-136.8 | Manual item M6 | Not run |
| AT-136.9 | Manual item M7 | Not run |
| AT-136.10 | Manual item M8 | Not run |
| AT-136.29 | Manual item M9 | Not run |

Open cases, not built (pending decision Q3):

| Case | Expected outcome |
|---|---|
| AT-130.11 | The sample holds team board changes |
| AT-130.12 | The sample holds project page changes |
| AT-130.13 | The sample holds changes that affect two boards |

The catalogue state of each case stays "Not run" until the Increment 2 acceptance run (TEST-01). This record is the evidence for the automated cases.

## 8. Manual record (DEC-47.7)

David runs these sessions. Nobody ran them. No item is marked as run.

Set-up for every item:
- Use the local stack with the demo fixture (README, "Local stack" and "Demo slice"). The catalogue setup "MANUAL" names this stack.
- For the live parts, use two browsers or two browser profiles. Sign in as `owner` in browser A and as `contributor` in browser B. Both read the demo project "Website relaunch".
- Write each result as "Passed" or "Failed". Write the evidence: for example a screenshot name, a screen-reader log or a short note. Write the date as YYYY-MM-DD.
- A failed item gets a short description of the fault. Report it to the development team as a candidate fix packet.

### M1. AT-31.1: keyboard-only journey (C, DEC-11, SC-08)

Steps:
1. In browser B, put the pointer away. Use only Tab, Shift+Tab, Enter, Space and the arrow keys.
2. Open the project list. Create a project with "Create project". Save it.
3. Open the board of the new project. Create a task with "Create task". Save it.
4. Use "Move to" on the new card to move it to In Progress.
5. Open the task page from its title link. Change the title and save it.

Expected result: the journey completes without a pointer. The focus is always visible. Enter or Space activates each button and link in the browser (native key activation, test plan 047).

| Step | Result | Evidence | Date |
|---|---|---|---|
| Create a project | | | |
| Create a task | | | |
| Move the task with "Move to" | | | |
| Change the title on the task page | | | |

### M2. AT-31.2: simple-pointer journey (C, DEC-11, SC-08, KX-10)

Steps:
1. In browser B, use single clicks only. Do not drag.
2. Do the journey of M1: create a project, create a task, and change its status with "Move to".
3. Reorder a card with the Up, Down, "Move to top" and "Move to bottom" buttons.

Expected result: the journey completes without a drag.

| Step | Result | Evidence | Date |
|---|---|---|---|
| Create a project | | | |
| Create a task | | | |
| Change the status with "Move to" | | | |
| Reorder with Up and Down | | | |
| Reorder with "Move to top" and "Move to bottom" | | | |

### M3. AT-31.4: the narrow view by keyboard (C, KX-09)

Steps:
1. Make browser B narrow, for example 375 pixels wide, or use the device mode of the browser.
2. Open the board of "Website relaunch". The column selector with counts shows (AT-31.3, AT-31.8).
3. By keyboard only, use each control: "Create task", the filters, a task link, "Move to" and the reorder buttons.

Expected result: each control works by keyboard on the narrow view. Enter or Space activates it natively. The web tests check the focus and the attributes only (`web/src/BoardNarrow.test.tsx`).

| Control | Result | Evidence | Date |
|---|---|---|---|
| The column selector with counts | | | |
| "Create task" | | | |
| The filters | | | |
| A task link | | | |
| "Move to" | | | |
| The reorder buttons | | | |

### M4. AT-31.7: live announcements during a drag and during an edit (P, UX-01, R-051)

The board holds live changes while a drag runs. It loads them once after the drop (`web/src/useBoard.ts`, RT-02). So the drag part checks the board before and after the drop.

Steps:
1. Start a screen reader in browser B, for example NVDA, VoiceOver or Orca.
2. In browser B, open the board of "Website relaunch". Start a drag of a card with the pointer, and hold it.
3. In browser A, move another card on the same board. Wait 3 seconds.
4. In browser B, look at the board while the drag still runs. Then drop the card in another column.
5. In browser A, move another card again. In browser B, reorder a card with the Up and Down buttons at the same time.
6. In browser B, open a task page. Open the editor and type in the title field.
7. In browser A, change the same task: its status, then its title.
8. Note what the screen reader says, and where the focus is, after each change of A.

Expected result:
- During the drag (step 4), the board of B does not change. The change of A does not show yet. The drag goes on, and no announcement interrupts it.
- After the drop, the board of B shows the drop of B and the change of A. The focus does not move to another control.
- During the keyboard reorder (step 5), the focus stays on the reorder button.
- In the editor (step 7), the text stays and the focus stays in the title field. The "Changed by" notice is announced politely.

| Session part | Result | Evidence | Date |
|---|---|---|---|
| During a pointer drag: the board does not change, and the drag goes on | | | |
| After the drop: the board shows the drop and the change of A | | | |
| A keyboard reorder while A moves a card | | | |
| An edit while A changes the status | | | |
| An edit while A changes the title | | | |

### M5. AT-136.1: the C items of the UX-01 checklist (C, KX-07, KX-09, DEC-47.7)

The Increment 2 part of the checklist is the first usable slice and the board journeys (06, AT-136). Record a verdict for each C item.

Each write action and each state has its own row and its own result fields.

Steps and expected results:

| Item | State | Steps | Expected result | Result | Evidence | Date |
|---|---|---|---|---|---|---|
| Task detail Save | pending | Edit a title and select Save on a slow network (the throttling of the browser tools) | A pending state shows before the answer | | | |
| Task detail Save | saved | Edit a title and select Save | The saved state shows only after the answer | | | |
| Task detail Save | denied | Edit a title and select Save after an administrator removed the access of the user | The denied message shows. A failure replaces the pending state | | | |
| Task detail Save | conflict | Edit a title and select Save after browser A changed the same task | The conflict state shows. Unsaved text stays | | | |
| Move to | pending | Use "Move to" on a card on a slow network (the throttling of the browser tools) | A pending state shows before the answer | | | |
| Move to | saved | Use "Move to" on a card | The saved state shows only after the answer | | | |
| Move to | denied | Use "Move to" on a card after an administrator removed the access of the user | The denied message shows. A failure replaces the pending state | | | |
| Move to | conflict | Use "Move to" on a card after browser A changed the same task | The conflict state shows. Unsaved text stays | | | |
| Drag and drop | pending | Drag a card to another column on a slow network (the throttling of the browser tools) | A pending state shows before the answer | | | |
| Drag and drop | saved | Drag a card to another column | The saved state shows only after the answer | | | |
| Drag and drop | denied | Drag a card to another column after an administrator removed the access of the user | The denied message shows. A failure replaces the pending state | | | |
| Drag and drop | conflict | Drag a card to another column after browser A changed the same task | The conflict state shows. Unsaved text stays | | | |
| Reorder | pending | Use the reorder buttons on a slow network (the throttling of the browser tools) | A pending state shows before the answer | | | |
| Reorder | saved | Use the reorder buttons | The saved state shows only after the answer | | | |
| Reorder | denied | Use the reorder buttons after an administrator removed the access of the user | The denied message shows. A failure replaces the pending state | | | |
| Reorder | conflict | Use the reorder buttons after browser A changed the same task | The conflict state shows. Unsaved text stays | | | |
| Create task | pending | Create a task on a slow network | A pending state shows before the answer | | | |
| Create task | saved | Create a task | The saved state shows only after the answer | | | |
| Create task | denied | Create a task as a user without the right | The denied message shows | | | |
| Create project | pending | Create a project on a slow network | A pending state shows before the answer | | | |
| Create project | saved | Create a project | The saved state shows only after the answer | | | |
| Create project | denied | Create a project as a user without the right | The denied message shows | | | |
| Board and search | empty | Open a board with an empty column | The empty-column text shows | | | |
| Board and search | no-match | Filter a column to no result | The no-match text differs from the empty-column text | | | |
| Board and search | loading failure | Stop the API, then open a board | The loading-failure message shows | | | |
| Board and search | denied | Open a board that the user cannot read | The denied message shows | | | |
| Board and search | search failure | Search while the API is stopped | The failure offers Try again | | | |

Expected result: each C item has a verdict, passed or failed, and evidence. The catalogue lists the web tests that already cover parts of these items (AT-136.2 to AT-136.7, AT-136.12 to AT-136.28). The manual verdict is the record that AT-136.1 asks for.

### M6. AT-136.8: moderated core journeys (P, UX-01, R-051)

Steps:
1. Invite first-time Contributors. Each works alone in a moderated session. Nobody helps them.
2. Each participant does the Increment 2 core journeys of UX-01:
   - create a task
   - move a card
   - reorder a card
   - find a task by display ID.
3. The comment, the project RAG update and the report download wait for later increments.

Expected result: each moderated core journey completes without help.

| Participant | Result | Evidence | Date |
|---|---|---|---|
| | | | |

### M7. AT-136.9: accessibility sessions with live updates (P, UX-01, R-051)

Steps:
1. Run the keyboard session (M1), the pointer session (M2) and the screen-reader session (M4) again, while browser A changes the same board and task.
2. Note every fault that stops the user.

Expected result: no session finds a blocking accessibility fault with live updates.

| Session | Result | Evidence | Date |
|---|---|---|---|
| Keyboard | | | |
| Pointer | | | |
| Screen reader | | | |

### M8. AT-136.10: the design-system item (P, UX-01, R-051)

Steps:
1. Open each screen of the journeys: project list, project form, board, task page, My tasks, search and the inbox.
2. Compare the typography, spacing, colours, buttons, forms, cards and dialogs with the shared components.

Expected result: the screens of the journeys use the shared design-system components.

| Result | Evidence | Date |
|---|---|---|
| | | |

### M9. AT-136.29: the review record (P, UX-01, R-051)

Steps:
1. After M6, write the number of participants here.

Expected result: the record states the number of participants.

| Number of participants | Result | Evidence | Date |
|---|---|---|---|
| | | | |

## 9. Questions for David

No question stays open. Packet 053 asked one question about the reconnect burst (section 11.4). David answered PM-135 A on 2026-12-16. Refer to section 12.

Confirmed values:
1. **Share of reconnect changes in the AT-130 sample.** The documents fix no share. Spec 033 uses 5%. David confirmed the value on 2026-12-16. The client waits at least 1 second before it reconnects (P), so a reconnect change takes about one second or more. With more than 5%, the p95 can fail.
2. **Active user for the workload (P).** The definition of an active user stays P (00-overview). This record uses one request every 5 seconds for each of the 30 accounts. David confirmed the value on 2026-12-16.

Decided: the reconnect burst (R-038, AC-27 rule 18). David answered PM-131 B on 2026-12-16:
- A separate packet after packet 033 spreads the reconnects of the web client over a longer random delay.
- That packet then repeats the burst with `make measure-live`.
- Packet 033 changes no production code. The burst result stays a recorded Fail in section 5.2.

One measurement failed its threshold: the reconnect burst. In the same phase, the write response p95 was over one second. Every other automated measurement passed or stayed below its review trigger.

## 10. Follow-ups

1. Run `make measure-live` on a throwaway database on the central PostgreSQL 17 instance (DEC-37.10), when that instance exists (decision PM-129 A, OI-12, OI-13). Add the numbers to section 4.
2. The separate packet after 033 (PM-131 B) spreads the reconnects of the web client over a longer random delay (R-038, AC-27 rule 18). Then it repeats the burst with `make measure-live`.
   - Packet 053 did this. The spread alone did not fix the burst (section 11). Round 2 of packet 053 fixed the server, and the burst passes (section 12).
3. The catalogue state of the automated AT-130 cases changes at the Increment 2 acceptance run (TEST-01).
4. Exports: run AT-130 again with an export running in Increment 6 (DEC-47.5).
5. AT-130.11 to AT-130.13 after the answer to Q3.

## 11. Round 6: packet 053, the reconnect spread

### 11.1 Change
- Before reconnect attempt `n`, the web client now waits a random time from 1 second to min(30 seconds, 5 seconds x 2^n). This rule is full jitter (P, spec 053).
- Before, the first reconnect waited exactly 1 second.
- The burst phase of `make measure-live` has three cases:
  - `burst`: each client waits the first reconnect delay of the web client (seed 53). This case gives the verdict.
  - `burst_all_at_once`: all clients open at once, in the server process, as in packet 033. Stress case, no verdict.
  - `burst_all_at_once_process`: all clients open at once from a separate process. The child reloads the views through HTTP on the same Uvicorn server. Stress case, no verdict.
- The sections above keep the packet 033 numbers.

### 11.2 Live workload test (`make measure-live`)
Run on 2026-12-16, start 10:06 UTC, on the PostgreSQL 17.12 test container with TLS. Other jobs ran on the host (load average about 2 on 4 CPUs). The steady, slow-client and stall phases gave results like section 5.2. The stall phase applied every hand-off bound.

| Case | First delay p50 / p95 / max (ms) | Reconnected | New connection to last `subscribed` p50 / p95 / max (ms) | `unavailable` closures | Write response p95 (ms) | Access change request max (ms) |
|---|---|---|---|---|---|---|
| Spread (verdict) | 2,789.6 / 4,747.9 / 4,987.9 | 90 of 90 | 366.4 / 1,274.1 / 1,597.3 | 100 | 891.2 | 1,791.4 |
| All at once, server process (stress) | 0 | 90 of 90 | 1,291.0 / 2,219.5 / 2,981.8 | 100 | 376.1 | 1,471.1 |
| All at once, separate process (stress) | 0 | 88 of 90 | 1,215.8 / 2,422.2 / 3,226.9 | 100 | 1,080.4 | 1,443.3 |

- The oversized-message and rate checks in the spread case closed with 1009 and 1008, as expected.
- No write got `503`. No subscription got `error`. The child process reloaded 305 views with no failure.
- The hub logged "Live access check failed closed: connections close" once in each case. Each time it closed every open connection (100) with the reason `unavailable`.

Diagnostic run (not a verdict). The same command, with the first window of the tool widened to 1 to 15 seconds in a local change that was not committed. The web client stayed at 1 to 5 seconds:

| Case | First delay p50 / p95 / max (ms) | Reconnected | New connection to last `subscribed` p50 / p95 / max (ms) | `unavailable` closures |
|---|---|---|---|---|
| Spread over 1 to 15 seconds | 7,263.6 / 14,117.7 / 14,957.7 | 90 of 90 | 50.5 / 556.8 / 801.0 | 100 |
| All at once, server process | 0 | 88 of 90 | 1,325.4 / 3,112.6 / 3,582.5 | 100 |
| All at once, separate process | 0 | 87 of 90 | 1,510.0 / 3,254.1 / 3,715.6 | 100 |

R-038 check:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 90 of 90 connections with a topic reconnected and subscribed. The access check of the hub failed closed once and closed all 100 connections with `unavailable` | Every connection reconnects. No write gets `503`. No `unavailable` closure | Fail |

What the numbers show:
- The spread works on the client side. The p95 time to `subscribed` fell from 2,219.5 ms (all at once) to 1,274.1 ms (1 to 5 seconds).
- With 1 to 15 seconds, the p95 fell to 556.8 ms.
- The access check still failed closed, also when the arrivals were spread over 15 seconds and every subscription took less than one second. So the arrival peak is not the only cause.
- The tool share is small. The separate-process case gave times like the same-process case (p95 2,422.2 ms and 2,219.5 ms). Most of the delay comes from the server.
- The access changes in the burst cases took up to 1.8 seconds, against at most 153 ms in the steady phase. The steady phase had 30 connections. The burst cases had 100.
- Round 1 hypothesis: the examination after an access change grows with the number of connections. Its reads share the database pool with the board loads.
- When the examination cannot confirm within 4 seconds, the hub fails closed. The round 1 tool did not measure the examination time.
- Round 2 measured it and corrected the hypothesis. Refer to section 12.2.

### 11.3 AT-130 (`make measure-at130`, scoped rerun)
Run on 2026-12-16, run ID `af04729b468d`. The Playwright test passed in 3.4 minutes. The runner found no problem. Every workload account took part. The cleanup left no container, network, volume, image tag or folder.

| Measurement | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Threshold | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 200 | 405.6 | 607.6 | 4,911.9 | 0 | p95 at most 1,000 ms | Pass |
| Save time, every change (AT-130.14) | 200 | 42.6 | 80.4 | 807.6 | 0 | p95 at most 1,000 ms | Pass |
| Normal changes | 180 | 357.6 | 562.6 | 607.6 | 0 | Not a pass criterion | - |
| During a reconnect (AT-130.7) | 10 | 3,581.2 | 4,911.9 | 4,911.9 | 0 | Not a pass criterion | - |

- The 10 reconnect changes took 1,867.7 to 4,911.9 ms. In packet 033 they took 1,004.7 to 1,168.0 ms. All 10 saved inside their reconnect window, 30 to 50 ms after the close.
- The p95 is the 190th of 200 values. The 10 reconnect changes are the 10 largest values, so the p95 is the largest normal value (607.6 ms). This agrees with spec 053, "Effect on AT-130".
- No reconnect change came near the 10-second miss limit (AT-130.4).

### 11.4 Verdict and question
- AT-130: Pass for the scoped rerun only: AT-130.1 to AT-130.10 and AT-130.14, with project board and task detail changes. The cases AT-130.11 to AT-130.13 stay open (team boards, project pages and changes that affect two boards, decision Q3, section 7).
- R-038 reconnect burst: Fail, also with the spread. The client change does not remove the fail-closed closures. Refer to the question below.

Question for David (packet 053):
- **The fail-closed access check at 100 connections.** The spread reconnect of PM-131 B does not fix the burst. The hub closed all connections with `unavailable` once in each case, also with a 15-second spread. Options:
  - A (recommended). A server packet gives the access check of the hub its own database connection or a reserved part of the pool. Then the board loads cannot hold its connection.
  - The same packet measures the examination time at 100 connections.
  - B. A server packet first measures where the access check spends its time at 100 connections. The candidates are the pool wait, the examination queries and the event loop. Then the packet chooses the fix.
  - C. Accept the Fail for Increment 2 and keep the fail-closed rule as the safe behaviour. The spread of packet 053 then limits the repeat of the burst after each close.
- Packet 053 keeps the client spread. It shortens the reconnect peak and does not change the AT-130 p95.
- David answered on 2026-12-16: PM-135 A, the server fix in packet 053. Refer to section 12.

## 12. Round 7: packet 053 round 2, the live check pool

### 12.1 Change
- David answered PM-135 A on 2026-12-16: fix the server in packet 053.
- The access check of the hub (AC-27 rule 18) and the session reconciliation (DEC-45.8) now read through their own pool. The pool has 2 connections, with pre-ping and no overflow (P, spec 053).
- The request pool, the hand-off, the deadline timer and the fail-closed limits do not change.
- `make measure-live` now times the access check in each phase (`api/tests/measure/watch_probe.py`). The timing is in the tool only, not in the production logs.
- Each burst case now closes its own connections at its end and counts only its own closures (Codex round 1, finding 3).

### 12.2 Why the access check failed closed
Run on 2026-12-16, start 11:49 UTC, before the fix, with the probe. Same container and tool as section 11.

The access check examines only connections with a subscription:
- the slow-client phase: 30 connections (20 workload connections and 10 slow clients)
- the burst cases: 85 to 90 connections of the 100.

In every phase the connections belong to 20 users. One examination opens one snapshot for each user, so it makes 20 pool checkouts.

| Phase | Connections | Pool wait p50 / p95 / max (ms) | Cancelled pool waits, max (ms) | Examinations, unfinished | Finished examination p50 / p95 (ms) | Queries p95 (ms) | Time for each connection p50 / p95 (ms) | Event loop lag p95 / max (ms) | Fail-closed |
|---|---|---|---|---|---|---|---|---|---|
| Slow clients | 30 | 0.3 / 3.3 / 74.5 | none | 24, 0 | 84.8 / 383.0 | 341.9 | 3.4 / 19.1 | 6.8 / 77.5 | 0 |
| Burst, spread | 90 | 0.3 / 204.8 / 396.7 | 2, 683.9 | 10, 2 | 83.2 / 147.7 | 124.2 | 1.0 / 5.6 | 10.9 / 104.5 | 1 |
| Burst, all at once | 86 | 30.6 / 611.4 / 611.4 | none | 2, 2 | none finished | - | - | 7.0 / 90.7 | 1 |
| Burst, all at once, separate process | 85 | 0.3 / 263.8 / 378.7 | 2, 271.8 | 8, 3 | 90.9 / 797.0 | 259.8 | 1.1 / 9.4 | 9.8 / 96.2 | 1 |

What the numbers show:
- A finished examination took about 80 to 90 ms at the p50 for 20 users, at 30 and at 90 connections. The queries are not the cause.
- The time for each connection falls as connections grow. The examination runs once for each user, not once for each connection. So a set-based rewrite is not necessary now.
- The event loop of the server was late by at most 105 ms. The loop is not the cause.
- In the bursts, one pool checkout waited up to 684 ms. 20 checkouts of this size fill the 2-second bound of an examination. The bound then cancels the examination.
- Two ticks without a confirmation reach the 4-second limit, and every connection closes with `unavailable`.
- The session reconciliation has the same defect. It reads through the request pool with a 1-second bound. It failed closed once in the first round 2 baseline run (start 11:43 UTC).

### 12.3 Live workload test after the fix (`make measure-live`)
Run on 2026-12-16, start 12:03 UTC, with the fix. Same container and tool. Load average about 1.4 on 4 CPUs. Another job ran a `docker build` on the host. The tool exited with status 0 and reported no problem.

Access check after the fix:

| Phase | Connections | Pool wait p50 / p95 / max (ms) | Examinations, unfinished | Examination p50 / p95 / max (ms) | Queries p95 (ms) | Time for each connection p50 / p95 (ms) | Event loop lag p95 / max (ms) | Fail-closed |
|---|---|---|---|---|---|---|---|---|
| Steady | 20 | 0.3 / 1.2 / 16.4 | 48, 0 | 82.5 / 111.2 / 440.0 | 100.1 | 4.1 / 5.6 | 6.1 / 75.6 | 0 |
| Slow clients | 30 | 0.3 / 3.8 / 22.6 | 24, 0 | 83.8 / 399.2 / 829.2 | 356.9 | 2.9 / 20.0 | 8.4 / 106.7 | 0 |
| Burst, spread | 90 | 0.4 / 9.2 / 13.3 | 12, 0 | 94.8 / 1,135.6 / 1,135.6 | 1,000.3 | 1.1 / 12.6 | 12.1 / 95.9 | 0 |
| Burst, all at once | 87 | 0.3 / 8.5 / 17.1 | 11, 0 | 94.7 / 1,270.5 / 1,270.5 | 1,127.9 | 1.1 / 14.6 | 11.5 / 117.1 | 0 |
| Burst, all at once, separate process | 88 | 1.4 / 9.6 / 100.1 | 10, 0 | 464.2 / 1,385.8 / 1,385.8 | 1,237.7 | 5.3 / 15.7 | 14.0 / 111.8 | 0 |

Burst cases after the fix:

| Case | Reconnected | New connection to last `subscribed` p50 / p95 / max (ms) | Closures | Write response p95 / max (ms) | Access change request max (ms) |
|---|---|---|---|---|---|
| Spread (verdict) | 90 of 90 | 238.0 / 846.3 / 1,190.9 | 102 `disconnected`, 2 `rate_limit` | 894.3 / 990.6 | 2,010.8 |
| All at once, server process (stress) | 88 of 90 | 1,276.5 / 2,307.6 / 3,437.7 | 97 `disconnected`, 3 `unavailable` | 1,255.3 / 1,335.5 | 994.3 |
| All at once, separate process (stress) | 90 of 90 | 1,236.6 / 2,654.9 / 3,218.3 | 98 `disconnected`, 2 `unavailable` | 1,204.8 / 1,416.4 | 1,907.8 |

- The spread case drew its first delays from seed 53: p50 2,790 ms, p95 4,748 ms, maximum 4,988 ms. The tool now rounds each delay to whole milliseconds.
- The oversized-message and rate checks in the spread case closed with 1009 and 1008, as expected.
- No write got `503`. No subscription got `error`. The child process reloaded 1,605 views with no failure.
- No phase had a fail-closed moment. The hub logged no fail-closed line.
- The `unavailable` closures of the stress cases came from single connections, not from a check that closes all connections. The probable source is a hand-off or a subscribe check that waited for the request pool. These paths keep the request pool (spec 053, "Open risks").
- In the stress cases, the write response p95 was over one second (1,255.3 ms and 1,204.8 ms). The stress cases give no verdict.
- The examination still takes longer under the burst load: a p95 of 1.1 to 1.4 seconds against its 2-second bound. The pool wait is now small, so the time is in the queries.
- The steady, slow-client and stall phases gave results like section 5.2. The stall phase applied every hand-off bound. The write response p95 was 151.2 ms (steady) and 146.5 ms (slow clients).

R-038 check:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 90 of 90 connections with a topic reconnected and subscribed. No `unavailable` closure. No write got `503` | Every connection reconnects. No write gets `503`. No `unavailable` closure | Pass |

### 12.4 AT-130 (`make measure-at130`, scoped rerun)
Run on 2026-12-16, run ID `75732a1e32c8`. The Playwright test passed in 3.4 minutes. The runner found no problem. Every workload account took part. The cleanup left no container, network, volume, image tag or folder.

| Measurement | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Threshold | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 200 | 359.4 | 698.6 | 5,229.2 | 0 | p95 at most 1,000 ms | Pass |
| Save time, every change (AT-130.14) | 200 | 42.7 | 90.5 | 812.7 | 0 | p95 at most 1,000 ms | Pass |
| Normal changes | 180 | 354.6 | 576.8 | 698.6 | 0 | Not a pass criterion | - |
| During a reconnect (AT-130.7) | 10 | 3,683.6 | 5,229.2 | 5,229.2 | 0 | Not a pass criterion | - |

- The 10 reconnect changes took 1,569.9 to 5,229.2 ms. All 10 saved inside their reconnect window, 31 to 46 ms after the close.
- The p95 is the largest normal value (698.6 ms), as spec 053 states.
- No reconnect change came near the 10-second miss limit (AT-130.4).
- The workload of the run: 1,320 requests in 206 seconds, 203 writes. The write response p95 of the workload was 41.1 ms.

### 12.5 Verdict
- AT-130: Pass for the scoped rerun only: AT-130.1 to AT-130.10 and AT-130.14, with project board and task detail changes. The cases AT-130.11 to AT-130.13 stay open (team boards, project pages and changes that affect two boards, decision Q3, section 7).
- R-038 reconnect burst: Pass, with the client spread and the live check pool.
- The stress cases show the remaining limits. All-at-once reconnects still slow the writes over one second, and a few single connections close with `unavailable`. They give no verdict.
- No question for David stays open. Spec 053 lists the open risks and the follow-ups.

## 13. Round 8: packet 053 round 3, the corrected burst counts

### 13.1 Change
Codex reviewed round 2 and found two defects in the burst tool. The server fix and the live check pool do not change.
- The round 2 reconnect count left out the 10 viewers. A refused viewer handshake did not fail the spread case. Now `reconnected` counts all 100 clients.
- A client counts as reconnected when its handshake succeeded and its connection was still open at the end of the hold.
- `subscribed` counts the 90 clients with a topic. The timings to `subscribed` count only these clients.
- A case now starts only after the connections before it drain. An undrained spread case makes the burst Inconclusive, with exit status 1.
- The spread case now also fails for a failed view reload and for a closure reason other than `disconnected` and `rate_limit`.

A new run was necessary, because the round 2 record has no count for the viewers.

### 13.2 Live workload test (`make measure-live`)
Run on 2026-12-16, start 13:02 UTC, on a new PostgreSQL 17.12 test container with TLS. The host load was not recorded. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected (all clients) | Subscribed (clients with a topic) | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Drained | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|
| Spread (verdict) | 2 | not counted | 90 of 90 | 238.0 / 846.3 / 1,190.9 | 102 `disconnected`, 2 `rate_limit` | yes | 894.3 |
| Spread (verdict) | 3 | 100 of 100 | 90 of 90 | 243.0 / 355.2 / 400.5 | 102 `disconnected`, 2 `rate_limit` | yes | 603.2 |
| All at once, server process (stress) | 2 | not counted | 88 of 90 | 1,276.5 / 2,307.6 / 3,437.7 | 97 `disconnected`, 3 `unavailable` | yes | 1,255.3 |
| All at once, server process (stress) | 3 | 91 of 100 | 85 of 90 | 1,298.2 / 2,421.7 / 3,141.6 | 91 `disconnected`, 9 `unavailable` | yes | 481.0 |
| All at once, separate process (stress) | 2 | not counted | 90 of 90 | 1,236.6 / 2,654.9 / 3,218.3 | 98 `disconnected`, 2 `unavailable` | yes | 1,204.8 |
| All at once, separate process (stress) | 3 | 95 of 100 | 89 of 90 | 1,299.6 / 2,433.6 / 2,945.8 | 95 `disconnected`, 5 `unavailable` | yes | 1,388.6 |

- The spread case: no view reload failed. The oversized-message and rate checks closed with 1009 and 1008. No write got `503`.
- No phase had a fail-closed moment. The access check pool wait stayed at most 18.8 ms in every phase.
- The examination p95 in the burst cases was 1,272.2 to 1,297.4 ms, against its 2-second bound.
- The stress cases now show more lost connections than the round 2 count showed. The round 2 count read only the clients with a topic, and it did not check the end of the hold.
- In the stress cases, every connection that was lost closed with `unavailable`, one connection at a time. No check closed all connections. The probable source stays the hand-off or the subscribe check on the request pool (spec 053, "Open risks").
- The child process reloaded 1,316 views with no failure.

R-038 check:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload, no write with `503`. Every case drained | Every connection reconnects. No write gets `503`. No `unavailable` closure | Pass |

### 13.3 AT-130
Round 3 changes only the burst tool. The web client and the API are the same as in the AT-130 run of section 12.4. So the scoped AT-130 result of section 12.4 stays valid, and no new AT-130 run was necessary.

### 13.4 Verdict
- R-038 reconnect burst: Pass, with all 100 clients counted.
- AT-130: Pass for the scoped rerun only (section 12.4). AT-130.11 to AT-130.13 stay open (team boards, project pages and changes that affect two boards, decision Q3).
- The stress cases give no verdict. They lost 9 and 5 of 100 connections, one at a time.

## 14. Round 9: packet 055, the live connection pool

### 14.1 Change
- The checks of each live connection now read through their own pool, the live connection pool. It has 15 connections, no overflow and pre-ping (P, spec 055).
- The moved checks are the deadline timer, the subscribe check, the hand-off with the check before send and the queue screen.
- The live check pool of packet 053 (3 connections) and the request pool (15 connections) do not change.
- The burst tool now counts reloads that raise or do not end, and every refused handshake. A case also waits for the handshakes in progress before it ends.
- Each burst case records its reload path and the source of each `unavailable` close request. The source is the name of the function that asked for the close.
- Each phase records the checkout wait of the live connection pool (`connection_pool`).
- The sections above keep their numbers.

### 14.2 Live workload test (`make measure-live`)
Run on 2026-12-16, start 16:37 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average about 1.6 on 4 CPUs before and after the run. No other measurement ran. The tool exited with status 0 and reported no problem.

| Case | Reconnected (all clients) | Subscribed (clients with a topic) | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Drained | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|
| Spread (verdict) | 100 of 100 | 90 of 90 | 263.4 / 1,174.2 / 1,464.4 | 102 `disconnected`, 2 `rate_limit` | none | yes | 972.5 |
| All at once, server process (stress) | 82 of 100 | 76 of 90 | 1,791.2 / 2,229.0 / 2,239.3 | 82 `disconnected`, 18 `unavailable` | 18 `_watch_deadline` | yes | 651.5 |
| All at once, separate process (stress) | 73 of 100 | 72 of 90 | 1,669.9 / 2,093.0 / 2,109.3 | 73 `disconnected`, 27 `unavailable` | 27 `_watch_deadline` | yes | 931.0 |

Checkout wait of the live connection pool:

| Phase | Checkouts | Wait p50 / p95 / max (ms) | Waits that ended without a connection, count and p50 (ms) |
|---|---|---|---|
| Steady | 1,195 | 3.3 / 7.5 / 86.6 | 0 |
| Slow clients | 755 | 3.2 / 6.0 / 94.8 | 0 |
| Burst, spread | 1,279 | 36.8 / 481.1 / 979.9 | 1, 66.2 |
| Burst, all at once | 1,429 | 96.4 / 660.9 / 1,735.0 | 34, 1,000.0 |
| Burst, all at once, separate process | 1,302 | 81.1 / 658.9 / 1,729.8 | 42, 1,001.7 |

- The spread case: no view reload failed, and no write got `503`. The oversized-message and rate checks closed with 1009 and 1008.
- The spread case drew its first delays from seed 53, as in sections 12 and 13: p50 2,790 ms, p95 4,748 ms, maximum 4,988 ms.
- No phase had a fail-closed moment of the access check. The live check pool wait stayed at most 20.8 ms.
- The stall phase applied every hand-off bound. The steady and slow-client phases gave results like section 12.3.
- No reload failed in any case, also with the new `exception` and `unfinished` counts. The child process reloaded 1,297 views with no failure.
- The reload path: the spread case and the first stress case reload in the server process, with an ASGI call and no HTTP. The second stress case reloads through HTTP/1.1 on the Uvicorn server, from the child process.

R-038 check:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload, no write with `503`. Every case drained | Every connection reconnects. No write gets `503`. No `unavailable` closure | Pass |

### 14.3 Why the stress cases still lose connections
What the probes confirm:
- The close-source probe names `_watch_deadline`, the deadline timer, for every `unavailable` close request of the stress cases: 18 and 27.
- It names no other function. The subscribe check, the hand-off and the closure deadline asked for no `unavailable` close.
- The pool probe saw 34 and 42 checkout waits that ended without a connection. Most of these waits ended after about 1 second (p50 1,000.0 and 1,001.7 ms).
- The pool probe does not name the caller of a wait. A bound or a close request can end a wait. So the record does not tie these waits to the timer.

What follows from the code (round 1):
- The timer read the session when a connection opened, with a 1-second bound. A read that did not end in time closed the connection with `unavailable`.
- In an all-at-once burst, these reads and the other checks of 100 connections wait for the same 15 connections.
- The access check and the reconciliation did not fail. Their own pool of 3 connections waited at most 20.8 ms.
- The stress cases lost more connections than in round 3 (section 13): 18 and 27, against 9 and 5. The round 3 tool had no source probe, so the round 3 sources are not known.
- The probes do not show why round 1 lost more connections than round 3. About 1,300 to 1,400 checkouts of the live connection pool came in each 30-second case.
- The spread case is also closer to the limit of the timer. Its pool wait reached 979.9 ms, against the 1-second bound. Its write response p95 was 972.5 ms, against the 1,000 ms threshold.
- Spec 055 decides that this packet tries no second design. Refer to the question below.

### 14.4 AT-130 (`make measure-at130`, scoped rerun)
Run on 2026-12-16, run ID `5be89558bb4f`. The Playwright test passed in 3.3 minutes. The runner found no problem. Every workload account took part. The cleanup left no container, network, volume, image tag or folder.

| Measurement | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Threshold | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 200 | 406.4 | 676.7 | 5,005.4 | 0 | p95 at most 1,000 ms | Pass |
| Save time, every change (AT-130.14) | 200 | 42.6 | 105.6 | 869.5 | 0 | p95 at most 1,000 ms | Pass |
| Normal changes | 180 | 365.1 | 577.5 | 676.7 | 0 | Not a pass criterion | - |
| During a reconnect (AT-130.7) | 10 | 2,911.4 | 5,005.4 | 5,005.4 | 0 | Not a pass criterion | - |

- The 10 reconnect changes took 1,548.7 to 5,005.4 ms. All 10 saved inside their reconnect window, 34 to 45 ms after the close.
- The p95 is the largest normal value (676.7 ms), as spec 053 states.
- No reconnect change came near the 10-second miss limit (AT-130.4).
- The workload of the run: 1,305 requests in 204 seconds, 208 writes. The write response p95 of the workload was 50.1 ms.

### 14.5 Verdict and question
- R-038 reconnect burst: Pass, with all 100 clients counted.
- AT-130: Pass for the scoped rerun only: AT-130.1 to AT-130.10 and AT-130.14. AT-130.11 to AT-130.13 stay open (team boards, project pages and changes that affect two boards, decision Q3).
- The stress cases give no verdict. They lost 18 and 27 of 100 connections, one at a time, all through the deadline timer.

Question for David (packet 055):
- **The deadline timer in an all-at-once burst.** The moved checks now wait for each other in the live connection pool. Options:
  - A (recommended). The handshake admission already reads the session on the request pool. The same query can also read the time left. The deadline timer then starts from that value and reads the session again only at the deadline. A burst then makes 100 fewer reads in the live connection pool at the worst moment.
  - B. A larger live connection pool, for example 30. Each API process then needs up to 49 connections, and OI-13 must allow them.
  - C. Accept the stress result. The spread case passes, and the web client spreads every reconnect since packet 053.
- David answered on 2026-12-16: option A. Section 14.6 records round 2.

### 14.6 Round 2: the first deadline from the admission read
Change:
- The handshake admission reads the session on the request pool anyway. Its query now also reads the seconds left until the earlier session deadline.
- The deadline timer starts from that value. It makes no read when a connection opens, and it reads the session only at each deadline.
- The live connection pool stays at 15 connections. The measurements below gave no reason to change it.
- The burst tool starts the 10-second reload grace when the socket closes (Codex finding 2).

`make measure-live`: run on 2026-12-16, start 18:15 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average 1.7 before the run and 3.2 after it. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|
| Spread (verdict) | 1 | 100 of 100 | 90 of 90 | 263.4 / 1,174.2 / 1,464.4 | 102 `disconnected`, 2 `rate_limit` | none | 972.5 |
| Spread (verdict) | 2 | 100 of 100 | 90 of 90 | 131.2 / 285.8 / 339.0 | 102 `disconnected`, 2 `rate_limit` | none | 473.7 |
| All at once, server process (stress) | 1 | 82 of 100 | 76 of 90 | 1,791.2 / 2,229.0 / 2,239.3 | 82 `disconnected`, 18 `unavailable` | 18 `_watch_deadline` | 651.5 |
| All at once, server process (stress) | 2 | 100 of 100 | 90 of 90 | 1,539.4 / 1,919.8 / 1,942.0 | 100 `disconnected` | none | 1,888.7 |
| All at once, separate process (stress) | 1 | 73 of 100 | 72 of 90 | 1,669.9 / 2,093.0 / 2,109.3 | 73 `disconnected`, 27 `unavailable` | 27 `_watch_deadline` | 931.0 |
| All at once, separate process (stress) | 2 | 100 of 100 | 90 of 90 | 1,480.0 / 2,044.0 / 2,072.1 | 100 `disconnected` | none | 1,001.1 |

Checkout wait of the live connection pool:

| Phase | Round | Checkouts | Wait p50 / p95 / max (ms) | Waits that ended without a connection, count and p50 (ms) |
|---|---|---|---|---|
| Burst, spread | 1 | 1,279 | 36.8 / 481.1 / 979.9 | 1, 66.2 |
| Burst, spread | 2 | 1,187 | 7.4 / 231.0 / 296.4 | 5, 296.7 |
| Burst, all at once | 1 | 1,429 | 96.4 / 660.9 / 1,735.0 | 34, 1,000.0 |
| Burst, all at once | 2 | 1,577 | 178.7 / 683.1 / 1,308.1 | 0 |
| Burst, all at once, separate process | 1 | 1,302 | 81.1 / 658.9 / 1,729.8 | 42, 1,001.7 |
| Burst, all at once, separate process | 2 | 1,500 | 145.4 / 578.8 / 1,578.0 | 0 |

- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- The close-source probe recorded no `unavailable` close request in any burst case.
- The spread case margins: the pool wait maximum was 296.4 ms against the 1-second bound of a timer read. The write response p95 was 473.7 ms against the 1,000 ms threshold.
- The spread case drew the same first delays as in round 1 (seed 53). The oversized-message and rate checks closed with 1009 and 1008.
- No view reload failed in any case, also with the new grace rule. The child process reloaded 1,618 views with no failure.
- No phase had a fail-closed moment of the access check. The live check pool wait stayed at most 21.4 ms. The stall phase applied every hand-off bound.
- The pool probe saw 5 checkout waits in the spread case that ended without a connection. No close followed from them. The probe does not name their caller.
- The stress cases still slow the writes. The write response p95 was 1,888.7 ms in the server-process case. The stress cases give no verdict.
- In the server-process stress case, the slowest examination of the access check took 2,003.7 ms. It finished, but at its 2-second bound.

R-038 check, round 2:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload, no write with `503`. Every case drained | Every connection reconnects. No write gets `503`. No `unavailable` closure | Pass |

`make measure-at130`: run on 2026-12-16, run ID `2299ab20ce2c`. The Playwright test passed in 3.3 minutes. The runner found no problem. The cleanup left no container, network, volume, image tag or folder.

| Measurement | Round | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 1 | 200 | 406.4 | 676.7 | 5,005.4 | 0 | Pass |
| Live interval, whole sample (AT-130.1) | 2 | 200 | 403.5 | 634.2 | 4,937.4 | 0 | Pass |
| Save time, every change (AT-130.14) | 2 | 200 | 42.7 | 95.0 | 907.5 | 0 | Pass |
| Normal changes | 2 | 180 | 363.9 | 586.2 | 634.2 | 0 | - |
| During a reconnect (AT-130.7) | 2 | 10 | 2,642.3 | 4,937.4 | 4,937.4 | 0 | - |

- The 10 reconnect changes took 1,513.2 to 4,937.4 ms. All 10 saved inside their reconnect window, 33 to 46 ms after the close.
- The workload of the run: 1,285 requests in 202 seconds, 208 writes. The write response p95 of the workload was 41.1 ms.

Verdict, round 2:
- R-038 reconnect burst: Pass.
- AT-130: Pass for the scoped rerun only. AT-130.11 to AT-130.13 stay open (decision Q3).
- The stress cases lost no connection in round 2. One run is one sample. The examination and the write times of the stress cases stay open risks.

### 14.7 Round 3: the clock of the timer
- Codex found that the admission took the loop time before the request pool checkout. A checkout wait then made the timer fire early.
- Round 3 takes the loop time after the checkout and before the query. The timer read at each deadline follows the same rule.
- Round 3 moved the clock only. The pool callers did not change, so no new `make measure-live` or `make measure-at130` run took place.
- The round 2 numbers of section 14.6 stay the result.

### 14.8 Round 4: the early timer read and cancelled reloads
Change:
- Codex F1: the timer design does not change. AC15 now says that a deadline read can run early by at most the admission query time. An early read that finds the session valid re-arms the timer. A new test shows it.
- Codex F2: the burst tool counts a reload that ends with `CancelledError` as a failed reload (`cancelled`). This changes how a burst case counts its reloads, so `make measure-live` ran once again.

`make measure-live`: run on 2026-12-16, start 20:23 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average 1.0 before the run and 2.0 after it. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 2 | 100 of 100 | 90 of 90 | 131.2 / 285.8 / 339.0 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 473.7 |
| Spread (verdict) | 4 | 100 of 100 | 90 of 90 | 306.9 / 1,833.1 / 2,224.1 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,944.7 |
| All at once, server process (stress) | 2 | 100 of 100 | 90 of 90 | 1,539.4 / 1,919.8 / 1,942.0 | 100 `disconnected` | none | 0 | 1,888.7 |
| All at once, server process (stress) | 4 | 100 of 100 | 90 of 90 | 1,665.3 / 2,753.6 / 2,834.4 | 100 `disconnected` | none | 0 | 1,019.0 |
| All at once, separate process (stress) | 2 | 100 of 100 | 90 of 90 | 1,480.0 / 2,044.0 / 2,072.1 | 100 `disconnected` | none | 0 | 1,001.1 |
| All at once, separate process (stress) | 4 | 0 of 100 | 90 of 90 | 1,394.3 / 1,814.7 / 1,866.5 | 100 `unavailable` | 100 `_fail_closed` | 0 | 1,438.7 |

Checkout wait of the live connection pool:

| Phase | Round | Wait p50 / p95 / max (ms) | Waits that ended without a connection |
|---|---|---|---|
| Burst, spread | 2 | 7.4 / 231.0 / 296.4 | 5 |
| Burst, spread | 4 | 106.0 / 702.3 / 1,559.2 | 53 |
| Burst, all at once | 4 | 161.6 / 636.8 / 2,077.1 | 0 |
| Burst, all at once, separate process | 4 | 208.2 / 957.0 / 1,892.8 | 0 |

What the probes confirm:
- No reload failed in any case, also with the new `cancelled` count. The tool reported no problem, so the R-038 spread verdict is Pass.
- The spread case had no `unavailable` close request. Its 53 waits that ended without a connection closed no connection. The probe does not name their caller.
- In the separate-process stress case, the close-source probe names `_fail_closed`, the access check, for all 100 closures. The access check failed closed once.
- In that case, both examinations of the access check did not finish within their 2-second bound. The live check pool wait stayed at most 140.2 ms.
- One user snapshot of these examinations took up to 257.9 ms (p95 205.3 ms). One examination opens 20 snapshots, one for each user.

Why the stress case lost connections:
- The examination opens one snapshot for each user (packet 039). Under this burst load, 20 snapshots took longer than the 2-second bound. Two unconfirmed examinations reach the fail-closed limit.
- This is the open risk of spec 053 and spec 055: a set-based examination across users is a Follow-up and out of scope. Round 4 changed no server code.
- The spread case margins were also smaller than in round 2. Its pool wait reached 1,559.2 ms.
- Its write response p95 was 1,944.7 ms, over the 1,000 ms write threshold that the tool reports. The tool does not fail the run for it.
- One run is one sample of the machine load. Round 4 tries no other design, as the brief requires.

R-038 check, round 4:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload, no write with `503`. Every case drained | Every connection reconnects. No write gets `503`. No `unavailable` closure | Pass |

`make measure-at130` did not run again. Round 4 changed the burst tool and the tests only, so the AT-130 result of section 14.6 stays valid.

## 15. Round 10: packet 056, the set-based access examination

### 15.1 Change
- One examination of the access check now opens one snapshot for every user, not one snapshot for each user (spec 056).
- The actors of all users are the first statement of the snapshot. Set-based queries with the same policy selectors then check every subscription.
- One examination makes 11 statements for 2 users and for 100 users (`test_query_count_is_fixed`).
- The probe of section 12 now times the one snapshot of each examination. Before this round it timed each user snapshot.
- The pools, the bounds and the burst tool do not change. The sections above keep their numbers.

### 15.2 Live workload test (`make measure-live`)
Run on 2026-12-16, start 22:32 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average 4.1 before the run and 4.3 after it, on 4 CPUs. Other jobs ran on the host. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 9 (14.8) | 100 of 100 | 90 of 90 | 306.9 / 1,833.1 / 2,224.1 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,944.7 |
| Spread (verdict) | 10 | 100 of 100 | 90 of 90 | 396.8 / 1,051.8 / 2,216.5 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,704.0 |
| All at once, server process (stress) | 9 (14.8) | 100 of 100 | 90 of 90 | 1,665.3 / 2,753.6 / 2,834.4 | 100 `disconnected` | none | 0 | 1,019.0 |
| All at once, server process (stress) | 10 | 100 of 100 | 90 of 90 | 1,642.5 / 2,030.0 / 2,054.4 | 100 `disconnected` | none | 0 | 1,301.2 |
| All at once, separate process (stress) | 9 (14.8) | 0 of 100 | 90 of 90 | 1,394.3 / 1,814.7 / 1,866.5 | 100 `unavailable` | 100 `_fail_closed` | 0 | 1,438.7 |
| All at once, separate process (stress) | 10 | 100 of 100 | 90 of 90 | 1,772.9 / 2,199.1 / 2,340.0 | 100 `disconnected` | none | 0 | 1,904.3 |

The access check in round 10. Each examination covers 20 users. The snapshot time is the whole examination, because one snapshot serves every user:

| Phase | Connections | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|---|
| Steady | 20 | 48, 0 | 18.0 / 68.2 / 104.4 | 12.9 | 0 |
| Slow clients | 30 | 24, 0 | 20.6 / 43.1 / 67.3 | 18.8 | 0 |
| Stall | 20 | 2, 0 | 16.4 / 18.7 / 18.7 | 4.6 | 0 |
| Burst, spread | 90 | 12, 0 | 21.8 / 138.9 / 138.9 | 21.2 | 0 |
| Burst, all at once | 90 | 10, 0 | 32.2 / 94.4 / 94.4 | 13.3 | 0 |
| Burst, all at once, separate process | 90 | 10, 0 | 75.2 / 147.7 / 147.7 | 18.0 | 0 |

The examination time for 20 users, before and after:

| Measurement | Before (per-user snapshots) | After (round 10) |
|---|---|---|
| Steady phase, examination p50 / p95 | 82.5 / 111.2 ms (section 12.3) | 18.0 / 68.2 ms |
| Burst cases, examination p95 | 1,135.6 to 1,385.8 ms (section 12.3) | 94.4 to 147.7 ms |
| Separate-process stress case | 2 examinations unfinished at the 2-second bound, one fail-closed moment (section 14.8) | 10 examinations, all finished, maximum 147.7 ms |
| One user snapshot in the burst | p95 205.3 ms, maximum 257.9 ms, 20 for each examination (section 14.8) | One snapshot for each examination, maximum 147.7 ms |

What the probes confirm:
- No phase had a fail-closed moment, and no examination passed its 2-second bound. The slowest examination took 147.7 ms.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,794 views with no failure. No write got `503`.
- The live connection pool had no checkout wait that ended without a connection.
- The spread case drew the same first delays as in sections 12 to 14: p50 2,790 ms, p95 4,748 ms, maximum 4,988 ms. The oversized-message and rate checks closed with 1009 and 1008.

What stays open:
- The write response p95 of the spread case was 1,704.0 ms, over the 1,000 ms write threshold that the tool reports. The tool does not fail the run for it. Round 9 had 1,944.7 ms. The host load was about 4 on 4 CPUs.
- The write times are outside spec 056. They come from the burst load on the request pool and the database, not from the access check.
- One run is one sample of the machine load.

R-038 check, round 10:

| Check | Result | Threshold | Verdict |
|---|---|---|---|
| Reconnect burst, spread | 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload, no write with `503`. Every case drained | Every connection reconnects. No write gets `503`. No `unavailable` closure | Pass |

### 15.3 AT-130 (`make measure-at130`, scoped rerun)
Run on 2026-12-16, start 22:38 UTC, run ID `74c80cac6a9a`. Load average 3.4 before the run. The Playwright test passed in 3.3 minutes. The runner found no problem. Every workload account took part. The cleanup left no container, network, volume, image tag or folder.

| Measurement | Round | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 9 (14.6) | 200 | 403.5 | 634.2 | 4,937.4 | 0 | Pass |
| Live interval, whole sample (AT-130.1) | 10 | 200 | 406.2 | 625.2 | 4,508.4 | 0 | Pass |
| Save time, every change (AT-130.14) | 10 | 200 | 42.7 | 79.5 | 834.5 | 0 | Pass |
| Normal changes | 10 | 180 | 352.1 | 577.4 | 625.2 | 0 | - |
| During a reconnect (AT-130.7) | 10 | 10 | 3,259.0 | 4,508.4 | 4,508.4 | 0 | - |

- The 10 reconnect changes took 1,583.7 to 4,508.4 ms. All 10 saved inside their reconnect window.
- The workload of the run: 1,271 requests in 201 seconds, 200 writes. The write response p95 of the workload was 67.8 ms.

### 15.4 Verdict
- R-038 reconnect burst: Pass.
- The separate-process stress case keeps all 100 connections. The access check no longer fails closed in it.
- AT-130: Pass for the scoped rerun only. AT-130.11 to AT-130.13 stay open (decision Q3).
- The stress cases give no verdict. Their write response p95 stays over one second.

### 15.5 Round 2: parts bounded by bind parameters
Change (Codex review of `bd4d1f3`):
- The examination builds each part of a set query only when the part runs. It yields to the event loop before each part.
- A part ends at 250 branches or 30,000 bind parameters. The count includes the team IDs of each actor.
- Inside these limits, one examination still makes 11 statements for 2 or for 100 users.

`make measure-live`: run on 2026-12-16, start 23:28 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average 3.5 before the run and 3.6 after it, on 4 CPUs. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 10 | 100 of 100 | 90 of 90 | 396.8 / 1,051.8 / 2,216.5 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,704.0 |
| Spread (verdict) | 10, round 2 | 100 of 100 | 90 of 90 | 427.0 / 1,212.8 / 1,600.9 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 3,278.6 |
| All at once, server process (stress) | 10 | 100 of 100 | 90 of 90 | 1,642.5 / 2,030.0 / 2,054.4 | 100 `disconnected` | none | 0 | 1,301.2 |
| All at once, server process (stress) | 10, round 2 | 100 of 100 | 90 of 90 | 2,107.9 / 2,859.2 / 2,954.4 | 100 `disconnected` | none | 0 | 2,459.9 |
| All at once, separate process (stress) | 10 | 100 of 100 | 90 of 90 | 1,772.9 / 2,199.1 / 2,340.0 | 100 `disconnected` | none | 0 | 1,904.3 |
| All at once, separate process (stress) | 10, round 2 | 100 of 100 | 90 of 90 | 1,923.2 / 2,761.4 / 2,831.8 | 100 `disconnected` | none | 0 | 1,398.6 |

The access check, round 2. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 19.9 / 62.5 / 74.8 | 20.7 | 0 |
| Slow clients | 24, 0 | 21.4 / 42.5 / 78.1 | 10.6 | 0 |
| Stall | 2, 0 | 23.1 / 26.1 / 26.1 | 1.9 | 0 |
| Burst, spread | 10, 0 | 31.4 / 122.6 / 122.6 | 22.9 | 0 |
| Burst, all at once | 10, 0 | 87.8 / 155.2 / 155.2 | 19.0 | 0 |
| Burst, all at once, separate process | 10, 0 | 62.6 / 106.0 / 106.0 | 19.4 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 155.2 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,529 views with no failure. No write got `503`.
- The spread case drew the same first delays as before. The oversized-message and rate checks closed with 1009 and 1008.
- In the spread case, the live connection pool had 64 checkout waits that ended without a connection. No `unavailable` close followed from them. The probe does not name their caller.

What stays open:
- The write response p95 of the spread case was 3,278.6 ms, against 1,704.0 ms in round 10. The tool reports the 1,000 ms threshold, but it does not fail the run for it.
- The examination took at most 155.2 ms, so the access check is not the cause of the slow writes. The host load and the burst load on the request pool are the probable sources. This record does not confirm them.

R-038 check, round 2: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`.

AT-130: no new run. Round 2 changed only how the examination splits its statements. Inside the batch limits it sends the same 11 statements, and its time stayed below 160 ms. The AT-130 result of section 15.3 stays valid.

### 15.6 Round 3: the paced inbox decision
Change (Codex review of `bdcf588`):
- A binary search finds the first change of each inbox. The user and the index of that change name an inbox case.
- Some loops of the examination grow with subscriptions times changes, rows or teams. Each of them yields to the event loop after 20,000 units of work.
- Inside the batch limits, one examination still makes 11 statements for 2 or for 100 users.

`make measure-live`: run on 2026-12-17, start 00:22 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average 1.7 before the run and 1.9 after it, on 4 CPUs. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 10, round 2 | 100 of 100 | 90 of 90 | 427.0 / 1,212.8 / 1,600.9 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 3,278.6 |
| Spread (verdict) | 10, round 3 | 100 of 100 | 90 of 90 | 164.8 / 653.9 / 727.2 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,935.8 |
| All at once, server process (stress) | 10, round 2 | 100 of 100 | 90 of 90 | 2,107.9 / 2,859.2 / 2,954.4 | 100 `disconnected` | none | 0 | 2,459.9 |
| All at once, server process (stress) | 10, round 3 | 100 of 100 | 90 of 90 | 1,799.2 / 2,439.0 / 2,543.3 | 100 `disconnected` | none | 0 | 1,568.7 |
| All at once, separate process (stress) | 10, round 2 | 100 of 100 | 90 of 90 | 1,923.2 / 2,761.4 / 2,831.8 | 100 `disconnected` | none | 0 | 1,398.6 |
| All at once, separate process (stress) | 10, round 3 | 100 of 100 | 90 of 90 | 1,474.5 / 2,027.0 / 2,077.2 | 100 `disconnected` | none | 0 | 1,050.9 |

The access check, round 3. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 19.4 / 52.7 / 73.3 | 10.0 | 0 |
| Slow clients | 24, 0 | 19.0 / 68.3 / 126.5 | 8.3 | 0 |
| Stall | 2, 0 | 21.5 / 25.5 / 25.5 | 2.3 | 0 |
| Burst, spread | 12, 0 | 40.3 / 134.2 / 134.2 | 18.8 | 0 |
| Burst, all at once | 13, 0 | 21.5 / 112.6 / 112.6 | 18.3 | 0 |
| Burst, all at once, separate process | 10, 0 | 22.5 / 75.8 / 75.8 | 12.9 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 134.2 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,161 views with no failure. No write got `503`.
- The spread case drew the same first delays as before. The oversized-message and rate checks closed with 1009 and 1008.
- The live connection pool had no checkout wait that ended without a connection.

What stays open:
- The write response p95 of the spread case was 1,935.8 ms. The tool reports the 1,000 ms threshold, but it does not fail the run for it. The examination took at most 134.2 ms in that case.

R-038 check, round 3: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`.

AT-130: no new run. Round 3 changed only the CPU work of the inbox decision and where it yields. The statements and the examination times stayed the same. The AT-130 result of section 15.3 stays valid.

### 15.7 Round 4: one shared change list
Change (Codex review of `1138993`, David's answer option B):
- Every inbox case shares one change list. A case is an actor and the index of its first change.
- The undo loop of one case yields to the event loop inside the loop. The pacing is best-effort. The controls stay the check before send and the fail-closed timer.

`make measure-live`: run on 2026-12-17, start 06:41 UTC, on a new PostgreSQL 17.12 test container with TLS. Load average 1.2 before the run and 4.2 after it, on 4 CPUs. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 10, round 3 | 100 of 100 | 90 of 90 | 164.8 / 653.9 / 727.2 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,935.8 |
| Spread (verdict) | 10, round 4 | 100 of 100 | 90 of 90 | 285.5 / 410.7 / 454.0 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,112.9 |
| All at once, server process (stress) | 10, round 3 | 100 of 100 | 90 of 90 | 1,799.2 / 2,439.0 / 2,543.3 | 100 `disconnected` | none | 0 | 1,568.7 |
| All at once, server process (stress) | 10, round 4 | 100 of 100 | 90 of 90 | 1,541.8 / 1,961.6 / 2,004.7 | 100 `disconnected` | none | 0 | 2,114.9 |
| All at once, separate process (stress) | 10, round 3 | 100 of 100 | 90 of 90 | 1,474.5 / 2,027.0 / 2,077.2 | 100 `disconnected` | none | 0 | 1,050.9 |
| All at once, separate process (stress) | 10, round 4 | 100 of 100 | 90 of 90 | 2,944.6 / 3,903.5 / 4,529.3 | 100 `disconnected` | none | 0 | 2,173.7 |

The access check, round 4. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 19.8 / 29.3 / 46.2 | 9.9 | 0 |
| Slow clients | 24, 0 | 18.0 / 23.2 / 24.5 | 5.7 | 0 |
| Stall | 2, 0 | 25.1 / 26.3 / 26.3 | 1.6 | 0 |
| Burst, spread | 12, 0 | 39.7 / 143.4 / 143.4 | 19.6 | 0 |
| Burst, all at once | 10, 0 | 50.7 / 97.5 / 97.5 | 34.4 | 0 |
| Burst, all at once, separate process | 9, 0 | 92.6 / 115.0 / 115.0 | 19.5 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 143.4 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,476 views with no failure. No write got `503`.
- The spread case drew the same first delays as before. The oversized-message and rate checks closed with 1009 and 1008.
- In the two stress cases, the live connection pool had 68 and 38 checkout waits that ended without a connection. No `unavailable` close followed from them. The probe does not name their caller.

What stays open:
- The write response p95 was 1,112.9 ms in the spread case and over 2 seconds in the stress cases. The tool does not fail the run for it. The examination took at most 143.4 ms.
- The separate-process stress case took up to 4,529.3 ms to the last `subscribed`. The load average rose to 4.2 during the run.

R-038 check, round 4: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`.

`make measure-at130`: run on 2026-12-17, start 06:36 UTC, run ID `dcf30aa0c533`. Load average 1.3 before the run. The Playwright test passed in 3.3 minutes. The runner found no problem. The cleanup left no container, network, volume, image tag or folder.

| Measurement | Round | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 10 (15.3) | 200 | 406.2 | 625.2 | 4,508.4 | 0 | Pass |
| Live interval, whole sample (AT-130.1) | 10, round 4 | 200 | 407.8 | 811.6 | 4,930.7 | 0 | Pass |
| Save time, every change (AT-130.14) | 10, round 4 | 200 | 42.7 | 106.7 | 822.0 | 0 | Pass |
| Normal changes | 10, round 4 | 180 | 391.2 | 565.8 | 811.6 | 0 | - |
| During a reconnect (AT-130.7) | 10, round 4 | 10 | 2,946.6 | 4,930.7 | 4,930.7 | 0 | - |

- The 10 reconnect changes took 1,097.5 to 4,930.7 ms. All 10 saved inside their reconnect window.
- The workload of the run: 1,264 requests in 200 seconds, 194 writes. The write response p95 of the workload was 52.4 ms.
- The p95 is the largest normal value (811.6 ms), as spec 053 states.

Verdict, round 4:
- R-038 reconnect burst: Pass.
- AT-130: Pass for the scoped rerun only. AT-130.11 to AT-130.13 stay open (decision Q3).

## 16. Round 11: packet 059, the live follow-ups

### 16.1 Change
Spec: `docs/specs/059-live-followups.md`.
- The notification, membership and drain reads of the access examination stream their rows. A server-side cursor fetches at most 500 rows at a time, in the same snapshot.
- The burst tool counts each failed reload once. The child process labels a refused or reset reload `oserror` and an HTTP failure with its status. The label `status` is gone.
- The deadline timer does not change. The close at the absolute expiry without a read waits for a decision of David (spec 059, "Questions for David").

### 16.2 Live workload test (`make measure-live`)
Run on 2026-12-17, start 12:39 UTC, on a new PostgreSQL 17.12 test container with TLS. Other jobs ran on the host. The load average was about 4.7 on 4 CPUs during the run. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 10, round 4 | 100 of 100 | 90 of 90 | 285.5 / 410.7 / 454.0 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 1,112.9 |
| Spread (verdict) | 11 | 100 of 100 | 90 of 90 | 499.1 / 950.1 / 1,256.9 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,349.7 |
| All at once, server process (stress) | 10, round 4 | 100 of 100 | 90 of 90 | 1,541.8 / 1,961.6 / 2,004.7 | 100 `disconnected` | none | 0 | 2,114.9 |
| All at once, server process (stress) | 11 | 100 of 100 | 90 of 90 | 2,168.9 / 2,763.2 / 2,853.6 | 100 `disconnected` | none | 0 | 1,453.4 |
| All at once, separate process (stress) | 10, round 4 | 100 of 100 | 90 of 90 | 2,944.6 / 3,903.5 / 4,529.3 | 100 `disconnected` | none | 0 | 2,173.7 |
| All at once, separate process (stress) | 11 | 100 of 100 | 90 of 90 | 1,883.7 / 2,480.1 / 2,650.9 | 100 `disconnected` | none | 0 | 971.8 |

The access check, round 11. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 30.0 / 106.7 / 138.0 | 31.2 | 0 |
| Slow clients | 24, 0 | 23.7 / 120.1 / 138.1 | 18.6 | 0 |
| Stall | 2, 0 | 30.1 / 32.5 / 32.5 | 3.0 | 0 |
| Burst, spread | 12, 0 | 43.6 / 205.3 / 205.3 | 28.5 | 0 |
| Burst, all at once | 11, 0 | 40.0 / 200.0 / 200.0 | 19.5 | 0 |
| Burst, all at once, separate process | 13, 0 | 74.7 / 198.6 / 198.6 | 17.4 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 205.3 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed in either process. The child process reloaded 1,493 views with no failure, so the new labels did not show.
- The oversized-message and rate checks closed with 1009 and 1008. The stall phase applied every hand-off bound.
- The live connection pool had 53 and 4 checkout waits that ended without a connection, in the spread case and the server-process stress case. No `unavailable` close followed from them.

What stays open:
- Outside the stall phase, the examination p95 was 106.7 to 205.3 ms, higher than in round 4 (97.5 to 143.4 ms in the bursts). The host load was higher too. The run gives no proof that the streamed reads cost or save time at this size: 20 users give few rows.
- The write response p95 was 2,349.7 ms in the spread case. The tool does not fail the run for it.

R-038 check, round 11: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`.

### 16.3 AT-130 (`make measure-at130`, scoped rerun)
Run on 2026-12-17, start 12:45 UTC, run ID `38027e9b7cbd`. Load average about 4.7 before the run, on 4 CPUs. The Playwright test passed in 3.6 minutes. The runner reported no problem, but the AT-130.1 check failed, so the command exited with status 2. The cleanup left no container, network, volume, image tag or folder.

| Measurement | Round | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Result |
|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 10, round 4 | 200 | 407.8 | 811.6 | 4,930.7 | 0 | Pass |
| Live interval, whole sample (AT-130.1) | 11 | 200 | 447.9 | 1,135.7 | 4,979.8 | 0 | Fail |
| Save time, every change (AT-130.14) | 11 | 200 | 44.2 | 151.6 | 826.2 | 0 | Pass |
| Normal changes | 11 | 180 | 388.4 | 697.3 | 1,135.7 | 0 | - |
| During a reconnect (AT-130.7) | 11 | 10 | 2,992.3 | 4,979.8 | 4,979.8 | 0 | - |

- The p95 of the whole sample is the largest normal value, as spec 053 states. That value is 1,135.7 ms, over the 1,000 ms limit.
- That change (`c59`, a move) got its live frame 116 ms after the save answer. From the frame to the paint it took 1,020 ms: the 300 ms window, the column reload and the browser render.
- The next normal values were 830.3, 792.4 and 785.8 ms. The normal p95 was 697.3 ms.
- The 10 reconnect changes took 1,552.5 to 4,979.8 ms. All 10 saved inside their reconnect window.
- The workload of the run: 1,377 requests in 218.9 seconds, 211 writes. The write response p95 of the workload was 86.8 ms.
- Packet 059 changes only the reads of the access examination and the burst tool. Neither is on the path from the save to the paint of a move. The probe does not prove the cause of the slow paint. The host load is a possible cause.

Verdict, round 11:
- R-038 reconnect burst: Pass.
- AT-130: Fail for the scoped rerun, by one normal change of 1,135.7 ms. The run was not repeated, as the brief requires one run. AT-130.11 to AT-130.13 stay open (decision Q3).

## 17. Round 12: packet 059 round 2, the absolute expiry without a read

### 17.1 Change
Spec: `docs/specs/059-live-followups.md`, round 2.
- DEC-49 limits the session-deadline re-read of SES-01 (implementation) item 7 to the idle deadline.
- A live connection closes at the absolute deadline from the admission read, without a read of the live connection pool. The close is never early.
- The burst tool counts a reload that the cleanup cancels only as `unfinished`.

### 17.2 Live workload test (`make measure-live`)
Run on 2026-12-17, start 20:06 UTC, on a new PostgreSQL 17.12 test container with TLS. Other jobs ran on the host. The load average was 3.7 before the run and 4.2 after it, on 4 CPUs. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 11 | 100 of 100 | 90 of 90 | 499.1 / 950.1 / 1,256.9 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,349.7 |
| Spread (verdict) | 12 | 100 of 100 | 90 of 90 | 346.2 / 463.0 / 795.1 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,055.6 |
| All at once, server process (stress) | 11 | 100 of 100 | 90 of 90 | 2,168.9 / 2,763.2 / 2,853.6 | 100 `disconnected` | none | 0 | 1,453.4 |
| All at once, server process (stress) | 12 | 100 of 100 | 90 of 90 | 1,694.1 / 2,198.8 / 2,220.7 | 100 `disconnected` | none | 0 | 1,493.7 |
| All at once, separate process (stress) | 11 | 100 of 100 | 90 of 90 | 1,883.7 / 2,480.1 / 2,650.9 | 100 `disconnected` | none | 0 | 971.8 |
| All at once, separate process (stress) | 12 | 100 of 100 | 90 of 90 | 1,657.2 / 2,855.5 / 2,994.7 | 100 `disconnected` | none | 0 | 2,376.9 |

The access check, round 12. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 20.2 / 28.7 / 128.0 | 18.6 | 0 |
| Slow clients | 24, 0 | 24.3 / 56.0 / 114.6 | 16.2 | 0 |
| Stall | 2, 0 | 18.1 / 22.3 / 22.3 | 2.3 | 0 |
| Burst, spread | 10, 0 | 104.0 / 201.0 / 201.0 | 33.5 | 0 |
| Burst, all at once | 11, 0 | 103.3 / 149.3 / 149.3 | 20.7 | 0 |
| Burst, all at once, separate process | 10, 0 | 86.4 / 228.8 / 228.8 | 21.0 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 228.8 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,623 views with no failure.
- No checkout of the live connection pool ended without a connection in any phase.
- The run lasts minutes, and no session reaches its absolute deadline. So this run does not exercise the new expiry timer. `test_absolute_expiry_closes_with_the_pool_full` covers it.

What stays open:
- The write response p95 was over 2 seconds in the spread case and in the separate-process stress case. The tool does not fail the run for it.

R-038 check, round 12: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`.

### 17.3 AT-130 (`make measure-at130`, second scoped rerun)
The brief of round 2 asks for a run on a quieter host. A script read the 1-minute load average once a minute. It was 3.66 at 20:12 UTC, 2.07 at 20:13 and 1.02 at 20:14 UTC, on 4 CPUs. The run then started at once.

Run on 2026-12-17, start 20:14 UTC, run ID `8e311c0e269f`. The load average was 0.93 at the end. The Playwright test passed in 3.3 minutes. The runner reported no problem and exited with status 0. The cleanup left no container, network, volume, image tag or folder.

| Measurement | Run | Host load at start (1 minute, 4 CPUs) | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Result |
|---|---|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | Round 11, `38027e9b7cbd` | about 4.7 | 200 | 447.9 | 1,135.7 | 4,979.8 | 0 | Fail |
| Live interval, whole sample (AT-130.1) | Round 12, `8e311c0e269f` | 1.02 | 200 | 403.9 | 772.5 | 4,810.1 | 0 | Pass |
| Save time, every change (AT-130.14) | Round 12 | 1.02 | 200 | 42.6 | 134.5 | 821.3 | 0 | Pass |
| Normal changes | Round 12 | 1.02 | 180 | 352.7 | 571.4 | 606.6 | 0 | - |
| During a reconnect (AT-130.7) | Round 12 | 1.02 | 10 | 2,538.5 | 4,810.1 | 4,810.1 | 0 | - |

- The 1,000 ms limit did not change.
- The slowest normal change took 606.6 ms. In round 11 one move took 1,135.7 ms on a host with a load of about 4.7.
- The 10 reconnect changes took 1,573.2 to 4,810.1 ms. All 10 saved inside their reconnect window.
- The workload of the run: 1,272 requests in 197.0 seconds, 226 writes. The write response p95 of the workload was 45.2 ms.
- The two runs differ in the host load. The probe does not prove that the load caused the round 11 Fail. Round 12 shows that the code of this packet passes AT-130 on a quiet host.

Verdict, round 12:
- R-038 reconnect burst: Pass.
- AT-130: Pass for the second scoped rerun (p95 772.5 ms). The first rerun of this packet failed (p95 1,135.7 ms, section 16.3). Both runs stay in this record. AT-130.11 to AT-130.13 stay open (decision Q3).

## 18. Round 13: packet 059 round 3, the scoped close of each stream

### 18.1 Change
Spec: `docs/specs/059-live-followups.md`, round 3.
- Every consumer of a streamed read closes it with `contextlib.aclosing()`. A cancel then closes the server-side cursor in the examination task, before its snapshot ends.
- The `notifies()` loop of the hub closes its generator the same way.

### 18.2 Live workload test (`make measure-live`)
Run on 2026-12-17, start 22:07 UTC, on a new PostgreSQL 17.12 test container with TLS. Other jobs ran on the host. The load average was 4.9 before the run and 4.8 after it, on 4 CPUs. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 12 | 100 of 100 | 90 of 90 | 346.2 / 463.0 / 795.1 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,055.6 |
| Spread (verdict) | 13 | 100 of 100 | 90 of 90 | 285.9 / 391.6 / 541.5 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,380.9 |
| All at once, server process (stress) | 12 | 100 of 100 | 90 of 90 | 1,694.1 / 2,198.8 / 2,220.7 | 100 `disconnected` | none | 0 | 1,493.7 |
| All at once, server process (stress) | 13 | 100 of 100 | 90 of 90 | 2,178.8 / 2,721.8 / 2,768.9 | 100 `disconnected` | none | 0 | 1,687.5 |
| All at once, separate process (stress) | 12 | 100 of 100 | 90 of 90 | 1,657.2 / 2,855.5 / 2,994.7 | 100 `disconnected` | none | 0 | 2,376.9 |
| All at once, separate process (stress) | 13 | 100 of 100 | 90 of 90 | 1,537.9 / 1,979.1 / 2,109.2 | 100 `disconnected` | none | 0 | 2,039.0 |

The access check, round 13. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 20.4 / 64.5 / 163.8 | 13.9 | 0 |
| Slow clients | 24, 0 | 21.1 / 67.5 / 137.2 | 13.5 | 0 |
| Stall | 2, 0 | 22.5 / 29.2 / 29.2 | 10.5 | 0 |
| Burst, spread | 11, 0 | 29.2 / 150.2 / 150.2 | 15.7 | 0 |
| Burst, all at once | 10, 0 | 110.3 / 166.1 / 166.1 | 27.8 | 0 |
| Burst, all at once, separate process | 11, 0 | 106.0 / 156.1 / 156.1 | 19.6 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 166.1 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,620 views with no failure.
- In the spread case, the live connection pool had 53 checkout waits that ended without a connection. No `unavailable` close followed from them.

What stays open:
- The write response p95 was 1,687.5 to 2,380.9 ms in the burst cases, at a host load of about 4.8. The tool does not fail the run for it.

R-038 check, round 13: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`. `make measure-at130` did not run again in this round.

## 19. Round 14: packet 059 round 4, the explicit close of the cursor

### 19.1 Change
Spec: `docs/specs/059-live-followups.md`, round 4.
- `streamed()` closes its `AsyncResult` in a `finally` block. psycopg then sends `CLOSE` for the server-side cursor while the snapshot transaction is still open.

### 19.2 Live workload test (`make measure-live`)
Run on 2026-12-17, start 23:04 UTC, on a new PostgreSQL 17.12 test container with TLS. Other jobs ran on the host. The load average was 4.5 before the run and 4.6 after it, on 4 CPUs. The tool exited with status 0 and reported no problem.

| Case | Round | Reconnected | Subscribed | Time to last `subscribed` p50 / p95 / max (ms) | Closures | Sources of `unavailable` | Failed reloads | Write response p95 (ms) |
|---|---|---|---|---|---|---|---|---|
| Spread (verdict) | 13 | 100 of 100 | 90 of 90 | 285.9 / 391.6 / 541.5 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,380.9 |
| Spread (verdict) | 14 | 100 of 100 | 90 of 90 | 501.8 / 2,348.3 / 2,994.9 | 102 `disconnected`, 2 `rate_limit` | none | 0 | 2,806.3 |
| All at once, server process (stress) | 13 | 100 of 100 | 90 of 90 | 2,178.8 / 2,721.8 / 2,768.9 | 100 `disconnected` | none | 0 | 1,687.5 |
| All at once, server process (stress) | 14 | 100 of 100 | 90 of 90 | 3,123.2 / 3,701.0 / 3,804.2 | 100 `disconnected` | none | 0 | 3,124.6 |
| All at once, separate process (stress) | 13 | 100 of 100 | 90 of 90 | 1,537.9 / 1,979.1 / 2,109.2 | 100 `disconnected` | none | 0 | 2,039.0 |
| All at once, separate process (stress) | 14 | 100 of 100 | 90 of 90 | 1,586.5 / 1,976.1 / 2,148.7 | 100 `disconnected` | none | 0 | 1,979.7 |

The access check, round 14. Each examination covers 20 users:

| Phase | Examinations, unfinished | Examination p50 / p95 / max (ms) | Live check pool wait max (ms) | Fail-closed |
|---|---|---|---|---|
| Steady | 48, 0 | 23.4 / 87.2 / 138.6 | 109.9 | 0 |
| Slow clients | 24, 0 | 23.5 / 44.7 / 66.3 | 16.5 | 0 |
| Stall | 2, 0 | 26.7 / 29.0 / 29.0 | 1.9 | 0 |
| Burst, spread | 11, 0 | 56.7 / 278.2 / 278.2 | 47.4 | 0 |
| Burst, all at once | 9, 0 | 177.0 / 237.7 / 237.7 | 178.6 | 0 |
| Burst, all at once, separate process | 13, 0 | 28.4 / 134.6 / 134.6 | 15.3 | 0 |

What the probes confirm:
- No phase had a fail-closed moment. The slowest examination took 278.2 ms, against its 2-second bound.
- The whole run had no `unavailable` closure: 342 `disconnected`, 2 `rate_limit` and 1 `slow_client` (the stall phase).
- Every burst case reconnected 100 of 100 clients and subscribed 90 of 90. No view reload failed. The child process reloaded 1,484 views with no failure.
- In the spread case, the live connection pool had 55 checkout waits that ended without a connection. No `unavailable` close followed from them.

What stays open:
- The spread case took up to 2,994.9 ms to the last `subscribed`, against 541.5 ms in round 13. The write response p95 was 1,979.7 to 3,124.6 ms in the burst cases. The host load was about 4.5. The tool does not fail the run for these times.

R-038 check, round 14: Pass. 100 of 100 clients reconnected and stayed open. 90 of 90 clients with a topic subscribed. No `unavailable` closure, no failed reload and no write with `503`. `make measure-at130` did not run again in this round.

## 20. Round 15: the quiet-host AT-130 run of DEC-50.18

### 20.1 Why this run
DEC-50.18 answers section 8, item 13, of `docs/reviews/increment-2-acceptance.md`:
- A: repeat the AT-130 run on a quiet host, and record that run as the acceptance evidence.
- B: a fix packet follows only if a run on a quiet host also fails.
- AT-130.1 stays Fail until the quiet-host run passes.

Hermes ran `make measure-at130` on pvectaidev with no other job running. Packet 098 copies the numbers from the result files. It does not run AT-130 again. The result files are in the checkout of David, `e2e/test-results/<run ID>/at130-result.json`.

### 20.2 First quiet-host run: invalid sample
Run on 2026-12-22, start 23:02 UTC, on `85bf841` (merge of PR #138, packet 087). Run ID `bf4f2c972f90`.
- The runner reported one problem: "a delayed-response change did not paint before its acknowledgement".
- So the sample is invalid, and the run has no verdict (`fail-invalid-sample`). The result file gives `pass` as null.
- The numbers have no verdict. The whole sample: 200 changes, p50 585.4 ms, p95 989.4 ms, maximum 5,146.7 ms, 0 misses. Without the 10 reconnects: p95 795.8 ms.
- The cause: a delayed move painted only after the acknowledgement. Packet 091 (PR #155, board paint speed) fixed the paint path.

### 20.3 Second quiet-host run: pass
Run on 2026-12-23, start 23:01 UTC, on `c9395f6` (merge of PR #159, packet 096). Run ID `2570a4ac191e`. No other job ran on the host. The Playwright status was 0, and the runner reported no problem.

| Measurement | n | p50 (ms) | p95 (ms) | Maximum (ms) | Misses | Result |
|---|---|---|---|---|---|---|
| Live interval, whole sample (AT-130.1) | 200 | 348.9 | 618.7 | 5,261.5 | 0 | Pass |
| Live interval, without the 10 planned reconnects | 190 | 345.9 | 524.5 | 618.7 | 0 | - |
| Normal changes | 180 | 346.8 | 524.5 | 618.7 | 0 | - |
| During a reconnect (AT-130.7) | 10 | 2,609.0 | 5,261.5 | 5,261.5 | 0 | - |
| Delayed request (AT-130.10) | 6 | 329.4 | 457.3 | 457.3 | 0 | - |
| Delayed response (AT-130.5) | 4 | 0.0 | 0.0 | 0.0 | 0 | - |
| Save time, every change (AT-130.14) | 200 | 42.2 | 108.7 | 812.6 | 0 | Pass |

- Completeness (AT-130.8): 200 changes saved, 200 in the sample, none missing, no write refused.
- The sample: 70 moves and 30 reorders on the project board, and 100 title edits on the task page.
- The 10 planned reconnect changes all saved inside their reconnect window.
- The 4 delayed-response changes painted before their acknowledgement, so they count as 0 ms.
- The workload: 1,250 requests in 196.8 seconds, 202 writes. The write response p95 of the workload was 43.0 ms.
- The server outbox lock waits: 316 waits, maximum 2.0 ms.
- Exports did not run. Exports come in Increment 6 (DEC-47.5).

### 20.4 The run commit and the acceptance commit
The Increment 2 acceptance commit is `66f6ed9` (merge of PR #160, packet 097). `git diff --stat c9395f6 66f6ed9` lists the 29 files of packet 097 only, the board custom field filters and the sort API.
- No file under `web/src/`, `e2e/` or `api/src/pm/live/` changes. So the browser paint path and the live hub do not change.
- Packet 097 changes the board read service. With no custom field filter and no custom field sort, `resolve_fields()` returns at once, with no query. The measurement uses neither.

### 20.5 Verdict
- AT-130.1: Pass on a quiet host. The p95 of the whole sample is 618.7 ms, against the 1,000 ms limit.
- Fix packet B of DEC-50.18 is not needed.
- `docs/reviews/increment-2-catalogue-run.md` cites this run for AT-130.1 to AT-130.10 and AT-130.14.
