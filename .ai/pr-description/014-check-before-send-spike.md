## Summary
- Proves the "check before send" of ARCHITECTURE.md 6.3 (C, DEC-29.3) in a spike, before GATE-I2. The High findings R-003 and N-001 wait for this evidence (DEC-30.1). The results are in `docs/reviews/check-before-send-spike.md`.
- Point 11 of `spikes/adr-0008/`. It is not the production live hub. It holds these parts:
  - A per-connection writer. It takes the `disclosure_revision` row `FOR SHARE` and checks the recipient.
  - The writer then confirms its session and hands the frame to a socket stand-in while it holds the row. Then it commits.
  - A hub that extends the packet 010 hub without changing it.
  - The real `pm` board read check (`load_actor()`, `visible_projects()`, `authorize()`). It is called read-only on the `pm` schema at Alembic head, as a runtime role with the migration grants only.
- Results:
  - a, Pass: a revocation that commits first stops every later frame.
  - b, Pass: a check that holds the row makes the revocation wait until the hand-off. The frame arrives (the accepted boundary). The next frame is dropped.
  - c, Pass: a killed check connection or a lock timeout drops the frame. The writer survives.
  - d, Pass: 61,500 frames, 50 revocations, 30 writers. No frame was checked or handed over after the revocation commit. 5,022 post-commit frames of revoked users were checked, and all were dropped.
  - e, Pass: the v0.5 design (observed revision) gave 851 violations in the first repetition, so the loop sees the difference.
  - f, Pass: check per frame p50 7.47 ms (1 connection), 48.24 ms (30 connections), 4.93 ms (30 connections, batches of 10).
  - g, Pass: commit to closure at most 13.44 ms through the relay, against 5 seconds (P). Frames queued while the subscription was open never reached the socket.
  - h, Partial: a writer backend that dies before the confirmation drops the frame. A backend that dies after the confirmation reply still lets one frame out after the commit. The failed COMMIT marks it, and the writer closes the connection's subscriptions.
- The Pass results of a-d hold while the writer's session stays alive from the confirmation to the COMMIT. A frame handed to a socket cannot be recalled.
- One observation needs a decision: under an overloaded hub, an access change waited up to 19.4 seconds for the row. At 5 events per second, the wait was p95 55.8 ms.
- `make spike-0008-v11` runs point 11 alone. `make test` and CI do not run it.

## Spec
- Spec: `docs/specs/014-check-before-send-spike.md`
- Test plan: `docs/test-plans/014-check-before-send-spike.md`
- PR draft path: `.ai/pr-description/014-check-before-send-spike.md`
- Results record: `docs/reviews/check-before-send-spike.md`
- Requirements covered (evidence only):
  - DEC-29.3 (C), DEC-29.4 (C), DEC-30.1 (C), DEC-30.2 (C), DEC-31.5 (C), POL-01 (C)
  - AC-27 (C / P: rules 5, 18, 20 and 24, the 5-second value stays P), AT-102 (C / P, not run, served)
  - ARCHITECTURE.md 6.3 "Check before send" and "Accepted boundary" (C), the 6.3 cost note (P)
  - ARCHITECTURE.md 6.4 "Closure deadline" (C / P), 4.5 "Runtime privileges for row locks" (P).

