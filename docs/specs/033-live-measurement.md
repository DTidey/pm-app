# Live acceptance measurement

**Spec file:** `docs/specs/033-live-measurement.md`  
**Spec slug:** live-measurement  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-15

## Problem statement
- Spec 025, "Build plan", section 033, plans the last live packet. It measures the live path of Increment 2 before the live-update acceptance.
- The section reads (quoted):
  - "Scope:
    - AT-130 at the AT-32 workload, with an export running when exports exist, and with reconnects
    - the outbox lock wait on the central PostgreSQL 17 instance at the FIX-02 workload (C, DEC-37.10)
    - the live workload test of ARCHITECTURE.md 6.8 (R-038), with slow clients and a reconnect burst
    - the access-change wait at the real workload (C, DEC-37.15)
    - P (AT-31, UX-01): the manual keyboard, pointer and screen-reader sessions with live updates from another user. They examine the announcements during a drag and during an edit. The record goes in `docs/reviews/`."
  - "Output: a record in `docs/reviews/`. No production code, unless a finding needs a fix packet."
  - "AT: AT-130 (Increment 2 part), AT-31 (the live part)."
  - "Depends on: 029, 030 and 032."
- DEC-47.7 adds the Increment 2 part of the UX-01 checklist (AT-136) to the same record. DEC-47.9 gives the FIX-02 generator (packet 046). DEC-47.14 makes this packet the last measurement.
- Today no tool measures these values. No record holds them.
- Goal: test-only measurement tools, one run of each tool, and the record `docs/reviews/live-acceptance-measurement.md`. The record also holds a manual section that David fills in.
- Expected outcome:
  - every automated number of this packet, with its environment and its pass or fail against its threshold
  - a map of the 20 catalogue cases of packet 033 to a measurement or a manual record item
  - the manual items, ready to run, with empty result fields.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Live update delivery row | C | 04-non-functional-and-operations.md, section 5 | Measures the metric in two browsers: the start, the end, the 95th percentile, misses, paints before the acknowledgement and delayed saves |
| Write response row | C | 04-non-functional-and-operations.md, section 5 | Records the save time of each measured change against the one-second target, apart from the live interval |
| Representative workload row (FIX-02) | C / P | 04-non-functional-and-operations.md, section 5 | Uses the FIX-02 data of packet 046 and 30 workload accounts. The definition of an active user stays P. This packet states its own workload assumption |
| RT-01 | C | 01-work-management.md | Measures the delivery time of project board and task detail changes |
| RT-07 | C | 01-work-management.md | Measures changes made while a client reconnects |
| UX-01 | C / P | 01-work-management.md, section 12 | The manual record items for the checklist and the live accessibility sessions. No marker changes |
| N-011 | C | 06-delivery-and-acceptance.md, AT-130 | A paint before the acknowledgement counts as 0 ms. A delayed save does not shorten the interval |
| DEC-11 | C | 07-decision-register.md | The write response target and the AT-31 journeys |
| DEC-17 | C | 07-decision-register.md | Live delivery within about one second |
| DEC-37.3 | C | 07-decision-register.md | The live-update metric is C. This packet applies it as written |
| DEC-37.10 | C | 07-decision-register.md | Measures the outbox lock wait at the FIX-02 workload. A p95 of more than 50 ms (P) starts a review |
| DEC-37.15 | C | 07-decision-register.md | Measures the access-change wait at the workload. No value of a long wait is decided |
| DEC-45.12 | C | 07-decision-register.md | Runs the slow-client and reconnect-burst phases against the P start values. The values stay P |
| DEC-47.5 | C | 07-decision-register.md | Exports do not exist. The "with an export running" part runs in Increment 6. The record says so |
| DEC-47.7 | C | 07-decision-register.md | The manual section holds the AT-31 Increment 2 part and the AT-136 checklist part |
| DEC-47.9 | C | 07-decision-register.md | Uses the FIX-02 generator of packet 046 |
| DEC-47.12 | C | 07-decision-register.md | The slow-client phase examines the hand-off bounds again. The behaviour stays a P detail |
| DEC-47.14 | C | 07-decision-register.md | This packet is the last measurement |
| PM-129 A | C | Decision of David Tidey, 2026-12-15 (round 2) | The measurements run on a throwaway PostgreSQL 17.12 test container with TLS, as in the ADR-0008 spike. The central-instance run stays open until that instance exists (OI-12, OI-13). Not a blocker |
| R-038 | P | ARCHITECTURE.md, sections 6.8 and 16.1 | The live workload test: slow clients and a reconnect burst |
| AT-130 | C | 06-delivery-and-acceptance.md, section 5.14 | AT-130.1 to AT-130.10 and AT-130.14 (Increment 2 part) |
| AT-32 | C / P | 06-delivery-and-acceptance.md, section 5.6 | The workload of the AT-130 run. AT-32 itself is final in Increment 7 and is not run here |
| AT-31 | C / P | 06-delivery-and-acceptance.md, section 5.6 | AT-31.1, AT-31.2, AT-31.4 and AT-31.7 as manual record items |
| AT-136 | C / P | 06-delivery-and-acceptance.md, section 5.14 | AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29 as manual record items |

