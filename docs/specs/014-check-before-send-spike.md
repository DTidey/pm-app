# Prove the check before send in a spike

**Spec file:** `docs/specs/014-check-before-send-spike.md`  
**Spec slug:** check-before-send-spike  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-05

## Problem statement
- Problem: ARCHITECTURE.md 6.3 defines the "check before send" (C, DEC-29.3). Each connection has one writer task. Immediately before the writer hands a frame to the socket, it checks the recipient against committed access state. The check holds the `disclosure_revision` row `FOR SHARE` until the hand-off. No code or test shows yet that this design works.
- Why it matters:
  - ARCHITECTURE.md 16 (C, DEC-30.1) places "the check before send" in the work that must finish before GATE-I2.
  - Two High findings wait for this evidence: R-003 (no defined release boundary at revocation) and N-001 (observed revision is not committed revision). `docs/reviews/gate-i2-evidence.md` records both as "Decision present, evidence missing".
  - The approver decided on 2026-12-05 to build this proof now.
- Goal: show, under real concurrency on PostgreSQL 17, whether the design stops every frame for a recipient whose revocation committed before the check. Show both orders:
  - The revocation commits first. The check sees it and drops the frame.
  - The check holds the row first. The revocation waits until the hand-off. That frame arrives (the accepted boundary, C).
- Affected area:
  - spike code in `spikes/adr-0008/spike0008/`: a new writer module and a new entitlement module, next to the packet 010 outbox, relay and hub
  - a new test module `spikes/adr-0008/tests/test_v11_check_before_send.py` ("point 11") and a small change to the spike `conftest.py` summary
  - `Makefile`: a new target `spike-0008-v11`
  - the default tests that describe the spike layout: `tests/test_spike_isolation.py` and `tests/test_repo_config.py`
  - a new results record `docs/reviews/check-before-send-spike.md`, `spikes/adr-0008/README.md`, `CHANGELOG.md` and `log/changelog-2026-12-05.md`.
- Expected outcome:
  - `make spike-0008-v11` runs cases a-g of point 11 alone. `make spike-0008` runs them with the packet 010 points.
  - `docs/reviews/check-before-send-spike.md` gives one result for each case: "Pass", "Fail", "Partial" or "Not run", with the numbers, the test and the limits of the evidence.
  - `make test` and CI do not run the spike tests.
- Point 11 is not an ADR-0008 validation point. It serves ARCHITECTURE.md 6.3. It is a spike, not the production live hub. Increment 2 builds the live hub.

## Requirements covered

The packet gives evidence for these IDs. It implements no production behaviour.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-29.3 | C | 07-decision-register.md | Evidence: the check against committed access state immediately before the hand-off, and the accepted boundary (cases a, b, c and d) |
| AC-27 | C / P | 03-access-control.md, section 2.5 | Evidence for rule 5: the check before hand-off, with no grace period. Evidence for rule 18: no frame under the old authority after the commit, and closure as the second control. Evidence for rule 24: the accepted boundary. Rule 20 (another valid route keeps the frames) as an adversarial case. The 5-second closure value stays P (case g) |
| AT-102 | C / P | 03-access-control.md, section 5 | Not run. The spike serves the later acceptance test. Its three revocation points map to cases b, d and g. AT-102 runs in Increment 2 against the real live hub |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The writer takes the `disclosure_revision` row `FOR SHARE` as step 1 of the lock order. The access change stand-in takes it with `UPDATE` first, and the outbox lock last |
| DEC-30.1 | C | 07-decision-register.md | Foundation evidence for R-003 and N-001 before GATE-I2. The approver records any status change |
| DEC-30.2 | C | 07-decision-register.md | Case g: the `access.changed` event reaches the hub through the packet 010 relay and PostgreSQL `LISTEN/NOTIFY` |
| DEC-31.5 | C | 07-decision-register.md | The spike runs on PostgreSQL 17 in testcontainers, with TLS |
| POL-01 | C | ARCHITECTURE.md 4.5 | The entitlement check calls the real `pm` code read-only: `load_actor()`, `visible_projects()` and `authorize(actor, "project.board.read", ...)` |
| ARCHITECTURE.md 6.3 "Check before send" and "Accepted boundary" | C | ARCHITECTURE.md 6.3 | The design that the spike proves or disproves |
| ARCHITECTURE.md 6.3 cost note | P | ARCHITECTURE.md 6.3 | Case f measures the check per frame, and the check of several queued frames of one connection in one transaction |
| ARCHITECTURE.md 6.4 "Closure deadline" | C / P | ARCHITECTURE.md 6.4 | Case g measures the time from the revocation commit to the closure of the subscription, against the 5-second value (P) |
| ARCHITECTURE.md 4.5 "Runtime privileges for row locks" | P | ARCHITECTURE.md 4.5 | The writer connects as a runtime role that has only the privileges of the `pm` migrations. `FOR SHARE` works with them |