## Acceptance Criteria
- [x] AC1: The writer runs the check in the order of ARCHITECTURE.md 6.3. A confirmation round trip comes before the hand-off. Any failure drops the frame. The entitlement is the real `pm` code, read-only, as a runtime role. No change to `api/src/pm`. The record states the window that remains (case h).
- [x] AC2: Case a. 4 of 4 frames dropped after the revocation committed, each checked after the commit. The control user received 4 of 4. Pass.
- [x] AC3: Case b. The writer paused after the confirmation. The revocation waited on the writer's row lock (seen in `pg_blocking_pids()`) and took the row 6.99 ms after the hand-off. The held frame arrived. The next frame was dropped. Pass.
- [x] AC4: Case c. Terminated connection and lock timeout (1,002 ms) each dropped the frame. The writer survived, and the next frame arrived. Pass.
- [x] AC5: Case d. 61,500 frames, 50 revocations. 0 violations under all four criteria. Coverage held: 0 errors, 41,000 control deliveries, 5,022 post-commit frames checked and dropped. Pass.
- [x] AC6: Case e. The v0.5 mode gave 851 violations in repetition 1, with full coverage. Pass.
- [x] AC7: Case f. p50 and p95 for each frame and each transaction, with 1 and 30 connections and with batches of 10. Revocation lock wait at 5 events per second: p95 55.8 ms. Pass.
- [x] AC8: Case g. 5 closures through the relay in 11.4-13.4 ms. Two frames queued while each subscription was open never reached the socket. A frame submitted after the closure was dropped. Pass.
- [x] AC9: The tests stay outside `testpaths`. `pm` imports no spike code. Only `spike0008/entitlement.py` imports `pm`. No dependency was added. The packet 010 points gave the recorded results.
- [x] AC10: `docs/reviews/check-before-send-spike.md` gives the environment, one row for each case, the window statement, the findings (R-003, N-001, AT-102) and the follow-ups.
- [x] AC11: The test plan, this PR draft, `spikes/adr-0008/README.md`, `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet.
- [x] AC12: Case h. Backend killed before the confirmation: frame dropped. Backend killed after the confirmation: frame handed over 0.21 ms after the commit, marked `delivered_then_commit_failed`, subscriptions closed. Partial, recorded with evidence.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `spikes/adr-0008/spike0008/sendcheck.py`: no error path hands a frame over. The hand-off follows the confirmation inside the transaction that holds the row. A failed COMMIT after a hand-off closes the connection's subscriptions.
  - Case h, variant 2: the one window that the design does not close. The approver decides whether it belongs to the accepted boundary.
  - `spikes/adr-0008/spike0008/entitlement.py`: it imports only the read-side policy code. `tests/test_spike_isolation.py` enforces this.
  - The runtime role password in `spikes/adr-0008/tests/v11_support.py` is a test value inside a throwaway container.
  - The tests terminate only a PostgreSQL backend of their own test database, and signal only the relay process that they start.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- [x] `make spike-0008`
- [x] `make spike-0008-v11`
- Results:
  - `make spike-0008` at commit `b241a7c`: 32 passed and 1 strict xfail in 421 seconds. Points 1-7 and 9 Pass, point 8 Fail (with the XFAIL), point 10 Fail, point 11 Partial (case h). Points 1-10 match `docs/reviews/adr-0008-spike.md`.
  - `make spike-0008-v11` at the same commit: 13 passed in 161 seconds.
  - `make lint`: Ruff, mypy (102 source files), import-linter (4 contracts kept), TypeScript and ESLint passed.
  - `make test`: 1332 pytest tests and 54 Vitest tests passed. No spike test was collected.
  - `make security`: no known vulnerabilities (pip-audit and npm audit).
  - Six adversarial design breaks (section 4 of the results record). Each one made a point 11 test fail, or made case d Partial.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - The tests ran in a private virtual environment. The worktree has its own `web/node_modules`.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- A writer backend that dies after the confirmation reply and before the hand-off lets one identifier-only frame out after the revocation commit. The failed COMMIT detects it, and the connection closes. No design can recall a frame that the socket has.
- Under an overloaded hub, an access change waited up to 19.4 seconds for the `disclosure_revision` row (p95 10.5 seconds). ARCHITECTURE.md 4.5 expects milliseconds and a `503` after 3 lock timeouts. The live workload test (R-038) must measure this at the real load.
- The socket is a stand-in list, and everything runs in one Python process. The race loop cannot catch a break whose window is microseconds wide. The forced cases b, c and h catch the tested breaks.
- The closure needs the relay in the spike. The independent `disclosure_changed` signal of ARCHITECTURE.md 6.4 is not built.
- The packet 010 rule "No spike file imports `pm`" is narrowed to one read-only module.
- No dependency changed. The shared `.venv` was not changed.