Requirement text that this packet applies (quoted):
- Live update delivery row (C, DEC-37.3): "The pass value is the 95th percentile, at most one second. The start is the saved acknowledgement in the acting browser. The end is the visible update in the other browser."
- The same row: "A change that never appears counts as a miss of more than one second. ... A paint before the saved acknowledgement counts as 0 ms. A delayed save does not shorten the interval."
- The same row: "Component timings, such as commit to send, are diagnostics only (section 5.2)."
- AT-130 (C, DEC-47.5): "the part 'with an export running' runs in Increment 6, when exports exist."
- DEC-37.10 (C): "before the Increment 2 live-update acceptance, measure the outbox lock wait again on the central PostgreSQL 17 instance at the FIX-02 workload. If that p95 is more than 50 ms, per-stream ordering gets a review then. The 50 ms value stays P."
- DEC-37.15 (C): "The live workload test (R-038) measures the wait of an access change at the real workload ... Not decided: the value of a long wait."

AT mapping: the 20 catalogue cases of packet 033 (`docs/acceptance/increment-2-catalogue.md`). The table in "Acceptance criteria" maps each case. The test plan maps each AC to its test or measurement.

## Scope
In scope:
- The API workload tool `api/tests/measure/`. It runs the application in-process against a throwaway PostgreSQL database. It measures:
  - the outbox lock wait at the FIX-02 workload (DEC-37.10)
  - the live workload test (R-038): a steady phase, a slow-client phase and a reconnect-burst phase
  - the access-change wait in each phase (DEC-37.15).
- The AT-130 browser tool: `e2e/run_measure.py`, the workload driver of the measure package, and the Playwright spec `e2e/tests/measure/at130.spec.ts`. It runs on a throwaway e2e stack that holds the FIX-02 data.
- The pure rules of the measurement (percentile, miss, 0 ms, sample completeness) in `api/tests/measure/stats.py`, with fast unit tests in `make test`.
- Two make targets, `measure-live` and `measure-at130`. Neither `make test` nor `make e2e-dev` runs them.
- `CLAUDE.md`, "Commands", names the two targets. `tests/test_repo_config.py` adds them to its list of targets.
- The record `docs/reviews/live-acceptance-measurement.md`, with the manual section.
- `README.md`, `CHANGELOG.md`, the log, the test plan and the PR draft.

Out of scope / non-goals:
- Production code changes. A failed threshold or a fault is recorded. It goes to "Questions for David" with a proposed fix packet.
- AT-130.11 to AT-130.13. They wait for the pending decision Q3. The record lists them as open.
- Team boards and comments (Increment 3). Exports (Increment 6, DEC-47.5). The WCAG evaluation and the AT-31 screen sizes (Increment 7, DEC-47.7).
- The run on the central PostgreSQL 17 instance. The tools accept its URL, but this packet runs only on throwaway databases. The record marks the central instance as not run yet.
- Decision PM-129 A (David Tidey, 2026-12-15): the outbox lock wait (DEC-37.10) and the other measurements run on a throwaway PostgreSQL 17.12 test container.
  The container uses TLS, as in the ADR-0008 spike. The central-instance run stays open until the central PostgreSQL 17 instance of the organisation exists (OI-12, OI-13). This is not a blocker.