Findings that the results serve, with no status change: R-003, N-001. AT-102 is the later acceptance test.

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `docs/reviews/gate-i2-evidence.md` or `docs/reviews/adr-0008-spike.md`. A later DEC docs packet (DEC-37) records the result and the approver's answers.

## Scope
In scope:
- A per-connection writer task in `spikes/adr-0008/spike0008/sendcheck.py`. Immediately before it hands a frame to the socket stand-in, it does these steps:
  1. It opens a short read transaction on a pooled connection.
  2. It runs `SELECT value FROM disclosure_revision FOR SHARE`.
  3. It checks the recipient's entitlement against committed access state.
  4. It confirms in the same transaction that its session is still alive. A live transaction still holds the row lock.
  5. It hands the frame to the socket stand-in while it still holds the row.
  6. It ends the transaction.
  If the check fails or cannot run (database error, timeout), the writer drops the frame. The writer continues with the next frame.
  If the COMMIT fails after a hand-off, the writer cannot recall the frame. It marks the frame `delivered_then_commit_failed` and closes every subscription of the connection.
- A checked hub, `CheckedHub`, in the same module. It extends the packet 010 `Hub`. It fans out each event to the writer queues of the matching subscriptions. On `access.changed`, it re-checks the affected subscriptions and closes those that the user can no longer read. The packet 010 `Hub` does not change.
- A batch mode of the writer: it checks several queued frames of one connection in one transaction (ARCHITECTURE.md 6.3 cost note).
- A v0.5 stand-in mode of the writer (`observed`). It caches the entitlement result for each observed revision and takes no `FOR SHARE`. A poller updates the observed revision every second. The mode exists only to show that the race loop can see the difference.
- The entitlement module `spikes/adr-0008/spike0008/entitlement.py`. It is the only spike file that imports `pm`. It calls the real `pm` selector and `authorize()` read-only.
- The access change stand-in in the test module. It follows ARCHITECTURE.md 4.5 in one transaction: `UPDATE disclosure_revision SET value = value + 1` first. Then the grant removal. Then the `access.changed` outbox event.
- The point 11 database: the `pm` Alembic migrations at head, the packet 010 outbox and relay tables and the Procrastinate schema. The packet 010 access stand-in tables and export tables are not created in it.
- The test module `spikes/adr-0008/tests/test_v11_check_before_send.py` with cases a-h and the adversarial cases.
- The Makefile target `spike-0008-v11`.

Out of scope / non-goals:
- The production live hub: no WebSocket endpoint in `pm`, no Alembic migration, no outbox in the application and no Compose service.
- Any change to `api/src/pm`.
- The live board, purge controls (AC-29), reconnect and `task.left_board` events. Increment 2 builds them.
- A change to the behaviour that the packet 010 tests prove.
- A redesign of ARCHITECTURE.md 6.3. A failed case is recorded with its evidence.
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `docs/reviews/gate-i2-evidence.md` or `docs/reviews/adr-0008-spike.md`.
- A new dependency, and Python, Node or TypeScript version changes.

