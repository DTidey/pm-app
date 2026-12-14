## Summary
- Packet 052 makes `api/tests/test_task_move_retired.py::test_retirement_after_concurrent_move` deterministic. It failed once in the required check `test` on PR #87 (commit `6c45526`, 1 failed, 3512 passed).
- Cause: the test started the retirement before the move held its `disclosure_revision` lock. On a slow runner the retirement committed first, so no lock wait happened. A local run with the move delayed by 1 second reproduced the CI message.
- Fix: the test waits until the move runs `_apply_move()` and holds its locks. Then it starts the retirement and waits until a backend waits for a lock of the move backend (`pg_blocking_pids()`).
- Round 2 (Codex review of `0226e3a`): a test pause in a live hand-off ended after 1 or 2 seconds. The 1-second send deadline and the 2-second `idle_in_transaction_session_timeout` backstop rolled the hand-off back.
  - The new test helper `keep_held_hand_off_open()` raises both values to 30 seconds in the tests that hold a hand-off. The application values do not change.
  - `test_hand_off_first_sign_out_waits`, `test_point1_hand_off_first` and `test_hand_off_holds_lock_first` now wait for a backend that the held hand-off blocks.
  - The retirement test now uses `_ordered()` of packet 044. Both browsers exist before the move starts.
- Round 3 (Codex review of `24c8215`):
  - `wait_until_blocked_by()` moves to the new module `api/tests/lock_wait_support.py`. One 10-second time bound covers the whole poll, database calls included.
  - `test_closure_deadline_fails_closed` and `test_purge_waits_for_an_access_change` no longer sleep 0.5 seconds. They wait for a backend that the holder blocks.
  - `test_close_cancels_a_lock_wait` sets the session deadline only after the hand-off waits for the lock. A slow setup no longer ends the session first.
  - `test_revision_row_deleted_while_load_waits` enters the thread pool before the holder. A failed wait now fails the test and does not hang it.
- Round 4 (final, Codex review of `8bbb5fc`, David's option A): the audit is best-effort. It covers the tests that the spec lists. A lock-wait test found later is a follow-up, not a blocker.
  - `test_live_backpressure.py::test_stalled_client` joins the audit as a follow-up. The test does not change.
  - The spec and test-plan commit now comes before the first test change. The final tree does not change.
- The audit in the spec asks three questions: order, backend and application deadline. It names the grep commands that find the tests. Round 2 adds the two ADR-0008 spike tests. Round 3 adds a sweep for four timing patterns.
- No application code, migration, dependency or workflow changes.

## Spec
- Spec: `docs/specs/052-lock-wait-test-race.md`
- Test plan: `docs/test-plans/052-lock-wait-test-race.md`
- PR draft path: `.ai/pr-description/052-lock-wait-test-race.md`
- Requirements covered:
  - DEC-41.1, DEC-43, AC-28 and DEC-29.4 (C): tested, not changed
  - AC-27 (C / P): tested, not changed. The 5-second value stays P
  - AT-13, AT-106 and AT-89 (C), AT-102 (C / P): parts.

## Acceptance Criteria
- [x] AC1: `test_retirement_after_concurrent_move` starts the retirement only after the move runs `_apply_move()` and holds its locks. The test waits for this with a timeout of `HOLD_SECONDS`.
- [x] AC2: The test then waits until a backend waits for a lock that the backend of the move holds (`pg_blocking_pids()`). A lock wait of another backend does not satisfy the wait.
- [x] AC3: The test keeps its expected results: the move gives 200 with status `todo`, the retirement gives `409 team_has_outstanding_work`, and the team stays active.
- [x] AC4: The spec lists every audited test with "fixed" or "already safe" and the reason. The audit asks three questions, and it names the grep that finds the tests.
- [x] AC5: The packet changes no application code and adds no dependency. Each test that the packet changes passes 20 separate runs. A variant of each test with the delay that reproduces its original race also passes 20 runs, where such a delay is practical.
- [x] AC6: Each test that holds a hand-off raises the send deadline and the backstop to 30 seconds with `keep_held_hand_off_open()`. The tests are the users of `gate_before_locks()` and `gate_after_check()`, and `test_hand_off_holds_lock_first`.
- [x] AC7: `test_hand_off_first_sign_out_waits`, `test_point1_hand_off_first` and `test_hand_off_holds_lock_first` wait until a backend waits for a lock of the held hand-off backend. The wait ends after at most 10 seconds in total, database calls included, before the 30-second hold ends.
- [x] AC8: `test_closure_deadline_fails_closed` and `test_purge_waits_for_an_access_change` wait for a backend that the holder blocks, not for a fixed time.
- [x] AC9: `test_close_cancels_a_lock_wait` sets the session deadline only after the hand-off waits for the lock of the access change. It keeps its checks: no frame, `4001 session_ended`, and no writer transaction or lock wait at the end.
- [x] AC10: `test_revision_row_deleted_while_load_waits` enters the thread pool before the holder. A failed wait releases the lock before the pool joins the load.
- [x] AC11: The spec lists the grep commands of the round 3 sweep and the result for each hit.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The diff holds test files and documents only.
  - The 30-second values apply only in the tests that call `keep_held_hand_off_open()`.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results (round 3):
  - `make lint`: ruff, ruff format (578 files), mypy (327 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3524 passed, 0 skipped. Vitest 677 passed in 31 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - Stress, round 1: 20 of 20 separate runs passed. Each run held the retirement test and its 1-second delayed variant.
  - Stress, round 2: 20 of 20 separate runs passed. Each run held the 7 changed tests and their 7 delayed variants, with 280 test passes and 0 failures.
  - Stress, round 3: 20 of 20 separate runs passed. Each run held the 4 changed tests, their 4 variants and the 8 users of the moved wait, with 320 test passes and 0 failures.
  - `.github/scripts/validate_pr.py` passes on this draft.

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
- Other tests keep `_wait_for_any_lock_wait()`. The audit shows that only the second party can wait in each of them. A later test that runs a background database task during the wait can make this helper pass for the wrong reason.
- `_hold_after()` and `wait_until_blocked_by()` both give up after 10 seconds. When the lock wait never comes, the failure message can come from either one.
- Packet 051 runs beside this packet. The packet that merges second merges `main` and keeps both changelog entries, with `main` first.

## Review findings judged not valid (round 4)
- Codex round 3, finding 1: not valid. The 30-second hand-off holds outlast the 10-second poll of `wait_until_blocked_by()`.
- Codex round 3, finding 2: not valid. Publisher B waits up to 4 attempts of 2 seconds each, and the poll samples every 20 milliseconds.

## Follow-ups
- Codex round 3, finding 4: a failed lock-wait poll can leave requests and open transactions active during the fixture teardown. Only `_ordered()` cancels and joins both parties.
- `test_live_backpressure.py::test_stalled_client`: its 2-second limit leaves 1 second over the 1-second send deadline of the stalled hand-off.
- The round 3 sweep finds deadline tests with no lock wait that start a short session deadline before their setup. The spec lists them under "Follow-ups". We recommend a separate packet.
- A later packet can move the "already safe" tests to the PID-based wait, if the open risk becomes real.