- A connection to `pm_app_dev` or to any database on the shared PostgreSQL server.
- New dependencies, migrations, and edits of `docs/requirements/`, `docs/ARCHITECTURE.md`, the ADRs, other specs and `.github/`.
- A run of the manual items. Only David runs them.

## Assumptions
- Active user (P, 00-overview glossary): this packet uses its own value. David confirmed the value on 2026-12-16:
  - each of the 30 workload accounts does one request every 5 seconds on average, with a random think time from 2.5 to 7.5 seconds
  - Contributors: 70% reads (project list, board, column page, task detail, My tasks, search) and 30% writes (move, reorder, title edit)
  - Portfolio viewers: reads only (project list, project detail, search).
- The workload accounts are the stable list of packet 046: Contributors `fix02-user-0006` to `fix02-user-0025` and Portfolio viewers `fix02-user-0056` to `fix02-user-0065`.
- The tools give the workload accounts sessions directly in the database, with the token rules of `pm.auth.tokens`. No account signs in through an issuer. The FIX-02 subjects are synthetic and no issuer knows them.
- AT-130 sample mix (New, this packet). The documents fix no shares. The record states them:
  - 100 project board changes: 60 moves, 30 reorders, 5 moves during a reconnect, 3 moves with a delayed request, 2 moves with a delayed response
  - 100 task detail changes: 90 title edits, 5 edits during a reconnect, 3 edits with a delayed request, 2 edits with a delayed response.
  - So 5% of the sample are changes during a client reconnect. David confirmed the value on 2026-12-16.
- The acting browser A sends each write with `fetch` in its application page, as `e2e/tests/live-board.spec.ts` does. The saved acknowledgement is the moment the successful write response reaches the page of A.
- The paint is the first animation frame in browser B after its document shows the change. Both pages read the same clock: `performance.timeOrigin + performance.now()`.
- Round 2 (finding 1): A changes only reserved cards, the first 120 cards of the To Do column of the largest board. The workload never writes a reserved card and never reorders the largest board. So no workload change can show as the change of A.
- Round 2 (finding 1): each paint check is true only for its own change. A move goes to the top of In Progress, and the card must show there and not in To Do. A reorder goes to the top of To Do, and the card must be first. A title edit must show the exact title.
- Round 2 (finding 2): a reconnect change counts only when A saves after the socket of B closed. The save must also end before the new `subscribed`.
- Round 2 (finding 5): the live clients of the API tool reload like the web client (`web/src/useLiveBoard.ts`, `web/src/useLiveTask.ts`). After each `subscribed`, the whole view loads. An event frame opens a 300 ms window. At its end, each named column reloads once, or the task reloads once.

## Proposed behavior / API
### Public interface
- `api/tests/measure/` (new, test-only, not collected by pytest):
  - `stats.py`: `percentile()` (nearest rank), `Summary`, `live_interval()` (the N-011 rules), `sample_complete()` (AT-130.8). Standard library only.
  - `workload.py`: the AT-32 workload driver with a pluggable `Transport`. Standard library only, so the e2e runner can use it.
  - `database.py`: the throwaway database. A PostgreSQL 17.12 test container with TLS, migrated and loaded with FIX-02, or a given runtime URL. It refuses `pm_app_dev`.
  - `probes.py`: test-only wrappers that time the outbox lock wait and the `disclosure_revision` lock of each protected write. They wrap the existing functions in process. They change no file in `api/src/`.
  - `clients.py`: live clients (normal, slow and burst) with the `websockets` library.
  - `phases.py`: the steady, slow-client, controlled-stall and reconnect-burst phases, and the access changes.
  - Round 2: `probes.py` also keeps failed lock attempts, and the frames, bytes, time and outcome of each hand-off.
  - `__main__.py`: the CLI.
- `e2e/run_measure.py` (new): starts a throwaway e2e stack with the functions of `e2e/run_e2e.py`, loads FIX-02, gives sessions, runs the workload and Playwright, then cleans up.
- `e2e/tests/measure/at130.spec.ts` (new) and a Playwright project `at130` that exists only when `PM_E2E_MEASURE=at130`. The project keeps no trace and no screenshot. No project of the configuration records a video (round 2, finding 8).
- `e2e/tests/measure/predicates.mjs` (new, round 2): the paint checks as pure functions.
- `docs/reviews/live-acceptance-measurement/at130-sample.json` (round 2): one row for each change of the recorded run. `live-result.json`: the API result.

