## Summary
- Packet 098 reruns the atomic Increment 2 catalogue on the new acceptance commit `66f6ed9` (merge of PR #160). Every row of "Work before Increment 2 acceptance (DEC-50.21)" merged or ran (TEST-01, DEC-47.10, DEC-50.21).
- Of the 435 Increment 2 cases: 423 Pass, 4 Fail, 2 Manual pending, 3 Gap and 3 Deferred. 7 cases left Increment 2 (DEC-50.3, DEC-50.4, DEC-50.5). On `9f15750` the counts were 321 Pass, 1 Fail, 9 Manual pending and 111 Gap of 442.
- AT-130.1 passes on a quiet host (DEC-50.18): run `2570a4ac191e` on `c9395f6`, p95 618.7 ms of 200 changes, 0 misses.
- The review record ends with "Decision for David" (section 10). This packet decides nothing.

## Spec
- Spec: `docs/specs/098-i2-acceptance-rerun.md`
- Test plan: `docs/test-plans/098-i2-acceptance-rerun.md`
- PR draft path: `.ai/pr-description/098-i2-acceptance-rerun.md`
- Requirements covered, all C: TEST-01, feature acceptance, the Increment 2 row, DEC-47.10, DEC-47.11, DEC-50.1 to DEC-50.21, DEC-37.1, DEC-37.2, DEC-37.16 and DEC-47.13.

## Changes
- `docs/reviews/increment-2-catalogue-run.md`: the state of each of the 442 cases on `66f6ed9`, with the `9f15750` counts as a "before" column. New state "Out of Increment 2" for the 7 cases that DEC-50 moved. Sections 5 and 6 list every case that is not Pass and every change since `9f15750`.
- `docs/reviews/increment-2-acceptance.md`: updated to `66f6ed9`. Section 1.3 lists the packets merged after `9f15750`. All 8 deferrals of the gate record are Pass. Section 8 closes the DEC-47 and DEC-50 items that merged packets closed, and it gives 7 current items in section 8.3. New section 10, "Decision for David".
- `docs/reviews/live-acceptance-measurement.md`: new section 20 with both quiet-host AT-130 runs. It records that only packet 097 differs between `c9395f6` and `66f6ed9`, with no file of the paint path or the live hub.
- New spec, test plan, PR draft, changelog fragment and `log/098-i2-acceptance-rerun.md`.
- No change to code, tests, the catalogue, `docs/requirements/`, ADRs, DECs, other specs or `.github/`.

## Acceptance Criteria
- [x] AC1: The run record names `66f6ed9` and each run with its counts, and the `E2E` and `CI` run IDs with "not read".
- [x] AC2: Each of the 442 cases has one state. The 7 moved cases are Out of Increment 2, and the 3 deferred cases cite their decisions. The counts add up, with the `9f15750` counts as a "before" column.
- [x] AC3: A Pass case cites tests that exist on `66f6ed9` and passed. A Fail case gives the cause, a Gap case says what is missing, and a Deferred or Out of Increment 2 case cites its decision.
- [x] AC4: The catalogue does not change.
- [x] AC5: The review record describes `66f6ed9` in sections 1, 3.3, 4.1, 4.2, 5, 6 and 7.2, with each closing packet and PR.
- [x] AC6: Section 8 closes the items that merged packets closed. Each open item gives facts, options and a recommendation.
- [x] AC7: The live measurement record has a section with both quiet-host AT-130 runs and the diff of `c9395f6` and `66f6ed9`.
- [x] AC8: The review record ends with "Decision for David", with the blocking cases, the options and one recommendation. It names DEC-37.16 and DEC-47.13.
- [x] AC9: The packet changes no file outside its scope. The style check, `make lint`, `make security`, `make changelog-check`, `make e2e-dev` (rounds 2, 3 and 4, 0 failures) and `validate_pr.py` pass. `make test` passed in rounds 2 and 4. In round 3, one Vitest test timed out under load and passed alone (Checks).

## Tests
- This packet changes no test. It reruns the existing tests on `66f6ed9`:
  - `UV_NO_SYNC=1 make test`: pytest 5,058 passed in 34.6 minutes. Vitest 1,360 passed and 4 expected failures (the `test.fails` cases of AT-136.2, AT-136.20, AT-136.24 and AT-136.3) in 63 files. The build and the no-eval check passed.
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`: 118 passed, 2 failed and 11 skipped of 131 tests in 13.0 minutes. The load average was about 6 to 7. The two failures (M2 pointer journey, stubbed M5 drag denial) waited 20 seconds for a notice or an alert. Both passed alone in a rerun (6.3 s and 3.0 s). The 11 skipped tests are the `test.fixme` cases of packet 063. Cleanup complete.
  - Review round 2, `flock /dev/shm/pm-e2e.lock make e2e-dev` alone on the host: 120 passed, 0 failed and 11 skipped of 131 tests, in 12.2 minutes. Load average 3.49 at the start (9.15 while it waited for the lock).
  - Review round 3, the same run alone: 120 passed, 0 failed and 11 skipped, in 11.8 minutes. Load average 6.68 at the start (8.85 while it waited for the lock).
  - Review round 4, the same run alone: 120 passed, 0 failed and 11 skipped, in 13.5 minutes. Load average 7.23 just before it.
  - Review round 4, `UV_NO_SYNC=1 make test` alone: pass. Load average 2.45 just before it.
  - Review round 2, `UV_NO_SYNC=1 make test` alone: pytest 5,058 passed in 35.1 minutes. Vitest 1,360 passed and 4 expected failures in 63 files. The build and the no-eval check passed.
- The evidence script found every citation of the run record in the inventories of `66f6ed9`: 5,058 pytest tests, 1,007 Vitest titles and 131 Playwright tests.
- The changed-test script found four cited tests that changed since `9f15750`. The run record, section 6.2, explains each one.

## Items for the approver
Section 8.3 of `docs/reviews/increment-2-acceptance.md` gives facts, options and a recommendation for each item:
1. AT-31.7 and AT-136.9 (P) wait for a screen reader session (M4 and the M4 repeat of M7). Recommendation: run it, and repeat M8 in the same session, because packet 064 changed the design system after `8eb6ac7`.
2. AT-136.2, AT-136.20, AT-136.24 and AT-136.3 (C) are Fail. The board shows no pending indicator for a Move to, a drop or a reorder. Recommendation: a small web packet adds it and removes the `test.fails` marks of packet 080.
3. AT-136.11 (P) is Gap: no measurement of the optimistic feedback target. Recommendation: the packet of item 2 adds the Playwright measurement.
4. AT-137.12 (C) is Gap: risks and issues come in Increment 4. Recommendation: a DEC defers it with the four DEC-37.2 fields (DEC-50.7, option B).
5. AT-18.4 (C) is Gap: packet 077 refuses every combined text and link update with `422 link_with_detail_change`, before the link check. Recommendation: a DEC states that the refusal meets AT-18.4.
6. `E2E` run 51535966591 and `CI` run 51535966795 on `66f6ed9` are not read. Recommendation: David confirms both, as DEC-50.16 did.
7. Spec 063, items 1 to 5: focus losses, a missing second announcement and the conflict values. 11 `test.fixme` cases skip these checks. No DEC answers them. Recommendation: fix them in the web packet of item 2.

Section 10 gives the decision: the 9 blocking cases, options A to C and a recommendation:
- one web packet closes items 2, 3 and 7
- a DEC answers items 4 and 5
- David runs the session of item 1
- a short rerun follows. The demo slice delivery waits for acceptance (DEC-37.16, DEC-47.13).

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus: the Pass and Gap states of the access cases, because a wrong Pass can hide a missing check. AT-18.4 is the one access case whose cited test changed its rule.

## Not in this PR (Follow-ups)
- The fixes of the open items of section 8.3. This packet changes no code or test.
- The stale statements of section 9 of the review record, for example the status line of the live measurement record.
- A new AT-130 run. The packet copies the numbers of the quiet-host run of Hermes.

## Checks
Results of review round 4:
- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `UV_NO_SYNC=1 make test`, alone: pass. Load average 2.45 just before it. pytest 5,058 passed in 31.2 minutes. Vitest 1,360 passed and 4 expected failures in 63 files. The build and the no-eval check passed. Round 3 timed out once in `web/scripts/eslint-config.test.mjs` (5.6 s against 5 s) and passed alone.
- [x] `UV_NO_SYNC=1 make security`: Bandit clean, pip-audit and both npm audits find no known vulnerability.
- [x] `UV_NO_SYNC=1 make changelog-check`: 33 fragment files and the Unreleased section pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`, alone: 120 passed, 0 failed, 11 skipped (the `test.fixme` cases of packet 063), in 13.5 minutes. Load average 7.23 just before the run. Rounds 2 and 3, alone: 120 passed, 0 failed, 11 skipped each. Round 1, in parallel with `make test`: 118 passed, 2 failed, 11 skipped. The two failed tests passed alone.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): pass.
- [x] Style checks of the added Markdown lines. They look for these patterns and find none in prose:
  - a sentence of more than 25 words
  - a semicolon or a contraction
  - "should", "would", "could", "may" or "might"
  - "e.g.", "i.e." or "etc."
  - the perfect tense, for example "has merged".
  - Lists of case IDs and lists of exact test titles are not sentences, so the length check does not apply to them.
- [ ] `E2E` run 51535966591 and `CI` run 51535966795: not read, `gh` is denied.

## Merges after the base
- Hermes checked GitHub on 2026-12-24 at 11:55 UTC. No PR was open. Three PRs merged at 11:53 UTC, after `66f6ed9`. They are #161 (packet 095, AT-101 validation), #162 (packet 099, field administration screens) and #163 (packet 102, card field and picker API). The record stays on `66f6ed9`.
- The run record, section 7, gives the read-only check of these merges. It found no change to the state of an Increment 2 case. This check reads files only. No test ran on `origin/main`. No item for the approver follows from it.

## Open risks
- `gh` is denied in the run environment, so this packet did not read `E2E` run 51535966591 and `CI` run 51535966795. Hermes reports the results in the PR.
- The AT-130 run is on `c9395f6`, not on `66f6ed9`. Packet 097 changes the board read service, but not for a request without custom field filters or sort.
- The manual results of DEC-50.8 ran on `8eb6ac7`. The web screens changed after that commit. M8 has no automated check. 11 `test.fixme` checks of packet 063 record known defects (item 7).
- The changed-test script compares test bodies, not helpers. The scope review of packet 060 was not repeated for the rows that did not change.
