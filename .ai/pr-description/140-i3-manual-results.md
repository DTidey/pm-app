## Summary

Spec: `docs/specs/140-i3-manual-results.md`

David Tidey ran the five manual sessions of `docs/reviews/increment-3-manual-sessions.md` on the demo on 2026-12-28, on `733ab54`. Every session passed. This packet records the results exactly as David reported them. It moves AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17 from Manual pending to Pass in `docs/reviews/increment-3-catalogue-run.md`.

Totals of the run record: before, Pass 448, Manual pending 5, Gap 95. After, Pass 453, Manual pending 0, Gap 95. The total stays 548.

Security review disposition: no meaningful security impact. The packet changes documentation only.

Acceptance criteria:

- [x] AC1: The session script holds the session fields, a Pass in each step Result cell, the S5 run table and the Results table. Each value is exactly as David reported it. Its status line is "Run on 2026-12-28 by David Tidey. All five sessions pass".
- [x] AC2: In the run record, AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17 are Pass. Each row cites its session, run by David Tidey on 2026-12-28 on `733ab54`, and keeps its Partial text.
- [x] AC3: A script recounts the case rows of section 9 of the run record. The counts match table 4.1, table 4.2, table 4.3 and the AT-31 count line. The total stays 548.
- [x] AC4: The run record says in one sentence that the manual cases ran on `733ab54`, a later commit of main than the acceptance commit. Section 5.2 lists no Manual pending case.
- [x] AC5: Catalogue section 12 has no status or result field, so `docs/acceptance/increment-3-catalogue.md` does not change.
- [x] AC6: The packet changes no file outside its scope. The Markdown files obey the documentation style of AGENTS.md. The checks `make lint`, `make test`, `make security` and `make changelog-check` pass. The `make e2e-dev` run passes, apart from one intermittent test that passes alone (refer to Checks). The script `.github/scripts/validate_pr.py` passes on the PR draft.

## Changes

- `docs/reviews/increment-3-manual-sessions.md`: status line, session fields, each step result, the S5 run table and the Results table.
- `docs/reviews/increment-3-catalogue-run.md`:
  - the five AT-31 rows of section 9 are Pass, with the session evidence and the Partial text
  - tables 4.1, 4.2 and 4.3 and the AT-31 count line
  - one sentence in section 4.1 on the commit `733ab54`
  - section 5.2 states that no case is Manual pending, and its table gains a Result column
  - the rule of section 3 now reads "A manual case keeps Manual pending until its session passes."
- New: the spec, the test plan, this PR draft, `docs/changelog/unreleased/140-i3-manual-results.md` and `log/140-i3-manual-results.md`.

## Tests

- Recount script on section 9 against tables 4.1, 4.2 and 4.3: no mismatch before and no mismatch after.
- `git diff origin/main -- docs/acceptance/increment-3-catalogue.md` is empty.

## Items for the approver

- David gave no step notes and no NVDA speech text. The notes cells say "Run by David Tidey, 2026-12-28. No notes." The S5 notes say that David reported no announcement that moved the focus or interrupted the input, and gave no speech text.
- The manual cases ran on `733ab54`, not on the acceptance commit `c702e18`. The session script allows a later commit of main.

## Not in this PR (Follow-ups)

- The intermittent failure of the `field-admin.spec.ts` promote test in the full `make e2e-dev` run. Refer to Checks.
- `docs/reviews/increment-3-acceptance.md` still shows 448 Pass and 5 Manual pending, and item N6 still asks for the sessions. The later Increment 3 acceptance packet updates it.
- The Increment 3 acceptance decision.

## Checks

The results of `make test`, `make security` and `make e2e-dev` are from round 1. Rounds 2 to 4 changed only Markdown. Each round ran `make lint`, `make changelog-check` and `validate_pr.py` again.

- `make lint`: pass.
- `make test`: pass. pytest 5474 passed. Vitest 81 files and 1584 tests passed. The web build and the no-eval check passed.
- `make security`: pass. Bandit, pip-audit and the npm audits found nothing.
- `make changelog-check`: pass, 76 fragment files.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 142 passed and 1 failed. The run cleaned up its stack.
  - The failed test is `e2e/tests/field-admin.spec.ts` "AT-54, AT-61: the owner creates a project field and an administrator promotes it", line 120. The promote succeeded, but the row "Stage ..." did not show in "Active organisation fields" within 20 seconds.
  - Alone (`--project field-admin --grep "administrator promotes it"`), the test passed in 4.9 seconds. The run cleaned up its stack.
  - This packet changes only Markdown, so the failure is not from this packet. The load average was about 3.
- `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`): "PR validation passed."