### CLI
```
make measure-live    # PYTHONPATH=api/src:api/tests python -m measure live [options]
make measure-at130   # python e2e/run_measure.py
```
- `python -m measure live [--database-url URL] [--steady S] [--slow S] [--burst-connections N] [--slow-clients N] [--seed N] [--out FILE]`
  - Without `--database-url`, the tool starts a PostgreSQL 17.12 test container with TLS, migrates it and loads FIX-02 at full size.
  - With `--database-url`, the URL is the runtime role of a throwaway database at the Alembic head, already loaded with `fixture-scale`. The tool refuses `pm_app_dev`. Round 3: the URL must name its database in the path, and the name must be `pm_measure` or `pm_measure_<suffix>`. The database must hold FIX-02 at full size. The recipes start with `@`. The output of both tools masks the password of a URL. The saved stack logs are not masked.
- `python e2e/run_measure.py [--changes-per-kind N]`. It uses the same isolation rules as `make e2e-dev`.
- Each tool writes a JSON result and prints a text summary.

### Measurements and thresholds

| Measurement | Value | Threshold | Basis |
|---|---|---|---|
| AT-130 live interval | p95 of the whole sample | at most 1,000 ms: pass, else fail | C, live update delivery row |
| AT-130 save time | p95 of the save times | at most 1,000 ms: pass, else fail | C, write response row |
| AT-130 components | acknowledgement to frame, frame to paint | none, diagnostics only | C, live update delivery row |
| Outbox lock wait | the raw p95 for each phase, and every failed attempt | more than 50 ms starts a review. A phase with no lock wait is "not measured" and fails the run | C, DEC-37.10. The 50 ms value is P |
| Access-change wait | p50, p95 and maximum for each phase | none decided | C, DEC-37.15 |
| R-038 slow clients, representative phase | the closures of each reason, and the workload numbers of the phase | none. The record states what happened | P, ARCHITECTURE.md 6.8 |
| Hand-off batch budget at a controlled stall | the frames and bytes of each transaction | at most 50 frames and at most 256 KiB for more than one frame. One larger frame goes alone. A bound that does not apply is a fault | P, DEC-45.12, DEC-47.12 |
| Hand-off send deadline at a controlled stall | the time of the stalled hand-off, and the close reason, of the stalled connection only | the hand-off of that connection stalls for 1 to 1.5 seconds, and the connection closes as `slow_client` within 1.5 seconds of its start. Else a fault | P, DEC-45.12 |
| R-038 reconnect burst | time from the start of each new connection with a topic to its last `subscribed`, and the closures. Round 3: a connection with no topic is not counted | every connection reconnects. No connection closes as `unavailable`. No `503` from a write | P, ARCHITECTURE.md 6.8, AC-27 rule 18 |
| R-038 incoming limits | oversized and too-frequent client messages | each such connection closes with its code: 1009 for an oversized message, 1008 for too many messages | P, ARCHITECTURE.md 6.8 |

### Error handling
- A refused database (name `pm_app_dev`, no FIX-02 data) stops the tool with exit status 1 before any write.
- A failed step of `e2e/run_measure.py` stops the run. The cleanup still runs, as in `make e2e-dev`.
- A write of browser A that the server refuses is not a change. The tool records it apart and tries again. Three refusals for one step fail the run.
- Round 2 (finding 3): the AT-130 runner gives no verdict for an empty or incomplete sample. It fails the run in these cases:
  - the test was skipped or failed
  - a planned change type or mode is missing
  - the saved changes and the sample entries do not match one to one
  - a delayed response did not paint first
  - a reconnect change saved outside its window.
- Round 2: the API tool exits with status 1 in these cases:
  - a phase has no lock wait, or a subscription gets `error`
  - a hand-off bound does not apply
  - a burst connection does not reconnect, or a connection closes as `unavailable`.