## Assumptions
- The socket stand-in is an in-process list for each connection. "Hand-off" means that the writer appends the frame to this list. A real socket adds a kernel buffer and the network after the hand-off. The accepted boundary (C) covers that part.
- A recipient is one `pm` user with one subscription to the board of one restricted project (`project-board:{id}`). The board read rule is `project.board.read` on a project that `visible_projects(actor)` returns. Tasks do not exist yet, so the project board check stands in for the task check of ARCHITECTURE.md 6.3.
- The frames come from the hub fan-out. Cases a-f call the fan-out directly, so that each case controls the order. Case g sends the events through the packet 010 relay and `LISTEN/NOTIFY`.
- "Revocation commit" is measured on the client. `lock_granted` is the time after the `UPDATE disclosure_revision` returns, so the access change holds the row. `committed` is the time after `COMMIT` returns. All times come from `time.monotonic()` in the test process.
- A frame "checked after the revocation commit" is a frame whose check started after `committed`. A frame "handed over after the commit" is a frame whose hand-off is after `committed`. A frame "handed over after the row lock" is a frame whose hand-off is after `lock_granted`.
- A hand-off cannot be undone. The design can only make sure that the row is held at the hand-off. It cannot recall a frame when the proof fails afterwards.
- 30 connections is the active-user scale of ARCHITECTURE.md 6.7 and 6.3.
- Point 11 runs in one asyncio event loop, as the API process does. The database gives the real concurrency: the writers, the revocations and the relay use separate PostgreSQL sessions.
- The writer pool has 30 connections by default. The check time therefore holds no pool wait. A smaller pool is a follow-up for the live workload test.
- The v0.5 mode polls the revision every second. This is the polling interval of ARCHITECTURE.md 6.4 ("reads the single `disclosure_revision` row every second").

## Proposed behavior / API
### Public interface
- `spikes/adr-0008/spike0008/entitlement.py`:
  - `can_read_board(connection, user_id, project_id) -> bool`: the real `pm` check. It calls `load_actor()`, `visible_projects(actor)` for the project, and `authorize(actor, "project.board.read", record)`.
- `spikes/adr-0008/spike0008/sendcheck.py`:
  - `Frame`: one event for one connection, with its record (project) ID and its times.
  - `Connection`: the socket stand-in, its subscriptions, its queue and the log of every send decision.
  - `Writer`: the per-connection writer task, with the modes `checked` (default) and `observed` (v0.5 stand-in), and a batch size.
  - `CheckedHub`: extends the packet 010 `Hub`. It adds `connect()`, `fan_out()` and the re-check on `access.changed` with the same entitlement.
  - Pause hooks, in order:
    - `before_lock`: frames taken from the queue, no transaction yet
    - `locked`: row held
    - `before_handoff`: checked, not confirmed
    - `after_confirm`: confirmed, the hand-off is next. The hooks use `asyncio.Event` objects. `Hooks.paused` lists the points where the writer really paused.
  - Frame outcomes: `delivered`, `denied`, `error`, `closed` and `delivered_then_commit_failed`.
- `make spike-0008-v11`: `uv run --group spike pytest spikes/adr-0008/tests/test_v11_check_before_send.py -p no:cacheprovider -s`.

### Inputs / outputs
- Inputs: environment variables with defaults. `spikes/adr-0008/README.md` lists them:
  - `SPIKE_V11_CONNECTIONS` (30): the number of connections in cases d, e and f
  - `SPIKE_V11_REPS` (5): the repetitions of the race loop in case d
  - `SPIKE_V11_FRAMES` (400): the frames for each repetition of the race loop
  - `SPIKE_V11_REVOKES` (10): the revocations for each repetition of the race loop
  - `SPIKE_V11_GAP_MS` (5): the mean gap between two frames of the race loop, in milliseconds
  - `SPIKE_V11_V05_REPS` (5): the maximum repetitions of the race loop in the v0.5 mode
  - `SPIKE_V11_COST_FRAMES` (100): the frames of the cost run in case f
  - `SPIKE_V11_BATCH` (10): the batch size of the batch run in case f
  - `SPIKE_V11_PACED_FRAMES` (50) and `SPIKE_V11_PACED_GAP_MS` (200): the paced run of case f, which measures the revocation lock wait at 5 events per second
  - `SPIKE_V11_CLOSURES` (5): the revocations of case g
  - `SPIKE_V11_POOL` (30): the size of the writer connection pool
  - `SPIKE_V11_CHECK_TIMEOUT_MS` (1000): the lock timeout of the check
  - `SPIKE_V11_SEED` (the current time): the seed of the race loop
  - `SPIKE_V11_ACCESS_CONNECT_TIMEOUT_S` (10) and `SPIKE_V11_ACCESS_TIMEOUT_MS` (60000): the connect and statement bounds of an access change
  - `SPIKE_V11_REP_TIMEOUT_S` (300): the bound of one whole race repetition.
