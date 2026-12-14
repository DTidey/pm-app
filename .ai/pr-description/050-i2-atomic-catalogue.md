## Summary
- New catalogue `docs/acceptance/increment-2-catalogue.md`: the atomic child cases of Increment 2 (TEST-01, DEC-47.10). Increment 2 acceptance runs it and records the results. This packet runs nothing and records no result.
- 45 parents and 442 child cases:
  - the 22 parents of the 06 index whose planned increment names 2: 242 cases
  - 23 access tests of 03 that another document ties to Increment 2: 200 cases. Section 2.1 of the catalogue states the rule, and table 9.2 gives the source of each test.
- Each case has an ID (`AT-nn.k`), basis, setup, action, one expected outcome, sources, planned evidence and the state Not run.
- Planned evidence:
  - 268 cases cite a test on main at `dfc61a1`. A script reads each cited file at that commit and finds each pytest function and each Vitest or Playwright title.
  - 102 cases wait for an unmerged packet: 029 (47), 030 (15), 032 (12), 033 (20, with 9 manual record cases) and 049 (8).
  - 14 cases are gaps with no test and no planned packet. The catalogue invents no test.
- Section 10 lists 42 parent parts that a later increment covers, each with its deciding source. Section 10.1 lists 6 parts that wait for Q3 and Q4. Each has a case. They stay an Increment 2 acceptance dependency.
- Section 14 holds six questions for David on real inconsistencies in 06 and 03.
- Location: `docs/acceptance/`, because the catalogue is a derived acceptance artefact (DOC-01). It is not a requirement document and not a review record. The spec gives the options.
- No change in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`.

## Spec
- Spec: `docs/specs/050-i2-atomic-catalogue.md`
- Test plan: `docs/test-plans/050-i2-atomic-catalogue.md`
- PR draft path: `.ai/pr-description/050-i2-atomic-catalogue.md`
- Requirements covered:
  - TEST-01 (C), 06 section 4
  - Feature acceptance (C, TEST-01, DEC-14), 06 section 2.1
  - the Increment 2 row (C), 06 section 2.3: "Run the atomic I2 catalogue"
  - DOC-01 and DEV-03 (C): atomic cases derive from 06
  - DEC-47.10 (C), with DEC-45.15, DEC-47.2, DEC-47.4, DEC-47.5, DEC-47.7 and DEC-47.11 for the deferred parts and the evidence rules.

## Acceptance Criteria
- [x] AC1: `docs/acceptance/increment-2-catalogue.md` exists. Its parent coverage table lists the 22 parents of the 06 index whose planned increment names 2. Each parent maps to at least one child case.
- [x] AC2: The catalogue states the rule that selects the 03 access tests. Its parent coverage table lists the 23 access tests of that rule (the 22 of the review record and AT-22), each with its source. Each one maps to at least one child case.
- [x] AC3: Each child case has eight fields. They are an `AT-nn.k` ID, basis, setup, action, one expected outcome, sources, planned evidence and the state "Not run".
- [x] AC4: Each child case has exactly one expected outcome. No case records a result other than "Not run".
- [x] AC5: A deferred-parts table lists each parent part that the index or a decision places in a later increment. Each row names the later increment and the source.
- [x] AC6: A gap table lists every child case whose planned evidence is "Gap". The catalogue invents no test.
- [x] AC7: Each case that waits for an unmerged packet (029, 030, 032, 033 or 049) names the packet. A table counts these cases for each packet.
- [x] AC8: Each test that the catalogue cites as existing evidence exists on main: each pytest `file::test`, each Vitest title and each Playwright title.
- [x] AC9: The catalogue lists the open items and the questions for David. The packet changes no file in `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, `api/`, `web/`, `e2e/` or `tests/`.
- [x] AC10: The Markdown files of the packet follow the documentation style of AGENTS.md. `CHANGELOG.md`, the log, the test plan and this draft describe the packet. `.github/scripts/validate_pr.py` passes on this draft.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - the access cases of section 8 against 03, because a wrong case can hide a missing check
  - the gap table: each gap is a real missing test, not a missing search.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make precommit`
- [x] The catalogue check of the test plan
- [x] The style check of the test plan on each new Markdown file
- [x] `.github/scripts/validate_pr.py` on this draft
- Results:
  - `make lint`: ruff, ruff format (570 files), mypy (326 files), import-linter (4 contracts kept), tsc and ESLint pass. Ruff format also checks the Python blocks of the test plan.
  - `make precommit`: ruff and ruff-format pass.
  - The catalogue check: 45 parents, 442 cases, 260 pytest and 79 title references at `dfc61a1`, 0 problems. Eighteen mutation runs each report the fault.
  - The style check: 0 errors and 0 long sentences in each new Markdown file and in the new log and changelog entries. The repository has no STE checker, so this is a rule script.
  - `tests/test_validate_pr.py`, `tests/test_workflow_docs.py` and `tests/test_repo_config.py`: 240 passed.
  - `.github/scripts/validate_pr.py` passes on this draft against `dfc61a1`.
  - `make test` and `make security` did not run. The packet changes no code, no dependency and no test.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Questions for David
The catalogue, section 14, gives the facts, the options and a recommendation for each question.
- Q1: 03 tests have no planned increment, and the 06 index shows "—" for them. A DEC can add the increment to the index (recommended), or accept the derivation of the catalogue.
- Q2: FIX-01 is not on main, but 06 sections 5.13 and 5.14 name FIX-01 data. A DEC can accept the access and demo fixtures for Increment 2 (recommended), or a packet can build FIX-01 first.
- Q3: AT-130 asks for samples on team boards and project pages, which come in Increments 3 and 4. The index gives no later part for them.
- Q4: AT-95 bullets 5 and 6 name comments, a team change and a restore. The index gives only "team board in 3".
- Q5: AT-111 (P) asks for an audit of a downgrade that DEC-41.2 refuses.
- Q6: AT-106 expects a rejection after a grant removal. A grant gives no project-link authority (AC-15), so the move commits in both orders.

## Open Risks
- The evidence column cites tests on main at `dfc61a1`. A later change can rename a test. The acceptance run reruns the catalogue check first.
- The catalogue check proves that a cited test exists. It does not prove that the test covers the case. The test plan lists the cases that the review read in the test code.
- Packets 029 and 049 run in parallel. When they merge, a follow-up replaces their packet numbers with test names.

## Follow-ups
- A DEC docs packet records the answers to Q1–Q6.
- A test packet or a decision closes the 72 gaps of section 11.

## Parallel packets
- Packets 029 (web) and 049 (test-only) run beside this one. This packet changes none of their files.
- When `CHANGELOG.md` or `log/changelog-2026-12-13.md` conflict, the packet that merges second merges `main` and keeps both entries, with the entries of `main` first.

## Round 2 (Codex review of `8d9898e`)
Hermes judged all nine findings valid. Each one is fixed:
- 1: AT-106.7 to AT-106.9 expect what `test_at106_grant_removal` asserts: the move commits in both orders, and the grantee loses read access. Q6 records the conflict with AT-106 in 03.
- 2: the AT-130 sample row left the deferred table, because no decision defers it. Section 10.1 lists it as pending Q3, with the AT-95 rows of Q4. Every deferred row cites a DEC, TEST-01 or the 06 index.
- 3: AT-65.7 and AT-65.8 repeat the task detail case with a long outage and with many changes (packet 030).
- 4: AT-107.7 drives `view.refetch` (packet 029, DEC-45.15).
- 5: AT-108.1 now covers tab one only. AT-108.14 and AT-108.16 cover tab two at its focus. AT-108.15 covers tab two before its session check (packet 029).
- 6: 33 cases split into two, each with the next free ID, so earlier IDs stay the same. The test plan, "Outcome review", lists each split and the outcomes kept as one.
- 7: AT-136 has one case for each KX-07 state (pending, saved, denied, conflict) and each KX-09 state. AT-136.1 expects a record with evidence for each C item.
- 8: the catalogue check reads the cited files at `dfc61a1` and compares the parents with the expected sets.
- 9: the setup code `MAN` is now `MANUAL`.

## Round 3 (Codex review of `de511dd`)
Hermes judged all 14 findings valid. 06, 03 and 07 decide each expected outcome. A test that asserts something else is a gap with "Partial:" or "Contradicting:".
- 1: a parent passes only when every child case passes, also in later increments.
- 2: the six parts that wait for Q3 and Q4 have cases, as gaps pending a decision.
- 3: AT-106.7 and AT-106.12 keep the rejection of 03. They are gaps pending Q6.
- 4: AT-108 has strict before-render cases for sign-out, account switch and session expiry (packet 029).
- 5: AT-102 has a closure case for each revocation point. Wrong or partial evidence became gaps.
- 6: AT-22 is a new access parent with five cases (Q1).
- 7: the assignee picker and the notes before save have browser cases.
- 8: AT-130 applies one 95th percentile to the whole mixed sample.
- 9: AT-136 has pending, saved, denied and conflict cases for drag, Move to, reorder and Save, and a verdict for each item.
- 10: AT-62 has the other-card drag, the drop result of each revision setup, and a split AT-62.11.
- 11: AT-41.8 and AT-92.13 cite the direct denials.
- 12: AT-28.3 and AT-31.4 have partial evidence and their real planned evidence.
- 13: AT-15.4 cites `test_at106_grant_removal`.
- 14: the check compares the coverage, packet and evidence tables with the case rows.
- Sweep A: four read-only reviews read every cited test. 38 cases changed, and 22 of them became gaps.
- Sweep B: every parent was walked sentence by sentence. Round 3 adds 103 cases. The test plan lists the parents.

## Round 4 (final, Codex review of `a954475`, PM-110 B)
The Codex review of the catalogue completeness is best-effort. The Increment 2 acceptance run is the real control. Findings of the same kind after round 4 become catalogue open items.
- 1: AT-07.2 has a visible Data task and an unassigned Contributor of Platform, as in packet 049 AC2.
- 2: AT-05.4 expects that the change of each assignee succeeds, each at the current revision (packet 049 AC1).
- 3: AT-108.35 to AT-108.40 check that cached pages and stored query data are cleared before render, for sign-out, account switch and expiry. All six are gaps.
- 4: AT-108.31 is split. AT-108.34 checks the empty storage.
- 5: AT-64.11 and AT-64.12 cite the late-commit tests. AT-64.13 is the live refresh of the open inbox (packet 032).
- 6: AT-62.6 cites `test_create_and_move_frames`, which reads the frames that the client receives.
- 7: AT-111.8 keeps the P audit of the downgrade, as "Gap. Pending decision, Q5".
- 8: the check compares the packet rows and both ends of each coverage range. Four new mutation runs each report the fault.
- 9: section 2.2 says that a pending part gets a case.
- 10: the ten mixed-evidence case IDs are a list.