## Acceptance criteria
- AC1: The AT-130 tool measures two browsers, A and B, on the throwaway e2e stack with the FIX-02 data, while the AT-32 workload runs. A and B are two workload Contributors on the largest board (AT-130.1 setup).
- AC2: The sample holds project board changes (moves and reorders) and task detail changes (title edits) (AT-130.2, AT-130.3).
- AC3: Each interval runs from the saved acknowledgement in A to the paint in B (AT-130.9).
- AC4: A change that B does not paint within 10 seconds counts as a miss over one second (AT-130.4).
- AC5: A paint before the acknowledgement counts as 0 ms (AT-130.5). The run holds changes with a delayed response, so this case occurs.
- AC6: A delayed save does not shorten the interval. The run holds changes with a delayed request. The interval never starts before the acknowledgement (AT-130.10).
- AC7: The sample holds changes made while B reconnects (AT-130.7).
- AC8: Every change that A saved is in the sample, as a paint or a miss (AT-130.8).
- AC9: The record shows the save time of each change against the write response target, apart from the live interval (AT-130.14).
- AC10: The record shows component timings as diagnostics only (AT-130.6).
- AC11: The tool applies the p95 threshold of one second once to the whole sample (AT-130.1). The record states that exports do not exist yet (DEC-47.5).
- AC12: The API tool measures the outbox lock wait at the FIX-02 workload and reports its p95 against the 50 ms review trigger (DEC-37.10).
- AC13: The API tool runs the live workload test with slow clients and a reconnect burst (R-038). It measures the access-change wait in each phase (DEC-37.15).
- AC14: Every measurement runs on a throwaway database. The tools take the database URL as a parameter. They refuse `pm_app_dev`. The record states the environment of each number and marks the central instance as not run yet.
- AC15: The record `docs/reviews/live-acceptance-measurement.md` holds the method, the environment, every number with its pass or fail, and the map of the 20 catalogue cases. It lists AT-130.11 to AT-130.13 as open (Q3).
- AC16: The record has a manual section for AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1, AT-136.8, AT-136.9, AT-136.10 and AT-136.29. Each item has steps, the expected result and empty "Result", "Evidence" and "Date" fields. No item is marked as run.
- AC17: The measurement code is test-only. `make test` and `make e2e-dev` do not run the measurements. `make test` runs the fast unit tests of the rules. No file under `api/src/`, `web/src/` or `deploy/` changes.
- AC18: The API tool runs a controlled stall. The record states whether each hand-off bound applied, with the close reason and the time. The bounds are 50 frames, 256 KiB and the 1-second send deadline (DEC-45.12), and one larger frame alone (DEC-47.12).
- AC19: The AT-130 runner refuses a verdict for an empty, skipped or incomplete sample. Its result keeps one row for each change with no credential. A copy of the rows of the recorded run is next to the record.

Catalogue map (20 cases):

| Case | AC | Evidence |
|---|---|---|
| AT-130.1 | AC1, AC11 | AT-130 run, whole-sample p95 |
| AT-130.2 | AC2 | AT-130 run, board changes |
| AT-130.3 | AC2 | AT-130 run, task detail changes |
| AT-130.4 | AC4 | `live_interval()` rule and the run count of misses |
| AT-130.5 | AC5 | `live_interval()` rule and the delayed-response changes |
| AT-130.6 | AC10 | AT-130 run, diagnostics table |
| AT-130.7 | AC7 | AT-130 run, reconnect changes |
| AT-130.8 | AC8 | `sample_complete()` and the run counts |
| AT-130.9 | AC3 | AT-130 run, interval definition |
| AT-130.10 | AC6 | `live_interval()` rule and the delayed-request changes |
| AT-130.14 | AC9 | AT-130 run, save times |
| AT-31.1 | AC16 | Manual item M1 |
| AT-31.2 | AC16 | Manual item M2 |
| AT-31.4 | AC16 | Manual item M3 |
| AT-31.7 | AC16 | Manual item M4 |
| AT-136.1 | AC16 | Manual item M5 |
| AT-136.8 | AC16 | Manual item M6 |
| AT-136.9 | AC16 | Manual item M7 |
| AT-136.10 | AC16 | Manual item M8 |
| AT-136.29 | AC16 | Manual item M9 |