- Input rules for the race loop of cases d and e:
  - at least 1 repetition and at least 1 frame
  - at least 1 revocation
  - at most `SPIKE_V11_CONNECTIONS` - 1 revocations. An invalid value stops the case with a `ValueError`. The paced run of case f revokes at most 5 users and keeps at least 1 control user.
- Outputs: `v11.json` in `SPIKE_RESULTS_DIR`, with one entry for each case and its verdict, and a line that starts with `SPIKE RESULT v11`.
- Error handling:
  - The writer catches every database error and every timeout of the check. It drops the frame, records the reason and continues. A broken pooled connection is discarded and replaced.
  - The writer never hands a frame over when the check or the confirmation did not complete.
  - A COMMIT failure after a hand-off gives the outcome `delivered_then_commit_failed`, not `delivered`. The writer then closes every subscription of the connection, so the client reloads through REST.

### Examples
```bash
make spike-0008-v11
SPIKE_V11_REPS=20 SPIKE_V11_V05_REPS=20 make spike-0008-v11
```

## Acceptance criteria
A criterion for one case is met when these three conditions are true:
- Its test runs the case as this spec states it.
- The test asserts the pass condition.
- The results record gives the measured result.

A recorded "Fail" or "Partial" with its evidence also meets the criterion.

- AC1: The writer runs the check before send as ARCHITECTURE.md 6.3 states it. The order is:
  - a short transaction
  - the `disclosure_revision` row `FOR SHARE`
  - the entitlement against committed state
  - a confirmation round trip in the same transaction
  - the hand-off while the row is held
  - the end of the transaction.
  The results record states which window the confirmation closes and which window remains (case h). A failed check or a check that cannot run drops the frame. The entitlement calls the real `pm` selector and `authorize()` read-only, with no change to `api/src/pm`. The writer connects as a runtime role. Its check uses only the privileges that the `pm` migrations grant. The test role has one grant beyond the `pm` migrations: `SELECT` on the spike `outbox` table. Only the packet 010 hub gap read uses it, in case g. The check before send does not read the outbox.
- AC2: Case a. The revocation commits first. Then the writer checks a frame for the revoked record. The frame is dropped. Later frames for that record are also dropped. A recipient that keeps its grant receives every frame.
- AC3: Case b. The writer holds the row `FOR SHARE` first and pauses after the confirmation, immediately before the hand-off. The revocation waits on the row lock while the writer pauses. The test records the wait. The frame is handed over before the revocation commits, and it arrives (the accepted boundary). The next frame for the same record is dropped.
- AC4: Case c. The check cannot run. Two variants:
  - The test terminates the check connection while the writer holds the row.
  - Another session holds the row exclusively, so the check reaches its lock timeout.
  Each time, the frame is dropped and the writer survives. The next frame is checked again and arrives.
- AC5: Case d. The race loop. 30 writers receive a stream of frames while revocations commit at random points. No frame whose check started after the revocation commit is delivered. No frame for a revoked record is handed over after the revocation commit. The case cannot pass vacuously. Each repetition must have:
  - the expected frame count and revocation count
  - zero errors
  - deliveries to every user that it did not revoke
  - for each revocation, at least one frame of that user that was checked after the commit and dropped.
  After each revocation, the producer sends one extra frame, so that such a frame exists. Missing coverage makes the case Partial. The results give the counts and every violation.
  The shared evaluator never gives Pass for a run with no repetition, no frame, no revocation or no control user. Each access change and each whole repetition is bounded. A breach is recorded as a Fail. A minimal mixed run (2 connections, 1 revocation) and the default 30-connection run both pass.
