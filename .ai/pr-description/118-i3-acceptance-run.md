## Summary

- Spec: `docs/specs/118-i3-acceptance-run.md`
- Test plan: `docs/test-plans/118-i3-acceptance-run.md`
- PR draft: `.ai/pr-description/118-i3-acceptance-run.md`
- Build plan row I3-23 of spec 065 (DEC-52.16): the Increment 3 acceptance run on one acceptance commit, `c702e18` (merge of PR #180). Docs only.
- The run gives a state to each of the 548 child cases of the Increment 3 catalogue.
- The states: 448 Pass, 0 Fail, 5 Manual pending, 95 Gap and 0 Deferred.
- The acceptance record gives the entry conditions, the deliverables, the parent counts and the measurements. It groups the gaps by a proposed closing packet and lists the items for the approver. It decides nothing.
- The manual session script holds the five AT-31 comment journey cases for the demo.

## Changes

- `docs/reviews/increment-3-catalogue-run.md` (new): the runs on `c702e18`, the state values, the counts per state, per catalogue section and per parent, and one table per parent.
- `docs/reviews/increment-3-acceptance.md` (new): the Increment 3 acceptance check in the format of the Increment 2 record.
- `docs/reviews/increment-3-manual-sessions.md` (new): sessions S1 to S5 for AT-31.10 to AT-31.13 and AT-31.17, with the Increment 2 session fields.
- Packet documents: spec, test plan, this draft, `log/118-i3-acceptance-run.md` and the changelog fragment.
- The catalogue does not change. Spec 115 does not allow a later packet to edit it, so its header status line also stays unchanged.

| Catalogue section | Parents | Pass | Fail | Manual pending | Gap | Deferred | Total |
|---|---|---|---|---|---|---|---|
| 4. Core workflow and team board | 10 | 84 | 0 | 5 | 9 | 0 | 98 |
| 5. Real-time | 3 | 9 | 0 | 0 | 13 | 0 | 22 |
| 6. Custom fields | 12 | 206 | 0 | 0 | 27 | 0 | 233 |
| 7. Access (03) | 26 | 149 | 0 | 0 | 46 | 0 | 195 |
| **Total** | **51** | **448** | **0** | **5** | **95** | **0** | **548** |

## Acceptance criteria

- [x] AC1: The run record names the acceptance commit `c702e18`. It gives the counts of `make test` and `make e2e-dev`. It gives `CI` run 51808712030 and `E2E` run 51808712067 with their result or "not read".
- [x] AC2: Each of the 548 child cases has exactly one state of the five. The counts per parent, per catalogue section and in total add up to 548.
- [x] AC3: A Pass case cites tests that exist on `c702e18` by their real names, and they passed in the run. A Fail case gives the cause. A Gap case says what is missing. A Deferred case cites its decision. A case whose evidence changed since `db2de8c` says so.
- [x] AC4: The catalogue file does not change.
- [x] AC5: The review record gives the Increment 3 gate status and each deliverable of the 06 Increment 3 row. It gives each parent with its counts. It gives the measurement results of AT-130, FIX-02 and the CF-10 lock window.
- [x] AC6: The review record groups the gaps by a proposed closing packet. It gives the catalogue questions Q1 to Q7 with their facts, options and recommendation, unchanged in meaning, and every other open item. It decides nothing.
- [x] AC7: The manual session script covers each manual case of catalogue section 12. Each step has an expected outcome and empty result fields. The script has the Increment 2 session fields.
- [x] AC8: The packet changes no file outside its scope. The Markdown files follow the documentation style of AGENTS.md. `make lint`, `make test`, `make security`, `make changelog-check` and `make e2e-dev` pass. `.github/scripts/validate_pr.py` passes on the PR draft.

Note on AC8: `make test` was not clean in either run. Each run had one flaky Vitest failure outside the packet. Each failed test passed alone, and no case cites it. The section "Checks" gives the results.

## Tests

- Evidence run on the clean worktree of `c702e18`:
  - pytest: 5,359 passed, 0 failed, in 25.8 minutes.
  - Vitest: 1,532 passed and 1 failed. `BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" failed once. It passed alone and with its whole file. No case cites it.
  - The web build and the no-eval check ran alone after the Vitest step and passed.
  - Playwright: 142 passed, 0 failed, 0 skipped, in 13.9 minutes, in parallel with `make test`. Cleanup complete.
- All 447 test citations of the catalogue are in the inventories of `c702e18`. Every cited test passed.
- `E2E` run 51808712067 on `c702e18`: success.
- `CI` run 51808712030 on `c702e18`: failure. Its annotation names `CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector". No case cites it. It failed in 3 of 13 local runs alone.
- Changed tests since `db2de8c`: packet 114 adds `test_job_entries_removal_to_empty`, which closes AT-60.8. No cited test was renamed.

## Items for the approver

Section 9 of `docs/reviews/increment-3-acceptance.md` gives facts, options and a recommendation for each item:

- Q1 to Q7 of the catalogue, unchanged in meaning, each with its state on `c702e18`.
- Catalogue open items 9 to 32, each with its state and what the approver can do. Items 9, 11, 15, 21, 24, 25 and 32 ask David to confirm a reading.
- N1: the CF-10 lock window misses 1,000 ms (longest probe wait 5,715 ms after packet 114). The brief states that David accepted the wait on 2026-12-25. No DEC records it, and the write target is C.
- N2: `CI` run 51808712030 on `c702e18` is red because of a flaky Vitest focus test of packet 105. Two other Vitest tests failed once each locally and passed alone. Recommendation: a small test fix packet for the three flaky tests, then a new `CI` run.
- N3: packet 117 is not on the acceptance commit. Rerun the cited tests of AT-54, AT-57 and AT-58 after it merges.
- N4: no DEC records Increment 2 acceptance. Parents with an Increment 2 part have no final verdict.
- N5: the catalogue header still says "Every case is Not run".
- N6: David runs the manual sessions S1 to S5. S5 needs NVDA.
- Gaps by proposed closing packet (section 8): A, API and access, 33. B, field values, CF-10 job and audit, 21. C, live team board, 24. D, screens, 10. E, a decision first (Q3, Q6, Q7), 7.

## Security Review

- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus: the Pass states of the access cases, because a wrong Pass can hide a missing check. The session script names no password.

## Not in this PR (Follow-ups)

- The four test-only gap packets A to D and the work of group E after the answers to Q3, Q6 and Q7.
- A fix of the three flaky Vitest tests. This packet changes no test.
- An AT-130 measurement with team board and two-board samples (Q6). No tool on main samples them.
- The copy of the manual session results into the run record, after David runs them.
- A rerun after packet 117 merges.

## Checks

- [x] `UV_NO_SYNC=1 make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [ ] `UV_NO_SYNC=1 make test`: not clean in one run. pytest 5,359 passed. Vitest 1,532 passed and 1 failed: `DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed". No case cites it. It passed alone and with its file. The whole Vitest suite then passed alone (1,533 passed). The web build and the no-eval check passed alone. The evidence run had the same pattern with a different test (`BoardLive.test.tsx`).
- [x] `UV_NO_SYNC=1 make security`: Bandit clean. pip-audit and both npm audits find no known vulnerability.
- [x] `UV_NO_SYNC=1 make changelog-check`: 53 fragment files and the Unreleased section pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 142 passed, 0 failed, 0 skipped, in 13.9 minutes. Cleanup complete. The evidence run gave the same result.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
- [x] Style checks of the added Markdown lines. They find none of these in prose:
  - a sentence of more than 25 words
  - a semicolon or a contraction
  - a modal of possibility or a Latin abbreviation.
  - The copied catalogue texts in the run record tables are not checked.

- Round 2 changed only Markdown, so `make test`, `make security` and `make e2e-dev` did not run again. The results above are from round 1. Round 2 ran `make lint`, `make changelog-check` and `validate_pr.py`, and all three pass.
- The three flaky Vitest tests are fixed in a separate test-reliability packet (packet 119).

## Review round 2

- The run record, section 4.1, and the acceptance record, section 3.3, list the 18 Pass cases that rest on a reading for David. No state or count changes.
- The manual session script names each comment control by its visible text and its accessible name, as the web source has them.
- In S5, each run uses its own texts, "Edit during run <n>" and "Live comment <n>". Each hide and unhide step names that comment.
- Generalising check: S1 to S4 now name each comment by its text. No other step of the three review records names a vague or unknown control.

## Open risks

- The `CI` run on the acceptance commit is red. The cause is a flaky test that no case cites, but a required check fails on `c702e18`.
- The job log of `CI` run 51808712030 needs authentication. The packet read only its public annotations.
- The evidence run of `make e2e-dev` ran in parallel with `make test`, at a load average of about 4 to 7.