## Security considerations
- Auth/authz impact: none in production. The tools write session rows for synthetic FIX-02 accounts in throwaway databases only. They use the token rules of `pm.auth.tokens`. No route, policy or session rule changes.
- Input handling or injection risk: the tools build SQL from fixed text and generated hexadecimal values only. They pass the account subjects through a fixed pattern check.
- Secrets or credential handling: session tokens and database passwords are new for each run. They stay in the run folder (mode 700) or in process memory. The JSON result and the record hold no token, no cookie and no password.
- Data exposure or privacy impact: synthetic data only (FIX-01 method, FIX-03).
- File system access impact: the e2e tool uses the run folder and `e2e/test-results/<run id>/`, as `make e2e-dev` does.
- Network or external service impact: local loopback, the run's own Compose network and the local test container only. The tools refuse `pm_app_dev`. No tool connects to the shared PostgreSQL server.
- Dependency or supply-chain impact: none. The tools use the locked packages only.
- Security notes for reviewers/testers: the certificate check stays on in every client. The e2e tool keeps every isolation rule of `make e2e-dev`.

## Edge cases
- A workload write and a write of A change the same task. A gets `409`. The change does not count. A picks another card.
- A workload reorder puts another card first in the column. The reorder predicate in B checks that the card moved up, not that it is first.
- B paints before the acknowledgement of A. The interval is 0 ms.
- B never paints. The interval is a miss. The percentile treats a miss as more than every measured value.
- A slow client of the AT-32 workload gets few small frames. Its socket buffers can take them all, so its send does not stall. The test records this. The stalled-send bound itself has the proof of packet 027 (`api/tests/test_live_backpressure.py`).
- The reconnect backoff starts at 1 second (P, ARCHITECTURE.md 6.8). A change during a reconnect therefore takes about one second or more. The record shows this and the effect of the reconnect share on the p95.

## Test guidance
- AC1-AC11 -> the AT-130 run (`make measure-at130`), `api/tests/test_measure_stats.py`, `tests/test_e2e_measure.py`
- AC12, AC13 -> the API run (`make measure-live`), `api/tests/test_measure_workload.py`
- AC14 -> `api/tests/test_measure_workload.py::test_refuses_dev_database`, `tests/test_e2e_measure.py`
- AC15, AC16 -> `tests/test_live_measurement_record.py`
- AC17 -> `tests/test_e2e_measure.py::test_measure_not_in_make_test_or_e2e`, `tests/test_e2e_measure.py::test_at130_project_keeps_no_trace`, `git diff --stat main -- api/src web/src deploy`
- AC18 -> the API run, `api/tests/test_measure_live_tool.py` (the stall report cases)
- AC19 -> `tests/test_e2e_measure.py` (the round 2 validation and row cases), `test_committed_sample_rows`

## Decision log
- 2026-12-15: A acts with `fetch` in its page, not with the board buttons. The board shows its saved notice only after its own reload (KX-08). That reload time moves the start of the interval.
- 2026-12-15: Sessions come from the database, not from Dex. The FIX-02 subjects are synthetic, and Dex knows only four users.
- 2026-12-15: The API tool calls the application in process for HTTP and through a real Uvicorn socket for the live connections. This needs no new HTTP client dependency.
- 2026-12-15: The probes wrap existing functions in the tool process only. The production code keeps its count-and-maximum summary line.
- 2026-12-15, round 2: the Codex review of tip 25aaa21 asked for 11 fixes. The test plan and the PR draft list them. AC18 and AC19 are new.
- 2026-12-15, round 2: decision PM-129 A of David. The measurements run on a throwaway PostgreSQL 17.12 test container with TLS. The central-instance run stays open.
- 2026-12-15, round 2: the reconnect burst failed with the reloads of the web client. This packet records it and asks David. It changes no production code.
- 2026-12-16, round 3: the Codex review of tip fee117b asked for 11 fixes in the tools and the record. The test plan and the PR draft list them.
- 2026-12-16, round 3: decision PM-131 B of David. A separate packet after 033 spreads the reconnects of the web client over a longer random delay, then repeats the burst. The burst result of packet 033 stays a recorded Fail.
- 2026-12-16, round 4 (decision PM-133 B): the last, narrow round. The test plan and the PR draft list its fixes. The AT-130 runner also takes `--database-url` with the shared guard.
