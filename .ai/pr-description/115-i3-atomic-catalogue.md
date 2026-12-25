## Summary

- Spec: `docs/specs/115-i3-atomic-catalogue.md`
- Test plan: `docs/test-plans/115-i3-atomic-catalogue.md`
- PR draft: `.ai/pr-description/115-i3-atomic-catalogue.md`
- Build plan row I3-21 of spec 065 (DEC-52.16): the Increment 3 atomic acceptance catalogue (TEST-01). Docs only.
- 51 parents and 548 child cases. Every case is Not run. The acceptance run I3-23 runs them.
- Spec 065 no longer calls the catalogue questions Q3 and Q4 open. DEC-50.3 A and DEC-50.4 A answered them on 2026-12-20.

## Changes

- `docs/acceptance/increment-3-catalogue.md` (new):
  - Rules, case IDs and setup codes. New IDs of a parent continue after its Increment 2 IDs. AT-95.12, AT-95.13, AT-130.11 and AT-130.13 keep their IDs (DEC-50.3, DEC-50.4).
  - The child cases of 25 parents of 06 and 26 parents of 03. AT-31 is a parent for its comment journey (DEC-47.7).
  - Section 8: six Increment 3 row items that no parent test names.
  - Coverage tables, 38 deferred parts, 96 gaps, 5 manual cases, 32 open items and 7 questions for David.
- `docs/specs/065-increment-3-design.md`: seven Q3 and Q4 statements give the answers, plus one dated decision log line.
- Packet documents: spec, test plan, this draft, `log/115-i3-atomic-catalogue.md` and the changelog fragment.
- Review fixes: every open item reference of the catalogue matches section 13. Open item 32 holds the AT-11 total point that AT-11.5 cites. The spec lists Q1 to Q7 in "Questions for David".

| Count | Value |
|---|---|
| Parents | 51 (25 of 06, 26 of 03) |
| Child cases | 548 |
| Basis C / P | 512 / 36 |
| Evidence: a test on main | 447 |
| Gaps | 96 |
| Manual cases | 5 (AT-31.10 to AT-31.13 and AT-31.17) |
| Deferred parts | 38 |

## Tests

- No test changes. The catalogue check of the test plan passes: 51 parents, 548 cases, 0 problems.
- It found all 443 pytest and 163 Vitest or Playwright references in the files at `db2de8c`.
- The gap and manual tables equal the case rows. Every deferred row cites the 06 index, a DEC or TEST-01.

## Acceptance criteria

- [x] AC1: `docs/acceptance/increment-3-catalogue.md` exists. Its coverage tables list the 50 parents of the 06 index whose planned increment names 3, and AT-31 for its comment journey (DEC-47.7). Each parent maps to at least one child case.
- [x] AC2: Each child case has eight fields. They are an ID of the form `AT-nn.k`, basis (C or P, with its source), setup and action. The others are one expected outcome, source requirements, planned evidence and the execution state "Not run".
- [x] AC3: The IDs of a parent with Increment 2 catalogue cases continue after the highest Increment 2 ID. AT-95.12, AT-95.13, AT-130.11 and AT-130.13 keep their IDs. Other parents count from 1 with no hole.
- [x] AC4: A deferred-parts table lists each parent part that is in a later increment. Each row names the later increment and its source: the 06 index, a DEC or TEST-01.
- [x] AC5: A gap table lists every child case whose planned evidence is "Gap". A manual table lists every manual case with what David must do. The catalogue invents no test.
- [x] AC6: Each test that the catalogue cites as evidence exists on main at `db2de8c`. This covers each pytest `file::test`, each Vitest title and each Playwright title. The test plan gives the check.
- [x] AC7: The catalogue lists the Increment 3 row items without a parent test, the open items and the questions for David.
- [x] AC8: Spec 065 no longer says that Q3 or Q4 is open or unanswered. Each corrected statement gives DEC-50.3 A or DEC-50.4 A. A dated decision log line records the change.
- [x] AC9: The packet changes no file in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`. The Markdown follows the documentation style of AGENTS.md. `.github/scripts/validate_pr.py` passes.

## Security review

- No meaningful security impact. The packet changes no code, route, permission, setting or dependency.
- Many cases describe access checks (03). A wrong case can hide a missing check, so the reviewer compares the access cases with 03.
- The catalogue names synthetic fixture users only.

## Items for the approver

Questions for David (catalogue, section 14). Each one needs a DEC:

- Q1: index entries without a later or earlier part. AT-31 has a comment journey in Increment 3 (DEC-47.7). AT-57, AT-58, AT-59, AT-60, AT-70, AT-71, AT-97, AT-99 and AT-123 have parts that later increments deliver. Recommendation A: a DEC revises the index entries.
- Q2: the Increment 3 row items without a parent test: status notification, bulk assignee replacement, retirement checklist, handover support and the KX-07 position. Recommendation A: a DEC adds parent tests.
- Q3: AT-106 owner transfer in the bulk team change has no test and no deferral (AT-106.21 to AT-106.24). Recommendation A: a test-only packet with an SQL owner transfer, as the Increment 2 tests did.
- Q4: AT-107 names a grant removal (Increment 4). The tests use a membership removal. Recommendation A: a DEC accepts it as the Increment 3 trigger.
- Q5: 06 names FIX-01 data. Most tests write their own rows on the access fixture. Recommendation A: a DEC accepts that for Increment 3.
- Q6: AT-130.11 and AT-130.13 have no measurement on main. Recommendation A: a measurement packet, then a new AT-130 run.
- Q7: AT-84 comment case: a board card shows no comment. Recommendation A: a DEC states the board outcome.

Other points:

- 96 gaps. The largest groups are AT-62 and AT-84 on the team board, AT-79 and AT-82 (setup of 03 not used), and AT-106 owner transfer. A test-only packet before I3-23 can close most of them, as DEC-50.7 did for Increment 2.
- The 5 manual cases need a screen reader for AT-31.17. DEC-50.8 records that none was available for Increment 2.
- The job prompt named `115-cf10-field-change-job` for the spec and this draft. That stem is a copy from packet 113, so this packet uses `115-i3-atomic-catalogue`, after the branch.

## Not in this PR (Follow-ups)

- The DEC packet that records the answers to Q1 to Q7.
- A test-only packet for the gaps of built behaviour.
- The Increment 3 acceptance run (I3-23).
- The AT-95 row of the spec 065 "Acceptance mapping" still names only bullets 1 to 3 and 7 on a team board. The catalogue follows the index. A later docs packet can align the row.

## Checks

- `make lint`: passed (ruff check, ruff format, mypy strict, import-linter, tsc, ESLint)
- `make test`: passed. pytest 5337 passed in 1,651 seconds. Vitest 1533 of 1533 passed. The web build and the no-eval check passed
- `make security`: passed. Bandit, pip-audit and npm audit in `web/` and `e2e/` found no known vulnerability
- `make changelog-check`: passed (50 fragments)
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed, 142 of 142 in 15.0 minutes. The cleanup left no container, network, volume, image tag or folder
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed
- The catalogue check of the test plan: 51 parents, 548 cases, 0 problems

Generated with [Claude Code](https://claude.com/claude-code)