- AC6: Case e. The race loop runs with the v0.5 mode of the writer (observed revision, no `FOR SHARE`). The results show that the race loop finds a violation, or they record that it did not within the repetitions. The coverage checks of case d apply, except the drop of each post-commit frame.
- AC7: Case f. The results give p50 and p95 of the check for each frame with 30 connections. The writer can also check several queued frames of one connection in one transaction. For this batch mode, the results give p50 and p95 for each frame and for each transaction. They also give the access change lock wait under a paced load, for comparison with the race loop. Each run asserts its expected frame count and its frames per transaction. The paced run uses the coverage checks of case d.
- AC8: Case g. After the `access.changed` event reaches the hub through the relay and `LISTEN/NOTIFY`, the hub closes the affected subscription. The results give the time from the revocation commit to the closure for each revocation, against the 5-second value (P). Two frames are queued while the subscription is still open, with the writer paused before it takes the row. After the closure, the writer resumes. Neither frame reaches the socket. A frame submitted after the closure is also dropped.
- AC9: Isolation:
  - The point 11 tests stay outside the default `testpaths`. `make spike-0008` and `make spike-0008-v11` run them. `make test` and CI do not.
  - `pm` imports no spike code (the packet 010 import-linter contract).
  - `spike0008/entitlement.py` is the only spike file that imports `pm`. A default test enforces this.
  - No file under `api/src/pm` changes. No dependency is added.
  - The packet 010 points give the same results as `docs/reviews/adr-0008-spike.md`.
- AC10: `docs/reviews/check-before-send-spike.md` records the environment and one row for each case a-h. Each row gives what ran, the numbers, exactly one result ("Pass", "Fail", "Partial" or "Not run"), the test and the limits of the evidence. The record lists the findings that the results serve (R-003, N-001 and AT-102), with no status change, and the follow-ups.
- AC11: The test plan, the PR draft, `spikes/adr-0008/README.md`, `CHANGELOG.md`, `log/changelog-2026-12-05.md` and `log/changelog-2026-12-06.md` record the packet.
- AC12: Case h. The writer's backend dies after the check, so PostgreSQL releases the row, and a revocation commits without waiting. Two variants:
  - The backend dies before the confirmation. The confirmation fails, and the frame is dropped.
  - The backend dies after the confirmation, immediately before the hand-off. The frame is handed over and cannot be recalled. The failed COMMIT marks it `delivered_then_commit_failed`, and the writer closes the connection's subscriptions.
  The results record gives the second variant as the window that the design does not close.

## Security considerations
- Auth/authz impact: none in `pm`. The spike calls the real `pm` policy code read-only. It changes no policy rule. The spike tests an access control (AC-27 rule 5) before the production code exists.
- Input handling or injection risk: the spike code uses bound SQL parameters and SQLAlchemy expressions. The test data is synthetic.
- Secrets or credential handling: the spike uses only throwaway testcontainers credentials. The runtime role password is a fixed test value inside the container. The spike never connects to the shared development database.
- Data exposure or privacy impact: none. The frames carry identifiers only, as DEC-29.1 states.
- File system access impact: the tests write the results file under `SPIKE_RESULTS_DIR` and temporary files under the pytest base folder.
- Network or external service impact: the tests pull the pinned PostgreSQL image, as packet 010 does. No other network call.
- Dependency or supply-chain impact: none. No new dependency.
- Process safety: the tests send signals only to the relay process that they start. They terminate only PostgreSQL backends of their own test database. The session container is removed at the end.
- Security notes for reviewers/testers:
  - Check that the writer never hands a frame over on an error path.
  - Check that `spike0008/entitlement.py` only reads (no insert, update or delete through `pm`).
  - Check the case d and case e results before the approver changes the status of R-003 and N-001.

## Edge cases
- A revocation commits while a frame waits in the queue. The check sees the commit and drops the frame.
- A revocation starts while the writer holds the row. The revocation waits. The frame arrives. The next frame is dropped.
- The check connection dies while the writer holds the row. PostgreSQL releases the row lock. The frame is dropped.
- The writer's backend dies after the entitlement check and before the confirmation. A revocation commits without waiting. The confirmation fails, and the frame is dropped.
- The writer's backend dies after the confirmation and before the hand-off. The frame is handed over after the revocation commit. The COMMIT fails, and the writer closes the subscriptions.
- The check waits on the row past its lock timeout. The frame is dropped.
- The pool connection is broken after a failure. The next check uses a new connection.
- The user keeps another valid route (a team grant) after a direct grant is removed. The frames continue (AC-27 rule 20).
- The user is suspended or becomes a Portfolio viewer. The frames stop (AC-02, AC-27 rule 17).
- A batch of queued frames is checked in one transaction while a revocation waits. The whole batch arrives. The next batch is dropped.
- A subscription closes while frames for it are queued and the writer is paused before the row lock. The writer drops them.
- The revocation commits while the event fan-out is stopped. The check before send still drops every frame. The subscription closes only through the relay in the spike.

## Test guidance
- AC1 -> `test_v11_check_before_send.py`: every case, through the writer. `test_adversarial_team_route_keeps_frames`, `test_adversarial_suspension_drops_frames`, `test_adversarial_viewer_downgrade_drops_frames`, `test_adversarial_batch_boundary`, `test_adversarial_fan_out_stopped`
- AC2 -> `test_case_a_revocation_first_drops_frame`
- AC3 -> `test_case_b_held_row_delays_revocation`
- AC4 -> `test_case_c_check_cannot_run` (two variants)
- AC5 -> `test_case_d_race_loop`
- AC6 -> `test_case_e_observed_revision_race_loop`
- AC7 -> `test_case_f_check_cost`
- AC8 -> `test_case_g_closure_after_access_changed`
- AC12 -> `test_case_h_backend_dies_before_handoff`
- AC9 -> `tests/test_spike_isolation.py` (`test_only_the_entitlement_module_imports_pm`, `test_entitlement_module_imports_only_read_side_policy_code`, `test_make_target_runs_point_11_alone`), `tests/test_repo_config.py::test_makefile_targets`, `api/tests/test_import_boundary.py`, the `make spike-0008` run
- AC10 -> `docs/reviews/check-before-send-spike.md`, reviewed by hand
- AC11 -> `.github/scripts/validate_pr.py` on the PR draft, reviewed by hand

## Decision log
- 2026-12-05: the entitlement uses the real `pm` code, because it runs with no change to `api/src/pm`. This narrows the packet 010 rule "No spike file imports `pm`" to one named module. The direction `pm` to spike stays forbidden.
- 2026-12-05: the point 11 database drops the packet 010 stand-in `disclosure_revision`, `spike_user` and `access_grant` tables and the export tables, then applies the `pm` migrations. The `pm` tables then hold the only access state, and the writer locks the real `disclosure_revision` row.
- 2026-12-05 (review round 2): the writer confirms its session in the same transaction before the hand-off. A hand-off cannot be undone, so no design closes the window between the reply of the last statement and the hand-off. The confirmation makes this window as small as one reply. A failed COMMIT after a hand-off closes the connection (fail closed), as AC-27 rule 18 states for a server that cannot confirm current access.
- 2026-12-05 (review round 2): every case asserts that the path under test ran (positive controls). The race loop is Partial when its coverage is missing.
- 2026-12-06 (review round 3): invalid race counts stop the case instead of being clamped. A clamped count can revoke every user and remove the delivery controls. Timeouts are Fail evidence, never Pass.
- 2026-12-05: the race loop uses two criteria. The brief criterion is "check started after the commit". The AT-102 criterion is "handed over after the commit". The second criterion also catches a writer that checks before the commit and hands the frame over after it.
- 2026-12-05: the adversarial design breaks (no `FOR SHARE`, hand-off after the transaction, delivery on a failed check) are manual mutations. The test plan records each failing test. The spike code holds only the correct mode and the v0.5 comparison mode.
